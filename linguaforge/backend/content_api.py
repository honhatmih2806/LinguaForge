import hashlib
import io
import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .db import ROOT, connect
from .documents import index_document, ocr_document, page_image
from .generator import generate, grade, normalize, public_question
from .scheduler import utcnow
from .translation import key, translate
from .course_groups import source_condition

router = APIRouter()
LEVELS = ('N5','N4','N3','N2','N1')
Level = Literal['N5','N4','N3','N2','N1']
AUDIO_EXT = {'.mp3','.m4a','.wav','.ogg','.flac','.aac','.opus'}


@router.get('/catalog')
def catalog():
    with connect() as conn:
        levels=[]
        for level in LEVELS:
            counts={r['type']:r['n'] for r in conn.execute('''SELECT i.type,count(DISTINCT i.id) n FROM items i
                WHERE i.level=? OR EXISTS(SELECT 1 FROM item_sources s WHERE s.item_id=i.id AND s.level=?) GROUP BY i.type''',(level,level))}
            levels.append({'level':level,'items':counts,
                           'documents':conn.execute('SELECT count(*) FROM documents WHERE level=?',(level,)).fetchone()[0],
                           'audio':conn.execute('SELECT count(*) FROM audio_tracks WHERE level=?',(level,)).fetchone()[0],
                           'exams':conn.execute('SELECT count(*) FROM exam_sets WHERE level=?',(level,)).fetchone()[0]})
        return {'levels':levels,'sources':[dict(r) for r in conn.execute('SELECT * FROM data_sources')],
                'dictionary_entries':conn.execute('SELECT count(*) FROM dictionary_entries').fetchone()[0],
                'jobs':[dict(r) for r in conn.execute('SELECT * FROM content_jobs')],
                'book_pages':conn.execute('SELECT count(*) FROM document_pages').fetchone()[0],
                'ocr_pages':conn.execute("SELECT count(*) FROM document_pages WHERE origin='ocr'").fetchone()[0],
                'image_pages_pending':conn.execute("SELECT count(*) FROM document_pages p JOIN documents d ON d.id=p.document_id WHERE p.origin='empty' AND d.format!='ppt'").fetchone()[0]}


class TranslationBody(BaseModel):
    text:str=Field(min_length=1,max_length=1200)


@router.post('/translate')
def translation(body:TranslationBody):
    return translate(body.text)


class SavedTranslation(BaseModel):
    model_config={'str_strip_whitespace':True}
    english:str=Field(min_length=1,max_length=1200)
    vietnamese:str=Field(min_length=1,max_length=3000)


@router.put('/translations')
def save_translation(body:SavedTranslation,background_tasks:BackgroundTasks):
    from .dictionary_api import save_entry,Entry
    save_entry(Entry(word=body.english,meaning_vi=body.vietnamese),background_tasks)
    return translate(body.english)


@router.get('/sources/{source_id}/license')
def source_license(source_id:str):
    mapping={'openjlpt':'data/sources/openjlpt/LICENSE','thichhoc':'data/sources/thichhoc/dict-en-vi/LICENSE-DATA','minna-n5':'data/sources/minna-n5/LICENSE'}
    if source_id not in mapping or not (ROOT/mapping[source_id]).exists():
        raise HTTPException(404,'Source license is not installed.')
    return FileResponse(ROOT/mapping[source_id],media_type='text/plain; charset=utf-8')


@router.get('/curriculum')
def curriculum(level:Level='N5'):
    with connect() as conn:
        source='minna-n5' if level=='N5' else 'local-minna'
        condition,values=source_condition(source)
        counts={(r['lesson'],r['type']):r['n'] for r in conn.execute(f'SELECT s.lesson,i.type,count(DISTINCT s.item_id) n FROM item_sources s JOIN items i ON i.id=s.item_id WHERE {condition} AND s.level=? GROUP BY s.lesson,i.type',(*values,level))}
        pages={r['lesson']:r['n'] for r in conn.execute('''SELECT p.lesson,count(*) n FROM document_pages p JOIN documents d ON d.id=p.document_id
            WHERE d.level=? AND p.lesson!='' GROUP BY p.lesson''',(level,))}
    return {'level':level,'source':source,'lessons':[{'lesson':str(number),'vocabulary':counts.get((str(number),'vocab'),0),'grammar':counts.get((str(number),'grammar'),0),'pages':pages.get(str(number),0)}
        for number in (range(1,26) if level=='N5' else range(26,51) if level=='N4' else [])]}


