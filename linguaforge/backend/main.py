import json
import random
import sqlite3
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .db import ROOT, connect, init_db
from .generator import DIRECTIONS, KINDS, generate, grade, public_question, unpack
from .importer import import_csv
from .scheduler import review, utcnow
from .library import find_items, item_filter
from .content_api import router as content_router
from .resources_api import router as resources_router
from .resource_index import seed_resources
from .markdown_import import router as markdown_router
from .course_groups import title_for_source
from .dictionary_api import router as dictionary_router
from .learning_api import router as learning_router
from .sentence_display import sentence_display


def seed_data():
    with connect() as conn:
        if conn.execute('SELECT COUNT(*) FROM items').fetchone()[0]:
            return
        import_csv(conn, (ROOT / 'data' / 'seed.csv').read_bytes(), 'LinguaForge original starter examples')
        for item in conn.execute('SELECT id,reading FROM items').fetchall():
            for direction in ('ja_en', 'en_ja') + (('reading',) if item['reading'] else ()):
                q = generate(conn, item['id'], 'flashcard', direction)
                conn.execute("UPDATE questions SET status='approved' WHERE id=?", (q['id'],))
            # Starter examples are authored with the bundled CSV. User-generated questions always stay draft.
            for kind in ('mcq', 'typing', 'cloze', 'matching', 'ordering', 'dictation'):
                try:
                    q = generate(conn, item['id'], kind, 'reading' if kind == 'typing' else 'ja_en')
                    conn.execute("UPDATE questions SET status='approved' WHERE id=?", (q['id'],))
                except ValueError:
                    pass


@asynccontextmanager
async def lifespan(app):
    init_db()
    seed_data()
    seed_resources()
    yield


app = FastAPI(title='LinguaForge local API', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173', 'http://127.0.0.1:5173'],
                   allow_methods=['*'], allow_headers=['*'])
app.include_router(content_router)
app.include_router(resources_router)
app.include_router(markdown_router)
app.include_router(dictionary_router)
app.include_router(learning_router)


@app.get('/health')
def health():
    return {'status': 'ok', 'app': 'linguaforge', 'version': '2.0'}


@app.post('/import')
async def import_file(file: UploadFile = File(...)):
    content = await file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(413, 'CSV must be smaller than 5 MB.')
    with connect() as conn:
        return import_csv(conn, content)


@app.get('/items')
def items(search: str = '', type: str = '', tag: str = '', level: str = '', source: str = '',
          limit: int = Query(10000, ge=1, le=10000), offset: int = Query(0, ge=0), lesson:str=''):
    with connect() as conn:
        return find_items(conn,search,type,level,source,tag,limit,offset,lesson)['items']


@app.get('/library')
def library(search: str = '', type: str = '', tag: str = '', level: str = '', source: str = '',
            limit: int = Query(60, ge=1, le=200), offset: int = Query(0, ge=0), lesson:str=''):
    with connect() as conn:
        return find_items(conn,search,type,level,source,tag,limit,offset,lesson)


@app.get('/items/{item_id}')
def item_detail(item_id: int):
    with connect() as conn:
        item = conn.execute('SELECT * FROM items WHERE id=?', (item_id,)).fetchone()
        if not item:
            raise HTTPException(404, 'Item not found.')
        info = conn.execute('SELECT * FROM kanji_info WHERE item_id=?', (item_id,)).fetchone()
        grammar = conn.execute('SELECT * FROM grammar_details WHERE item_id=?', (item_id,)).fetchone()
        sources = conn.execute('''SELECT s.title,s.url,s.license,x.level,x.lesson,x.source_id,x.metadata FROM item_sources x
            JOIN data_sources s ON s.id=x.source_id WHERE x.item_id=?''', (item_id,)).fetchall()
        display_title=next((json.loads(r['metadata']).get('display_title') for r in reversed(sources) if json.loads(r['metadata']).get('display_title')),item['english'] if item['type']=='grammar' else '')
        return {**dict(item),'display_title':display_title, 'sentences': [sentence_display(r) for r in conn.execute('SELECT * FROM sentences WHERE item_id=?', (item_id,))],
                'kanji': dict(info) if info else None,
                'grammar': dict(grammar) if grammar else None, 'sources': [{**{k:r[k] for k in ('url','license','level','lesson')},'title':title_for_source(r),'details':json.loads(r['metadata']) if r['source_id'].startswith('ai-md-') else None} for r in sources],
                'reviews': [dict(r) for r in conn.execute('SELECT direction,due FROM review_states WHERE item_id=?', (item_id,))]}


