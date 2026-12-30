"""CLI entry point for LinguaForge Japanese data scraping & normalization pipeline.

Examples:
    # 1. Fetch/verify all open datasets + normalize to data/normalized/*.json
    python -m scripts.scraper.run_pipeline --all-open

    # 2. Scrape HTML websites (opt-in, polite rate-limited) + normalize
    python -m scripts.scraper.run_pipeline --scrape-html vnjpclub tuhoconline vvs --normalize

    # 3. Also fetch MinnaNoDS YAML (personal study only)
    python -m scripts.scraper.run_pipeline --fetch-minna-ds --normalize

    # 4. Import normalized JSON into linguaforge/data/app.db
    python -m scripts.scraper.run_pipeline --import-db
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.scraper.fetch_repos import fetch_all_open_sources, fetch_minna_no_ds
from scripts.scraper.import_to_db import import_normalized_to_db
from scripts.scraper.normalize import Normalizer
from scripts.scraper.scrape_html import (
    scrape_hanabira_resources,
    scrape_jlpt_official,
    scrape_tuhoconline,
    scrape_vnjpclub,
    scrape_vvs,
)


def _parse_lessons(spec: str) -> list[int]:
    lessons: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            lessons.extend(range(int(a), int(b) + 1))
        elif part:
            lessons.append(int(part))
    return sorted(set(n for n in lessons if 1 <= n <= 50))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LinguaForge Japanese Data Scraper & Normalization Pipeline")
    parser.add_argument("--all-open", action="store_true", help="Fetch/verify all open datasets and run normalization.")
    parser.add_argument("--fetch-open", action="store_true", help="Fetch/verify open GitHub repos + Tatoeba.")
    parser.add_argument("--tatoeba-vi", action="store_true", help="Also download Tatoeba Vietnamese sentences + links.")
    parser.add_argument("--fetch-minna-ds", action="store_true", help="Opt-in: fetch vitto4/MinnaNoDS YAML.")
    parser.add_argument("--force", action="store_true", help="Force re-downloading cached open repositories.")
    parser.add_argument(
        "--scrape-html",
        nargs="+",
        choices=["vnjpclub", "tuhoconline", "vvs", "hanabira", "jlpt", "all"],
        help="Opt-in polite HTML scrapers to run.",
    )
    parser.add_argument("--lessons", default="1-50", help="Lesson range for Minna HTML scrapers (e.g. 1-50 or 1-5).")
    parser.add_argument("--delay", type=float, default=1.5, help="Seconds between HTTP requests per host (default 1.5).")
    parser.add_argument("--normalize", action="store_true", help="Normalize, deduplicate, and export JSON datasets.")
    parser.add_argument("--import-db", action="store_true", help="Import normalized JSON into linguaforge/data/app.db.")
    args = parser.parse_args(argv)

    if not any([args.all_open, args.fetch_open, args.fetch_minna_ds, args.scrape_html, args.normalize, args.import_db]):
        parser.print_help()
        return 0

    report: dict = {}

    if args.all_open or args.fetch_open:
        print("[1/3] Checking/fetching open datasets...", flush=True)
        report["open_sources"] = fetch_all_open_sources(force=args.force, tatoeba_vi=args.tatoeba_vi)

    if args.fetch_minna_ds:
        print("[*] Fetching vitto4/MinnaNoDS YAML...", flush=True)
        report["minna_no_ds"] = fetch_minna_no_ds(force=args.force)

    if args.scrape_html:
        targets = (
            ["vnjpclub", "tuhoconline", "vvs", "hanabira", "jlpt"]
            if "all" in args.scrape_html
            else args.scrape_html
        )
        lessons = _parse_lessons(args.lessons)
        scraped_results = []
        for target in targets:
            print(f"[*] Scraping {target} (delay={args.delay}s)...", flush=True)
            if target == "vnjpclub":
                scraped_results.append(scrape_vnjpclub(lessons=lessons, delay=args.delay))
            elif target == "tuhoconline":
                scraped_results.append(scrape_tuhoconline(lessons=lessons, delay=args.delay))
            elif target == "vvs":
                scraped_results.append(scrape_vvs(lessons=lessons, delay=args.delay))
            elif target == "hanabira":
                scraped_results.append(scrape_hanabira_resources(delay=args.delay))
            elif target == "jlpt":
                scraped_results.append(scrape_jlpt_official(delay=args.delay))
        report["html_scraped"] = scraped_results

    if args.all_open or args.normalize:
        print("[2/3] Normalizing, enriching, and deduplicating datasets...", flush=True)
        report["normalized"] = Normalizer().run()

    if args.import_db:
        print("[3/3] Importing normalized data into SQLite app.db...", flush=True)
        report["db_import"] = import_normalized_to_db()

    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