@router.get('/documents')
def documents(level:str='',category:str='',search:str='',lesson:str=''):
    with connect() as conn:
        return [dict(r) for r in conn.execute('''SELECT d.*, (SELECT count(*) FROM document_pages p
            WHERE p.document_id=d.id AND p.origin!='empty') text_pages,
            (SELECT count(*) FROM document_pages p WHERE p.document_id=d.id AND p.origin='ocr') ocr_pages,
            (SELECT count(*) FROM document_answers a WHERE a.document_id=d.id) answered_pages
            FROM documents d WHERE (?='' OR level=?) AND (?='' OR category=?) AND title LIKE ?
            AND (?='' OR d.lesson=? OR EXISTS(SELECT 1 FROM document_pages p WHERE p.document_id=d.id AND p.lesson=?))
            ORDER BY lesson,title''',
            (level,level,category,category,f'%{search}%',lesson,lesson,lesson))]


@router.get('/documents/{doc_id}')
def document_detail(doc_id:int,search:str='',section:str='',lesson:str=''):
    with connect() as conn:
        doc=conn.execute('SELECT * FROM documents WHERE id=?',(doc_id,)).fetchone()
        if not doc:
            raise HTTPException(404,'Book not found.')
        pages=conn.execute('''SELECT p.page_number,p.origin,p.confidence,p.lesson,p.section,p.reviewed,
            substr(p.text,1,130) preview,a.rating,a.updated_at FROM document_pages p
            LEFT JOIN document_answers a ON a.document_id=p.document_id AND a.page_number=p.page_number
            WHERE p.document_id=? AND p.page_number<=(SELECT page_count FROM documents WHERE id=p.document_id)
            AND p.text LIKE ? AND (?='' OR p.section=?) AND (?='' OR p.lesson=?) ORDER BY p.page_number''',
            (doc_id,f'%{search}%',section,section,lesson,lesson)).fetchall()
        return {**dict(doc),'pages':[dict(r) for r in pages]}


@router.get('/documents/{doc_id}/file')
def document_file(doc_id:int):
    with connect() as conn:
        doc=conn.execute('SELECT path,filename FROM documents WHERE id=?',(doc_id,)).fetchone()
    if not doc or not Path(doc['path']).is_file():
        raise HTTPException(404,'Original file is missing from this computer.')
    return FileResponse(doc['path'],filename=doc['filename'])


def get_page(doc_id,page_number):
    with connect() as conn:
        doc=conn.execute('SELECT * FROM documents WHERE id=?',(doc_id,)).fetchone()
        page=conn.execute('SELECT * FROM document_pages WHERE document_id=? AND page_number=?',(doc_id,page_number)).fetchone()
    if not doc or not page or page_number>doc['page_count']:
        raise HTTPException(404,'Page not found.')
    return dict(doc),dict(page)


@router.get('/documents/{doc_id}/pages/{page_number}')
def document_page(doc_id:int,page_number:int):
    _,page=get_page(doc_id,page_number)
    with connect() as conn:
        saved=conn.execute('SELECT * FROM document_answers WHERE document_id=? AND page_number=?',(doc_id,page_number)).fetchone()
    return {**page,'saved':dict(saved) if saved else None}


@router.get('/documents/{doc_id}/pages/{page_number}/image')
def document_page_image(doc_id:int,page_number:int):
    doc,page=get_page(doc_id,page_number)
    try:
        path=page_image(doc,page)
    except (OSError,ValueError) as exc:
        raise HTTPException(404,str(exc))
    return FileResponse(path,media_type='image/png')


class PagePatch(BaseModel):
    text:str|None=Field(default=None,max_length=100000)
    lesson:str|None=Field(default=None,max_length=40)
    section:Literal['reference','exercise','answer-key','grammar']|None=None
    reviewed:bool|None=None


@router.patch('/documents/{doc_id}/pages/{page_number}')
def patch_page(doc_id:int,page_number:int,body:PagePatch):
    get_page(doc_id,page_number)
    with connect() as conn:
        for field,value in body.model_dump(exclude_none=True).items():
            conn.execute(f'UPDATE document_pages SET {field}=? WHERE document_id=? AND page_number=?',(value,doc_id,page_number))
        if body.text is not None:
            conn.execute("UPDATE document_pages SET origin='manual',confidence=NULL WHERE document_id=? AND page_number=?",(doc_id,page_number))
    return document_page(doc_id,page_number)


