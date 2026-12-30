"""Normalize, enrich, deduplicate, and classify all Japanese learning datasets into unified JSON."""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .config import NORMALIZED_DIR, SCRAPED_DIR, SOURCES_DIR, SOURCE_REGISTRY
from .kana_utils import (
    clean_japanese_term,
    kana_to_romaji,
    normalize_dedup_key,
    split_kanji_kana,
)
from .ts_parser import parse_ts_exports

_LEVEL_RANK = {"N5": 5, "N4": 4, "N3": 3, "N2": 2, "N1": 1, "": 0}


def _pick_higher_priority_level(a: str, b: str) -> str:
    """Prefer more foundational (higher number N5 > N4 > ... > N1) when both are valid, else non-empty."""
    a = (a or "").upper().strip()
    b = (b or "").upper().strip()
    if a in _LEVEL_RANK and b in _LEVEL_RANK:
        if not a:
            return b
        if not b:
            return a
        return a if _LEVEL_RANK[a] >= _LEVEL_RANK[b] else b
    return a or b


def _load_bunchaway_vi_dict() -> dict[str, str]:
    """Load bunchaway/tu-dien-nhat-viet final.csv (NO header row) into {term: vietnamese_meaning}."""
    csv_path = SOURCES_DIR / "bunchaway-nhat-viet" / "final.csv"
    vi_map: dict[str, str] = {}
    if not csv_path.is_file():
        return vi_map

    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 2:
                continue
            headword = clean_japanese_term(row[0])
            meaning = row[1].strip().replace("\r\n", "\n")
            if not headword or not meaning:
                continue
            # Keep first concise definition, avoid overwriting with duplicates
            if headword not in vi_map:
                vi_map[headword] = meaning
            compact = headword.replace(" ", "")
            if compact and compact not in vi_map:
                vi_map[compact] = meaning
    return vi_map


