import hashlib,json,random,re
from pathlib import Path
from typing import Literal
from fastapi import APIRouter,HTTPException,Query
from pydantic import BaseModel,Field,model_validator
from .db import ROOT,connect
from .library import item_filter
from .generator import public_question,normalize
from .scheduler import utcnow

router=APIRouter()

@router.get('/study-session/topics')
def topics(level:str=''):
    with connect() as conn:
        values={tag.strip() for row in conn.execute("SELECT DISTINCT tags FROM items WHERE (?='' OR level=?)",(level,level)) for tag in row[0].split(',')}
    return sorted(v for v in values if v and v not in ('needs-review','ai-markdown'))

@router.get('/study-session')
def flash_session(count:int=Query(10,ge=1,le=500),direction:Literal['ja_en','en_ja','mixed']='ja_en',
    pool:Literal['due','new','wrong','topic']='due',topic:str='',level:str='',source:str='',lesson:str='',type:str=''):
    if pool=='topic' and not topic.strip():raise HTTPException(422,'Choose a topic before starting.')
    where,args=item_filter(item_type=type,level=level,source=source,lesson=lesson,tag=topic if pool=='topic' else '')
    with connect() as conn:
        condition='1=1'
        if pool=='due':condition='r.due IS NOT NULL AND r.due<=?';args=[utcnow().isoformat(),*args]
        if pool=='new':condition='NOT EXISTS(SELECT 1 FROM review_states v WHERE v.item_id=i.id)'
        if pool=='wrong':condition='''EXISTS(SELECT 1 FROM review_logs l WHERE l.id=(SELECT z.id FROM review_logs z
            WHERE z.item_id=i.id AND z.direction=q.direction AND (z.rating IS NOT NULL OR z.correct IS NOT NULL) ORDER BY z.id DESC LIMIT 1)
            AND (l.rating=1 OR l.correct=0))'''
        directions=['ja_en','en_ja'] if direction=='mixed' else [direction]
        rows=conn.execute(f'''SELECT q.*,i.reading,r.due FROM questions q JOIN items i ON i.id=q.item_id LEFT JOIN review_states r
            ON r.item_id=q.item_id AND r.direction=q.direction WHERE q.status='approved' AND q.kind='flashcard'
            AND q.direction IN ({','.join('?' for _ in directions)}) AND {condition} AND {where}
            ORDER BY r.due,q.id''',[*directions,*args]).fetchall()
        grouped={}
        for row in rows:grouped.setdefault(row['item_id'],[]).append(row)
        groups=list(grouped.values())
        if pool!='due':random.shuffle(groups)
        selected=[random.choice(group) for group in groups[:count]]
    return {'questions':[public_question(row) for row in selected],'available':len(groups),'requested':count,
        'notice':f'Only {len(selected)} words match this selection.' if len(selected)<count else '',
        'due_count':len(selected) if pool=='due' else 0,'new_count':len(selected) if pool=='new' else 0,'backlog':False,'daily_new_studied':0}

class ReadingQuestion(BaseModel):
    q:str=Field(min_length=1,max_length=2000)
    choices:list[str]=Field(min_length=2,max_length=8)
    answer:int=Field(ge=0)
    explain:str=Field(default='',max_length=4000)
    @model_validator(mode='after')
    def valid(self):
        if self.answer>=len(self.choices):raise ValueError('Answer index outside choices.')
        return self
class Cloze(BaseModel):
    text:str=Field(min_length=1,max_length=20000)
    bank:list[str]=Field(default_factory=list,max_length=100)
    answers:dict[str,list[str]]
    @model_validator(mode='after')
    def valid(self):
        holes=set(re.findall(r'\{(\d+)\}',self.text))
        if not holes or holes!=set(self.answers) or any(not v or any(not a.strip() for a in v) for v in self.answers.values()):raise ValueError('Cloze holes and answer keys must match.')
        return self
class Reading(BaseModel):
    id:str=Field(pattern=r'^[A-Za-z0-9_-]{1,80}$')
    level:Literal['N5','N4','N3','N2','N1']
    title:str=Field(min_length=1,max_length=300)
    text:str=Field(min_length=1,max_length=20000)
    translation_en:str=Field(default='',max_length=20000)
    translation_vi:str=Field(default='',max_length=20000)
    source:str=Field(default='User-provided reading',max_length=2000)
    questions:list[ReadingQuestion]=Field(default_factory=list,max_length=100)
    cloze:Cloze|None=None

def readings():
    folder=ROOT.parent/'dataset/reading'
    results=[]
    for file in sorted(folder.glob('*.json')):
        blob=file.read_bytes()
        if len(blob)>2*1024*1024:continue
        try:record=Reading.model_validate_json(blob)
        except ValueError:continue
        if any(record.id==r[0].id for r in results):continue
        results.append((record,hashlib.sha256(blob).hexdigest()))
    return results

def get_reading(reading_id):
    found=next((r for r in readings() if r[0].id==reading_id),None)
    if not found:raise HTTPException(404,'No valid reading lesson found.')
    return found

@router.get('/reading')
def reading_list(level:str=''):
    return [{'id':r.id,'title':r.title,'level':r.level,'questions':len(r.questions),'cloze':bool(r.cloze),'source':r.source} for r,_ in readings() if not level or r.level==level]

@router.get('/reading/{reading_id}')
def reading_detail(reading_id:str):
    record,revision=get_reading(reading_id)
    return {'id':record.id,'title':record.title,'text':record.text,'level':record.level,'revision':revision,'source':record.source,
        'questions':[{'q':q.q,'choices':q.choices} for q in record.questions],
        'cloze':{'text':record.cloze.text,'bank':record.cloze.bank} if record.cloze else None}

class ReadingAnswer(BaseModel):
    revision:str=Field(min_length=64,max_length=64)
    mode:Literal['reading','cloze']
    answers:list[int|None]=Field(default_factory=list,max_length=100)
    cloze_answers:dict[str,str]=Field(default_factory=dict,max_length=100)

@router.post('/reading/{reading_id}/answer')
def grade_reading(reading_id:str,body:ReadingAnswer):
    r,revision=get_reading(reading_id)
    if revision!=body.revision:raise HTTPException(409,'The lesson has changed. Reopen it before submitting.')
    if body.mode=='reading':
        if len(body.answers)!=len(r.questions):raise HTTPException(422,'The answer count does not match the questions.')
        results=[{'index':i,'correct':answer==q.answer,'answer':q.choices[q.answer],'explanation':q.explain} for i,(q,answer) in enumerate(zip(r.questions,body.answers))]
    else:
        if not r.cloze:raise HTTPException(422,'This lesson has no cloze exercise.')
        if set(body.cloze_answers)!=set(r.cloze.answers):raise HTTPException(422,'The submitted blanks do not match this exercise.')
        results=[{'index':hole,'correct':normalize(body.cloze_answers[hole]) in [normalize(a) for a in accepted],'answers':accepted} for hole,accepted in r.cloze.answers.items()]
    score=sum(x['correct'] for x in results)
    with connect() as conn:
        conn.execute('INSERT INTO reading_attempts(reading_id,revision,mode,score,total,answers,created_at) VALUES(?,?,?,?,?,?,?)',
            (r.id,revision,body.mode,score,len(results),body.model_dump_json(),utcnow().isoformat()))
    return {'score':score,'total':len(results),'results':results,'translation_en':r.translation_en,'translation_vi':r.translation_vi}
