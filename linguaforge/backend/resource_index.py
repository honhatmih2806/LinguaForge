"""Public link metadata only. Never downloads lessons, exam bodies, ebooks, scripts or audio."""
import hashlib
import json
import re
import time
from collections import deque
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from .db import ROOT, connect
from .scheduler import utcnow

HOST='www.tiengnhatdongian.com'
ORIGIN='https://'+HOST
AGENT='LinguaForge-LinkIndex/1.0'
COLLECTIONS=[
    ('/flashcard/','flashcard','','Flashcard · danh mục tham khảo'),
    ('/tong-hop-toan-bo-de-thi/','exam','','Đề thi · danh mục tham khảo'),
    ('/tong-hop-de-thi-cac-nam/','exam','','Đề theo năm · danh mục tham khảo'),
    ('/tong-hop-toan-bo-giao-trinh/','textbook','','Giáo trình · danh mục tham khảo'),
    *[(f'/series/hoc-tu-vung-mimikara-oboeru-n{n}/','vocabulary',f'N{n}',f'Mimikara N{n} · danh mục bài học') for n in (3,2)],
    *[(f'/series/tong-hop-ngu-phap-n{n}/','grammar',f'N{n}',f'Ngữ pháp N{n} · danh mục tham khảo') for n in (5,4,3,2,1)],
    *[(f'/de-thi-n{n}{"-2" if n==4 else ""}/','exam',f'N{n}',f'Đề N{n} · danh mục tham khảo') for n in (5,4,3,2,1)],
]
ASSET=re.compile(r'\.(?:pdf|zip|rar|7z|mp3|mp4|m4a|wav|ogg|flac|aac|opus|apkg|jpg|png|svg|js|css|exe)(?:/|$)',re.I)


def canonical(url,base=ORIGIN):
    try:
        parts=urlsplit(urljoin(base,url))
        port=parts.port
    except ValueError:
        return None
    if parts.scheme!='https' or parts.hostname not in (HOST,'tiengnhatdongian.com') or parts.username or parts.password or port not in (None,443):
        return None
    path=unquote(parts.path)
    if ASSET.search(path) or any(x in path.lower() for x in ('/wp-','/link_download/','/refer/','download','/feed/')):
        return None
    normalized=parts.path.rstrip('/')+'/' if parts.path!='/' else '/'
    if normalized=='/de-thi-n4/':normalized='/de-thi-n4-2/'
    return urlunsplit(('https',HOST,normalized,parts.query,''))


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        if tag.lower()=='a':
            values=dict(attrs)
            if values.get('href'):
                self.hrefs.append(values['href'])


def describe(url,category='',level=''):
    path=unquote(urlsplit(url).path).lower()
    slug=path.strip('/').split('/')[-1]
    found=re.search(r'(?:^|[-/])n([1-5])(?:[-/]|$)',path)
    detected='N'+found.group(1) if found else ''
    if path=='/flashcard/' or path.startswith('/flashcard/') or 'flashcard' in slug:
        kind='flashcard'
    elif 'de-thi' in path:
        kind='exam'
    elif 'ngu-phap' in path:
        kind='grammar'
    elif 'tu-vung' in path or 'mimikara' in path:
        kind='vocabulary'
    elif any(s in path for s in ('giao-trinh','soumatome','shinkanzen','minna')):
        kind='textbook'
    else:
        return None
    # Descriptions are authored here from URL facts, not copied from anchor text or article prose.
    labels={'flashcard':'Flashcards','exam':'Đề thi','grammar':'Ngữ pháp','vocabulary':'Từ vựng','textbook':'Giáo trình'}
    series='Mimikara Oboeru' if 'mimikara' in path or 'mimi-kara' in path else 'Soumatome' if 'soumatome' in path or 'soumatomo' in path else 'Shinkanzen' if 'shinkanzen' in path else 'Minna no Nihongo' if 'minna' in path else 'JLPT' if kind=='exam' else ''
    unit=re.search(r'(?:unit|tuan)[-_]?(\d{1,3})',slug)
    lesson=re.search(r'(?:bai|lesson)[-_]?(\d{1,3})',slug)
    year=re.search(r'(?:^|-)((?:19|20)\d{2})(?:-|$)',slug)
    month=re.search(r'thang-(0?[1-9]|1[0-2])(?:-|$)',slug)
    title=' · '.join(x for x in (labels[kind],detected,series if series!='JLPT' else '') if x)
    if year:
        title+=f" · {int(month.group(1)) if month else '?'}/{year.group(1)}"
    if unit:title+=f' · Unit {int(unit.group(1)):02d}'
    if lesson:title+=f' · Bài {int(lesson.group(1))}'
    if not (unit or lesson or year):
        title+=' · '+('Danh mục' if path in {c[0] for c in COLLECTIONS} else hashlib.sha256(url.encode()).hexdigest()[:6])
    return {'url':url,'title':title,'category':kind,'level':detected,'series':series,
            'unit':str(int(unit.group(1))) if unit else '', 'lesson':str(int(lesson.group(1))) if lesson else '',
            'year':int(year.group(1)) if year else None,'month':int(month.group(1)) if month else None}