class PageAnswer(BaseModel):
    answer:str=Field(max_length=50000)
    rating:int|None=Field(default=None,ge=1,le=4)


@router.put('/documents/{doc_id}/pages/{page_number}/answer')
def save_page_answer(doc_id:int,page_number:int,body:PageAnswer):
    get_page(doc_id,page_number)
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO document_answers VALUES(?,?,?,?,?)',(doc_id,page_number,body.answer,body.rating,utcnow().isoformat()))
    return {'saved':True}


@router.post('/documents/{doc_id}/ocr')
def start_document_ocr(doc_id:int,background_tasks:BackgroundTasks):
    with connect() as conn:
        doc=conn.execute('SELECT id,format,metadata FROM documents WHERE id=?',(doc_id,)).fetchone()
        if not doc:
            raise HTTPException(404,'Book not found.')
        if doc['format']=='ppt' and not json.loads(doc['metadata']).get('rendered_pdf'):
            raise HTTPException(422,'Convert this legacy PowerPoint to PDF before OCR.')
        job_name=f'ocr-document-{doc_id}'
        job=conn.execute('SELECT status FROM content_jobs WHERE name=?',(job_name,)).fetchone()
        if job and job['status']=='running':
            raise HTTPException(409,'OCR is already running for this book.')
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',(job_name,'running','OCR queued.',utcnow().isoformat()))
    background_tasks.add_task(ocr_document,doc_id)
    return {'queued':True}


@router.post('/documents/upload')
async def upload_document(background_tasks:BackgroundTasks,file:UploadFile=File(...),level:Level=Form('N4'),category:str=Form('textbook')):
    ext=Path(file.filename or '').suffix.casefold()
    if ext not in ('.pdf','.pptx','.ppt'):
        raise HTTPException(422,'Choose a PDF, PPTX or PPT book.')
    directory=ROOT/'data/imports'
    directory.mkdir(parents=True,exist_ok=True)
    destination=directory/(uuid.uuid4().hex+ext)
    size=0
    with destination.open('wb') as output:
        while chunk:=await file.read(1024*1024):
            size+=len(chunk)
            if size>150*1024*1024:
                output.close();destination.unlink(missing_ok=True)
                raise HTTPException(413,'Book must be smaller than 150 MB.')
            output.write(chunk)
    try:
        doc_id,added=index_document(destination,level=level,category=category,series='Minna no Nihongo' if level in ('N5','N4') else 'JLPT')
        if added:
            with connect() as conn:
                conn.execute('UPDATE documents SET title=?,filename=? WHERE id=?',(Path(file.filename).stem,file.filename,doc_id))
            if ext!='.ppt':
                background_tasks.add_task(ocr_document,doc_id)
        else:
            destination.unlink(missing_ok=True)
    except Exception:
        destination.unlink(missing_ok=True)
        raise HTTPException(422,'Could not read this document. Check that the file is valid.')
    return {'id':doc_id,'added':added,'message':'All pages indexed. Scanned text needs OCR; the original pages are available immediately.'}


def save_audio(blob,filename,title='',level='N5',lesson='',book_id=None,source_url=''):
    ext=Path(filename).suffix.casefold()
    if ext not in AUDIO_EXT:
        raise ValueError('Supported audio: MP3, M4A, WAV, OGG, FLAC, AAC, OPUS.')
    sha=hashlib.sha256(blob).hexdigest()
    with connect() as conn:
        old=conn.execute('SELECT id FROM audio_tracks WHERE sha256=?',(sha,)).fetchone()
        if old:
            return old['id'],False
        if book_id and not conn.execute('SELECT id FROM documents WHERE id=?',(book_id,)).fetchone():
            raise ValueError('Linked book was not found.')
        folder=ROOT/'data/media';folder.mkdir(parents=True,exist_ok=True)
        path=folder/(sha+ext)
        path.write_bytes(blob)
        track_id=conn.execute('''INSERT INTO audio_tracks(sha256,title,filename,path,level,lesson,book_id,source_url,created_at)
            VALUES(?,?,?,?,?,?,?,?,?)''',(sha,title or Path(filename).stem,Path(filename).name,str(path),level,lesson,book_id,source_url,utcnow().isoformat())).lastrowid
    return track_id,True


@router.get('/media')
def audio_tracks(level:str='',lesson:str='',book_id:int|None=None):
    with connect() as conn:
        return [dict(r) for r in conn.execute('''SELECT id,title,filename,level,lesson,book_id,source_url,created_at,
            transcript!='' has_transcript FROM audio_tracks WHERE (?='' OR level=?) AND (?='' OR lesson=?)
            AND (? IS NULL OR book_id=?) ORDER BY lesson,title''',(level,level,lesson,lesson,book_id,book_id))]


