"""Extract user-supplied lesson tables without discarding the surrounding Markdown."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def extract(path):
    text=path.read_text(encoding='utf-8-sig');lines=text.splitlines()
    lesson=None;headers=[];section='';entries=[];grammar=None;hand=False
    for index,line in enumerate(lines):
        match=re.match(r'^# BÀI (\d+)',line)
        if match:lesson=int(match[1]);headers=[];grammar=None
        if line.startswith('## '):section=line;grammar=None;hand=False
        if line.startswith('### '):
            hand='Ghi chú viết tay' in line
            if section.startswith('## IV.'):
                grammar={'lesson':lesson,'line':index+1,'type':'grammar','title':re.sub(r'^### \d+\.\s*','',line),'body':[]};entries.append(grammar)
            else:grammar=None
        elif grammar:grammar['body'].append(line)
        if line.startswith('|'):
            cells=[c.strip() for c in line.strip().strip('|').split('|')]
            if any('Nghĩa' in c for c in cells):headers=cells;continue
            if all(re.fullmatch(r'[: -]+',c) for c in cells):continue
            vi=next((i for i,h in enumerate(headers) if 'Nghĩa' in h),None)
            if vi is None or len(cells)!=len(headers):raise ValueError(f'Unrecognized table at line {index+1}')
            kana=next((i for i,h in enumerate(headers) if 'Hiragana' in h),None)
            jp=next((i for i,h in enumerate(headers) if 'Tiếng Nhật' in h),kana)
            kanji=next((i for i,h in enumerate(headers) if h=='Kanji'),None)
            if jp is None:raise ValueError(f'Japanese column missing at line {index+1}')
            raw=cells[jp];candidate=cells[kanji] if kanji is not None else ''
            def clean(value):
                value=re.sub(r'（[^）]*）','',value)
                value=re.sub(r'\s*\[[^]]*～[^]]*\]','',value)
                value=re.sub(r'\s+(?:III|II|I)\*?(?=\s|$)','',value)
                return value.replace('*','').lstrip('※').strip()
            japanese=clean(candidate) or clean(raw)
            reading=clean(raw) if kana is not None else ''
            notes=' | '.join(f'{h}: {c}' for h,c in zip(headers,cells) if c)
            entries.append({'type':'vocab','lesson':lesson,'line':index+1,'japanese':japanese,'reading':reading,'vietnamese':cells[vi],'notes':notes})
        if hand:
            m=re.match(r'- \*\*(.*?)\*\*(.*)',line)
            if m:
                rest=m[2].strip();reading=''
                n=re.match(r'\((.*?)\):\s*(.*)',rest)
                if n:meaning=n[1];reading=n[2]
                else:meaning=rest.lstrip(': ')
                entries.append({'type':'vocab','lesson':lesson,'line':index+1,'japanese':m[1],'reading':reading,'vietnamese':meaning,'notes':line})
    return entries

if __name__=='__main__':
    path=ROOT.parent/'dataset/data_N4_bai2829.md'
    entries=extract(path)
    output=ROOT/'data/table-markdown-extracted.json'
    output.write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
    for i,e in enumerate(entries):print(json.dumps({'i':i,'lesson':e['lesson'],'type':e['type'],'jp':e.get('japanese',e.get('title')),'vi':e.get('vietnamese')},ensure_ascii=True))
