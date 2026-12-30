"""Configuration, source registry, and polite HTTP client for LinguaForge scraper."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

ROOT = Path(__file__).resolve().parents[2]
SOURCES_DIR = ROOT / "data" / "sources"
SCRAPED_DIR = ROOT / "data" / "scraped"
HTTP_CACHE_DIR = SCRAPED_DIR / "_http_cache"
NORMALIZED_DIR = ROOT / "data" / "normalized"

USER_AGENT = "LinguaForgeBot/1.0 (+local educational Japanese study pipeline)"
DEFAULT_DELAY_SECONDS = 1.5


@dataclass(frozen=True)
class SourceMeta:
    id: str
    name: str
    url: str
    license: str
    category: str  # open_repo | open_corpus | html_site | unverified_repo
    content_types: tuple[str, ...]
    notes: str = ""


SOURCE_REGISTRY: dict[str, SourceMeta] = {
    "jlpt-vocabulary": SourceMeta(
        id="jlpt-vocabulary",
        name="JLPT Vocabulary (Bluskyo)",
        url="https://github.com/Bluskyo/JLPT_Vocabulary",
        license="Data: CC BY (Jonathan Waller); Software: MIT",
        category="open_repo",
        content_types=("vocabulary", "kanji"),
        notes="JLPT N5-N1 vocabulary and kanji levels.",
    ),
    "hanabira-content": SourceMeta(
        id="hanabira-content",
        name="Hanabira Japanese Content",
        url="https://github.com/tristcoil/hanabira.org-japanese-content",
        license="CC BY 4.0 (attribution: hanabira.org)",
        category="open_repo",
        content_types=("grammar", "sentences"),
        notes="N5-N1 Japanese grammar explanations and example sentences.",
    ),
    "yomitan-jlpt": SourceMeta(
        id="yomitan-jlpt",
        name="Yomitan JLPT Vocabulary",
        url="https://github.com/stephenmk/yomitan-jlpt-vocab",
        license="CC BY-SA 4.0",
        category="open_repo",
        content_types=("vocabulary",),
        notes="JLPT level classifications with JMdict sequence IDs and English definitions.",
    ),
    "bunchaway-nhat-viet": SourceMeta(
        id="bunchaway-nhat-viet",
        name="Từ điển Nhật - Việt (bunchaway)",
        url="https://github.com/bunchaway/tu-dien-nhat-viet",
        license="CC BY-SA 4.0 (declared in README)",
        category="open_repo",
        content_types=("dictionary",),
        notes="Japanese-Vietnamese dictionary CSV (no header row).",
    ),
    "smart-quiz-data": SourceMeta(
        id="smart-quiz-data",
        name="2026 Smart Quiz",
        url="https://github.com/VictorAurelius/2026-Smart-Quiz",
        license="MIT (third-party rights retained)",
        category="open_repo",
        content_types=("vocabulary", "grammar", "kanji", "questions", "exams"),
        notes="Minna 1-25, N4-N1 lessons, Kanji with Han-Viet, mock exam papers.",
    ),
    "tatoeba-japanese": SourceMeta(
        id="tatoeba-japanese",
        name="Tatoeba Japanese Sentences",
        url="https://tatoeba.org/vi/downloads",
        license="CC BY 2.0 FR / CC0",
        category="open_corpus",
        content_types=("sentences",),
        notes="Detailed Japanese example sentences with author attribution.",
    ),
    "openjlpt": SourceMeta(
        id="openjlpt",
        name="OpenJLPT",
        url="https://github.com/evanclan/OpenJLPT",
        license="CC BY-SA 4.0",
        category="open_repo",
        content_types=("vocabulary", "kanji", "grammar", "sentences"),
        notes="Structured N5-N1 vocab, kanji (with strokes/radicals/Han-Viet), and grammar.",
    ),
    "minna-no-ds": SourceMeta(
        id="minna-no-ds",
        name="GitHub - MinnaNoDS",
        url="https://github.com/vitto4/MinnaNoDS",
        license="Unlicensed / Publisher copyright (personal study only, not for commercial reuse)",
        category="unverified_repo",
        content_types=("vocabulary",),
        notes="Minna no Nihongo I & II YAML dataset.",
    ),
    "vnjpclub": SourceMeta(
        id="vnjpclub",
        name="VNJPCLUB - Minna no Nihongo",
        url="https://www.vnjpclub.com/tu-vung-minna-no-nihongo/",
        license="Copyrighted website (check reuse permission before republishing)",
        category="html_site",
        content_types=("vocabulary", "questions"),
        notes="50 Minna no Nihongo vocabulary lessons and exercises.",
    ),
    "tuhoconline": SourceMeta(
        id="tuhoconline",
        name="Tự học Online - Minna no Nihongo",
        url="https://tuhoconline.net/tong-hop-tu-vung-minna-no-nihongo.html",
        license="Copyrighted website (check reuse permission before republishing)",
        category="html_site",
        content_types=("vocabulary",),
        notes="50 Minna no Nihongo vocabulary lessons.",
    ),
    "vvs": SourceMeta(
        id="vvs",
        name="VVS - Minna no Nihongo",
        url="https://vvs.edu.vn/gioi-thieu-50-bai-tu-vung-tieng-nhat-minna-no-nihongo-giai-thich-ngu-phap-2/",
        license="Copyrighted website (check reuse permission before republishing)",
        category="html_site",
        content_types=("vocabulary", "grammar"),
        notes="50 Minna no Nihongo vocabulary and grammar lessons.",
    ),
    "hanabira-resources": SourceMeta(
        id="hanabira-resources",
        name="Hanabira Resources",
        url="https://hanabira.org/resources",
        license="Varies per resource (check individual resource license)",
        category="html_site",
        content_types=("exams", "vocabulary", "kanji", "grammar"),
        notes="Downloadable PDF, CSV, Anki decks, and mock tests.",
    ),
    "jlpt-official": SourceMeta(
        id="jlpt-official",
        name="JLPT Official Sample Questions",
        url="https://www.jlpt.jp/e/samples/sampleindex.html",
        license="Copyright JEES & The Japan Foundation (official sample links only)",
        category="html_site",
        content_types=("exams",),
        notes="Official N5-N1 sample workbooks, answer keys, and MP3 listening files.",
    ),
}


class PoliteHttpClient:
    """Rate-limited HTTP client with optional robots.txt compliance and disk caching."""

    def __init__(
        self,
        delay: float = DEFAULT_DELAY_SECONDS,
        respect_robots: bool = True,
        use_cache: bool = True,
        timeout: float = 30.0,
    ) -> None:
        self.delay = max(0.2, delay)
        self.respect_robots = respect_robots
        self.use_cache = use_cache
        self._last_request_by_host: dict[str, float] = {}
        self._robots: dict[str, Optional[RobotFileParser]] = {}
        self._client = httpx.Client(
            headers={
                "User-Agent": USER_AGENT,
                "Accept-Language": "vi,ja;q=0.9,en;q=0.8",
            },
            follow_redirects=True,
            timeout=timeout,
        )
        if self.use_cache:
            HTTP_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "PoliteHttpClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return HTTP_CACHE_DIR / f"{digest}.cache"

    def _allowed_by_robots(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots:
            rp = RobotFileParser()
            robots_url = f"{origin}/robots.txt"
            try:
                resp = self._client.get(robots_url, timeout=10.0)
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                    self._robots[origin] = rp
                else:
                    self._robots[origin] = None
            except Exception:
                self._robots[origin] = None
        rp = self._robots[origin]
        return True if rp is None else rp.can_fetch(USER_AGENT, url)

    def _throttle(self, host: str) -> None:
        now = time.monotonic()
        last = self._last_request_by_host.get(host, 0.0)
        wait = self.delay - (now - last)
        if wait > 0:
            time.sleep(wait)
        self._last_request_by_host[host] = time.monotonic()

    def get_text(self, url: str, retries: int = 3) -> str:
        cache_file = self._cache_path(url)
        if self.use_cache and cache_file.exists():
            return cache_file.read_text(encoding="utf-8", errors="replace")

        if not self._allowed_by_robots(url):
            raise PermissionError(f"Blocked by robots.txt: {url}")

        host = urlparse(url).netloc
        last_exc: Optional[Exception] = None
        for attempt in range(retries):
            try:
                self._throttle(host)
                resp = self._client.get(url)
                resp.raise_for_status()
                text = resp.text
                if self.use_cache:
                    cache_file.write_text(text, encoding="utf-8")
                return text
            except Exception as exc:
                last_exc = exc
                time.sleep(min(5.0, (attempt + 1) * 1.5))
        raise RuntimeError(f"Failed to fetch {url}: {last_exc}") from last_exc

    def get_bytes(self, url: str, retries: int = 3) -> bytes:
        host = urlparse(url).netloc
        last_exc: Optional[Exception] = None
        for attempt in range(retries):
            try:
                self._throttle(host)
                resp = self._client.get(url)
                resp.raise_for_status()
                return resp.content
            except Exception as exc:
                last_exc = exc
                time.sleep(min(5.0, (attempt + 1) * 1.5))
        raise RuntimeError(f"Failed to fetch bytes from {url}: {last_exc}") from last_exc
