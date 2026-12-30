"""Polite, rate-limited HTML scrapers for Minna no Nihongo & JLPT resource websites.

NOTE: These scrapers are opt-in (`--scrape-html`). Respect robots.txt, rate limits,
and copyright/reuse terms of each website before republishing any scraped content.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin

from lxml import html as lxml_html

from .config import PoliteHttpClient, SCRAPED_DIR, SOURCE_REGISTRY

_LESSON_NUM_RE = re.compile(r"(?:bai|bài|lesson)[\s\-_]*0*(\d{1,2})\b", re.IGNORECASE)
_SPACE_RE = re.compile(r"\s+")


def _clean(text: str) -> str:
    return _SPACE_RE.sub(" ", (text or "")).strip()


def _extract_lesson_number(text: str) -> int | None:
    m = _LESSON_NUM_RE.search(text or "")
    if not m:
        return None
    num = int(m.group(1))
    return num if 1 <= num <= 50 else None


def _save_scraped(source_id: str, payload: dict) -> Path:
    SCRAPED_DIR.mkdir(parents=True, exist_ok=True)
    meta = SOURCE_REGISTRY[source_id]
    envelope = {
        "source_id": source_id,
        "source_name": meta.name,
        "source_url": meta.url,
        "license": meta.license,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        **payload,
    }
    out_path = SCRAPED_DIR / f"{source_id}.json"
    out_path.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def _parse_vocab_tables(doc: lxml_html.HtmlElement, lesson: int, page_url: str) -> list[dict]:
    """Generic parser for Minna no Nihongo vocabulary HTML tables (Kana / Kanji / Han-Viet / Meaning)."""
    rows_out: list[dict] = []
    for table in doc.xpath("//table"):
        trs = table.xpath(".//tr")
        if len(trs) < 2:
            continue
        headers = [_clean(c.text_content()).lower() for c in trs[0].xpath("./th|./td")]
        # Detect column indices heuristically
        idx_kana = idx_kanji = idx_meaning = idx_hv = idx_romaji = None
        for idx, h in enumerate(headers):
            if any(k in h for k in ("từ vựng", "hiragana", "katakana", "kana", "tiếng nhật")):
                if idx_kana is None:
                    idx_kana = idx
            elif any(k in h for k in ("kanji", "hán tự", "chữ hán")):
                idx_kanji = idx
            elif any(k in h for k in ("âm hán", "hán việt")):
                idx_hv = idx
            elif "romaji" in h:
                idx_romaji = idx
            elif any(k in h for k in ("nghĩa", "tiếng việt", "meaning")):
                idx_meaning = idx

        start_row = 1 if any(x is not None for x in (idx_kana, idx_kanji, idx_meaning)) else 0
        for tr in trs[start_row:]:
            cells = [_clean(c.text_content()) for c in tr.xpath("./td|./th")]
            if len(cells) < 2:
                continue
            # Fallback column mapping when header labels vary
            if idx_meaning is not None and idx_meaning < len(cells):
                kana = cells[idx_kana] if (idx_kana is not None and idx_kana < len(cells)) else cells[0]
                kanji = cells[idx_kanji] if (idx_kanji is not None and idx_kanji < len(cells)) else ""
                meaning = cells[idx_meaning]
                han_viet = cells[idx_hv] if (idx_hv is not None and idx_hv < len(cells)) else ""
                romaji = cells[idx_romaji] if (idx_romaji is not None and idx_romaji < len(cells)) else ""
            else:
                # Common 3-4 column layout: [Kana, Kanji, (HanViet), Meaning]
                kana = cells[0]
                kanji = cells[1] if len(cells) >= 3 else ""
                han_viet = cells[2] if len(cells) >= 4 else ""
                meaning = cells[-1]
                romaji = ""

            if not (kana or kanji) or not meaning:
                continue
            if meaning.lower() in ("nghĩa", "tiếng việt", "meaning"):
                continue

            audio_links = tr.xpath(".//audio/@src | .//source/@src | .//a[contains(@href,'.mp3')]/@href")
            rows_out.append(
                {
                    "lesson": lesson,
                    "jlpt_level": "N5" if lesson <= 25 else "N4",
                    "kanji": kanji,
                    "kana": kana,
                    "romaji": romaji,
                    "han_viet": han_viet,
                    "vietnamese": meaning,
                    "audio_url": urljoin(page_url, audio_links[0]) if audio_links else "",
                    "page_url": page_url,
                }
            )
    return rows_out


def scrape_vnjpclub(
    lessons: Iterable[int] = range(1, 51),
    *,
    include_exercises: bool = True,
    delay: float = 1.5,
) -> dict:
    """Scrape Minna no Nihongo vocabulary (lessons 1-50) and exercises from vnjpclub.com."""
    index_url = "https://www.vnjpclub.com/tu-vung-minna-no-nihongo/"
    lesson_set = set(lessons)
    vocab_items: list[dict] = []
    exercise_items: list[dict] = []
    errors: list[str] = []

    with PoliteHttpClient(delay=delay) as http:
        lesson_urls: dict[int, str] = {}
        try:
            index_doc = lxml_html.fromstring(http.get_text(index_url))
            for a in index_doc.xpath("//a[@href]"):
                href = urljoin(index_url, a.get("href", ""))
                text = _clean(a.text_content())
                num = _extract_lesson_number(href) or _extract_lesson_number(text)
                if num and num in lesson_set and "vnjpclub.com" in href and "tu-vung" in href.lower():
                    lesson_urls.setdefault(num, href)
        except Exception as exc:
            errors.append(f"index: {exc}")

        # Fallback standard URL pattern for any missing lessons
        for n in sorted(lesson_set):
            lesson_urls.setdefault(n, f"https://www.vnjpclub.com/minna-no-nihongo/bai-{n}-tu-vung.html")

        for n in sorted(lesson_urls):
            url = lesson_urls[n]
            try:
                doc = lxml_html.fromstring(http.get_text(url))
                vocab_items.extend(_parse_vocab_tables(doc, n, url))
            except Exception as exc:
                errors.append(f"vocab lesson {n} ({url}): {exc}")

            if include_exercises:
                ex_url = f"https://www.vnjpclub.com/minna-no-nihongo/bai-{n}-bai-tap.html"
                try:
                    ex_doc = lxml_html.fromstring(http.get_text(ex_url))
                    # Extract exercise blocks (paragraphs / list items / tables inside main content)
                    blocks = ex_doc.xpath("//article//p | //div[contains(@class,'content')]//p | //div[contains(@class,'bai-tap')]//p")
                    texts = [_clean(b.text_content()) for b in blocks if _clean(b.text_content())]
                    if texts:
                        exercise_items.append(
                            {
                                "lesson": n,
                                "jlpt_level": "N5" if n <= 25 else "N4",
                                "page_url": ex_url,
                                "lines": texts,
                            }
                        )
                except Exception as exc:
                    errors.append(f"exercise lesson {n} ({ex_url}): {exc}")

    out_path = _save_scraped(
        "vnjpclub",
        {"vocabulary": vocab_items, "exercises": exercise_items, "errors": errors},
    )
    return {
        "source_id": "vnjpclub",
        "vocabulary": len(vocab_items),
        "exercises": len(exercise_items),
        "errors": len(errors),
        "output": str(out_path),
    }


def scrape_tuhoconline(lessons: Iterable[int] = range(1, 51), *, delay: float = 1.5) -> dict:
    """Scrape Minna no Nihongo 50 lessons vocabulary from tuhoconline.net."""
    index_url = "https://tuhoconline.net/tong-hop-tu-vung-minna-no-nihongo.html"
    lesson_set = set(lessons)
    vocab_items: list[dict] = []
    errors: list[str] = []

    with PoliteHttpClient(delay=delay) as http:
        lesson_urls: dict[int, str] = {}
        try:
            index_doc = lxml_html.fromstring(http.get_text(index_url))
            for a in index_doc.xpath("//a[@href]"):
                href = urljoin(index_url, a.get("href", ""))
                text = _clean(a.text_content())
                num = _extract_lesson_number(href) or _extract_lesson_number(text)
                if num and num in lesson_set and "tuhoconline.net" in href and "tu-vung" in href.lower():
                    lesson_urls.setdefault(num, href)
        except Exception as exc:
            errors.append(f"index: {exc}")

        for n in sorted(lesson_urls):
            url = lesson_urls[n]
            try:
                doc = lxml_html.fromstring(http.get_text(url))
                vocab_items.extend(_parse_vocab_tables(doc, n, url))
            except Exception as exc:
                errors.append(f"lesson {n} ({url}): {exc}")

    out_path = _save_scraped("tuhoconline", {"vocabulary": vocab_items, "errors": errors})
    return {
        "source_id": "tuhoconline",
        "vocabulary": len(vocab_items),
        "errors": len(errors),
        "output": str(out_path),
    }


def scrape_vvs(lessons: Iterable[int] = range(1, 51), *, delay: float = 1.5) -> dict:
    """Scrape Minna no Nihongo 50 lessons vocabulary & grammar from vvs.edu.vn."""
    index_url = "https://vvs.edu.vn/gioi-thieu-50-bai-tu-vung-tieng-nhat-minna-no-nihongo-giai-thich-ngu-phap-2/"
    lesson_set = set(lessons)
    vocab_items: list[dict] = []
    grammar_items: list[dict] = []
    errors: list[str] = []

    with PoliteHttpClient(delay=delay) as http:
        lesson_urls: dict[int, str] = {}
        try:
            index_doc = lxml_html.fromstring(http.get_text(index_url))
            for a in index_doc.xpath("//a[@href]"):
                href = urljoin(index_url, a.get("href", ""))
                text = _clean(a.text_content())
                num = _extract_lesson_number(href) or _extract_lesson_number(text)
                if num and num in lesson_set and "vvs.edu.vn" in href:
                    lesson_urls.setdefault(num, href)
        except Exception as exc:
            errors.append(f"index: {exc}")

        for n in sorted(lesson_urls):
            url = lesson_urls[n]
            try:
                doc = lxml_html.fromstring(http.get_text(url))
                vocab_items.extend(_parse_vocab_tables(doc, n, url))
                # Extract grammar headings + following explanation paragraphs
                for h in doc.xpath("//h2|//h3"):
                    title = _clean(h.text_content())
                    if any(k in title.lower() for k in ("ngữ pháp", "mẫu câu", "cấu trúc", "～", "~")):
                        sibs = h.xpath("following-sibling::p[position()<=3]")
                        usage = "\n".join(_clean(p.text_content()) for p in sibs if _clean(p.text_content()))
                        if usage:
                            grammar_items.append(
                                {
                                    "lesson": n,
                                    "jlpt_level": "N5" if n <= 25 else "N4",
                                    "pattern": title,
                                    "usage": usage,
                                    "page_url": url,
                                }
                            )
            except Exception as exc:
                errors.append(f"lesson {n} ({url}): {exc}")

    out_path = _save_scraped(
        "vvs",
        {"vocabulary": vocab_items, "grammar": grammar_items, "errors": errors},
    )
    return {
        "source_id": "vvs",
        "vocabulary": len(vocab_items),
        "grammar": len(grammar_items),
        "errors": len(errors),
        "output": str(out_path),
    }


def scrape_hanabira_resources(*, delay: float = 1.5) -> dict:
    """Scrape resource catalog links (PDF, CSV, Anki, Mock Tests) from hanabira.org/resources."""
    url = "https://hanabira.org/resources"
    resources: list[dict] = []
    errors: list[str] = []

    with PoliteHttpClient(delay=delay) as http:
        try:
            doc = lxml_html.fromstring(http.get_text(url))
            seen: set[str] = set()
            for a in doc.xpath("//a[@href]"):
                href = urljoin(url, a.get("href", ""))
                if href in seen:
                    continue
                lower = href.lower()
                if any(ext in lower for ext in (".pdf", ".csv", ".apkg", ".json", ".zip", "github.com", "mock", "jlpt")):
                    seen.add(href)
                    resources.append({"title": _clean(a.text_content()) or Path(href).name, "url": href})
        except Exception as exc:
            errors.append(str(exc))

    out_path = _save_scraped("hanabira-resources", {"resources": resources, "errors": errors})
    return {"source_id": "hanabira-resources", "resources": len(resources), "errors": len(errors), "output": str(out_path)}


def scrape_jlpt_official(*, delay: float = 1.5) -> dict:
    """Scrape official JLPT sample workbook PDF and MP3 links from jlpt.jp."""
    url = "https://www.jlpt.jp/e/samples/sampleindex.html"
    files: list[dict] = []
    errors: list[str] = []

    with PoliteHttpClient(delay=delay) as http:
        try:
            doc = lxml_html.fromstring(http.get_text(url))
            seen: set[str] = set()
            for a in doc.xpath("//a[@href]"):
                href = urljoin(url, a.get("href", ""))
                if href in seen:
                    continue
                lower = href.lower()
                if any(ext in lower for ext in (".pdf", ".mp3", ".zip", "sample")):
                    seen.add(href)
                    level_match = re.search(r"\b(n[1-5])\b", href + " " + _clean(a.text_content()), re.IGNORECASE)
                    files.append(
                        {
                            "title": _clean(a.text_content()) or Path(href).name,
                            "level": level_match.group(1).upper() if level_match else "",
                            "kind": "audio" if ".mp3" in lower else "pdf" if ".pdf" in lower else "page",
                            "url": href,
                        }
                    )
        except Exception as exc:
            errors.append(str(exc))

    out_path = _save_scraped("jlpt-official", {"files": files, "errors": errors})
    return {"source_id": "jlpt-official", "files": len(files), "errors": len(errors), "output": str(out_path)}
