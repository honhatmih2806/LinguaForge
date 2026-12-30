from typing import Literal

from fastapi import APIRouter,BackgroundTasks,File,HTTPException,Query,UploadFile
from pydantic import BaseModel,Field

from .db import connect
from .resource_index import refresh_index
from .scheduler import utcnow

router=APIRouter()


@router.get('/resources')
def resources(level:str='',category:str='',series:str='',year:int|None=None,search:str='',saved:bool=False,
              status:str='',limit:int=Query(40,ge=1,le=100),offset:int=Query(0,ge=0)):
    clauses=['1=1'];args=[]
    for value,column in [(level,'r.level'),(category,'r.category'),(series,'r.series'),(year,'r.year'),(status,'coalesce(p.status,\'new\')')]:
        if value is not None and value!='':
            clauses.append(column+'=?');args.append(value)
    if search:
        clauses.append('(r.title LIKE ? OR r.url LIKE ? OR r.unit LIKE ? OR r.lesson LIKE ? OR p.notes LIKE ?)')
        args.extend([f'%{search}%']*5)
    if saved:clauses.append('p.bookmarked=1')
    where=' AND '.join(clauses)
    with connect() as conn:
        total=conn.execute(f'''SELECT count(*) FROM web_resources r LEFT JOIN resource_progress p ON p.resource_id=r.id
            WHERE {where}''',args).fetchone()[0]
        rows=conn.execute(f'''SELECT r.*,coalesce(p.bookmarked,0) bookmarked,coalesce(p.status,'new') status,
            coalesce(p.notes,'') notes,(SELECT count(*) FROM resource_assets a WHERE a.resource_id=r.id) asset_count
            FROM web_resources r LEFT JOIN resource_progress p ON p.resource_id=r.id
            WHERE {where} ORDER BY r.year DESC,r.month DESC,r.unit,r.lesson,r.id LIMIT ? OFFSET ?''',[*args,limit,offset]).fetchall()
        return {'items':[dict(r) for r in rows],'total':total,'limit':limit,'offset':offset}


@router.get('/resources/summary')
def summary():
    with connect() as conn:
        return {'total':conn.execute('SELECT count(*) FROM web_resources').fetchone()[0],
                'by_category':{r['category']:r['n'] for r in conn.execute('SELECT category,count(*) n FROM web_resources GROUP BY category')},
                'years':[r[0] for r in conn.execute('SELECT DISTINCT year FROM web_resources WHERE year IS NOT NULL ORDER BY year DESC')],
                'series':[r[0] for r in conn.execute("SELECT DISTINCT series FROM web_resources WHERE series!='' ORDER BY series")],
                'saved':conn.execute('SELECT count(*) FROM resource_progress WHERE bookmarked=1').fetchone()[0],
                'completed':conn.execute("SELECT count(*) FROM resource_progress WHERE status='completed'").fetchone()[0],
                'last_checked':conn.execute('SELECT max(checked_at) FROM web_resources').fetchone()[0],
                'job':dict(r) if (r:=conn.execute("SELECT * FROM content_jobs WHERE name='resource-index'").fetchone()) else None,
                'mode':'Link metadata only; remote learning content has not been copied.'}


def run_refresh():
    try:
        report=refresh_index()
        message=f"Đã kiểm tra {len(report['visited'])} trang danh mục; thêm {report['new_links']} liên kết; {len(report['errors'])} trang lỗi."
        status='partial' if report['errors'] else 'done'
    except Exception as exc:
        message=str(exc)[:1000];status='failed'
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',('resource-index',status,message,utcnow().isoformat()))


@router.post('/resources/refresh')
def refresh(background_tasks:BackgroundTasks):
    with connect() as conn:
        job=conn.execute("SELECT status,updated_at FROM content_jobs WHERE name='resource-index'").fetchone()
        if job and job['status']=='running':
            from datetime import datetime,timedelta
            if datetime.fromisoformat(job['updated_at'])>utcnow()-timedelta(minutes=10):
                raise HTTPException(409,'The link index is already refreshing.')
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',('resource-index','running','Checking public collection pages.',utcnow().isoformat()))
    background_tasks.add_task(run_refresh)
    return {'queued':True}


