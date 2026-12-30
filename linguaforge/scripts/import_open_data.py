"""Map pinned OpenJLPT and thichhoc snapshots into the local database, idempotently."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.db import connect, init_db
from backend.generator import generate
from backend.scheduler import utcnow


def dump(value):
    return json.dumps(value, ensure_ascii=False)


def import_openjlpt():
    base = ROOT / 'data/sources/openjlpt'
    manifest = json.loads((base / 'manifest.json').read_text(encoding='utf-8'))
    added, reused = 0, 0
    with connect() as conn:
        conn.execute('''INSERT INTO data_sources VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,revision=excluded.revision''',
                     ('openjlpt', 'OpenJLPT · N5–N1', 'https://github.com/evanclan/OpenJLPT', 'CC BY-SA 4.0',
                      'Reference JLPT vocabulary, kanji, grammar. Not a Minna textbook transcription.',
                      'OpenJLPT contributors; Jonathan Waller; JMdict/KANJIDIC2 (EDRDG); Tatoeba contributors (CC BY 2.0 FR, per-sentence links).', manifest['revision']))
        for level in ('n5', 'n4', 'n3', 'n2', 'n1'):
            for kind, item_type in (('vocab', 'vocab'), ('kanji', 'kanji'), ('grammar', 'grammar')):
                rows = json.loads((base / f'data/json/{kind}/{level}.json').read_text(encoding='utf-8'))
                for index, row in enumerate(rows):
                    external_id = f'{level}/{kind}/{row.get("id", row.get("character", index))}'
                    if conn.execute('SELECT 1 FROM item_sources WHERE source_id=? AND external_id=?', ('openjlpt', external_id)).fetchone():
                        continue
                    ja = row.get('word') or row.get('character') or row['pattern']
                    reading = row.get('reading', '')
                    if kind == 'kanji':
                        reading = '|'.join(row.get('onyomi', []) + row.get('kunyomi', []))
                    en = '; '.join(row.get('meanings', [])[:4]) if kind != 'grammar' else row['meaning']
                    tags = ','.join(row.get('tags', row.get('pos', [])))
                    old = conn.execute('SELECT id FROM items WHERE type=? AND japanese=? AND reading=?', (item_type, ja, reading)).fetchone()
                    if old:
                        item_id = old['id']; reused += 1
                    else:
                        item_id = conn.execute('INSERT INTO items(type,japanese,reading,english,level,tags) VALUES(?,?,?,?,?,?)',
                                               (item_type, ja, reading, en, level.upper(), tags)).lastrowid
                        added += 1
                    conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',
                                 (item_id, 'openjlpt', external_id, level.upper(), '', dump(row)))
                    for example in row.get('examples', []):
                        if conn.execute('SELECT 1 FROM sentences WHERE item_id=? AND ja=?', (item_id, example['ja'])).fetchone():
                            continue
                        source = f"Tatoeba #{example['tatoeba_id']} · https://tatoeba.org/en/sentences/show/{example['tatoeba_id']} · CC BY 2.0 FR" if example.get('tatoeba_id') else 'OpenJLPT original grammar example · CC BY-SA 4.0'
                        conn.execute('INSERT INTO sentences(item_id,ja,en,source) VALUES(?,?,?,?)', (item_id, example['ja'], example['en'], source))
                    if kind == 'grammar':
                        conn.execute('INSERT OR REPLACE INTO grammar_details VALUES(?,?,?)', (item_id, row.get('formation', ''), row.get('notes', '')))
                    if kind == 'kanji':
                        conn.execute('''INSERT OR REPLACE INTO kanji_info VALUES(?,?,?,?,?,?)''',
                                     (item_id, '・'.join(row.get('onyomi', [])), '・'.join(row.get('kunyomi', [])),
                                      row.get('han_viet', ''), row.get('strokes'), row.get('radical', '')))
                    for direction in ('ja_en', 'en_ja') + (('reading',) if reading else ()):
                        if not conn.execute('SELECT 1 FROM questions WHERE item_id=? AND kind=? AND direction=?', (item_id, 'flashcard', direction)).fetchone():
                            q = generate(conn, item_id, 'flashcard', direction)
                            conn.execute("UPDATE questions SET status='approved' WHERE id=?", (q['id'],))
                    if added % 200 == 0:
                        conn.commit()
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)', ('openjlpt', 'done', f'{added} new items; {reused} existing items linked.', utcnow().isoformat()))
    print(f'OpenJLPT: {added} added, {reused} reused.', flush=True)


def import_dictionary():
    base = ROOT / 'data/sources/thichhoc'
    manifest = json.loads((base / 'manifest.json').read_text(encoding='utf-8'))
    total = 0
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO data_sources VALUES(?,?,?,?,?,?,?)',
                     ('thichhoc', 'Từ điển Anh–Việt thichhoc.com', 'https://github.com/thichhoc-org/thichhoc-dict',
                      'CC BY-SA 4.0', 'Offline word and phrase meanings; upstream translations include automated entries, not all human reviewed.',
                      'Dữ liệu từ điển: Từ điển Anh–Việt thichhoc.com (thichhoc-dict), giấy phép CC BY-SA 4.0. Nguồn gốc: WordNet 3.1 (Princeton), CMUdict (CMU), Wiktionary. Đã chỉnh sửa cấu trúc lưu trữ; giữ nguyên nội dung nghĩa.', manifest['revision']))
        for path in sorted((base / 'dict-en-vi/data/entries').glob('*.jsonl')):
            records, forms = [], []
            for line in path.read_text(encoding='utf-8').splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                meanings = row.get('senses_vi', [])
                if not meanings:
                    continue
                headword = row['headword'].casefold()
                records.append((row['id'], headword, row.get('pos', ''), dump(meanings), dump(row.get('senses_en', [])), row.get('source', '')))
                forms.extend((f.casefold(), headword) for f in row.get('inflections', []))
            conn.executemany('INSERT OR REPLACE INTO dictionary_entries VALUES(?,?,?,?,?,?)', records)
            conn.executemany('INSERT OR IGNORE INTO dictionary_forms VALUES(?,?)', forms)
            total += len(records)
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)', ('dictionary', 'done', f'{total} entries loaded.', utcnow().isoformat()))
    print(f'Dictionary: {total} source entries imported.', flush=True)


if __name__ == '__main__':
    init_db()
    from backend.main import seed_data
    seed_data()
    import_openjlpt()
    import_dictionary()
