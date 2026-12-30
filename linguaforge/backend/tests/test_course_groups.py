import json
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.markdown_import import sample

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('LINGUAFORGE_DB',str(tmp_path/'test.db'))
    monkeypatch.setattr('backend.markdown_import.ROOT',tmp_path/'app')
    with TestClient(app) as c:yield c

def test_minna_group_combines_import_without_losing_titles_or_lesson_filter(client):
    data=sample();data['course']='minna-2';data['items'][0]['display_title']='Bày tỏ suy nghĩ'
    blob=('# Batch\n```json\n'+json.dumps(data,ensure_ascii=False)+'\n```\n').encode()
    response=client.post('/markdown/import',files={'file':('data_2026-12-30_bai26-27_v1.md',blob)})
    assert response.status_code==200,response.text
    rows=client.get('/library?source=local-minna&level=N4&lesson=26&type=grammar').json()
    assert rows['total']==1 and rows['items'][0]['display_title']=='Bày tỏ suy nghĩ'
    assert client.get('/library',params={'source':'local-minna','search':'Bày tỏ'}).json()['total']==1
    assert client.get('/library?source=minna-n5&lesson=26').json()['total']==0
    assert client.get('/library?source=local-minna&lesson=28').json()['total']==0
    item=client.get('/items/'+str(rows['items'][0]['id'])).json()
    assert item['japanese']=='〜と思います' and item['display_title']=='Bày tỏ suy nghĩ'
    assert item['sources'][0]['title']=='Minna 2'
    curriculum=client.get('/curriculum?level=N4').json()
    assert curriculum['lessons'][0]['vocabulary']==0 and curriculum['lessons'][0]['grammar']==1

def test_explicit_minna_2_rejects_lesson_25(client):
    data=sample();data['course']='minna-2';data['lessons']=[25,27];data['items'][0]['lesson']=25
    blob=('```json\n'+json.dumps(data)+'\n```\n').encode()
    assert client.post('/markdown/import',files={'file':('data_2026-12-30_bai25-27_v1.md',blob)}).status_code==422
