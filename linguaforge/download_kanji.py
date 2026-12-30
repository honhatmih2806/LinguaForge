"""Download the starter KanjiVG SVGs once; no network is used by the running app."""
import csv
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'frontend' / 'public' / 'kanji'
BASE = 'https://raw.githubusercontent.com/KanjiVG/kanjivg/master/'


def download(name):
    target = DEST / name.split('/')[-1]
    if target.exists():
        return
    with urlopen(BASE + name, timeout=30) as response:
        target.write_bytes(response.read())


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--all',action='store_true',help='Also fetch kanji installed in the local database.')
    args=parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    with (ROOT / 'data' / 'seed.csv').open(encoding='utf-8', newline='') as file:
        names = ['kanji/' + f"{ord(row['japanese']):05x}.svg" for row in csv.DictReader(file) if row['type'] == 'kanji']
    if args.all:
        from backend.db import connect
        with connect() as conn:
            names.extend('kanji/'+f"{ord(row['japanese']):05x}.svg" for row in conn.execute("SELECT japanese FROM items WHERE type='kanji'") if len(row['japanese'])==1)
    names=sorted(set(names))
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(download, names + ['COPYING']))
    print(f'{len(names)} KanjiVG SVGs available locally. License: frontend/public/kanji/COPYING')
