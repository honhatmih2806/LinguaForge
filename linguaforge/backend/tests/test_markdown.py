import json
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.markdown_import import sample
from backend.db import connect

NAME='data_2026-12-30_bai26-27_v1.md'
def md(data):return ('# AI data\n\n```json\n'+json.dumps(data,ensure_ascii=False)+'\n```\n').encode()

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('LINGUAFORGE_DB',str(tmp_path/'test.db'))
    monkeypatch.setattr('backend.markdown_import.ROOT',tmp_path/'app')
    with TestClient(app) as session:yield session

def send(client,route,data=None,name=NAME):return client.post('/markdown/'+route,files={'file':(name,md(data or sample()),'text/markdown')})

def test_preview_import_drafts_provenance_and_idempotency(client):
    with connect() as c:before=c.execute('SELECT count(*) FROM items').fetchone()[0]
    preview=send(client,'preview');assert preview.status_code==200,preview.text
    with connect() as c:assert c.execute('SELECT count(*) FROM items').fetchone()[0]==before
    result=send(client,'import');assert result.status_code==200,result.text
    source=result.json()['source_id']
    with connect() as c:
        links=c.execute('SELECT * FROM item_sources WHERE source_id=?',(source,)).fetchall()
        assert len(links)==2
        assert json.loads(links[0]['metadata'])['vietnamese']
        for row in links:
            new=c.execute("SELECT status FROM questions WHERE item_id=? AND metadata LIKE '%markdown_source%'",(row['item_id'],)).fetchall()
            assert all(q['status']=='draft' for q in new)
        count=c.execute('SELECT count(*) FROM questions').fetchone()[0]
    assert send(client,'import').json()['duplicate']
    with connect() as c:assert c.execute('SELECT count(*) FROM questions').fetchone()[0]==count

@pytest.mark.parametrize('mutation',[lambda b:b['items'][0].update(lesson=30),lambda b:b.update(images=['../../secret.png']),lambda b:b['items'][0].update(english=''),lambda b:b.update(extra='not allowed')])
def test_invalid_batch_is_atomic(client,mutation):
    b=sample();mutation(b)
    with connect() as c:before=c.execute('SELECT count(*) FROM items').fetchone()[0]
    assert send(client,'import',b).status_code==422
    with connect() as c:assert c.execute('SELECT count(*) FROM items').fetchone()[0]==before

def test_filename_conflict_and_new_version_preserve_existing_items(client):
    assert send(client,'preview',name='data_bad.md').status_code==422
    assert send(client,'import').status_code==200
    b=sample();b['items'][0]['english']='Different proposed meaning'
    assert send(client,'import',b).status_code==409
    b['version']=2
    result=send(client,'import',b,name=NAME.replace('v1','v2'))
    assert result.status_code==200 and result.json()['imported']==0 and result.json()['reused']==2
    with connect() as c:assert c.execute("SELECT english FROM items WHERE japanese='〜と思います'").fetchone()[0]=='I think that ...'
