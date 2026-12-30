"""Idempotent importer from data/normalized/*.json into LinguaForge SQLite app.db."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .config import NORMALIZED_DIR, ROOT

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.db import connect, init_db
from backend.scheduler import utcnow


def import_normalized_to_db(normalized_dir: Path = NORMALIZED_DIR) -> dict:
    """Import normalized vocabulary, grammar, kanji, and exams into app.db without touching review history."""
    init_db()
    vocab = json.loads((normalized_dir / "vocabulary.json").read_text(encoding="utf-8"))
    grammar = json.loads((normalized_dir / "grammar.json").read_text(encoding="utf-8"))
    kanji = json.loads((normalized_dir / "kanji.json").read_text(encoding="utf-8"))
    sources = json.loads((normalized_dir / "sources.json").read_text(encoding="utf-8"))

    stats = {"vocab_added": 0, "grammar_added": 0, "kanji_added": 0, "reused": 0}

    with connect() as conn:
        for src in sources:
            if not src.get("used_in_build"):
                continue
            conn.execute(
                """INSERT INTO data_sources(id, title, url, license, description, attribution, revision)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET title=excluded.title, url=excluded.url, license=excluded.license""",
                (
                    src["id"],
                    src["name"],
                    src["url"],
                    src["license"],
                    src.get("notes", ""),
                    src["name"],
                    "normalized",
                ),
            )

        for v in vocab:
            ja = v["kanji"] or v["katakana"] or v["hiragana"]
            reading = v["hiragana"] or v["katakana"]
            meaning = v["vietnamese"] or v["english"]
            if not ja or not meaning:
                continue
            lvl = v["jlpt_level"] or "N5"
            tags = ",".join(filter(None, [v.get("lesson", ""), v.get("pos", "")]))
            row = conn.execute(
                "SELECT id FROM items WHERE type='vocab' AND japanese=? AND reading=?",
                (ja, reading),
            ).fetchone()
            if row:
                item_id = row["id"]
                stats["reused"] += 1
            else:
                item_id = conn.execute(
                    "INSERT INTO items(type,japanese,reading,english,level,tags) VALUES('vocab',?,?,?,?,?)",
                    (ja, reading, meaning, lvl, tags),
                ).lastrowid
                stats["vocab_added"] += 1
            for ex in v.get("examples", [])[:3]:
                if ex.get("ja") and not conn.execute(
                    "SELECT 1 FROM sentences WHERE item_id=? AND ja=?", (item_id, ex["ja"])
                ).fetchone():
                    conn.execute(
                        "INSERT INTO sentences(item_id,ja,en,source) VALUES(?,?,?,?)",
                        (item_id, ex["ja"], ex.get("vi") or ex.get("en") or "", ",".join(v["sources"])),
                    )

        for g in grammar:
            meaning = g["vietnamese"] or g["english"] or g["meaning"]
            if not g["pattern"] or not meaning:
                continue
            lvl = g["jlpt_level"] or "N5"
            row = conn.execute(
                "SELECT id FROM items WHERE type='grammar' AND japanese=? AND reading=''",
                (g["pattern"],),
            ).fetchone()
            if row:
                item_id = row["id"]
                stats["reused"] += 1
            else:
                item_id = conn.execute(
                    "INSERT INTO items(type,japanese,reading,english,level,tags) VALUES('grammar',?,'',?,?,?)",
                    (g["pattern"], meaning, lvl, g.get("lesson", "")),
                ).lastrowid
                stats["grammar_added"] += 1
            conn.execute(
                "INSERT OR REPLACE INTO grammar_details(item_id,formation,notes) VALUES(?,?,?)",
                (item_id, g.get("formation", ""), g.get("usage", "")),
            )

        for k in kanji:
            meaning = k["meaning"] or k["english"] or k["han_viet"]
            if not k["character"] or not meaning:
                continue
            lvl = k["jlpt_level"] or "N5"
            reading = "|".join(k.get("onyomi", []) + k.get("kunyomi", []))
            row = conn.execute(
                "SELECT id FROM items WHERE type='kanji' AND japanese=?",
                (k["character"],),
            ).fetchone()
            if row:
                item_id = row["id"]
                stats["reused"] += 1
            else:
                item_id = conn.execute(
                    "INSERT INTO items(type,japanese,reading,english,level,tags) VALUES('kanji',?,?,?,?,?)",
                    (k["character"], reading, meaning, lvl, k.get("lesson", "")),
                ).lastrowid
                stats["kanji_added"] += 1
            conn.execute(
                """INSERT OR REPLACE INTO kanji_info(item_id,onyomi,kunyomi,han_viet,strokes,radical)
                   VALUES(?,?,?,?,?,?)""",
                (
                    item_id,
                    "・".join(k.get("onyomi", [])),
                    "・".join(k.get("kunyomi", [])),
                    k.get("han_viet", ""),
                    k.get("strokes"),
                    k.get("radical", ""),
                ),
            )

        conn.execute(
            "INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)",
            (
                "normalized-pipeline",
                "done",
                f"+{stats['vocab_added']} vocab, +{stats['grammar_added']} grammar, +{stats['kanji_added']} kanji ({stats['reused']} reused)",
                utcnow().isoformat(),
            ),
        )
    return stats
