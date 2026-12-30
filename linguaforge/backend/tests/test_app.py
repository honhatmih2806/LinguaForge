import csv
import io
import json
import sqlite3
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from backend.db import connect
from backend.generator import generate, grade, normalize
from backend.main import app
from backend.scheduler import utcnow


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('LINGUAFORGE_DB', str(tmp_path / 'test.db'))
    with TestClient(app) as client:
        yield client


def make_csv(count=50):
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['type', 'japanese', 'reading', 'english'])
    for i in range(count):
        writer.writerow(['vocab', f'テスト{i}', f'てすと{i}', f'test word {i}'])
    return out.getvalue().encode('utf-8-sig')


def test_T01_T03_import_50_and_duplicates(client):
    before = len(client.get('/items').json())
    result = client.post('/import', files={'file': ('sample.csv', make_csv())}).json()
    assert result == {'imported': 50, 'errors': []}
    assert len(client.get('/items').json()) == before + 50
    second = client.post('/import', files={'file': ('sample.csv', make_csv())}).json()
    assert second['imported'] == 0 and len(second['errors']) == 50


def test_T02_missing_english_reports_line(client):
    data = 'type,japanese,english\nvocab,テスト,\nvocab,テスト2,valid\n'
    result = client.post('/import', files={'file': ('x.csv', data.encode())}).json()
    assert result['imported'] == 1
    assert result['errors'] == [{'line': 2, 'message': 'Missing: english'}]


def test_import_validation_and_quoted_fields(client):
    bad = client.post('/import', files={'file': ('x.csv', b'\xff')}).json()
    assert bad['errors'][0]['line'] == 1
    data = 'type,japanese,english\nvocab,テスト,"test, sample"\ninvalid,無効,no\n'
    result = client.post('/import', files={'file': ('x.csv', data.encode())}).json()
    assert result['imported'] == 1 and result['errors'][0]['line'] == 3


def test_T04_mcq_has_four_unique_choices(client):
    result = client.post('/questions/generate', json={'item_ids': [1], 'kinds': ['mcq']}).json()
    q = result['generated'][0]
    assert q['status'] == 'draft'
    assert len(q['choices']) == len(set(q['choices'])) == 4
    assert sum(c in q['answers'] for c in q['choices']) == 1


def test_T05_answer_normalization(client):
    with connect() as conn:
        row = conn.execute("SELECT * FROM questions WHERE item_id=1 AND kind='mcq'").fetchone()
        assert grade(row, ' Water  。')
    assert normalize('　水。 ') == '水'
    assert normalize('to  eat!') == 'to eat'
    assert normalize('an ice') != normalize('a nice')


def test_T06_again_is_sooner_than_easy(client):
    due = []
    for item_id, rating in [(1, 1), (2, 4)]:
        q = next(q for q in client.get('/questions?status=approved').json() if q['item_id'] == item_id and q['kind'] == 'flashcard' and q['direction'] == 'ja_en')
        feedback = client.post('/answers', json={'question_id': q['id']}).json()
        result = client.post('/reviews', json={'item_id': item_id, 'rating': rating, 'log_id': feedback['log_id']})
        assert result.status_code == 200
        due.append(result.json()['due'])
    assert due[0] < due[1]


def test_T07_state_survives_restart(client):
    q = client.get('/session/today?kind=flashcard').json()['questions'][0]
    answer = client.post('/answers', json={'question_id': q['id']}).json()
    client.post('/reviews', json={'item_id': q['item_id'], 'rating': 4, 'log_id': answer['log_id']})
    before = client.get(f"/items/{q['item_id']}").json()['reviews']
    with TestClient(app) as second:
        assert second.get(f"/items/{q['item_id']}").json()['reviews'] == before


def test_draft_excluded_from_session_and_answer(client):
    client.post('/import', files={'file': ('x.csv', make_csv(1))})
    item_id = client.get('/items?search=test%20word%200').json()[0]['id']
    q = client.post('/questions/generate', json={'item_ids': [item_id], 'kinds': ['flashcard']}).json()['generated'][0]
    assert q['id'] not in [i['id'] for i in client.get('/session/today').json()['questions']]
    assert client.post('/answers', json={'question_id': q['id']}).status_code == 404
    assert client.patch(f"/questions/{q['id']}", json={'status': 'approved'}).status_code == 200


