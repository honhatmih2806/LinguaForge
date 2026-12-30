import io
import json
import zipfile
from types import SimpleNamespace

import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend.db import connect
from backend.main import app
from backend.documents import ocr_image


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('LINGUAFORGE_DB',str(tmp_path/'test.db'))
    monkeypatch.setattr('backend.documents.ROOT',tmp_path)
    monkeypatch.setattr('backend.documents.CACHE',tmp_path/'cache')
    monkeypatch.setattr('backend.content_api.ROOT',tmp_path)
    with TestClient(app) as client:
        yield client


def test_offline_translation_exact_inflection_glossary_and_override(client):
    with connect() as conn:
        conn.execute('INSERT INTO dictionary_entries VALUES(?,?,?,?,?,?)',('eat-v','eat','v',json.dumps(['ăn']),json.dumps(['eat']),'open-data'))
        conn.execute('INSERT INTO dictionary_entries VALUES(?,?,?,?,?,?)',('water-n','water','n',json.dumps(['nước']),json.dumps(['water']),'open-data'))
        conn.execute('INSERT INTO dictionary_forms VALUES(?,?)',('ate','eat'))
    for text in ['water',' Water ','to eat','ate']:
        result=client.post('/translate',json={'text':text}).json()
        assert result['mode']=='phrase' and result['entries'][0]['vietnamese']
    result=client.post('/translate',json={'text':'eat water'}).json()
    assert result['mode']=='glossary' and len(result['entries'])==2
    assert client.post('/translate',json={'text':'unknownwordzz'}).json()['mode']=='missing'
    result=client.put('/translations',json={'english':'water','vietnamese':'nước uống'}).json()
    assert result['entries'][0]['vietnamese']==['nước uống']


def test_levels_and_pagination_filter_study_and_library(client):
    data='type,japanese,reading,english,level\nvocab,確認,かくにん,confirmation,N3\nvocab,準備,じゅんび,preparation,N4\n'
    assert client.post('/import',files={'file':('levels.csv',data.encode())}).json()['imported']==2
    for level in ['N3','N4']:
        library=client.get(f'/library?level={level}&limit=1').json()
        assert library['total']==1 and library['items'][0]['level']==level
        item_id=library['items'][0]['id']
        q=client.post('/questions/generate',json={'item_ids':[item_id],'kinds':['flashcard']}).json()['generated'][0]
        client.patch(f"/questions/{q['id']}",json={'status':'approved'})
        session=client.get(f'/session/today?level={level}&kind=flashcard').json()['questions']
        assert len(session)==1 and session[0]['item_id']==item_id
        assert client.get(f'/stats?level={level}').json()['total']==1
    result=client.get('/library?level=N5&limit=5&offset=5').json()
    assert len(result['items'])==5 and result['total']==60


def make_pdf():
    doc=pymupdf.open()
    for number in range(2):
        page=doc.new_page()
        page.insert_text((50,60),f'Exercise page {number+1}. Write a sentence and compare with your answer key. This is an original test document.')
    blob=doc.tobytes();doc.close()
    return blob


def test_reindex_moved_original_repairs_path_without_losing_pages_or_answers(client,tmp_path):
    from backend.documents import index_document
    original=tmp_path/'old-book.pdf'
    original.write_bytes(make_pdf())
    book_id,added=index_document(original,level='N4')
    assert added
    assert client.put(f'/documents/{book_id}/pages/1/answer',json={'answer':'My saved answer','rating':3}).status_code==200
    folder=tmp_path/'dataset';folder.mkdir()
    moved=folder/original.name
    original.rename(moved)
    reused,added=index_document(moved)
    assert reused==book_id and not added
    with connect() as conn:
        assert conn.execute('SELECT path FROM documents WHERE id=?',(book_id,)).fetchone()[0]==str(moved.resolve())
        assert conn.execute('SELECT count(*) FROM documents').fetchone()[0]==1
    assert client.get(f'/documents/{book_id}/file').content==moved.read_bytes()
    assert len(client.get(f'/documents/{book_id}').json()['pages'])==2
    assert client.get(f'/documents/{book_id}/pages/1').json()['saved']['answer']=='My saved answer'


def test_full_book_upload_pages_original_image_answers_and_manual_review(client):
    blob=make_pdf()
    response=client.post('/documents/upload',files={'file':('my-book.pdf',blob,'application/pdf')},data={'level':'N4','category':'workbook'})
    assert response.status_code==200,response.text
    doc_id=response.json()['id']
    book=client.get(f'/documents/{doc_id}').json()
    assert book['page_count']==len(book['pages'])==2
    assert client.get(f'/documents/{doc_id}/file').content==blob
    assert client.get(f'/documents/{doc_id}/pages/1/image').content.startswith(b'\x89PNG')
    assert client.get(f'/documents/{doc_id}/pages/3').status_code==404
    assert client.put(f'/documents/{doc_id}/pages/2/answer',json={'answer':'1. 私は学生です。','rating':3}).json()['saved']
    page=client.get(f'/documents/{doc_id}/pages/2').json()
    assert page['saved']['rating']==3 and '学生' in page['saved']['answer']
    assert client.patch(f'/documents/{doc_id}/pages/2',json={'text':'Corrected text','reviewed':True,'section':'exercise','lesson':'26'}).status_code==200
    page=client.get(f'/documents/{doc_id}/pages/2').json()
    assert page['origin']=='manual' and page['reviewed']==1 and page['lesson']=='26'
    assert len(client.get(f'/documents/{doc_id}?section=exercise').json()['pages'])==1
    assert client.post('/documents/upload',files={'file':('duplicate.pdf',blob,'application/pdf')}).json()['added'] is False


