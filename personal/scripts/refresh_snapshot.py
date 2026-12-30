"""Read-only aggregate inventory; no personal answers, secrets or source text exported."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / 'linguaforge/data/app.db'
OUT = ROOT / 'personal/snapshots/system-latest.json'
TABLES = ('items', 'sentences', 'kanji_info', 'grammar_details', 'questions',
          'documents', 'document_pages', 'audio_tracks', 'exam_sets',
          'exam_set_questions', 'dictionary_entries', 'dictionary_forms',
          'web_resources', 'markdown_batches', 'data_sources')


def main():
    if not DB.is_file():
        raise SystemExit('Local database is missing; initialize the app before refreshing the snapshot.')
    conn = sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('BEGIN')
        snapshot = {
            'captured_at': datetime.now(timezone(timedelta(hours=7))).isoformat(),
            'database': 'linguaforge/data/app.db',
            'scope': 'Aggregate content counts only; not a dataset export or backup.',
            'counts': {table: conn.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
                       for table in TABLES},
            'items_by_level_type': [dict(row) for row in conn.execute(
                'SELECT level,type,count(*) AS count FROM items GROUP BY level,type ORDER BY level,type')],
            'questions_by_status': [dict(row) for row in conn.execute(
                'SELECT status,count(*) AS count FROM questions GROUP BY status')],
        }
    finally:
        conn.close()
    snapshot['local_api'] = {}
    for endpoint in ('health', 'dictionary/config'):
        try:
            with urlopen('http://127.0.0.1:8001/' + endpoint, timeout=3) as response:
                data = json.load(response)
            allowed = ('status', 'app', 'version') if endpoint == 'health' else ('provider', 'configured', 'model')
            snapshot['local_api'][endpoint] = {key: data[key] for key in allowed if key in data}
        except (OSError, ValueError):
            snapshot['local_api'][endpoint] = {'available': False}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Snapshot updated: {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
