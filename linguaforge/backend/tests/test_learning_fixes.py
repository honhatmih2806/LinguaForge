import csv,io,json
from pathlib import Path
from email.message import Message
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.db import connect
from backend.dictionary_api import check_entry
from backend.scheduler import utcnow

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('LINGUAFORGE_DB',str(tmp_path/'test.db'))
    monkeypatch.setenv('LINGUAFORGE_MEANING_CHECK','none')
    monkeypatch.setattr('backend.learning_api.ROOT',tmp_path/'app')
    folder=tmp_path/'dataset/reading';folder.mkdir(parents=True)
    source=Path(__file__).resolve().parents[3]/'dataset/reading/001.json'
    (folder/'001.json').write_bytes(source.read_bytes())
    with TestClient(app) as session:yield session

def test_saved_word_precedes_dictionary_and_survives_with_context_and_csv(client):
    with connect() as c:
        c.execute('INSERT INTO dictionary_entries VALUES(?,?,?,?,?,?)',('oneself-test','oneself','pron',json.dumps(['old meaning']),'[]','test'))
    response=client.put('/dictionary/user',json={'word':' Oneself ','lang':'en','meaning_vi':'bản thân, chính mình','context':'Do it oneself.'})
    assert response.status_code==200,response.text
    found=client.get('/dictionary/en/Oneself').json()
    assert found['entries'][0]['vietnamese']==['bản thân, chính mình'] and found['user']['status']=='user'
    assert found['user']['context']=='Do it oneself.'
    assert client.post('/translate',json={'text':'oneself'}).json()['entries'][0]['vietnamese']==['bản thân, chính mình']
    with connect() as c:assert json.loads(c.execute("SELECT senses_vi FROM dictionary_entries WHERE id='oneself-test'").fetchone()[0])==['old meaning']
    exported=list(csv.DictReader(io.StringIO(client.get('/dictionary/export').content.decode('utf-8-sig'))))
    assert exported[0]['word']=='oneself' and len(exported)==1
    assert client.put('/dictionary/user',json={'word':'blank','meaning_vi':'   '}).status_code==422
    assert client.put('/translations',json={'english':'blank','vietnamese':'   '}).status_code==422

def test_japanese_meaning_and_personal_flashcards_use_separate_fsrs(client):
    client.put('/dictionary/user',json={'word':'学校','lang':'ja','meaning_vi':'trường học'})
    assert client.get('/dictionary/ja/学校').json()['entries'][0]['vietnamese']==['trường học']
    assert client.post('/dictionary/cards',json={'word':'学校','lang':'ja'}).json()['added']
    assert len(client.get('/dictionary/cards').json())==1
    assert client.post('/dictionary/cards/review',json={'word':'学校','lang':'ja','rating':3}).json()['due']
    assert client.get('/dictionary/cards?due_only=true').json()==[]
    with connect() as c:
        assert c.execute('SELECT count(*) FROM user_card_logs').fetchone()[0]==1
        assert c.execute('SELECT count(*) FROM review_logs').fetchone()[0]==0

def test_background_check_never_overwrites_meaning_and_ignores_stale_results(client,monkeypatch):
    client.put('/dictionary/user',json={'word':'oneself','meaning_vi':'bản thân'})
    entry=client.get('/dictionary/en/oneself').json()['user']
    monkeypatch.setenv('LINGUAFORGE_MEANING_CHECK','claude');monkeypatch.setenv('ANTHROPIC_API_KEY','test-placeholder')
    payload={'content':[{'type':'text','text':json.dumps({'ok':False,'suggestion':'chính mình','reason':'Cần xem ngữ cảnh.'})}]}
    class Reply(io.BytesIO):pass
    with patch('backend.dictionary_api.urlopen',return_value=Reply(json.dumps(payload).encode())):
        check_entry('oneself','en','bản thân','',entry['updated_at'])
    changed=client.get('/dictionary/en/oneself').json()['user']
    assert changed['meaning_vi']=='bản thân' and changed['status']=='needs_review' and changed['suggestion']=='chính mình'
    with patch('backend.dictionary_api.urlopen',side_effect=OSError('unavailable')):
        check_entry('oneself','en','bản thân','','stale-revision')
    assert client.get('/dictionary/en/oneself').json()['user']['status']=='needs_review'
    with patch('backend.dictionary_api.urlopen',side_effect=OSError('unavailable')):
        check_entry('oneself','en','bản thân','',entry['updated_at'])
    assert client.get('/dictionary/en/oneself').json()['user']['status']=='user'

def test_free_dictionary_cannot_verify_vietnamese(client,monkeypatch):
    client.put('/dictionary/user',json={'word':'water','meaning_vi':'nước'})
    entry=client.get('/dictionary/en/water').json()['user']
    monkeypatch.setenv('LINGUAFORGE_MEANING_CHECK','dictionary')
    with patch('backend.dictionary_api.urlopen',return_value=io.BytesIO(b'[{"word":"water"}]')):
        check_entry('water','en','nước','',entry['updated_at'])
    updated=client.get('/dictionary/en/water').json()['user']
    assert updated['status']=='user' and 'does not verify' in updated['reason']

def test_configured_flashcards_count_pool_and_mixed_words(client):
    result=client.get('/study-session?count=5&pool=new&direction=mixed&level=N5').json()
    assert len(result['questions'])==5 and len({q['item_id'] for q in result['questions']})==5
    assert all('answers' not in q for q in result['questions'])
    assert client.get('/study-session?count=501').status_code==422
    assert client.get('/study-session?pool=topic').status_code==422
    assert client.get('/study-session?pool=due').json()['questions']==[]
    q=result['questions'][0]
    feedback=client.post('/answers',json={'question_id':q['id'],'answer':''}).json()
    client.post('/reviews',json={'item_id':q['item_id'],'direction':q['direction'],'rating':1,'log_id':feedback['log_id']})
    assert client.get('/study-session?pool=wrong&direction=mixed').json()['questions'][0]['item_id']==q['item_id']
    short=client.get('/study-session?pool=topic&topic=unavailable-topic&count=50').json()
    assert short['questions']==[] and short['notice']

def test_reading_hides_solution_until_submit_and_accepts_alternative_cloze(client):
    public=client.get('/reading/r001').json()
    assert 'translation_en' not in public and 'answer' not in public['questions'][0]
    assert 'answers' not in public['cloze']
    body={'revision':public['revision'],'mode':'cloze','cloze_answers':{'1':'に','2':'を','3':'に'}}
    graded=client.post('/reading/r001/answer',json=body).json()
    assert graded['score']==graded['total']==3 and graded['translation_en']
    body['revision']='0'*64
    assert client.post('/reading/r001/answer',json=body).status_code==409
    grade=client.post('/reading/r001/answer',json={'revision':public['revision'],'mode':'reading','answers':[1]}).json()
    assert grade['score']==1
    with connect() as c:assert c.execute('SELECT count(*) FROM reading_attempts').fetchone()[0]==2