@router.get('/media/{track_id}/file')
def audio_file(track_id:int):
    with connect() as conn:
        track=conn.execute('SELECT path,filename FROM audio_tracks WHERE id=?',(track_id,)).fetchone()
    if not track or not Path(track['path']).is_file():
        raise HTTPException(404,'Audio file not found.')
    return FileResponse(track['path'],filename=track['filename'],content_disposition_type='inline')


@router.post('/media/upload')
async def upload_audio(file:UploadFile=File(...),level:Level=Form('N5'),lesson:str=Form(''),book_id:int|None=Form(None),source_url:str=Form('')):
    filename=file.filename or 'audio.mp3'
    blob=await file.read(250*1024*1024+1)
    if len(blob)>250*1024*1024:
        raise HTTPException(413,'Audio archive must be smaller than 250 MB.')
    added,skipped,errors=0,0,[]
    entries=[]
    if Path(filename).suffix.casefold()=='.zip':
        try:
            with zipfile.ZipFile(io.BytesIO(blob)) as archive:
                files=[i for i in archive.infolist() if not i.is_dir() and Path(i.filename).suffix.casefold() in AUDIO_EXT]
                if len(files)>1000 or sum(i.file_size for i in files)>1024*1024*1024 or any(i.file_size>250*1024*1024 for i in files):
                    raise ValueError('Archive expands beyond the supported limit.')
                for info in files:
                    entries.append((Path(info.filename).name,archive.read(info)))
        except (zipfile.BadZipFile,RuntimeError,ValueError) as exc:
            raise HTTPException(422,str(exc))
    else:
        entries=[(filename,blob)]
    for name,content in entries:
        try:
            inferred=re.search(r'(?:lesson|bai|bài|L)[ _-]?(\d{1,2})',name,re.I)
            _,created=save_audio(content,name,level=level,lesson=lesson or (inferred.group(1) if inferred else ''),book_id=book_id,source_url=source_url)
            added+=int(created);skipped+=int(not created)
        except ValueError as exc:
            errors.append(f'{name}: {exc}')
    return {'imported':added,'skipped':skipped,'errors':errors}


@router.post('/media/scan')
def scan_audio():
    count,skipped,errors=0,0,[]
    for level in LEVELS:
        directory=ROOT/'data/inbox'/level/'audio'
        directory.mkdir(parents=True,exist_ok=True)
        for path in directory.rglob('*'):
            if path.is_file() and path.suffix.casefold() in AUDIO_EXT and path.stat().st_size<=250*1024*1024:
                inferred=re.search(r'(?:lesson|bai|bài|L)[ _-]?(\d{1,2})',path.name,re.I)
                try:
                    _,created=save_audio(path.read_bytes(),path.name,level=level,lesson=inferred.group(1) if inferred else '')
                    count+=int(created);skipped+=int(not created)
                except ValueError as exc:
                    errors.append(f'{path.name}: {exc}')
    return {'imported':count,'skipped':skipped,'errors':errors}


class TrackPatch(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=250)
    level:Level|None=None
    lesson:str|None=Field(default=None,max_length=40)
    transcript:str|None=Field(default=None,max_length=30000)
    source_url:str|None=Field(default=None,max_length=1000)


@router.get('/media/{track_id}/transcript')
def transcript(track_id:int):
    with connect() as conn:
        row=conn.execute('SELECT transcript FROM audio_tracks WHERE id=?',(track_id,)).fetchone()
    if not row:
        raise HTTPException(404,'Track not found.')
    return {'transcript':row['transcript']}


@router.patch('/media/{track_id}')
def patch_track(track_id:int,body:TrackPatch):
    with connect() as conn:
        if not conn.execute('SELECT 1 FROM audio_tracks WHERE id=?',(track_id,)).fetchone():
            raise HTTPException(404,'Track not found.')
        for field,value in body.model_dump(exclude_none=True).items():
            conn.execute(f'UPDATE audio_tracks SET {field}=? WHERE id=?',(value,track_id))
    return {'saved':True}


class ListeningAnswer(BaseModel):
    answer:str=Field(max_length=30000)


