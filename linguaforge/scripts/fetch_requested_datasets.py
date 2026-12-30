"""Fetch reviewed licensed snapshots. Never executes downloaded code or downloads site media."""
import bz2
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path,PurePosixPath
from urllib.parse import quote
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT.parent/'dataset/sources'
SPECS=[
 ('Bluskyo/JLPT_Vocabulary','jlpt-vocabulary','Data: CC BY, Jonathan Waller; software: MIT'),
 ('tristcoil/hanabira.org-japanese-content','hanabira-content','CC BY 4.0; attribution hanabira.org'),
 ('bunchaway/tu-dien-nhat-viet','bunchaway-nhat-viet','CC BY-SA 4.0, declared in README'),
 ('stephenmk/yomitan-jlpt-vocab','yomitan-jlpt','CC BY-SA 4.0'),
 ('VictorAurelius/2026-Smart-Quiz','smart-quiz-data','MIT; third-party rights retained'),
]

def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'LinguaForge licensed dataset snapshot'}),timeout=90) as response:
                return response.read()
        except Exception:
            if attempt==2:raise
            time.sleep(attempt+1)

def json_get(url):return json.loads(fetch(url))

def safe_path(value):
    parts=PurePosixPath(value).parts
    if not parts or any(p in ('..','.') or ':' in p for p in parts):
        # Encode Windows-reserved characters in filenames, preserving the original path in the manifest.
        if any(p in ('..','.') for p in parts):raise ValueError('Unsafe repository path')
    return Path(*[re.sub(r'[<>:"\\|?*]',lambda m:'%'+format(ord(m[0]),'02X'),p) for p in parts])

def repo_snapshot(spec):
    repo,name,license_name=spec
    target=DEST/name;target.mkdir(parents=True,exist_ok=True)
    old=target/'manifest.json'
    if old.exists():
        saved=json.loads(old.read_text(encoding='utf-8'))
        if all((target/f['stored_path']).is_file() and hashlib.sha256((target/f['stored_path']).read_bytes()).hexdigest()==f['sha256'] for f in saved['files']):
            return {'name':name,'files':len(saved['files']),'revision':saved['revision'],'status':'cached'}
    meta=json_get('https://api.github.com/repos/'+repo)
    tree=json_get('https://api.github.com/repos/'+repo+'/git/trees/'+meta['default_branch']+'?recursive=1')
    if tree.get('truncated'):raise RuntimeError('Repository tree truncated; completeness cannot be checked')
    revision=tree['sha'];entries=[e for e in tree['tree'] if e['type']=='blob']
    if name=='smart-quiz-data':
        selected=[e for e in entries if (e['path'].startswith('svelte-app/src/lib/data/') or e['path'].startswith('svelte-app/scripts/fetch-exams/') or e['path'] in ('LICENSE','README.md','svelte-app/LICENSE'))
                  and not any(w in e['path'].lower() for w in ('minna-md','/imported/'))
                  and Path(e['path']).suffix.lower() in ('.ts','.json','.js','.md','.txt','')]
        contents=None
    else:
        # Trees inspected before fetching the archive: these four contain no audio/video/PDF binaries.
        if any(Path(e['path']).suffix.lower() in ('.mp3','.wav','.mp4','.m4a','.ogg','.pdf') for e in entries):
            raise RuntimeError('Unexpected media; full archive fetch blocked')
        selected=entries
        archive=fetch('https://codeload.github.com/'+repo+'/zip/'+revision)
        (target/'snapshot.zip').write_bytes(archive)
        contents={}
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            for member in zipped.infolist():
                if not member.is_dir():contents[member.filename.split('/',1)[1]]=zipped.read(member)
    def save(entry):
        p=entry['path'];relative=safe_path(p);destination=target/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        blob=contents[p] if contents is not None else fetch('https://raw.githubusercontent.com/'+repo+'/'+revision+'/'+quote(p,safe='/'))
        expected=hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()
        if expected!=entry['sha']:raise ValueError('Git blob mismatch: '+p)
        destination.write_bytes(blob)
        return {'path':p,'stored_path':relative.as_posix(),'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest()}
    with ThreadPoolExecutor(max_workers=6) as pool:files=list(pool.map(save,selected))
    manifest={'repository':repo,'revision':revision,'license':license_name,'url':'https://github.com/'+repo,
              'files':files,'repository_blob_count':len(entries),'selected_blob_count':len(selected),
              'scope':'Full repository snapshot' if contents is not None else 'Text data and exam pipeline only; explicitly imported Minna MD files excluded; downloaded scripts not executed',
              'excluded_paths':[e['path'] for e in entries if e not in selected]}
    old.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return {'name':name,'files':len(files),'revision':revision,'status':'downloaded','scope':manifest['scope']}

def tatoeba():
    target=DEST/'tatoeba-japanese';target.mkdir(parents=True,exist_ok=True)
    url='https://downloads.tatoeba.org/exports/per_language/jpn/jpn_sentences_detailed.tsv.bz2'
    compressed=fetch(url)
    data=bz2.decompress(compressed)
    (target/'jpn_sentences_detailed.tsv.bz2').write_bytes(compressed)
    (target/'jpn_sentences_detailed.tsv').write_bytes(data)
    count=sum(1 for line in data.splitlines() if line)
    manifest={'url':url,'license':'CC BY 2.0 FR; some entries also CC0; author usernames retained in detailed export',
              'attribution':'Tatoeba contributors; https://tatoeba.org/en/downloads; sentence URL https://tatoeba.org/en/sentences/show/{id}',
              'scope':'Japanese detailed text sentences only; not the entire worldwide corpus, translations or audio',
              'sentences':count,'sha256':hashlib.sha256(data).hexdigest(),'compressed_sha256':hashlib.sha256(compressed).hexdigest()}
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return {'name':'tatoeba-japanese','status':'downloaded','sentences':count,'scope':manifest['scope']}

if __name__=='__main__':
    results=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures=[(spec[1],pool.submit(repo_snapshot,spec)) for spec in SPECS]
        futures.append(('tatoeba-japanese',pool.submit(tatoeba)))
        for name,future in futures:
            try:result=future.result()
            except Exception as exc:result={'name':name,'status':'failed','error':str(exc)}
            results.append(result);print(json.dumps(result,ensure_ascii=True),flush=True)
    report={'sources':results,'not_downloaded':[
        {'source':'vitto4/MinnaNoDS','reason':'No reuse license; README explicitly says content belongs to publisher.'},
        {'source':'VNJPCLUB / Tuhoconline / VVS / Hanabira external resources / official JLPT','reason':'Bulk republication rights not established; no protected lesson, textbook, exam or audio bodies copied.'}],
        'app_database_imported':False,'complete_copy_of_all_requested_websites':False}
    (DEST/'REQUESTED_SOURCES_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