@router.get('/resources/{resource_id}')
def detail(resource_id:int):
    with connect() as conn:
        row=conn.execute('''SELECT r.*,coalesce(p.bookmarked,0) bookmarked,coalesce(p.status,'new') status,
            coalesce(p.notes,'') notes FROM web_resources r LEFT JOIN resource_progress p ON p.resource_id=r.id WHERE r.id=?''',(resource_id,)).fetchone()
        if not row:raise HTTPException(404,'Resource not found.')
        attachments=[]
        for asset in conn.execute('SELECT * FROM resource_assets WHERE resource_id=?',(resource_id,)):
            if asset['kind']=='document':
                found=conn.execute('SELECT id,title,level FROM documents WHERE id=?',(asset['asset_id'],)).fetchone()
            else:
                found=conn.execute('SELECT id,title,level FROM audio_tracks WHERE id=?',(asset['asset_id'],)).fetchone()
            if found:attachments.append({**dict(found),'kind':asset['kind']})
    return {**dict(row),'assets':attachments}


class ProgressPatch(BaseModel):
    bookmarked:bool|None=None
    status:Literal['new','learning','completed']|None=None
    notes:str|None=Field(default=None,max_length=10000)


@router.patch('/resources/{resource_id}')
def patch_progress(resource_id:int,body:ProgressPatch):
    with connect() as conn:
        if not conn.execute('SELECT 1 FROM web_resources WHERE id=?',(resource_id,)).fetchone():raise HTTPException(404,'Resource not found.')
        conn.execute('INSERT OR IGNORE INTO resource_progress(resource_id,updated_at) VALUES(?,?)',(resource_id,utcnow().isoformat()))
        for field,value in body.model_dump(exclude_none=True).items():
            conn.execute(f'UPDATE resource_progress SET {field}=?,updated_at=? WHERE resource_id=?',(value,utcnow().isoformat(),resource_id))
    return detail(resource_id)


class AssetBody(BaseModel):
    kind:Literal['document','audio']
    asset_id:int=Field(gt=0)


@router.post('/resources/{resource_id}/assets')
def attach(resource_id:int,body:AssetBody):
    with connect() as conn:
        if not conn.execute('SELECT 1 FROM web_resources WHERE id=?',(resource_id,)).fetchone():raise HTTPException(404,'Resource not found.')
        table='documents' if body.kind=='document' else 'audio_tracks'
        if not conn.execute(f'SELECT 1 FROM {table} WHERE id=?',(body.asset_id,)).fetchone():raise HTTPException(404,'Local asset not found.')
        conn.execute('INSERT OR IGNORE INTO resource_assets VALUES(?,?,?,?)',(resource_id,body.kind,body.asset_id,utcnow().isoformat()))
    return detail(resource_id)


@router.post('/resources/{resource_id}/upload')
async def upload_local_asset(resource_id:int,background_tasks:BackgroundTasks,file:UploadFile=File(...)):
    from pathlib import Path
    from .content_api import AUDIO_EXT,save_audio,upload_document
    with connect() as conn:
        resource=conn.execute('SELECT * FROM web_resources WHERE id=?',(resource_id,)).fetchone()
        if not resource:raise HTTPException(404,'Resource not found.')
    ext=Path(file.filename or '').suffix.lower()
    level=resource['level'] or 'N3'
    if ext in ('.pdf','.ppt','.pptx'):
        result=await upload_document(background_tasks,file,level,'exam' if resource['category']=='exam' else 'textbook')
        asset_id=result['id'];kind='document'
        if result['added']:
            with connect() as conn:
                conn.execute('UPDATE documents SET series=? WHERE id=?',(resource['series'] or 'JLPT',asset_id))
    elif ext in AUDIO_EXT:
        blob=await file.read(250*1024*1024+1)
        if len(blob)>250*1024*1024:raise HTTPException(413,'Audio must be smaller than 250 MB.')
        asset_id,_=save_audio(blob,file.filename,level=level,lesson=resource['lesson'],source_url=resource['url'])
        kind='audio'
    else:
        raise HTTPException(422,'Choose a local PDF, PPT, PPTX or audio file. ZIP audio can be imported in Listening.')
    return attach(resource_id,AssetBody(kind=kind,asset_id=asset_id))