class GenerateBody(BaseModel):
    item_ids: list[int] = Field(min_length=1, max_length=500)
    kinds: list[str] = Field(default=['flashcard'], min_length=1, max_length=7)
    direction: Literal['ja_en', 'en_ja', 'reading'] = 'ja_en'


@app.post('/questions/generate')
def generate_questions(body: GenerateBody):
    generated, errors = [], []
    with connect() as conn:
        for item_id in dict.fromkeys(body.item_ids):
            for kind in dict.fromkeys(body.kinds):
                try:
                    generated.append(generate(conn, item_id, kind, body.direction))
                except ValueError as exc:
                    errors.append({'item_id': item_id, 'kind': kind, 'message': str(exc)})
    return {'generated': generated, 'errors': errors}


@app.get('/questions')
def questions(status: str = 'draft', item_id: int | None = None, level: str = '', limit: int = Query(1000,ge=1,le=10000), offset:int=Query(0,ge=0)):
    with connect() as conn:
        where,filters=item_filter(level=level)
        rows = conn.execute(f'''SELECT q.*, i.japanese FROM questions q JOIN items i ON i.id=q.item_id
            WHERE (?='' OR q.status=?) AND (? IS NULL OR q.item_id=?) AND {where} ORDER BY q.id DESC LIMIT ? OFFSET ?''',
            (status, status, item_id, item_id, *filters, limit, offset)).fetchall()
        return [unpack(r) for r in rows]


class QuestionPatch(BaseModel):
    prompt: str | None = Field(default=None, min_length=1)
    answers: list[str] | None = Field(default=None, min_length=1)
    choices: list[str] | None = None
    explanation: str | None = None
    status: Literal['draft', 'approved', 'rejected'] | None = None


def validate_question(q):
    if not q['prompt'].strip() or not q['answers'] or not all(a.strip() for a in q['answers']):
        raise HTTPException(422, 'A non-empty prompt and accepted answers are required.')
    if q['kind'] == 'mcq':
        if len(set(q['choices'])) != 4 or sum(c in q['answers'] for c in q['choices']) != 1:
            raise HTTPException(422, 'Multiple choice needs 4 distinct choices and exactly 1 correct choice.')
    if q['kind'] == 'matching':
        try:
            pairs = json.loads(q['answers'][0])
            if set(pairs) != {i['id'] for i in q['metadata']['left']} or set(pairs.values()) != set(q['metadata']['right']):
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            raise HTTPException(422, 'Matching answers must match the generated pairs.')
    if q['kind'] == 'ordering':
        from collections import Counter
        if not any(Counter(''.join(q['choices'])) == Counter(a) for a in q['answers']):
            raise HTTPException(422, 'The sentence must use all generated fragments.')


@app.patch('/questions/{question_id}')
def patch_question(question_id: int, body: QuestionPatch):
    with connect() as conn:
        row = conn.execute('SELECT * FROM questions WHERE id=?', (question_id,)).fetchone()
        if not row:
            raise HTTPException(404, 'Question not found.')
        q = unpack(row)
        updates = body.model_dump(exclude_none=True)
        q.update(updates)
        validate_question(q)
        for key, value in updates.items():
            conn.execute(f'UPDATE questions SET {key}=? WHERE id=?',
                         (json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value, question_id))
        return unpack(conn.execute('SELECT * FROM questions WHERE id=?', (question_id,)).fetchone())