def store_links(records,origin):
    now=utcnow().isoformat() if origin.startswith(ORIGIN) else ''
    added=0
    with connect() as conn:
        for item in records:
            existing=conn.execute('SELECT id FROM web_resources WHERE url=?',(item['url'],)).fetchone()
            conn.execute('''INSERT INTO web_resources(url,title,category,level,series,unit,lesson,year,month,discovered_from,checked_at,note)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET
                title=excluded.title,category=excluded.category,level=excluded.level,series=excluded.series,
                unit=excluded.unit,lesson=excluded.lesson,year=excluded.year,month=excluded.month,
                checked_at=CASE WHEN excluded.checked_at!='' THEN excluded.checked_at ELSE web_resources.checked_at END''',
                (*[item[k] for k in ('url','title','category','level','series','unit','lesson','year','month')],origin,now,
                 'Liên kết tham khảo; nội dung học, đề, đáp án và audio chưa được chép vào app.'))
            added+=int(not existing)
    return added


def seed_resources():
    records=[]
    for path,category,level,title in COLLECTIONS:
        item=describe(ORIGIN+path,category,level)
        item['title']=title
        records.append(item)
    return store_links(records,'User-provided resource collections')


def refresh_index(max_pages=50,delay=.6):
    """Visit allowlisted collection/pagination pages, collect hyperlinks, store no HTML or article text."""
    seed_resources()
    audit={'started_at':utcnow().isoformat(),'scope':'HTML anchor URLs from collection pages only; no article bodies/assets retained',
           'visited':[],'errors':[],'new_links':0,'robots_checked':False}
    request=lambda u:Request(u,headers={'User-Agent':AGENT,'Accept':'text/html,text/plain;q=.8'})
    with urlopen(request(ORIGIN+'/robots.txt'),timeout=30) as response:
        robots_text=response.read(128*1024).decode('utf-8','replace')
    robot=RobotFileParser();robot.parse(robots_text.splitlines());audit['robots_checked']=True
    queue=deque((ORIGIN+path,category,level) for path,category,level,_ in COLLECTIONS)
    visited=set()
    roots={c[0].rstrip('/') for c in COLLECTIONS}
    while queue and len(visited)<max_pages:
        url,category,level=queue.popleft()
        if url in visited:continue
        visited.add(url)
        if not robot.can_fetch(AGENT,url):
            audit['errors'].append({'url':url,'message':'robots.txt disallows indexing this URL.'});continue
        try:
            with urlopen(request(url),timeout=35) as response:
                if not response.headers.get_content_type().startswith('text/html') or not canonical(response.url):
                    raise ValueError('Only same-site HTML collection pages are accepted.')
                raw=response.read(5*1024*1024+1)
                if len(raw)>5*1024*1024:raise ValueError('Collection page exceeds 5 MB.')
                html=raw.decode('utf-8','replace')
            parser=Links();parser.feed(html)
            records=[]
            for href in dict.fromkeys(parser.hrefs):
                link=canonical(href,url)
                if not link or urlsplit(link).query:continue
                path=unquote(urlsplit(link).path)
                base=re.sub(r'/page/\d+/?$','',path).rstrip('/')
                page=re.search(r'/page/(\d+)/?$',path)
                if page and base in roots and int(page.group(1))<=20:
                    queue.append((link,category,level));continue
                item=describe(link,category,level)
                if item:records.append(item)
            audit['new_links']+=store_links(records,url)
            audit['visited'].append({'url':url,'hyperlinks':len(records),'http_status':200})
        except Exception as exc:
            audit['errors'].append({'url':url,'message':str(exc)[:300]})
        time.sleep(delay)
    audit['finished_at']=utcnow().isoformat()
    folder=ROOT/'data/resource-index';folder.mkdir(parents=True,exist_ok=True)
    (folder/'latest-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    return audit
