"""Prepare an isolated database for screenshots; never submit demo answers to the live DB."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.scheduler import utcnow

if __name__=='__main__':
    target=ROOT/'data/demo/product-demo.db'
    target.parent.mkdir(parents=True,exist_ok=True)
    with connect() as source,sqlite3.connect(target) as demo:
        source.backup(demo)
    audio=(ROOT.parent/'dataset/demo-fixtures/original-audio.wav').resolve()
    with sqlite3.connect(target) as demo:
        sha=hashlib.sha256(audio.read_bytes()).hexdigest()
        demo.execute('''INSERT OR IGNORE INTO audio_tracks(sha256,title,filename,path,level,lesson,transcript,created_at)
            VALUES(?,?,?,?,?,?,?,?)''',(sha,'DEMO · Audio kiểm thử im lặng',audio.name,str(audio),'N5','1','水を飲みます。',utcnow().isoformat()))
        item=demo.execute("SELECT id FROM items WHERE japanese='水' AND type='vocab' ORDER BY id LIMIT 1").fetchone()
        if item:
            # Add a draft only in the demo copy to illustrate the review workflow.
            row=demo.execute("SELECT * FROM questions WHERE item_id=? AND kind='mcq' LIMIT 1",item).fetchone()
            if row:
                columns=[c[1] for c in demo.execute('PRAGMA table_info(questions)')][1:]
                values=list(row[1:]);values[columns.index('status')]='draft'
                demo.execute(f"INSERT INTO questions({','.join(columns)}) VALUES({','.join('?' for _ in columns)})",values)
    print(json.dumps({'database':str(target),'production_changed':False,'audio':'Silent self-authored UI fixture; not textbook listening content.'}))