@app.get('/session/today')
def session(new_limit: int = Query(10, ge=0, le=10), direction: str = 'ja_en', kind: str = '', include_audio: bool = True,
            level: str = '', source: str = '', type: str = '', lesson:str=''):
    if direction not in DIRECTIONS or (kind and kind not in KINDS):
        raise HTTPException(422, 'Unsupported direction or exercise.')
    now = utcnow()
    with connect() as conn:
        where,filters = item_filter(item_type=type, level=level, source=source,lesson=lesson)
        rows = conn.execute(f'''SELECT q.*,r.due,i.reading,i.level,i.type item_type FROM questions q JOIN items i ON i.id=q.item_id LEFT JOIN review_states r
            ON r.item_id=q.item_id AND r.direction=q.direction
            WHERE q.status='approved' AND q.direction=? AND (?='' OR q.kind=?)
            AND (r.due IS NULL OR r.due<=?) AND {where} ORDER BY r.due IS NULL,r.due,q.id''',
            (direction, kind, kind, now.isoformat(), *filters)).fetchall()
        grouped = {}
        for row in rows:
            if not kind and not include_audio and row['kind'] == 'dictation':
                continue
            grouped.setdefault(row['item_id'], []).append(row)
        due = [group for group in grouped.values() if group[0]['due']]
        new = [group for group in grouped.values() if not group[0]['due']]
        first_dates = conn.execute('''SELECT count(*) FROM (
            SELECT item_id, min(answered_at) AS first_day FROM review_logs WHERE rating IS NOT NULL GROUP BY item_id
            ) WHERE substr(first_day,1,10)=?''', (now.date().isoformat(),)).fetchone()[0]
        remaining = 0 if len(due) >= 30 else max(0, new_limit - first_dates)
        selected = due[:100] + new[:remaining]
        return {'questions': [public_question(random.choice(g)) for g in selected],
                'due_count': len(due), 'new_count': min(len(new), remaining),
                'backlog': len(due) >= 30, 'daily_new_studied': first_dates}


class AnswerBody(BaseModel):
    question_id: int
    answer: str | dict[str, str] = ''
    ms: int = Field(default=0, ge=0, le=86400000)


@app.post('/answers')
def answer(body: AnswerBody):
    with connect() as conn:
        row = conn.execute("SELECT * FROM questions WHERE id=? AND status='approved'", (body.question_id,)).fetchone()
        if not row:
            raise HTTPException(404, 'Approved question not found.')
        correct = None if row['kind'] == 'flashcard' else grade(row, body.answer)
        cur = conn.execute('''INSERT INTO review_logs(item_id,question_id,direction,correct,answered_at,ms)
            VALUES(?,?,?,?,?,?)''', (row['item_id'], row['id'], row['direction'], correct, utcnow().isoformat(), body.ms))
        return {'correct': correct, 'answers': json.loads(row['answers']), 'explanation': row['explanation'], 'log_id': cur.lastrowid}


class ReviewBody(BaseModel):
    item_id: int
    direction: Literal['ja_en', 'en_ja', 'reading'] = 'ja_en'
    rating: int = Field(ge=1, le=4)
    log_id: int


@app.post('/reviews')
def post_review(body: ReviewBody):
    with connect() as conn:
        log = conn.execute('SELECT * FROM review_logs WHERE id=? AND item_id=? AND direction=?',
                           (body.log_id, body.item_id, body.direction)).fetchone()
        if not log:
            raise HTTPException(404, 'Matching answer log not found.')
        if log['rating'] is not None:
            raise HTTPException(409, 'This answer has already been reviewed.')
        return review(conn, body.item_id, body.direction, body.rating, body.log_id)


@app.get('/stats')
def stats(days: int = Query(30, ge=7, le=365), level: str = ''):
    now = utcnow()
    start = (now - timedelta(days=days - 1)).date().isoformat()
    with connect() as conn:
        where, filters = item_filter(level=level)
        totals = {r['type']: r['n'] for r in conn.execute(f'SELECT i.type,count(*) n FROM items i WHERE {where} GROUP BY i.type', filters)}
        logs = conn.execute(f'SELECT l.* FROM review_logs l JOIN items i ON i.id=l.item_id WHERE l.answered_at>=? AND {where} ORDER BY l.answered_at', (start,*filters)).fetchall()
        graded = [r for r in logs if r['correct'] is not None]
        activity = []
        for offset in range(days):
            day = (now - timedelta(days=days - 1 - offset)).date().isoformat()
            daily = [r for r in logs if r['answered_at'][:10] == day]
            activity.append({'date': day, 'count': len(daily), 'correct': sum(r['correct'] or 0 for r in daily)})
        weak_rows = conn.execute(f'''SELECT i.*,count(*) attempts, round(avg(l.correct)*100) accuracy
            FROM review_logs l JOIN items i ON i.id=l.item_id WHERE l.answered_at>=? AND l.correct IS NOT NULL
            AND {where} GROUP BY i.id ORDER BY accuracy,attempts DESC LIMIT 8''', (start,*filters)).fetchall()
        topics = conn.execute(f'''SELECT i.tags topic, count(*) attempts, round(avg(l.correct)*100) accuracy
            FROM review_logs l JOIN items i ON i.id=l.item_id WHERE l.answered_at>=? AND l.correct IS NOT NULL
            AND {where} GROUP BY i.tags ORDER BY accuracy''', (start,*filters)).fetchall()
        active_days = {r['answered_at'][:10] for r in conn.execute('SELECT answered_at FROM review_logs')}
        streak, cursor = 0, now.date()
        if cursor.isoformat() not in active_days:
            cursor -= timedelta(days=1)
        while cursor.isoformat() in active_days:
            streak += 1
            cursor -= timedelta(days=1)
        return {'total': sum(totals.values()), 'by_type': totals,
                'studied': conn.execute(f'SELECT count(DISTINCT r.item_id) FROM review_states r JOIN items i ON i.id=r.item_id WHERE {where}', filters).fetchone()[0],
                'due': conn.execute(f'SELECT count(*) FROM review_states r JOIN items i ON i.id=r.item_id WHERE due<=? AND {where}', (now.isoformat(),*filters)).fetchone()[0],
                'drafts': conn.execute("SELECT count(*) FROM questions WHERE status='draft'").fetchone()[0],
                'reviews': len(logs), 'accuracy': round(sum(r['correct'] for r in graded) / len(graded) * 100) if graded else None,
                'minutes': round(sum(r['ms'] for r in logs) / 60000, 1), 'streak': streak,
                'activity': activity, 'weak_items': [dict(r) for r in weak_rows], 'topics': [dict(r) for r in topics],
                'exams': [dict(r) for r in conn.execute('SELECT * FROM exam_results ORDER BY id DESC LIMIT 20')]}


