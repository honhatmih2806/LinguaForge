"""Fetch pinned, openly licensed data. No textbook scans or protected recordings."""
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'data' / 'sources'


def fetch(url):
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'LinguaForge/2 local study data'}), timeout=90) as response:
                return response.read()
        except Exception:
            if attempt == 3:
                raise
            time.sleep(attempt + 1)


def repository(repo, name, choose, license_name='CC BY-SA 4.0', required_paths=None):
    target = DEST / name
    target.mkdir(parents=True, exist_ok=True)
    manifest = target / 'manifest.json'
    saved=None
    if manifest.exists():
        saved = json.loads(manifest.read_text(encoding='utf-8'))
        if all((target / f['path']).exists() for f in saved['files']) and set(required_paths or []) <= {f['path'] for f in saved['files']}:
            print(f'{name}: cached {len(saved["files"])} files', flush=True)
            return
    revision=saved['revision'] if saved else 'main'
    tree = json.loads(fetch(f'https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1'))
    sha = tree['sha']
    entries = [e for e in tree['tree'] if e['type'] == 'blob' and choose(e['path'])]
    def save(entry):
        path = entry['path']
        file = target / path
        file.parent.mkdir(parents=True, exist_ok=True)
        old=next((f for f in saved['files'] if f['path']==path),None) if saved else None
        if old and file.exists() and hashlib.sha256(file.read_bytes()).hexdigest()==old['sha256']:
            return old
        content = fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{path}')
        file.write_bytes(content)
        return {'path': path, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
    with ThreadPoolExecutor(max_workers=8) as pool:
        files = list(pool.map(save, entries))
    manifest.write_text(json.dumps({'repository': repo, 'revision': sha, 'license': license_name,
                                   'files': files}, indent=2), encoding='utf-8')
    print(f'{name}: {len(files)} files, revision {sha}', flush=True)


def main():
    jlpt_paths=['LICENSE','README.md','data/json/meta.json','sources/grammar/README.md']+[f'data/json/{kind}/n{n}.json' for kind in ('vocab','kanji','grammar') for n in (5,4,3,2,1)]
    repository('evanclan/OpenJLPT', 'openjlpt', lambda p: p in ('LICENSE', 'README.md', 'data/json/meta.json', 'sources/grammar/README.md')
               or p in jlpt_paths,required_paths=jlpt_paths)
    repository('thichhoc-org/thichhoc-dict', 'thichhoc', lambda p: p.startswith('dict-en-vi/data/entries/')
               or p in ('README.md', 'LICENSE', 'dict-en-vi/LICENSE-DATA'))
    repository('5ifty6ix/minna-no-nihongo-game','minna-n5',lambda p:p in ('vocab.js','LICENSE','README.md'),'CC BY-NC 4.0')


if __name__ == '__main__':
    main()