class Normalizer:
    def __init__(self) -> None:
        self.vi_dict = _load_bunchaway_vi_dict()
        self.vocab: dict[str, dict[str, Any]] = {}
        self.grammar: dict[str, dict[str, Any]] = {}
        self.kanji: dict[str, dict[str, Any]] = {}
        self.questions: dict[str, dict[str, Any]] = {}
        self.exams: dict[str, dict[str, Any]] = {}
        self.sentences: list[dict[str, Any]] = []
        self._sentence_seen: set[str] = set()
        self.used_sources: set[str] = set()

        if self.vi_dict:
            self.used_sources.add("bunchaway-nhat-viet")

    def _lookup_vi(self, kanji: str, hiragana: str, katakana: str) -> str:
        for key in (kanji, katakana, hiragana):
            if key and key in self.vi_dict:
                return self.vi_dict[key]
        return ""

    def add_vocab(
        self,
        *,
        japanese: str,
        reading: str = "",
        vietnamese: str = "",
        english: str = "",
        jlpt_level: str = "",
        lesson: str = "",
        pos: str = "",
        romaji: str = "",
        examples: list[dict[str, str]] | None = None,
        source_id: str,
    ) -> None:
        jp = clean_japanese_term(japanese)
        rd = clean_japanese_term(reading)
        if not jp and not rd:
            return
        kanji, hiragana, katakana = split_kanji_kana(jp, rd)
        key = normalize_dedup_key(kanji or katakana or hiragana, hiragana or katakana)
        if not key:
            return

        if not romaji:
            romaji = kana_to_romaji(hiragana or katakana)
        if not vietnamese:
            vietnamese = self._lookup_vi(kanji, hiragana, katakana)

        self.used_sources.add(source_id)
        existing = self.vocab.get(key)
        if existing is None:
            self.vocab[key] = {
                "lesson": lesson,
                "jlpt_level": jlpt_level.upper() if jlpt_level else "",
                "kanji": kanji,
                "hiragana": hiragana,
                "katakana": katakana,
                "romaji": romaji,
                "vietnamese": vietnamese.strip(),
                "english": english.strip(),
                "pos": pos.strip(),
                "examples": list(examples or []),
                "sources": [source_id],
            }
            return

        # Merge & enrich without losing existing values
        if lesson and not existing["lesson"]:
            existing["lesson"] = lesson
        elif lesson and lesson.startswith("Minna") and not existing["lesson"].startswith("Minna"):
            existing["lesson"] = lesson
        existing["jlpt_level"] = _pick_higher_priority_level(existing["jlpt_level"], jlpt_level)
        if kanji and not existing["kanji"]:
            existing["kanji"] = kanji
        if hiragana and not existing["hiragana"]:
            existing["hiragana"] = hiragana
        if katakana and not existing["katakana"]:
            existing["katakana"] = katakana
        if romaji and not existing["romaji"]:
            existing["romaji"] = romaji
        if vietnamese and not existing["vietnamese"]:
            existing["vietnamese"] = vietnamese.strip()
        if english and not existing["english"]:
            existing["english"] = english.strip()
        if pos and not existing["pos"]:
            existing["pos"] = pos.strip()
        if examples:
            seen_ja = {ex.get("ja", "") for ex in existing["examples"]}
            for ex in examples:
                ja = ex.get("ja", "").strip()
                if ja and ja not in seen_ja:
                    existing["examples"].append(ex)
                    seen_ja.add(ja)
        if source_id not in existing["sources"]:
            existing["sources"].append(source_id)

    def add_grammar(
        self,
        *,
        pattern: str,
        meaning: str = "",
        vietnamese: str = "",
        english: str = "",
        formation: str = "",
        usage: str = "",
        jlpt_level: str = "",
        lesson: str = "",
        examples: list[dict[str, str]] | None = None,
        source_id: str,
    ) -> None:
        pat = clean_japanese_term(pattern)
        if not pat:
            return
        key = normalize_dedup_key(pat)
        if not key:
            return
        self.used_sources.add(source_id)

        merged_meaning = meaning.strip() or vietnamese.strip() or english.strip()
        existing = self.grammar.get(key)
        if existing is None:
            self.grammar[key] = {
                "pattern": pat,
                "jlpt_level": jlpt_level.upper() if jlpt_level else "",
                "lesson": lesson,
                "meaning": merged_meaning,
                "vietnamese": vietnamese.strip(),
                "english": english.strip(),
                "formation": formation.strip(),
                "usage": usage.strip(),
                "examples": list(examples or []),
                "sources": [source_id],
            }
            return

        existing["jlpt_level"] = _pick_higher_priority_level(existing["jlpt_level"], jlpt_level)
        if lesson and not existing["lesson"]:
            existing["lesson"] = lesson
        if vietnamese and not existing["vietnamese"]:
            existing["vietnamese"] = vietnamese.strip()
            existing["meaning"] = vietnamese.strip()
        if english and not existing["english"]:
            existing["english"] = english.strip()
        if formation and not existing["formation"]:
            existing["formation"] = formation.strip()
        if usage and len(usage) > len(existing["usage"]):
            existing["usage"] = usage.strip()
        if examples:
            seen_ja = {ex.get("ja", "") for ex in existing["examples"]}
            for ex in examples:
                ja = ex.get("ja", "").strip()
                if ja and ja not in seen_ja:
                    existing["examples"].append(ex)
                    seen_ja.add(ja)
        if source_id not in existing["sources"]:
            existing["sources"].append(source_id)

    def add_kanji(
        self,
        *,
        character: str,
        onyomi: list[str] | None = None,
        kunyomi: list[str] | None = None,
        han_viet: str = "",
        meaning: str = "",
        english: str = "",
        strokes: int | None = None,
        radical: str = "",
        jlpt_level: str = "",
        lesson: str = "",
        examples: list[dict[str, str]] | None = None,
        source_id: str,
    ) -> None:
        ch = (character or "").strip()
        if not ch or len(ch) > 2:
            return
        self.used_sources.add(source_id)
        existing = self.kanji.get(ch)
        if existing is None:
            self.kanji[ch] = {
                "character": ch,
                "jlpt_level": jlpt_level.upper() if jlpt_level else "",
                "lesson": lesson,
                "onyomi": list(onyomi or []),
                "kunyomi": list(kunyomi or []),
                "han_viet": han_viet.strip(),
                "meaning": (meaning or han_viet or english).strip(),
                "english": english.strip(),
                "strokes": strokes,
                "radical": radical.strip(),
                "examples": list(examples or []),
                "sources": [source_id],
            }
            return

        existing["jlpt_level"] = _pick_higher_priority_level(existing["jlpt_level"], jlpt_level)
        if lesson and not existing["lesson"]:
            existing["lesson"] = lesson
        if onyomi and not existing["onyomi"]:
            existing["onyomi"] = list(onyomi)
        if kunyomi and not existing["kunyomi"]:
            existing["kunyomi"] = list(kunyomi)
        if han_viet and not existing["han_viet"]:
            existing["han_viet"] = han_viet.strip()
        if meaning and not existing["meaning"]:
            existing["meaning"] = meaning.strip()
        if english and not existing["english"]:
            existing["english"] = english.strip()
        if strokes and not existing["strokes"]:
            existing["strokes"] = strokes
        if radical and not existing["radical"]:
            existing["radical"] = radical.strip()
        if examples and not existing["examples"]:
            existing["examples"] = list(examples)
        if source_id not in existing["sources"]:
            existing["sources"].append(source_id)

    def add_sentence(
        self,
        *,
        ja: str,
        en: str = "",
        vi: str = "",
        romaji: str = "",
        keyword: str = "",
        jlpt_level: str = "",
        source_id: str,
    ) -> None:
        ja_clean = (ja or "").strip()
        if not ja_clean or ja_clean in self._sentence_seen:
            return
        self._sentence_seen.add(ja_clean)
        self.used_sources.add(source_id)
        self.sentences.append(
            {
                "ja": ja_clean,
                "en": (en or "").strip(),
                "vi": (vi or "").strip(),
                "romaji": (romaji or "").strip(),
                "keyword": (keyword or "").strip(),
                "jlpt_level": jlpt_level.upper() if jlpt_level else "",
                "source_id": source_id,
            }
        )

    # ---- Source Loaders ----

    def load_jlpt_vocabulary(self) -> None:
        base = SOURCES_DIR / "jlpt-vocabulary" / "data"
        vocab_json = base / "vocab" / "results" / "JLPT_vocab_ALL.json"
        if vocab_json.is_file():
            data = json.loads(vocab_json.read_text(encoding="utf-8"))
            for word, entries in data.items():
                if not isinstance(entries, list):
                    continue
                for entry in entries:
                    lvl = entry.get("level")
                    self.add_vocab(
                        japanese=word,
                        reading=entry.get("reading", ""),
                        jlpt_level=f"N{lvl}" if lvl else "",
                        source_id="jlpt-vocabulary",
                    )

        kanji_json = base / "kanji" / "results" / "JLPT_kanji_ALL.json"
        if kanji_json.is_file():
            data = json.loads(kanji_json.read_text(encoding="utf-8"))
            for ch, lvl in data.items():
                self.add_kanji(
                    character=ch,
                    jlpt_level=f"N{lvl}" if lvl else "",
                    source_id="jlpt-vocabulary",
                )

    def load_yomitan_jlpt(self) -> None:
        base = SOURCES_DIR / "yomitan-jlpt" / "original_data"
        if not base.is_dir():
            return
        for lvl in (5, 4, 3, 2, 1):
            csv_file = base / f"n{lvl}.csv"
            if not csv_file.is_file():
                continue
            with csv_file.open("r", encoding="utf-8", errors="replace", newline="") as f:
                for row in csv.DictReader(f):
                    kanji = (row.get("kanji") or "").strip()
                    kana = (row.get("kana") or "").strip()
                    defn = (row.get("waller_definition") or "").strip()
                    self.add_vocab(
                        japanese=kanji or kana,
                        reading=kana,
                        english=defn,
                        jlpt_level=f"N{lvl}",
                        source_id="yomitan-jlpt",
                    )

    def load_openjlpt(self) -> None:
        base = SOURCES_DIR / "openjlpt" / "data" / "json"
        if not base.is_dir():
            return
        for lvl in ("n5", "n4", "n3", "n2", "n1"):
            lvl_u = lvl.upper()
            v_file = base / "vocab" / f"{lvl}.json"
            if v_file.is_file():
                for row in json.loads(v_file.read_text(encoding="utf-8")):
                    examples = [
                        {"ja": ex.get("ja", ""), "en": ex.get("en", ""), "vi": ""}
                        for ex in row.get("examples", [])
                        if ex.get("ja")
                    ]
                    self.add_vocab(
                        japanese=row.get("word", ""),
                        reading=row.get("reading", ""),
                        english="; ".join(row.get("meanings", [])[:4]),
                        jlpt_level=lvl_u,
                        pos=", ".join(row.get("pos", [])),
                        examples=examples,
                        source_id="openjlpt",
                    )

            k_file = base / "kanji" / f"{lvl}.json"
            if k_file.is_file():
                for row in json.loads(k_file.read_text(encoding="utf-8")):
                    self.add_kanji(
                        character=row.get("character", ""),
                        onyomi=row.get("onyomi", []),
                        kunyomi=row.get("kunyomi", []),
                        han_viet=row.get("han_viet", ""),
                        meaning="; ".join(row.get("meanings", [])[:4]),
                        english="; ".join(row.get("meanings", [])[:4]),
                        strokes=row.get("strokes"),
                        radical=row.get("radical", ""),
                        jlpt_level=lvl_u,
                        source_id="openjlpt",
                    )

            g_file = base / "grammar" / f"{lvl}.json"
            if g_file.is_file():
                for row in json.loads(g_file.read_text(encoding="utf-8")):
                    examples = [
                        {"ja": ex.get("ja", ""), "en": ex.get("en", ""), "vi": ""}
                        for ex in row.get("examples", [])
                        if ex.get("ja")
                    ]
                    self.add_grammar(
                        pattern=row.get("pattern", ""),
                        english=row.get("meaning", ""),
                        formation=row.get("formation", ""),
                        usage=row.get("notes", ""),
                        jlpt_level=lvl_u,
                        examples=examples,
                        source_id="openjlpt",
                    )

    def load_hanabira(self) -> None:
        base = SOURCES_DIR / "hanabira-content"
        g_dir = base / "grammar_json"
        if g_dir.is_dir():
            for path in sorted(g_dir.glob("grammar_ja_*.json")):
                m = re.search(r"N[1-5]", path.name)
                lvl = m.group(0) if m else ""
                for row in json.loads(path.read_text(encoding="utf-8")):
                    examples = [
                        {
                            "ja": ex.get("jp", ""),
                            "romaji": ex.get("romaji", ""),
                            "en": ex.get("en", ""),
                            "vi": "",
                        }
                        for ex in row.get("examples", [])
                        if ex.get("jp")
                    ]
                    self.add_grammar(
                        pattern=row.get("title", ""),
                        english=row.get("short_explanation", ""),
                        formation=row.get("formation", ""),
                        usage=row.get("long_explanation", ""),
                        jlpt_level=lvl,
                        examples=examples,
                        source_id="hanabira-content",
                    )

        s_dir = base / "sentences_json_japanese"
        if s_dir.is_dir():
            for path in sorted(s_dir.glob("*.json")):
                m = re.search(r"N[1-5]", path.name)
                lvl = m.group(0) if m else ""
                for row in json.loads(path.read_text(encoding="utf-8")):
                    self.add_sentence(
                        ja=row.get("sentence_original", ""),
                        en=row.get("sentence_english", ""),
                        romaji=row.get("sentence_romaji", ""),
                        keyword=(row.get("key") or "").rstrip("_"),
                        jlpt_level=lvl,
                        source_id="hanabira-content",
                    )

    def load_smart_quiz(self) -> None:
        base = SOURCES_DIR / "smart-quiz-data" / "svelte-app" / "src" / "lib" / "data"
        if not base.is_dir():
            return

        # 1. Minna no Nihongo Lessons 1-25 (N5)
        minna_dir = base / "minna" / "lessons"
        if minna_dir.is_dir():
            for path in sorted(minna_dir.glob("lesson-*.ts")):
                try:
                    exports = parse_ts_exports(path)
                except Exception:
                    continue
                for obj in exports:
                    if not isinstance(obj, dict):
                        continue
                    num = obj.get("lessonNumber")
                    lesson_label = f"Minna {int(num):02d}" if num else path.stem
                    for v in obj.get("vocabulary", []):
                        ex_text = v.get("example", "")
                        examples = [{"ja": ex_text, "en": "", "vi": ""}] if ex_text else []
                        self.add_vocab(
                            japanese=v.get("japanese", ""),
                            reading=v.get("kana", ""),
                            vietnamese=v.get("vietnamese", ""),
                            english=v.get("english", ""),
                            jlpt_level="N5",
                            lesson=lesson_label,
                            pos=v.get("type", ""),
                            examples=examples,
                            source_id="smart-quiz-data",
                        )
                    for g in obj.get("grammar", []):
                        examples = [
                            {
                                "ja": ex.get("japanese", ""),
                                "vi": ex.get("vietnamese", ""),
                                "en": ex.get("english", ""),
                            }
                            for ex in g.get("examples", [])
                            if ex.get("japanese")
                        ]
                        self.add_grammar(
                            pattern=g.get("pattern", ""),
                            vietnamese=g.get("vietnamese", ""),
                            english=g.get("english", ""),
                            usage=g.get("explanation", ""),
                            jlpt_level="N5",
                            lesson=lesson_label,
                            examples=examples,
                            source_id="smart-quiz-data",
                        )

        # 2. Course Lessons N4-N1
        for lvl in ("n4", "n3", "n2", "n1"):
            l_dir = base / "courses" / lvl / "lessons"
            if not l_dir.is_dir():
                continue
            for path in sorted(l_dir.glob("lesson-*.ts")):
                try:
                    exports = parse_ts_exports(path)
                except Exception:
                    continue
                for obj in exports:
                    if not isinstance(obj, dict):
                        continue
                    num = obj.get("lessonNumber")
                    lesson_label = f"{lvl.upper()}-{int(num):02d}" if num else f"{lvl.upper()}-{path.stem}"
                    for v in obj.get("vocabulary", []):
                        ex_text = v.get("example", "")
                        examples = [{"ja": ex_text, "en": "", "vi": ""}] if ex_text else []
                        self.add_vocab(
                            japanese=v.get("japanese", ""),
                            reading=v.get("kana", ""),
                            vietnamese=v.get("vietnamese", ""),
                            english=v.get("english", ""),
                            jlpt_level=lvl.upper(),
                            lesson=lesson_label,
                            pos=v.get("type", ""),
                            examples=examples,
                            source_id="smart-quiz-data",
                        )
                    for g in obj.get("grammar", []):
                        examples = [
                            {
                                "ja": ex.get("japanese", ""),
                                "vi": ex.get("vietnamese", ""),
                                "en": ex.get("english", ""),
                            }
                            for ex in g.get("examples", [])
                            if ex.get("japanese")
                        ]
                        self.add_grammar(
                            pattern=g.get("pattern", ""),
                            vietnamese=g.get("vietnamese", ""),
                            english=g.get("english", ""),
                            usage=g.get("explanation", ""),
                            jlpt_level=lvl.upper(),
                            lesson=lesson_label,
                            examples=examples,
                            source_id="smart-quiz-data",
                        )

        # 3. Kanji lessons & N3-N1 Kanji
        kanji_dir = base / "kanji"
        if kanji_dir.is_dir():
            for path in sorted(kanji_dir.rglob("*.ts")):
                if path.name in ("index.ts", "radicals.ts"):
                    continue
                try:
                    exports = parse_ts_exports(path)
                except Exception:
                    continue
                for obj in exports:
                    if isinstance(obj, dict) and "kanji" in obj:
                        num = obj.get("lessonNumber")
                        lesson_label = f"Minna {int(num):02d}" if num else ""
                        items = obj.get("kanji", [])
                    elif isinstance(obj, list):
                        lesson_label = ""
                        items = obj
                    else:
                        continue
                    for k in items:
                        if not isinstance(k, dict) or not k.get("character"):
                            continue
                        jlpt = k.get("jlpt")
                        self.add_kanji(
                            character=k["character"],
                            onyomi=k.get("onyomi", []),
                            kunyomi=k.get("kunyomi", []),
                            han_viet=k.get("vietnamese", "") if len(str(k.get("vietnamese", ""))) <= 30 else "",
                            meaning=k.get("vietnamese", ""),
                            english=k.get("english", ""),
                            strokes=k.get("strokeCount"),
                            jlpt_level=f"N{jlpt}" if jlpt else "",
                            lesson=lesson_label,
                            examples=k.get("examples", []),
                            source_id="smart-quiz-data",
                        )

        # 4. Exams & Questions
        papers_path = base / "exams" / "papers.ts"
        if papers_path.is_file():
            try:
                exports = parse_ts_exports(papers_path)
            except Exception:
                exports = []
            for arr in exports:
                if not isinstance(arr, list):
                    continue
                for paper in arr:
                    if not isinstance(paper, dict) or not paper.get("id"):
                        continue
                    self.used_sources.add("smart-quiz-data")
                    exam_id = str(paper["id"])
                    level = str(paper.get("level", "")).upper()
                    q_ids: list[str] = []
                    audio_files: list[str] = []
                    for sec in paper.get("sections", []):
                        sec_type = sec.get("type", "general")
                        for q in sec.get("questions", []):
                            qid = str(q.get("id") or f"{exam_id}-{len(q_ids) + 1}")
                            opts = q.get("options", [])
                            ans_idx = q.get("answerIndex")
                            ans_text = opts[ans_idx] if isinstance(ans_idx, int) and 0 <= ans_idx < len(opts) else ""
                            if q.get("audioUrl"):
                                audio_files.append(q["audioUrl"])
                            self.questions[qid] = {
                                "id": qid,
                                "exam_id": exam_id,
                                "section": sec_type,
                                "prompt": q.get("prompt", ""),
                                "question_type": "multiple_choice",
                                "choices": opts,
                                "answer_index": ans_idx,
                                "answer": ans_text,
                                "explanation": q.get("explanation", ""),
                                "difficulty": level,
                                "sources": ["smart-quiz-data"],
                            }
                            q_ids.append(qid)

                    self.exams[exam_id] = {
                        "id": exam_id,
                        "title": paper.get("title", exam_id),
                        "level": level,
                        "duration_minutes": paper.get("durationMinutes", 30),
                        "question_ids": q_ids,
                        "audio_files": sorted(set(audio_files)),
                        "sources": ["smart-quiz-data"],
                    }

    def load_minna_no_ds(self) -> None:
        base = SOURCES_DIR / "minna-no-ds"
        if not base.is_dir():
            return
        for yml in sorted(base.rglob("*.yml")) + sorted(base.rglob("*.yaml")):
            try:
                data = yaml.safe_load(yml.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            entries = data if isinstance(data, list) else data.get("vocabulary", []) if isinstance(data, dict) else []
            for item in entries:
                if not isinstance(item, dict):
                    continue
                lesson = item.get("lesson")
                lesson_label = f"Minna {int(lesson):02d}" if isinstance(lesson, int) else str(lesson or "")
                lvl = "N5" if isinstance(lesson, int) and lesson <= 25 else "N4" if isinstance(lesson, int) else ""
                self.add_vocab(
                    japanese=item.get("kanji") or item.get("kana") or "",
                    reading=item.get("kana", ""),
                    romaji=item.get("romaji", ""),
                    english=item.get("en", "") or item.get("english", ""),
                    jlpt_level=lvl,
                    lesson=lesson_label,
                    source_id="minna-no-ds",
                )

    def load_scraped_html(self) -> None:
        if not SCRAPED_DIR.is_dir():
            return
        for json_file in sorted(SCRAPED_DIR.glob("*.json")):
            try:
                payload = json.loads(json_file.read_text(encoding="utf-8"))
            except Exception:
                continue
            source_id = payload.get("source_id", json_file.stem)
            for v in payload.get("vocabulary", []):
                num = v.get("lesson")
                lesson_label = f"Minna {int(num):02d}" if isinstance(num, int) else str(num or "")
                self.add_vocab(
                    japanese=v.get("kanji") or v.get("kana") or "",
                    reading=v.get("kana", ""),
                    romaji=v.get("romaji", ""),
                    vietnamese=v.get("vietnamese", ""),
                    jlpt_level=v.get("jlpt_level", ""),
                    lesson=lesson_label,
                    source_id=source_id,
                )
            for g in payload.get("grammar", []):
                num = g.get("lesson")
                lesson_label = f"Minna {int(num):02d}" if isinstance(num, int) else str(num or "")
                self.add_grammar(
                    pattern=g.get("pattern", ""),
                    usage=g.get("usage", ""),
                    jlpt_level=g.get("jlpt_level", ""),
                    lesson=lesson_label,
                    source_id=source_id,
                )

    def export_tatoeba_jsonl(self, out_dir: Path) -> int:
        tsv = SOURCES_DIR / "tatoeba-japanese" / "jpn_sentences_detailed.tsv"
        if not tsv.is_file():
            return 0
        self.used_sources.add("tatoeba-japanese")
        out_path = out_dir / "tatoeba_sentences.jsonl"
        count = 0
        with tsv.open("r", encoding="utf-8", errors="replace") as fin, out_path.open(
            "w", encoding="utf-8", newline="\n"
        ) as fout:
            for line in fin:
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 3:
                    continue
                rec = {
                    "tatoeba_id": parts[0],
                    "ja": parts[2],
                    "author": parts[3] if len(parts) > 3 and parts[3] != "\\N" else "",
                    "url": f"https://tatoeba.org/en/sentences/show/{parts[0]}",
                    "license": "CC BY 2.0 FR",
                    "source_id": "tatoeba-japanese",
                }
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count += 1
        return count

    def run(self, out_dir: Path = NORMALIZED_DIR) -> dict:
        out_dir.mkdir(parents=True, exist_ok=True)

        # Load in priority order: structured Vietnamese/Minna first, then JLPT reference datasets
        self.load_smart_quiz()
        self.load_openjlpt()
        self.load_hanabira()
        self.load_yomitan_jlpt()
        self.load_jlpt_vocabulary()
        self.load_minna_no_ds()
        self.load_scraped_html()

        # Sort outputs cleanly by JLPT level (N5 -> N1 -> unclassified), then lesson/text
        def level_sort(lvl: str) -> int:
            return {"N5": 1, "N4": 2, "N3": 3, "N2": 4, "N1": 5}.get(lvl, 9)

        vocab_list = sorted(
            self.vocab.values(),
            key=lambda x: (level_sort(x["jlpt_level"]), x["lesson"] or "ZZZ", x["hiragana"] or x["kanji"]),
        )
        grammar_list = sorted(
            self.grammar.values(),
            key=lambda x: (level_sort(x["jlpt_level"]), x["lesson"] or "ZZZ", x["pattern"]),
        )
        kanji_list = sorted(
            self.kanji.values(),
            key=lambda x: (level_sort(x["jlpt_level"]), x["strokes"] or 99, x["character"]),
        )
        question_list = list(self.questions.values())
        exam_list = sorted(self.exams.values(), key=lambda x: (level_sort(x["level"]), x["id"]))

        sources_list = [
            {
                "id": meta.id,
                "name": meta.name,
                "url": meta.url,
                "license": meta.license,
                "category": meta.category,
                "used_in_build": meta.id in self.used_sources,
                "notes": meta.notes,
            }
            for meta in SOURCE_REGISTRY.values()
        ]

        tatoeba_count = self.export_tatoeba_jsonl(out_dir)

        (out_dir / "vocabulary.json").write_text(json.dumps(vocab_list, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "grammar.json").write_text(json.dumps(grammar_list, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "kanji.json").write_text(json.dumps(kanji_list, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "questions.json").write_text(json.dumps(question_list, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "exams.json").write_text(json.dumps(exam_list, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "sentences.json").write_text(json.dumps(self.sentences, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / "sources.json").write_text(json.dumps(sources_list, ensure_ascii=False, indent=2), encoding="utf-8")

        summary = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "output_dir": str(out_dir),
            "counts": {
                "vocabulary": len(vocab_list),
                "vocabulary_with_vietnamese": sum(1 for v in vocab_list if v["vietnamese"]),
                "vocabulary_with_lesson": sum(1 for v in vocab_list if v["lesson"]),
                "grammar": len(grammar_list),
                "grammar_with_vietnamese": sum(1 for g in grammar_list if g["vietnamese"]),
                "kanji": len(kanji_list),
                "questions": len(question_list),
                "exams": len(exam_list),
                "curated_sentences": len(self.sentences),
                "tatoeba_sentences": tatoeba_count,
                "dictionary_vi_entries_loaded": len(self.vi_dict),
            },
            "vocabulary_by_level": dict(Counter(v["jlpt_level"] or "UNCLASSIFIED" for v in vocab_list)),
            "grammar_by_level": dict(Counter(g["jlpt_level"] or "UNCLASSIFIED" for g in grammar_list)),
            "kanji_by_level": dict(Counter(k["jlpt_level"] or "UNCLASSIFIED" for k in kanji_list)),
            "sources_used": sorted(self.used_sources),
        }
        (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return summary