@app.get('/exam')
def exam(mode: Literal['placement', 'mock'] = 'placement', include_audio: bool = True, level: str = ''):
    with connect() as conn:
        # Choose at most one approved non-flashcard exercise for each item.
        where,filters=item_filter(level=level)
        rows = conn.execute(f"SELECT q.* FROM questions q JOIN items i ON i.id=q.item_id WHERE status='approved' AND kind!='flashcard' AND {where} ORDER BY random()",filters).fetchall()
        unique = {}
        for row in rows:
            if not include_audio and row['kind'] == 'dictation':
                continue
            unique.setdefault(row['item_id'], row)
        return {'mode': mode, 'questions': [public_question(r) for r in list(unique.values())[:16 if mode == 'placement' else 30]]}


class ExamBody(BaseModel):
    mode: Literal['placement', 'mock']
    answers: list[AnswerBody] = Field(min_length=1, max_length=30)


@app.post('/exam')
def submit_exam(body: ExamBody):
    if len({a.question_id for a in body.answers}) != len(body.answers):
        raise HTTPException(422, 'Duplicate question IDs.')
    with connect() as conn:
        results = []
        for a in body.answers:
            row = conn.execute("SELECT * FROM questions WHERE id=? AND status='approved' AND kind!='flashcard'", (a.question_id,)).fetchone()
            if not row:
                raise HTTPException(422, 'Only approved exercises can be assessed.')
            results.append({'question_id': a.question_id, 'correct': grade(row, a.answer),
                            'answers': json.loads(row['answers']), 'explanation': row['explanation']})
        score = sum(r['correct'] for r in results)
        conn.execute('INSERT INTO exam_results(mode,score,total,created_at) VALUES(?,?,?,?)',
                     (body.mode, score, len(results), utcnow().isoformat()))
        ratio = score / len(results)
        return {'score': score, 'total': len(results), 'results': results,
                'recommendation': 'Ready for new lessons.' if ratio >= .875 else 'Review the missed topics.' if ratio >= .625 else 'Revisit the foundations before adding new items.'}


@app.get('/export')
def backup():
    # SQLite backup API produces a consistent copy while the app is running.
    import tempfile
    from starlette.background import BackgroundTask
    handle = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    path = Path(handle.name)
    handle.close()
    from contextlib import closing
    with connect() as source, closing(sqlite3.connect(path)) as dest:
        source.backup(dest)
    return FileResponse(path, filename=f'linguaforge-{utcnow().date()}.db', background=BackgroundTask(path.unlink))


@app.get('/seed.csv')
def sample_csv():
    return FileResponse(ROOT / 'data' / 'seed.csv', filename='linguaforge-seed.csv')


dist = ROOT / 'frontend' / 'dist'
if dist.exists():
    app.mount('/', StaticFiles(directory=dist, html=True), name='frontend')
