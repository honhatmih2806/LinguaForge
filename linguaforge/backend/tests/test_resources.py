import io
import json
from email.message import Message

import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend.db import connect
from backend.main import app
from backend.resource_index import ORIGIN, canonical, describe, refresh_index, store_links


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('LINGUAFORGE_DB',str(tmp_path/'resources.db'))
    monkeypatch.setattr('backend.documents.ROOT',tmp_path)
    monkeypatch.setattr('backend.documents.CACHE',tmp_path/'cache')
    monkeypatch.setattr('backend.content_api.ROOT',tmp_path)
    monkeypatch.setattr('backend.resource_index.ROOT',tmp_path)
    with TestClient(app) as session:
        yield session


def test_resource_progress_filters_and_refresh_preserves_notes(client):
    url=ORIGIN+'/de-thi-n3-thang-12-2025/'
    store_links([describe(url)],ORIGIN+'/tong-hop-toan-bo-de-thi/')
    results=client.get('/resources',params={'year':2025,'level':'N3','category':'exam'}).json()
    assert results['total']==1
    resource=results['items'][0]
    assert resource['month']==12 and resource['availability']=='external'
    resource_id=resource['id']
    response=client.patch(f'/resources/{resource_id}',json={'bookmarked':True,'status':'learning','notes':'Cần ôn trợ từ'})
    assert response.status_code==200
    store_links([describe(url)],ORIGIN+'/tong-hop-toan-bo-de-thi/')
    saved=client.get('/resources',params={'saved':True,'search':'Cần ôn trợ từ','status':'learning'}).json()
    assert saved['total']==1 and saved['items'][0]['id']==resource_id
    assert client.get('/resources/summary').json()['saved']==1
    assert client.patch(f'/resources/{resource_id}',json={'status':'invented'}).status_code==422
    assert client.patch('/resources/999999',json={'notes':'unknown'}).status_code==404


def test_local_resource_upload_attaches_every_page_without_remote_fetch(client):
    resource=client.get('/resources',params={'level':'N2','category':'vocabulary'}).json()['items'][0]
    doc=pymupdf.open()
    for i in range(2):
        doc.new_page().insert_text((30,60),f'Original resource exercise {i+1}. Write your own response here.')
    blob=doc.tobytes();doc.close()
    response=client.post(f"/resources/{resource['id']}/upload",files={'file':('original.pdf',blob,'application/pdf')})
    assert response.status_code==200,response.text
    asset=response.json()['assets'][0]
    assert asset['kind']=='document' and asset['level']=='N2'
    book=client.get(f"/documents/{asset['id']}").json()
    assert len(book['pages'])==2
    assert client.get(f"/documents/{asset['id']}/file").content==blob
    endpoint=f"/resources/{resource['id']}/assets"
    assert len(client.post(endpoint,json={'kind':'document','asset_id':asset['id']}).json()['assets'])==1
    assert client.post(endpoint,json={'kind':'audio','asset_id':999999}).status_code==404
    assert client.post(endpoint,json={'kind':'remote','asset_id':1}).status_code==422


def test_n1_n2_curriculum_uploads_and_local_audio_attachment(client):
    assert {r['level'] for r in client.get('/catalog').json()['levels']}=={'N5','N4','N3','N2','N1'}
    for level in ('N2','N1'):
        assert client.get('/curriculum',params={'level':level}).json()['lessons']==[]
        response=client.post('/media/upload',files={'file':(f'{level}_L01.wav',b'RIFF original fixture bytes '+level.encode(),'audio/wav')},data={'level':level})
        assert response.status_code==200,response.text
        tracks=client.get('/media',params={'level':level}).json()
        assert len(tracks)==1
        resource=client.get('/resources',params={'level':level}).json()['items'][0]
        response=client.post(f"/resources/{resource['id']}/assets",json={'kind':'audio','asset_id':tracks[0]['id']})
        assert response.json()['assets'][0]['level']==level


@pytest.mark.parametrize('url',[
    'https://outside.example/de-thi-n3/','javascript:alert(1)',
    ORIGIN+'/audio.mp3',ORIGIN+'/protected.pdf',ORIGIN+'/wp-json/wp/v2/posts',
    ORIGIN+'/download/answer',ORIGIN+':bad/de-thi-n3/',
])
def test_index_rejects_assets_other_hosts_and_invalid_urls(url):
    assert canonical(url) is None


def test_index_only_visits_collection_pages_and_keeps_link_facts(client,monkeypatch,tmp_path):
    calls=[]
    class Response(io.BytesIO):
        def __init__(self,url,body,content_type):
            super().__init__(body.encode());self.url=url;self.headers=Message();self.headers['Content-Type']=content_type
    def fetch(request,timeout):
        url=request.full_url;calls.append(url)
        if url.endswith('/robots.txt'):
            return Response(url,'User-agent: *\nAllow: /','text/plain')
        assert url in {ORIGIN+'/flashcard/',ORIGIN+'/tong-hop-toan-bo-de-thi/'}
        return Response(url,'<a href="/de-thi-n3-thang-7-2024/">Do not store this prose</a>'
            '<p>Do not store article content</p><a href="/protected.pdf">PDF</a>'
            '<a href="/audio.mp3">Audio</a>','text/html')
    monkeypatch.setattr('backend.resource_index.urlopen',fetch)
    report=refresh_index(max_pages=2,delay=0)
    assert len(calls)==3 and report['robots_checked'] and not report['errors']
    row=client.get('/resources',params={'year':2024}).json()['items'][0]
    assert row['level']=='N3' and row['month']==7
    with connect() as conn:
        stored=json.dumps([dict(r) for r in conn.execute('SELECT * FROM web_resources')])
    assert 'Do not store' not in stored and 'protected.pdf' not in stored and 'audio.mp3' not in stored
    assert list((tmp_path/'data/resource-index').iterdir())==[tmp_path/'data/resource-index/latest-audit.json']