@router.post('/media/{track_id}/answer')
def listening_answer(track_id:int,body:ListeningAnswer):
    with connect() as conn:
        row=conn.execute('SELECT transcript FROM audio_tracks WHERE id=?',(track_id,)).fetchone()
        if not row:
            raise HTTPException(404,'Track not found.')
        correct=normalize(body.answer)==normalize(row['transcript']) if row['transcript'] else None
        conn.execute('INSERT INTO listening_attempts(track_id,answer,correct,created_at) VALUES(?,?,?,?)',
                     (track_id,body.answer,correct,utcnow().isoformat()))
    return {'correct':correct,'transcript':row['transcript']}


@router.get('/exam-sets')
def exam_sets(level:str='',status:str='published'):
    with connect() as conn:
        return [dict(r) for r in conn.execute('''SELECT e.*,count(q.question_id) question_count FROM exam_sets e
            LEFT JOIN exam_set_questions q ON q.exam_id=e.id WHERE (?='' OR level=?) AND (?='' OR status=?)
            GROUP BY e.id ORDER BY level DESC,e.id''',(level,level,status,status))]


class BankQuestion(BaseModel):
    kind:Literal['mcq','typing','cloze','matching','ordering','dictation']
    prompt:str=Field(min_length=1,max_length=20000)
    answers:list[str]=Field(min_length=1,max_length=50)
    choices:list[str]=Field(default_factory=list,max_length=100)
    explanation:str=Field(default='',max_length=20000)
    direction:Literal['ja_en','en_ja','reading']='ja_en'
    item_id:int|None=None
    japanese:str=Field(default='',max_length=500)
    english:str=Field(default='',max_length=1000)
    reading:str=Field(default='',max_length=500)
    item_type:Literal['vocab','kanji','grammar']='vocab'
    section:str=Field(default='vocabulary',max_length=100)
    metadata:dict=Field(default_factory=dict)