def test_audio_zip_stays_local_deduplicates_and_grades_only_with_transcript(client,tmp_path):
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w') as archive:
        archive.writestr('../../L26_01.wav',b'RIFF-test-data')
        archive.writestr('ignore.html','<script>no</script>')
    result=client.post('/media/upload',files={'file':('recordings.zip',buffer.getvalue())},data={'level':'N4'}).json()
    assert result=={'imported':1,'skipped':0,'errors':[]}
    tracks=client.get('/media?level=N4').json()
    assert len(tracks)==1 and tracks[0]['lesson']=='26' and 'transcript' not in tracks[0]
    track_id=tracks[0]['id']
    assert not (tmp_path/'L26_01.wav').exists()
    assert client.get(f'/media/{track_id}/file').content==b'RIFF-test-data'
    assert client.post(f'/media/{track_id}/answer',json={'answer':'水'}).json()['correct'] is None
    client.patch(f'/media/{track_id}',json={'transcript':'水を飲みます。'})
    assert client.post(f'/media/{track_id}/answer',json={'answer':' 水 を 飲みます '}).json()['correct'] is True
    assert client.post(f'/media/{track_id}/answer',json={'answer':'wrong'}).json()['correct'] is False
    second=client.post('/media/upload',files={'file':('duplicate.wav',b'RIFF-test-data')}).json()
    assert second['imported']==0 and second['skipped']==1


def test_question_bank_requires_review_before_exam_and_strict_submission(client):
    bank=client.get('/question-bank/template').json()
    bank['title']='Original exam test'
    blob=json.dumps(bank,ensure_ascii=False).encode()
    result=client.post('/question-bank/import',files={'file':('bank.json',blob)}).json()
    exam_id=result['exam_id']
    assert result['imported']==1
    assert client.get(f'/exam-sets/{exam_id}').status_code==404
    assert client.post(f'/exam-sets/{exam_id}/publish').status_code==422
    q=client.get('/questions?status=draft').json()[0]
    assert client.patch(f"/questions/{q['id']}",json={'status':'approved'}).status_code==200
    assert client.post(f'/exam-sets/{exam_id}/publish').status_code==200
    exam=client.get(f'/exam-sets/{exam_id}').json()
    assert len(exam['questions'])==1 and 'answers' not in exam['questions'][0]
    assert client.post(f'/exam-sets/{exam_id}/submit',json={'answers':[{'question_id':999,'answer':'water'}]}).status_code==422
    graded=client.post(f'/exam-sets/{exam_id}/submit',json={'answers':[{'question_id':q['id'],'answer':'water'}],'elapsed_ms':2000}).json()
    assert graded['score']==graded['total']==1
    assert client.get('/stats').json()['exams'][0]['exam_id']==exam_id
    assert client.post('/question-bank/import',files={'file':('bank.json',blob)}).json()['duplicate'] is True


def test_invalid_bank_rolls_back_atomically(client):
    bank=client.get('/question-bank/template').json()
    bank['questions'][0]['choices']=['water']*4
    before=len(client.get('/questions?status=draft').json())
    assert client.post('/question-bank/import',files={'file':('bad.json',json.dumps(bank).encode())}).status_code==422
    assert len(client.get('/questions?status=draft').json())==before
    assert client.get('/exam-sets?status=draft').json()==[]


def test_ocr_checks_tsv_format_and_retains_actual_text(tmp_path,monkeypatch):
    monkeypatch.setattr('backend.documents.ROOT',tmp_path)
    image=tmp_path/'page.png';image.write_bytes(b'original-image-fixture')
    tsv='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n5\t1\t1\t1\t1\t1\t0\t0\t5\t5\t92.5\t学校\n'
    calls=[]
    def run(command,**kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0,stdout=tsv,stderr='')
    monkeypatch.setattr('backend.documents.subprocess.run',run)
    result=ocr_image(image)
    assert result=={'text':'学校','confidence':92.5}
    assert 'tessedit_create_tsv=1' in calls[0]
    # Invalid plain-text output must never silently become an empty successful OCR page.
    image.write_bytes(b'another-page')
    monkeypatch.setattr('backend.documents.subprocess.run',lambda *a,**kw:SimpleNamespace(returncode=0,stdout='plain text',stderr='bad config'))
    with pytest.raises(RuntimeError,match='TSV'):
        ocr_image(image)


def test_minna_lesson_filter_is_tied_to_the_selected_source(client):
    with connect() as conn:
        for source in ['minna-n5','local-minna']:
            conn.execute('INSERT INTO data_sources(id,title) VALUES(?,?)',(source,source))
        conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',(1,'minna-n5','a','N5','1','{}'))
        conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',(2,'minna-n5','b','N5','2','{}'))
        conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',(1,'local-minna','c','N4','26','{}'))
    data=client.get('/library?level=N5&source=minna-n5&lesson=1').json()
    assert data['total']==1 and data['items'][0]['id']==1
    assert client.get('/library?source=minna-n5&lesson=26').json()['total']==0
    q=client.get('/session/today?source=minna-n5&lesson=1&kind=flashcard').json()['questions']
    assert len(q)==1 and q[0]['item_id']==1
    curriculum=client.get('/curriculum?level=N5').json()
    assert len(curriculum['lessons'])==25 and curriculum['lessons'][0]['vocabulary']==1
