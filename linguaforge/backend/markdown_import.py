"""Validated Markdown handoff from an external AI; data only, never executable code."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter,File,HTTPException,UploadFile
from fastapi.responses import Response
from pydantic import BaseModel,ConfigDict,Field,ValidationError,field_validator,model_validator

from .db import ROOT,connect
from .generator import generate
from .scheduler import utcnow
from .course_groups import course_for

router=APIRouter(prefix='/markdown')

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)

class Entry(Strict):
    display_title:str=Field(default='',max_length=200)
    id:str=Field(pattern=r'^[A-Za-z0-9_-]{1,80}$')
    type:Literal['vocab','grammar']
    lesson:int=Field(ge=1,le=50)
    japanese:str=Field(min_length=1,max_length=500)
    reading:str=Field(default='',max_length=500)
    english:str=Field(min_length=1,max_length=2000)
    vietnamese:str=Field(min_length=1,max_length=2000)
    formation:str=Field(default='',max_length=4000)
    notes:str=Field(default='',max_length=4000)
    example_ja:str=Field(default='',max_length=2000)
    example_en:str=Field(default='',max_length=2000)
    example_vi:str=Field(default='',max_length=2000)
    page:str=Field(default='',max_length=80)
    needs_review:bool=True

class Batch(Strict):
    course:Literal['minna-1','minna-2']|None=None
    schema_version:Literal['linguaforge-md/1']
    sent_date:date
    version:int=Field(ge=1,le=9999)
    level:Literal['N5','N4','N3','N2','N1']
    lessons:list[int]=Field(min_length=1,max_length=50)
    source:str=Field(min_length=1,max_length=1000)
    images:list[str]=Field(default_factory=list,max_length=100)
    items:list[Entry]=Field(min_length=1,max_length=500)

    @field_validator('images')
    @classmethod
    def relative_images(cls,values):
        for value in values:
            if not re.fullmatch(r'[\w ./()-]+\.(?:png|jpg|jpeg|webp)',value,re.I) or value.startswith(('/','\\')) or '..' in value.split('/') or '\\' in value:
                raise ValueError('images must be relative image filenames; no URLs or parent paths.')
        return values

    @model_validator(mode='after')
    def check_batch(self):
        if self.course=='minna-1' and (self.level!='N5' or any(n<1 or n>25 for n in self.lessons)):raise ValueError('Minna 1: N5, bài 1–25.')
        if self.course=='minna-2' and (self.level!='N4' or any(n<26 or n>50 for n in self.lessons)):raise ValueError('Minna 2: N4, bài 26–50.')
        if len(set(self.lessons))!=len(self.lessons) or any(n<1 or n>50 for n in self.lessons):raise ValueError('lessons must contain unique numbers 1..50.')
        if any(item.lesson not in self.lessons for item in self.items):raise ValueError('Item lesson is outside batch lessons.')
        if len({item.id for item in self.items})!=len(self.items):raise ValueError('Duplicate item id.')
        if len({(item.type,item.japanese,item.reading) for item in self.items})!=len(self.items):raise ValueError('Duplicate study item inside batch.')
        return self

def sample():
    return {'schema_version':'linguaforge-md/1','sent_date':'2026-12-30','version':1,'level':'N4','course':'minna-2',
        'lessons':[26,27],'source':'Ví dụ tự soạn cho định dạng nhận dữ liệu; không phải bản chép SGK',
        'images':['images/bai26-trang1.jpg'], 'items':[
        {'id':'b26-g01','type':'grammar','lesson':26,'display_title':'Bày tỏ suy nghĩ','japanese':'〜と思います','reading':'とおもいます',
         'english':'I think that ...','vietnamese':'Tôi nghĩ rằng ...','formation':'Mệnh đề + と思います',
         'notes':'Ví dụ kiểm tra định dạng, cần đối chiếu bài nguồn.','example_ja':'明日は晴れると思います。',
         'example_en':'I think it will be sunny tomorrow.','example_vi':'Tôi nghĩ ngày mai trời sẽ nắng.',
         'page':'1','needs_review':True},
        {'id':'b27-v01','type':'vocab','lesson':27,'japanese':'準備','reading':'じゅんび',
         'english':'preparation','vietnamese':'sự chuẩn bị','needs_review':True}]}

def template():
    return '# Dữ liệu mẫu giao nhận AI\n\nVí dụ tự soạn, không dùng làm bằng chứng nội dung bài 26/27. Thay bằng dữ liệu đã đối chiếu ảnh.\n\n```json\n'+json.dumps(sample(),ensure_ascii=False,indent=2)+'\n```\n'

def parse(content,filename):
    if len(content)>5*1024*1024:raise HTTPException(413,'Markdown files must be no larger than 5 MB.')
    try:text=content.decode('utf-8-sig')
    except UnicodeDecodeError:raise HTTPException(422,'Use UTF-8 encoding.')
    blocks=re.findall(r'^```json[ \t]*\r?\n(.*?)^```[ \t]*\r?$',text,re.M|re.S)
    if len(blocks)!=1:raise HTTPException(422,'Markdown must contain exactly one fenced JSON block. Other code is never executed.')
    try:
        def pairs(values):
            result={}
            for key,value in values:
                if key in result:raise ValueError('Duplicate JSON key: '+key)
                result[key]=value
            return result
        batch=Batch.model_validate(json.loads(blocks[0],object_pairs_hook=pairs))
    except (ValueError,ValidationError) as exc:raise HTTPException(422,str(exc)[:6000])
    expected=f'data_{batch.sent_date.isoformat()}_bai'+ '-'.join(str(n) for n in sorted(batch.lessons))+f'_v{batch.version}.md'
    if filename!=expected:raise HTTPException(422,'Expected filename: '+expected)
    return batch

def tables(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS markdown_batches (
        batch_key TEXT PRIMARY KEY,sha256 TEXT UNIQUE NOT NULL,filename TEXT NOT NULL,source_id TEXT NOT NULL,
        imported INTEGER NOT NULL,reused INTEGER NOT NULL,drafts INTEGER NOT NULL,created_at TEXT NOT NULL)''')

def ingest(content,filename,apply=False):
    batch=parse(content,filename)
    sha=hashlib.sha256(content).hexdigest()
    key=f'{batch.sent_date}:'+','.join(map(str,sorted(batch.lessons)))+f':{batch.version}'
    with connect() as conn:
        conn.execute('BEGIN IMMEDIATE' if apply else 'BEGIN')
        tables(conn)
        old=conn.execute('SELECT * FROM markdown_batches WHERE batch_key=? OR sha256=?',(key,sha)).fetchone()
        if old:
            if old['sha256']!=sha:raise HTTPException(409,'This date/lesson/version already exists with different content. Increase the version; existing data is not overwritten.')
            return {'duplicate':True,'imported':0,'reused':len(batch.items),'drafts':0,'filename':filename}
        existing=[]
        for entry in batch.items:
            existing.append(conn.execute('SELECT id,english FROM items WHERE type=? AND japanese=? AND reading=?',
                (entry.type,entry.japanese,entry.reading)).fetchone())
        preview={'duplicate':False,'filename':filename,'level':batch.level,'lessons':batch.lessons,
            'total':len(batch.items),'new_items':sum(row is None for row in existing),
            'reused_items':sum(row is not None for row in existing),'items':[item.model_dump() for item in batch.items],
            'warnings':['All new questions are drafts. Review them in Create.','Existing items are linked to the source without overwriting content or review schedules.','Image names are references only. The importer does not download URLs or read files from Markdown paths.']}
        if not apply:return preview
        source_id='ai-md-'+sha
        course=course_for(batch.level,batch.lessons,batch.source,batch.course)
        source_title={'minna-1':'Minna 1','minna-2':'Minna 2'}.get(course,'Dữ liệu nhập Markdown')
        conn.execute('INSERT INTO data_sources VALUES(?,?,?,?,?,?,?)',(source_id,source_title,'','User-provided; original rights retained',batch.source,'AI extraction; human review required',sha))
        imported=reused=drafts=0
        for entry,old_item in zip(batch.items,existing):
            if old_item:item_id=old_item['id'];reused+=1
            else:
                item_id=conn.execute('INSERT INTO items(type,japanese,reading,english,level,tags) VALUES(?,?,?,?,?,?)',
                    (entry.type,entry.japanese,entry.reading,entry.english,batch.level,'ai-markdown,needs-review')).lastrowid
                imported+=1
                if entry.type=='grammar':conn.execute('INSERT INTO grammar_details VALUES(?,?,?)',(item_id,entry.formation,entry.notes+'\nNghĩa Việt: '+entry.vietnamese))
                if entry.example_ja:conn.execute('INSERT INTO sentences(item_id,ja,en,source) VALUES(?,?,?,?)',(item_id,entry.example_ja,entry.example_en,filename))
                for direction in ('ja_en','en_ja'):
                    q=generate(conn,item_id,'flashcard',direction)
                    conn.execute('UPDATE questions SET metadata=? WHERE id=?',(json.dumps({'markdown_source':source_id,'needs_review':True,'vietnamese':entry.vietnamese},ensure_ascii=False),q['id']))
                    conn.execute('UPDATE questions SET explanation=explanation || ? WHERE id=?',('\nNghĩa Việt (AI, cần đối chiếu): '+entry.vietnamese,q['id']))
                    drafts+=1
            metadata=entry.model_dump()
            metadata['course']=course
            if entry.type=='grammar' and not metadata['display_title']:
                metadata['display_title']=entry.vietnamese[:180]+('…' if len(entry.vietnamese)>180 else '')
            conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',(item_id,source_id,entry.id,batch.level,str(entry.lesson),json.dumps(metadata,ensure_ascii=False)))
        folder=ROOT.parent/'dataset/uploads/markdown';folder.mkdir(parents=True,exist_ok=True)
        (folder/(sha+'_'+filename)).write_bytes(content)
        conn.execute('INSERT INTO markdown_batches VALUES(?,?,?,?,?,?,?,?)',(key,sha,filename,source_id,imported,reused,drafts,utcnow().isoformat()))
        return {'duplicate':False,'filename':filename,'source_id':source_id,'imported':imported,'reused':reused,'drafts':drafts}

@router.get('/template')
def get_template():return Response(template(),media_type='text/markdown; charset=utf-8',headers={'Content-Disposition':'attachment; filename="data_2026-12-30_bai26-27_v1.md"'})

@router.get('/schema')
def get_schema():return Batch.model_json_schema()

@router.post('/preview')
async def preview(file:UploadFile=File(...)):return ingest(await file.read(5*1024*1024+1),file.filename or '',False)

@router.post('/import')
async def import_md(file:UploadFile=File(...)):return ingest(await file.read(5*1024*1024+1),file.filename or '',True)