class BankFile(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    level:Level
    minutes:int=Field(default=40,ge=1,le=240)
    source:str=Field(default='User-provided question bank',max_length=1500)
    questions:list[BankQuestion]=Field(min_length=1,max_length=500)


@router.get('/question-bank/template')
def bank_template():
    from fastapi.responses import Response
    example={'title':'Bài luyện của tôi','level':'N5','minutes':20,'source':'Nội dung tôi cung cấp',
             'questions':[{'kind':'mcq','japanese':'水','reading':'みず','english':'water','item_type':'vocab',
                           'prompt':'水','answers':['water'],'choices':['water','book','school','teacher'],
                           'explanation':'水（みず）means water.','direction':'ja_en','section':'vocabulary'}]}
    return Response(json.dumps(example,ensure_ascii=False,indent=2),media_type='application/json',
                    headers={'Content-Disposition':'attachment; filename="linguaforge-question-bank.json"'})


@router.post('/question-bank/import')
async def import_bank(file:UploadFile=File(...)):
    from pydantic import ValidationError
    from .main import validate_question
    content=await file.read(5*1024*1024+1)
    if len(content)>5*1024*1024:
        raise HTTPException(413,'Question bank must be smaller than 5 MB.')
    try:
        body=BankFile.model_validate_json(content.decode('utf-8-sig'))
    except (ValidationError,UnicodeDecodeError) as exc:
        raise HTTPException(422,str(exc)[:2000])
    fingerprint=hashlib.sha256(content).hexdigest()
    with connect() as conn:
        old=conn.execute('SELECT message FROM content_jobs WHERE name=?',('bank-'+fingerprint,)).fetchone()
        if old:
            return {'exam_id':int(old['message']),'imported':0,'duplicate':True}
        exam_id=conn.execute("INSERT INTO exam_sets(title,level,description,minutes,source,status) VALUES(?,?,?,?,?,'draft')",
            (body.title,body.level,'Your imported bank; review questions in Create before publishing.',body.minutes,body.source)).lastrowid
        source_id='bank-'+fingerprint[:16]
        conn.execute('INSERT INTO data_sources VALUES(?,?,?,?,?,?,?)',(source_id,body.title,'','User-provided; original rights retained',body.source,body.source,fingerprint))
        for index,entry in enumerate(body.questions,1):
            q=entry.model_dump()
            validate_question(q)
            item_id=entry.item_id
            if item_id:
                if not conn.execute('SELECT 1 FROM items WHERE id=?',(item_id,)).fetchone():
                    raise HTTPException(422,f'Question {index}: study item not found.')
            else:
                if not entry.japanese.strip() or not entry.english.strip():
                    raise HTTPException(422,f'Question {index}: give an item_id or japanese + english.')
                old_item=conn.execute('SELECT id FROM items WHERE type=? AND japanese=? AND reading=?',
                    (entry.item_type,entry.japanese,entry.reading)).fetchone()
                item_id=old_item['id'] if old_item else conn.execute('INSERT INTO items(type,japanese,reading,english,level,tags) VALUES(?,?,?,?,?,?)',
                    (entry.item_type,entry.japanese,entry.reading,entry.english,body.level,'user-question-bank')).lastrowid
            qid=conn.execute('''INSERT INTO questions(item_id,direction,kind,prompt,answers,choices,explanation,metadata)
                VALUES(?,?,?,?,?,?,?,?)''',(item_id,entry.direction,entry.kind,entry.prompt,json.dumps(entry.answers,ensure_ascii=False),
                                         json.dumps(entry.choices,ensure_ascii=False),entry.explanation,json.dumps({**entry.metadata,'source':body.source},ensure_ascii=False))).lastrowid
            conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',(item_id,source_id,str(index),body.level,'',json.dumps({'source':body.source},ensure_ascii=False)))
            conn.execute('INSERT INTO exam_set_questions VALUES(?,?,?,?)',(exam_id,qid,index,entry.section))
        conn.execute('INSERT INTO content_jobs VALUES(?,?,?,?)',('bank-'+fingerprint,'done',str(exam_id),utcnow().isoformat()))
    return {'exam_id':exam_id,'imported':len(body.questions),'duplicate':False}


@router.post('/exam-sets/{exam_id}/publish')
def publish_exam(exam_id:int):
    with connect() as conn:
        if not conn.execute('SELECT 1 FROM exam_sets WHERE id=?',(exam_id,)).fetchone():
            raise HTTPException(404,'Exam not found.')
        counts=conn.execute('''SELECT count(*) total,sum(q.status='approved') approved FROM exam_set_questions e
            JOIN questions q ON q.id=e.question_id WHERE e.exam_id=?''',(exam_id,)).fetchone()
        if not counts['total'] or counts['approved']!=counts['total']:
            raise HTTPException(422,'Review every question in Create before publishing the test.')
        conn.execute("UPDATE exam_sets SET status='published' WHERE id=?",(exam_id,))
    return {'published':True}


@router.get('/exam-sets/{exam_id}')
def exam_set(exam_id:int):
    with connect() as conn:
        exam=conn.execute("SELECT * FROM exam_sets WHERE id=? AND status='published'",(exam_id,)).fetchone()
        if not exam:
            raise HTTPException(404,'Exam not found.')
        rows=conn.execute('''SELECT q.*,eq.section FROM exam_set_questions eq JOIN questions q ON q.id=eq.question_id
            WHERE eq.exam_id=? AND q.status='approved' ORDER BY eq.position''',(exam_id,)).fetchall()
    return {**dict(exam),'questions':[public_question(q) for q in rows]}


class ExamSetAnswer(BaseModel):
    answers:list[dict]=Field(min_length=1,max_length=200)
    elapsed_ms:int=Field(default=0,ge=0,le=86400000)


@router.post('/exam-sets/{exam_id}/submit')
def submit_exam_set(exam_id:int,body:ExamSetAnswer):
    with connect() as conn:
        exam=conn.execute("SELECT * FROM exam_sets WHERE id=? AND status='published'",(exam_id,)).fetchone()
        if not exam:
            raise HTTPException(404,'Exam not found.')
        rows=conn.execute('''SELECT q.* FROM questions q JOIN exam_set_questions eq ON eq.question_id=q.id
            WHERE eq.exam_id=? AND q.status='approved' ORDER BY eq.position''',(exam_id,)).fetchall()
        submitted={r.get('question_id'):r.get('answer','') for r in body.answers}
        if len(submitted)!=len(body.answers) or set(submitted)!={r['id'] for r in rows}:
            raise HTTPException(422,'Submit every exam question once, with no extra IDs.')
        results=[{'question_id':r['id'],'correct':grade(r,submitted[r['id']]),'answers':json.loads(r['answers']),'explanation':r['explanation']} for r in rows]
        score=sum(r['correct'] for r in results)
        conn.execute('INSERT INTO exam_results(mode,score,total,created_at,exam_id,level,elapsed_ms) VALUES(?,?,?,?,?,?,?)',
                     ('mock',score,len(rows),utcnow().isoformat(),exam_id,exam['level'],body.elapsed_ms))
    return {'score':score,'total':len(rows),'results':results,'recommendation':'Review the explanations and revisit missed topics.'}
