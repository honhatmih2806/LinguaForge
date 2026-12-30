"""One reviewed conversion of the user's table Markdown. Original text is preserved unchanged."""
import hashlib,json,sqlite3,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from prepare_table_markdown import extract
from backend.markdown_import import ingest,parse
from backend.db import connect
from backend.scheduler import utcnow

# English glosses translated from the supplied Vietnamese, not copied from another textbook.
EN='''sell well
dance
chew; bite
choose; select
attend university regularly
take notes
serious; well-behaved
enthusiastic
admirable; excellent
just right
gentle; kind
scenery
beauty salon
kitchen
experience
strength
popularity
shape
color
taste
chewing gum
goods; merchandise
price
salary
bonus
game
program
television drama
singer
novel
novelist
specialist; professional (suffix)
machine (suffix)
my son
someone else's son
my daughter
someone else's daughter
oneself
future
for a while
usually
moreover; besides
therefore; so
I have a small favor to ask.
actually; in fact
conversation
hmm; well
notice; announcement
participate
date; day
Saturday
gymnasium; sports hall
free of charge
invite
event
railway line
nearest station (Nishi-Ogikubo Station in this example)
five minutes on foot
reinforced-concrete apartment building
low-rise wooden apartment building
detached house
three years old (building age)
rent
security deposit, partially refundable on moving out
nonrefundable gift payment to the landlord
management fee
south-facing
eighth floor of a ten-story building
home with living room, dining room, kitchen and two rooms
six tatami mats of floor area
real estate agency (Yasui Real Estate in this example)
do one action while doing another
habitual or repeated action
list similar points or give multiple reasons
therefore; as a result
add a particle after the noun toki
open (a door opens)
close (a door closes)
come on; light up (a light)
go out; turn off (a light)
break down (a chair)
break; shatter (a glass)
break; snap (a tree)
tear (paper)
become dirty (clothes)
be attached; have a pocket
come off (a button)
stop; park (a vehicle)
make a mistake
drop
be locked (a lock)
wipe; clean
replace
tidy up
plate
rice bowl; bowl
cup; drinking glass
glass (as supplied in the source)
bag
documents
branch
station employee
police box
speech; give a speech
reply; give a reply
Please go ahead and leave before me.
The Tale of Genji, a Heian-period novel by Murasaki Shikibu
the train that just left
forgotten item; lost property
about this size; about this much
side (suffix)
pocket
area; vicinity (suffix)
I do not remember.
luggage rack
if I remember correctly; probably
Oh, what a relief!
Shinjuku, a place or station in Tokyo
earthquake
wall
clock hand
point; indicate
in front of the station
fall over
west
in the direction of
burn
reporter
east
west
south
north
Oh no!; I've messed up!
resulting state of an action
completion of an action; regret about an action
destination marked by ni with go, come or return
refer back with sore, sono or sou
found it; there it is
retain de or ni after dokoka'''.splitlines()
GRAMMAR={71:'Vます-stem ながら V',72:'Vて います（習慣）',73:'普通形 し、普通形 し、〜',74:'それで',75:'〜とき + 助詞',
         133:'Vて います（状態）',134:'Vて しまいました／Vて しまいます',135:'場所 に 行きます／来ます／帰ります',
         136:'それ／その／そう',137:'ありました',138:'どこかで／どこかに'}

if __name__=='__main__':
    source=ROOT.parent/'dataset/data_N4_bai2829.md'
    raw=source.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    entries=extract(source)
    assert len(entries)==len(EN)==139,(len(entries),len(EN))
    normalized=[]
    for index,(row,english) in enumerate(zip(entries,EN)):
        if row['type']=='grammar':
            body='\n'.join(row['body']).strip().rstrip('-').strip()
            japanese=GRAMMAR[index]
            vietnamese=next((line.split(':',1)[-1].strip().lstrip('*').strip() for line in row['body'] if '**Ý nghĩa:**' in line),row['title'])
            if len(vietnamese)>1900:vietnamese=row['title']
            item={'japanese':japanese,'reading':'','vietnamese':vietnamese,'formation':row['title'],'notes':body}
        else:item={k:row[k] for k in ('japanese','reading','vietnamese','notes')}
        item.update({'id':f'b{row["lesson"]}-{row["type"]}-{index+1:03d}','type':row['type'],'lesson':row['lesson'],
            'english':english,'page':f'MD line {row["line"]}','needs_review':True})
        item['notes']='Nghĩa Anh do AI dịch từ nghĩa Việt, cần đối chiếu. Nguồn: '+source.name+f' (dòng {row["line"]}).\n'+item['notes']
        normalized.append(item)
    # Do not silently discard any source row. Every row must have a distinct study key in this batch.
    batch={'schema_version':'linguaforge-md/1','sent_date':'2026-12-30','version':1,'level':'N4','lessons':[28,29],
        'source':source.name+' · SHA-256 '+sha+' · do người dùng cung cấp; bản gốc giữ nguyên; nghĩa Anh là bản dịch AI',
        'images':[],'items':normalized}
    target=ROOT.parent/'dataset/incoming/markdown/data_2026-12-30_bai28-29_v1.md'
    content=('# Bản chuẩn hóa từ '+source.name+'\n\nBản gốc vẫn được giữ nguyên. Tất cả nghĩa Anh cần duyệt.\n\n```json\n'+json.dumps(batch,ensure_ascii=False,indent=2)+'\n```\n').encode('utf-8')
    parse(content,target.name)
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
    preview=ingest(content,target.name,False)
    print(json.dumps({k:v for k,v in preview.items() if k!='items'},ensure_ascii=True),flush=True)
    if '--apply' not in sys.argv:sys.exit(0)
    backup=ROOT/'data/backups'/('before-bai2829-'+utcnow().strftime('%Y%m%d-%H%M%S')+'.db')
    with connect() as conn,sqlite3.connect(backup) as copy:conn.backup(copy)
    result=ingest(content,target.name,True)
    report={'original':str(source),'original_sha256':sha,'normalized':str(target),
        'vocabulary_rows':128,'grammar_rows':11,'result':result,
        'notes':'Vietnamese original retained; English AI-translated; surrounding translations/dialogue retained in original Markdown; no missing Japanese passages reconstructed.'}
    assert hashlib.sha256(source.read_bytes()).hexdigest()==sha
    (ROOT/'data/IMPORT_BAI2829_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True))