@pytest.mark.parametrize('kind', ['mcq', 'typing', 'cloze', 'matching', 'ordering', 'dictation'])
def test_each_exercise_grades_correct_and_wrong(client, kind):
    q = next(q for q in client.get('/questions?status=approved').json() if q['kind'] == kind)
    answer = json.loads(q['answers'][0]) if kind == 'matching' else q['answers'][0]
    good = client.post('/answers', json={'question_id': q['id'], 'answer': answer}).json()
    bad = client.post('/answers', json={'question_id': q['id'], 'answer': 'definitely wrong'}).json()
    assert good['correct'] is True and bad['correct'] is False


def test_kanji_and_direction_independence(client):
    kanji = client.get('/items?type=kanji').json()[0]
    detail = client.get(f"/items/{kanji['id']}").json()
    assert detail['kanji']['strokes'] == 3
    assert detail['kanji']['onyomi'] and detail['kanji']['kunyomi'] and detail['kanji']['han_viet']
    with connect() as conn:
        q = generate(conn, 1, 'typing', 'en_ja')
        assert set(q['answers']) == {'水', 'みず'}


def test_no_answers_leak_in_session(client):
    data = client.get('/session/today?kind=matching').json()
    assert data['questions']
    for q in data['questions']:
        assert 'answers' not in q and 'explanation' not in q
        assert set(q['metadata']) == {'left', 'right'}
    for q in client.get('/session/today?direction=reading').json()['questions']:
        assert 'reading' not in q and 'reading' not in q['metadata']


def test_no_voice_excludes_dictation_from_mixed_sessions_and_exam(client):
    for url in ('/session/today?direction=en_ja&include_audio=false', '/exam?include_audio=false'):
        assert all(q['kind'] != 'dictation' for q in client.get(url).json()['questions'])


def test_due_first_backlog_pauses_new(client):
    with connect() as conn:
        from backend.scheduler import review
        for item in conn.execute('SELECT id FROM items LIMIT 31').fetchall():
            review(conn, item['id'], 'ja_en', 3)
        conn.execute('UPDATE review_states SET due=?', ((utcnow()-timedelta(days=1)).isoformat(),))
    data = client.get('/session/today').json()
    assert data['due_count'] == 31 and data['new_count'] == 0 and data['backlog'] is True
    assert len(data['questions']) == 31


def test_review_only_and_daily_quota(client):
    assert client.get('/session/today?new_limit=0').json()['questions'] == []
    for q in client.get('/session/today?kind=flashcard&new_limit=5').json()['questions']:
        log = client.post('/answers', json={'question_id': q['id']}).json()
        client.post('/reviews', json={'item_id': q['item_id'], 'direction': q['direction'], 'rating': 4, 'log_id': log['log_id']})
    assert client.get('/session/today?new_limit=5').json()['new_count'] == 0


def test_invalid_review_and_repeat_protected(client):
    q = client.get('/session/today').json()['questions'][0]
    log = client.post('/answers', json={'question_id': q['id'], 'answer': 'x'}).json()
    body = {'item_id': q['item_id'], 'direction': q['direction'], 'rating': 3, 'log_id': log['log_id']}
    assert client.post('/reviews', json={**body, 'rating': 5}).status_code == 422
    assert client.post('/reviews', json=body).status_code == 200
    assert client.post('/reviews', json=body).status_code == 409


def test_question_validation(client):
    q = client.post('/questions/generate', json={'item_ids': [1], 'kinds': ['mcq']}).json()['generated'][0]
    assert client.patch(f"/questions/{q['id']}", json={'choices': ['water']*4, 'status': 'approved'}).status_code == 422
    assert client.patch(f"/questions/{q['id']}", json={'answers': ['']}).status_code == 422


def test_exam_and_stats(client):
    exam = client.get('/exam').json()
    assert len(exam['questions']) == 16
    assert len({q['item_id'] for q in exam['questions']}) == 16
    answers = []
    with connect() as conn:
        for q in exam['questions']:
            expected = json.loads(conn.execute('SELECT answers FROM questions WHERE id=?', (q['id'],)).fetchone()[0])[0]
            answers.append({'question_id': q['id'], 'answer': json.loads(expected) if q['kind'] == 'matching' else expected})
    result = client.post('/exam', json={'mode': 'placement', 'answers': answers}).json()
    assert result['score'] == result['total'] == 16
    assert client.get('/stats').json()['exams'][0]['score'] == 16
    assert client.post('/exam', json={'mode': 'mock', 'answers': [answers[0]] * 2}).status_code == 422


def test_backup_is_valid_sqlite(client, tmp_path):
    response = client.get('/export')
    assert response.status_code == 200
    path = tmp_path / 'backup.db'
    path.write_bytes(response.content)
    with sqlite3.connect(path) as conn:
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert conn.execute('SELECT count(*) FROM items').fetchone()[0] == 60
