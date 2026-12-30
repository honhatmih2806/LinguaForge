"""Safe, pure-Python TypeScript data literal parser (never executes downloaded JS/TS code)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_EXPORT_RE = re.compile(
    r"export\s+const\s+[A-Za-z0-9_]+\s*(?::[^=]+)?=\s*(?=[\[{])",
    re.MULTILINE,
)


def _extract_balanced_literal(text: str, start: int) -> str:
    """Extract balanced {...} or [...] literal starting at index `start`."""
    open_ch = text[start]
    close_ch = "}" if open_ch == "{" else "]"
    depth = 0
    i = start
    n = len(text)
    in_str: str | None = None

    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue

        # Skip line comments
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        # Skip block comments
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue

        if ch in ("'", '"', "`"):
            in_str = ch
            i += 1
            continue

        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
        i += 1
    raise ValueError("Unbalanced TypeScript literal")


def _js_literal_to_json(src: str) -> str:
    """Convert a JS/TS object/array literal into strict JSON without executing code."""
    out: list[str] = []
    i = 0
    n = len(src)

    while i < n:
        ch = src[i]

        # Line comment
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            nl = src.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        # Block comment
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            end = src.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue

        # Strings: single, double, or backtick
        if ch in ("'", '"', "`"):
            quote = ch
            i += 1
            buf: list[str] = []
            while i < n:
                c = src[i]
                if c == "\\" and i + 1 < n:
                    nxt = src[i + 1]
                    if nxt == "'":
                        buf.append("'")
                    elif nxt == '"':
                        buf.append('\\"')
                    elif nxt == "`":
                        buf.append("`")
                    elif nxt in ("\\", "/", "b", "f", "n", "r", "t", "u"):
                        buf.append("\\" + nxt)
                    elif nxt == "\n":
                        pass
                    else:
                        buf.append(nxt)
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                if c == '"':
                    buf.append('\\"')
                elif c == "\n":
                    buf.append("\\n")
                elif c == "\r":
                    pass
                elif c == "\t":
                    buf.append("\\t")
                else:
                    buf.append(c)
                i += 1
            out.append('"' + "".join(buf) + '"')
            continue

        # Unquoted object keys: identifier followed by optional whitespace and ':'
        if ch.isalpha() or ch in ("_", "$"):
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in ("_", "$")):
                j += 1
            ident = src[i:j]
            k = j
            while k < n and src[k] in " \t\r\n":
                k += 1
            if k < n and src[k] == ":":
                # Check if previous non-space token was '{' or ','
                prev = "".join(out).rstrip()
                if prev.endswith("{") or prev.endswith(","):
                    out.append(f'"{ident}"')
                    i = j
                    continue
            # Handle JS literals true/false/null/undefined
            if ident == "undefined":
                out.append("null")
            else:
                out.append(ident)
            i = j
            continue

        out.append(ch)
        i += 1

    text = "".join(out)
    # Remove trailing commas before } or ]
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return text


def parse_ts_exports(path: Path) -> list[Any]:
    """Parse all exported array/object constants from a TypeScript data file."""
    content = path.read_text(encoding="utf-8", errors="replace")
    results: list[Any] = []
    for match in _EXPORT_RE.finditer(content):
        literal = _extract_balanced_literal(content, match.end())
        json_text = _js_literal_to_json(literal)
        results.append(json.loads(json_text))
    return results
