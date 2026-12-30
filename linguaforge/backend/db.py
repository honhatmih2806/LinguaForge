import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def connect():
    path = Path(os.environ.get('LINGUAFORGE_DB', ROOT / 'data' / 'app.db'))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY, type TEXT NOT NULL CHECK(type IN ('vocab','kanji','grammar')),
            japanese TEXT NOT NULL, reading TEXT NOT NULL DEFAULT '', english TEXT NOT NULL,
            level TEXT NOT NULL DEFAULT 'N5', tags TEXT NOT NULL DEFAULT '',
            UNIQUE(type,japanese,reading)
        );
        CREATE TABLE IF NOT EXISTS sentences (
            id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id),
            ja TEXT NOT NULL, en TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'User CSV'
        );
        CREATE TABLE IF NOT EXISTS kanji_info (
            item_id INTEGER PRIMARY KEY REFERENCES items(id), onyomi TEXT DEFAULT '',
            kunyomi TEXT DEFAULT '', han_viet TEXT DEFAULT '', strokes INTEGER, radical TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id),
            direction TEXT NOT NULL DEFAULT 'ja_en', kind TEXT NOT NULL,
            prompt TEXT NOT NULL, answers TEXT NOT NULL, choices TEXT NOT NULL DEFAULT '[]',
            explanation TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft'
                CHECK(status IN ('draft','approved','rejected')), metadata TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS review_states (
            item_id INTEGER NOT NULL REFERENCES items(id), direction TEXT NOT NULL,
            card_json TEXT NOT NULL, due TEXT NOT NULL, PRIMARY KEY(item_id,direction)
        );
        CREATE TABLE IF NOT EXISTS review_logs (
            id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id),
            question_id INTEGER REFERENCES questions(id), direction TEXT NOT NULL,
            rating INTEGER, correct INTEGER, answered_at TEXT NOT NULL, ms INTEGER NOT NULL DEFAULT 0,
            reviewed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS exam_results (
            id INTEGER PRIMARY KEY, mode TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_due ON review_states(due);
        CREATE INDEX IF NOT EXISTS idx_questions ON questions(status,item_id,direction);
        CREATE INDEX IF NOT EXISTS idx_question_kind ON questions(item_id,kind,direction);
        CREATE INDEX IF NOT EXISTS idx_items_level ON items(type,level,id);
        CREATE INDEX IF NOT EXISTS idx_logs ON review_logs(answered_at);
        CREATE TABLE IF NOT EXISTS data_sources (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT DEFAULT '', license TEXT DEFAULT '',
            description TEXT DEFAULT '', attribution TEXT DEFAULT '', revision TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS item_sources (
            item_id INTEGER NOT NULL REFERENCES items(id), source_id TEXT NOT NULL REFERENCES data_sources(id),
            external_id TEXT NOT NULL, level TEXT NOT NULL, lesson TEXT DEFAULT '', metadata TEXT DEFAULT '{}',
            PRIMARY KEY(source_id,external_id)
        );
        CREATE INDEX IF NOT EXISTS idx_item_source ON item_sources(item_id,source_id,level);
        CREATE TABLE IF NOT EXISTS grammar_details (
            item_id INTEGER PRIMARY KEY REFERENCES items(id), formation TEXT DEFAULT '', notes TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS dictionary_entries (
            id TEXT PRIMARY KEY, headword TEXT NOT NULL, pos TEXT DEFAULT '',
            senses_vi TEXT NOT NULL, senses_en TEXT DEFAULT '[]', source TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_dictionary_word ON dictionary_entries(headword);
        CREATE TABLE IF NOT EXISTS dictionary_forms (
            form TEXT NOT NULL, headword TEXT NOT NULL, PRIMARY KEY(form,headword)
        );
        CREATE TABLE IF NOT EXISTS translation_overrides (
            english TEXT PRIMARY KEY, vietnamese TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY, sha256 TEXT NOT NULL UNIQUE, title TEXT NOT NULL, filename TEXT NOT NULL,
            path TEXT NOT NULL, format TEXT NOT NULL, level TEXT NOT NULL DEFAULT 'N4',
            series TEXT NOT NULL DEFAULT 'Minna no Nihongo', lesson TEXT DEFAULT '', category TEXT DEFAULT 'textbook',
            page_count INTEGER NOT NULL DEFAULT 0, status TEXT DEFAULT 'indexed', metadata TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS document_pages (
            document_id INTEGER NOT NULL REFERENCES documents(id), page_number INTEGER NOT NULL,
            text TEXT DEFAULT '', origin TEXT DEFAULT 'empty', confidence REAL, lesson TEXT DEFAULT '',
            section TEXT DEFAULT '', reviewed INTEGER NOT NULL DEFAULT 0, image_path TEXT DEFAULT '',
            PRIMARY KEY(document_id,page_number)
        );
        CREATE TABLE IF NOT EXISTS document_answers (
            document_id INTEGER NOT NULL, page_number INTEGER NOT NULL, answer TEXT DEFAULT '',
            rating INTEGER, updated_at TEXT NOT NULL,
            PRIMARY KEY(document_id,page_number),
            FOREIGN KEY(document_id,page_number) REFERENCES document_pages(document_id,page_number)
        );
        CREATE TABLE IF NOT EXISTS audio_tracks (
            id INTEGER PRIMARY KEY, sha256 TEXT NOT NULL UNIQUE, title TEXT NOT NULL, filename TEXT NOT NULL,
            path TEXT NOT NULL, level TEXT DEFAULT 'N5', lesson TEXT DEFAULT '', book_id INTEGER REFERENCES documents(id),
            source_url TEXT DEFAULT '', transcript TEXT DEFAULT '', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS listening_attempts (
            id INTEGER PRIMARY KEY, track_id INTEGER NOT NULL REFERENCES audio_tracks(id), answer TEXT NOT NULL,
            correct INTEGER, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS exam_sets (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, level TEXT NOT NULL, description TEXT DEFAULT '',
            minutes INTEGER DEFAULT 30, source TEXT DEFAULT 'LinguaForge original practice', status TEXT DEFAULT 'published'
        );
        CREATE TABLE IF NOT EXISTS exam_set_questions (
            exam_id INTEGER NOT NULL REFERENCES exam_sets(id), question_id INTEGER NOT NULL REFERENCES questions(id),
            position INTEGER NOT NULL, section TEXT DEFAULT 'vocabulary', PRIMARY KEY(exam_id,position)
        );
        CREATE TABLE IF NOT EXISTS content_jobs (
            name TEXT PRIMARY KEY, status TEXT NOT NULL, message TEXT DEFAULT '', updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS web_resources (
            id INTEGER PRIMARY KEY, url TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
            category TEXT NOT NULL, level TEXT DEFAULT '', series TEXT DEFAULT '',
            unit TEXT DEFAULT '', lesson TEXT DEFAULT '', year INTEGER, month INTEGER,
            discovered_from TEXT DEFAULT '', checked_at TEXT NOT NULL,
            availability TEXT DEFAULT 'external', note TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_resource_filters ON web_resources(category,level,year);
        CREATE TABLE IF NOT EXISTS resource_progress (
            resource_id INTEGER PRIMARY KEY REFERENCES web_resources(id),
            bookmarked INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'new',
            notes TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS resource_assets (
            resource_id INTEGER NOT NULL REFERENCES web_resources(id),
            kind TEXT NOT NULL CHECK(kind IN ('document','audio')),
            asset_id INTEGER NOT NULL, attached_at TEXT NOT NULL,
            PRIMARY KEY(resource_id,kind,asset_id)
        );
        CREATE TABLE IF NOT EXISTS user_entries (
            word TEXT NOT NULL,lang TEXT NOT NULL,meaning_vi TEXT NOT NULL,context TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'user',updated_at TEXT NOT NULL,suggestion TEXT NOT NULL DEFAULT '',
            reason TEXT NOT NULL DEFAULT '',in_deck INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(word,lang)
        );
        CREATE TABLE IF NOT EXISTS user_card_states (
            word TEXT NOT NULL,lang TEXT NOT NULL,card_json TEXT NOT NULL,due TEXT NOT NULL,
            PRIMARY KEY(word,lang),FOREIGN KEY(word,lang) REFERENCES user_entries(word,lang)
        );
        CREATE TABLE IF NOT EXISTS user_card_logs (
            id INTEGER PRIMARY KEY,word TEXT NOT NULL,lang TEXT NOT NULL,rating INTEGER NOT NULL,created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reading_attempts (
            id INTEGER PRIMARY KEY,reading_id TEXT NOT NULL,revision TEXT NOT NULL,mode TEXT NOT NULL,
            score INTEGER NOT NULL,total INTEGER NOT NULL,answers TEXT NOT NULL,created_at TEXT NOT NULL
        );
        ''')
        conn.execute("INSERT OR IGNORE INTO user_entries(word,lang,meaning_vi,updated_at) SELECT english,'en',vietnamese,updated_at FROM translation_overrides")
        # Additive migration: keep all existing study history.
        columns = {r['name'] for r in conn.execute('PRAGMA table_info(exam_results)')}
        for column, sql_type in [('exam_id', 'INTEGER'), ('level', 'TEXT'), ('elapsed_ms', 'INTEGER')]:
            if column not in columns:
                conn.execute(f'ALTER TABLE exam_results ADD COLUMN {column} {sql_type}')
        conn.commit()
        conn.execute('PRAGMA journal_mode=WAL')
