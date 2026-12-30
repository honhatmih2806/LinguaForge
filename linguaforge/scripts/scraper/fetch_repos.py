"""Fetch open GitHub repositories, Tatoeba corpus, and optional MinnaNoDS YAML."""
from __future__ import annotations

import bz2
import hashlib
import io
import json
import re
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import quote

from .config import PoliteHttpClient, SOURCES_DIR, SOURCE_REGISTRY

OPEN_GITHUB_REPOS: list[tuple[str, str]] = [
    ("Bluskyo/JLPT_Vocabulary", "jlpt-vocabulary"),
    ("tristcoil/hanabira.org-japanese-content", "hanabira-content"),
    ("bunchaway/tu-dien-nhat-viet", "bunchaway-nhat-viet"),
    ("stephenmk/yomitan-jlpt-vocab", "yomitan-jlpt"),
    ("VictorAurelius/2026-Smart-Quiz", "smart-quiz-data"),
]


def _safe_path(value: str) -> Path:
    parts = PurePosixPath(value).parts
    if not parts or any(p in ("..", ".") for p in parts):
        raise ValueError(f"Unsafe repository path: {value}")
    return Path(*[re.sub(r'[<>:"\\|?*]', lambda m: "%" + format(ord(m[0]), "02X"), p) for p in parts])


def fetch_github_repo(
    repo: str,
    source_id: str,
    *,
    force: bool = False,
    text_only_filter: bool = False,
) -> dict:
    """Download a GitHub repository snapshot into data/sources/<source_id> with SHA verification."""
    target = SOURCES_DIR / source_id
    target.mkdir(parents=True, exist_ok=True)
    manifest_path = target / "manifest.json"

    if manifest_path.exists() and not force:
        saved = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = saved.get("files", [])
        if files and all((target / f.get("stored_path", f["path"])).is_file() for f in files[:25]):
            return {
                "source_id": source_id,
                "repository": repo,
                "status": "cached",
                "files": len(files),
                "revision": saved.get("revision", ""),
            }

    with PoliteHttpClient(delay=0.3, respect_robots=False, use_cache=False, timeout=90.0) as http:
        meta = json.loads(http.get_text(f"https://api.github.com/repos/{repo}"))
        default_branch = meta["default_branch"]
        tree = json.loads(
            http.get_text(f"https://api.github.com/repos/{repo}/git/trees/{default_branch}?recursive=1")
        )
        if tree.get("truncated"):
            raise RuntimeError(f"GitHub tree truncated for {repo}")

        revision = tree["sha"]
        blobs = [e for e in tree["tree"] if e["type"] == "blob"]

        if text_only_filter and source_id == "smart-quiz-data":
            selected = [
                e
                for e in blobs
                if (
                    e["path"].startswith("svelte-app/src/lib/data/")
                    or e["path"].startswith("svelte-app/scripts/fetch-exams/")
                    or e["path"] in ("LICENSE", "README.md", "svelte-app/LICENSE")
                )
                and not any(w in e["path"].lower() for w in ("minna-md", "/imported/"))
                and Path(e["path"]).suffix.lower() in (".ts", ".json", ".js", ".md", ".txt", "")
            ]
            contents = None
        else:
            selected = blobs
            archive = http.get_bytes(f"https://codeload.github.com/{repo}/zip/{revision}")
            (target / "snapshot.zip").write_bytes(archive)
            contents = {}
            with zipfile.ZipFile(io.BytesIO(archive)) as zf:
                for member in zf.infolist():
                    if not member.is_dir():
                        parts = member.filename.split("/", 1)
                        if len(parts) == 2:
                            contents[parts[1]] = zf.read(member)

        def save_blob(entry: dict) -> dict:
            p = entry["path"]
            rel = _safe_path(p)
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if contents is not None:
                data = contents[p]
            else:
                data = http.get_bytes(f"https://raw.githubusercontent.com/{repo}/{revision}/{quote(p, safe='/')}")
            dest.write_bytes(data)
            return {
                "path": p,
                "stored_path": rel.as_posix(),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            saved_files = list(pool.map(save_blob, selected))

    src_meta = SOURCE_REGISTRY.get(source_id)
    manifest = {
        "repository": repo,
        "revision": revision,
        "license": src_meta.license if src_meta else "Unknown",
        "url": f"https://github.com/{repo}",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "files": saved_files,
        "selected_blob_count": len(saved_files),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "source_id": source_id,
        "repository": repo,
        "status": "downloaded",
        "files": len(saved_files),
        "revision": revision,
    }


def fetch_tatoeba(*, include_vietnamese_links: bool = False, force: bool = False) -> dict:
    """Download Tatoeba Japanese detailed sentences (and optional Vietnamese translation links)."""
    target = SOURCES_DIR / "tatoeba-japanese"
    target.mkdir(parents=True, exist_ok=True)
    tsv_path = target / "jpn_sentences_detailed.tsv"

    result: dict = {"source_id": "tatoeba-japanese", "status": "cached"}
    with PoliteHttpClient(delay=0.5, respect_robots=False, use_cache=False, timeout=120.0) as http:
        if not tsv_path.exists() or force:
            url = "https://downloads.tatoeba.org/exports/per_language/jpn/jpn_sentences_detailed.tsv.bz2"
            compressed = http.get_bytes(url)
            data = bz2.decompress(compressed)
            (target / "jpn_sentences_detailed.tsv.bz2").write_bytes(compressed)
            tsv_path.write_bytes(data)
            result["status"] = "downloaded"
            result["sentences"] = sum(1 for line in data.splitlines() if line)
        else:
            with tsv_path.open("rb") as f:
                result["sentences"] = sum(1 for line in f if line.strip())

        if include_vietnamese_links:
            vie_tsv = target / "vie_sentences.tsv"
            if not vie_tsv.exists() or force:
                vie_url = "https://downloads.tatoeba.org/exports/per_language/vie/vie_sentences.tsv.bz2"
                vie_data = bz2.decompress(http.get_bytes(vie_url))
                vie_tsv.write_bytes(vie_data)
            links_tsv = target / "links.csv"
            if not links_tsv.exists() or force:
                links_url = "https://downloads.tatoeba.org/exports/links.tar.bz2"
                raw_tar = http.get_bytes(links_url)
                with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:bz2") as tf:
                    for member in tf.getmembers():
                        if member.name.endswith("links.csv"):
                            extracted = tf.extractfile(member)
                            if extracted:
                                links_tsv.write_bytes(extracted.read())
                                break
            result["vietnamese_links"] = True

    return result


def fetch_minna_no_ds(*, force: bool = False) -> dict:
    """Opt-in fetch for vitto4/MinnaNoDS YAML dataset (personal study use only)."""
    return fetch_github_repo("vitto4/MinnaNoDS", "minna-no-ds", force=force)


def fetch_all_open_sources(*, force: bool = False, tatoeba_vi: bool = False) -> list[dict]:
    """Fetch or verify all open-licensed repositories and Tatoeba."""
    results: list[dict] = []
    for repo, source_id in OPEN_GITHUB_REPOS:
        try:
            res = fetch_github_repo(
                repo,
                source_id,
                force=force,
                text_only_filter=(source_id == "smart-quiz-data"),
            )
        except Exception as exc:
            res = {"source_id": source_id, "repository": repo, "status": "failed", "error": str(exc)}
        results.append(res)
    try:
        results.append(fetch_tatoeba(include_vietnamese_links=tatoeba_vi, force=force))
    except Exception as exc:
        results.append({"source_id": "tatoeba-japanese", "status": "failed", "error": str(exc)})
    return results
