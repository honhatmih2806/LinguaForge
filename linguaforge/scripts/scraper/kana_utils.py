"""Pure-Python Japanese text utilities: Kanji/Kana splitting, Hepburn Romaji, and dedup keys."""
from __future__ import annotations

import re
import unicodedata

_HIRAGANA_RE = re.compile(r"[\u3040-\u309F]")
_KATAKANA_RE = re.compile(r"[\u30A0-\u30FF]")
_KANJI_RE = re.compile(r"[\u4E00-\u9FFF\u3400-\u4DBF々]")
_FURIGANA_PAREN_RE = re.compile(r"[（(][^）)]*[）)]")
_SPACE_RE = re.compile(r"[\s\u3000]+")

# Complete Hepburn Hiragana digraphs and monographs
_DIGRAPHS = {
    "きゃ": "kya", "きゅ": "kyu", "きょ": "kyo",
    "しゃ": "sha", "しゅ": "shu", "しょ": "sho",
    "ちゃ": "cha", "ちゅ": "chu", "ちょ": "cho",
    "にゃ": "nya", "にゅ": "nyu", "にょ": "nyo",
    "ひゃ": "hya", "ひゅ": "hyu", "ひょ": "hyo",
    "みゃ": "mya", "みゅ": "myu", "みょ": "myo",
    "りゃ": "rya", "りゅ": "ryu", "りょ": "ryo",
    "ぎゃ": "gya", "ぎゅ": "gyu", "ぎょ": "gyo",
    "じゃ": "ja",  "じゅ": "ju",  "じょ": "jo",
    "びゃ": "bya", "びゅ": "byu", "びょ": "byo",
    "ぴゃ": "pya", "ぴゅ": "pyu", "ぴょ": "pyo",
    "ふぁ": "fa",  "ふぃ": "fi",  "ふぇ": "fe",  "ふぉ": "fo",
    "てぃ": "ti",  "でぃ": "di",  "とぅ": "tu",  "どぅ": "du",
    "うぃ": "wi",  "うぇ": "we",  "うぉ": "wo",
    "ゔぁ": "va",  "ゔぃ": "vi",  "ゔぇ": "ve",  "ゔぉ": "vo",
    "しぇ": "she", "ちぇ": "che", "じぇ": "je",
    "つぁ": "tsa", "つぃ": "tsi", "つぇ": "tse", "つぉ": "tso",
}

_MONOGRAPHS = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o",
    "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
    "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
    "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
    "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no",
    "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo",
    "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro",
    "わ": "wa", "ゐ": "wi", "ゑ": "we", "を": "o", "ん": "n",
    "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go",
    "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
    "だ": "da", "ぢ": "ji", "づ": "zu", "デ": "de", "で": "de", "ど": "do",
    "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po",
    "ゔ": "vu",
    "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o",
    "ゃ": "ya", "ゅ": "yu", "ょ": "yo", "ゎ": "wa",
    "〜": "~", "～": "~", "・": " ", "、": ", ", "。": ".",
}


def katakana_to_hiragana(text: str) -> str:
    """Convert Katakana characters (ァ-ヶ) to Hiragana."""
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def has_kanji(text: str) -> bool:
    return bool(_KANJI_RE.search(text or ""))


def has_katakana(text: str) -> bool:
    return bool(_KATAKANA_RE.search(text or ""))


def has_hiragana(text: str) -> bool:
    return bool(_HIRAGANA_RE.search(text or ""))


def clean_japanese_term(text: str) -> str:
    """Remove inline furigana parentheses like 先生（せんせい） -> 先生."""
    if not text:
        return ""
    cleaned = _FURIGANA_PAREN_RE.sub("", text)
    return _SPACE_RE.sub(" ", cleaned).strip()


def split_kanji_kana(japanese: str, reading: str = "") -> tuple[str, str, str]:
    """Return (kanji, hiragana, katakana) normalized fields."""
    jp = clean_japanese_term(japanese)
    rd = clean_japanese_term(reading)

    kanji = jp if has_kanji(jp) else ""
    katakana = ""
    hiragana = ""

    if has_katakana(jp) and not has_kanji(jp):
        katakana = jp
    elif has_katakana(rd) and not has_hiragana(rd):
        katakana = rd

    if rd:
        if has_hiragana(rd):
            hiragana = rd
        elif has_katakana(rd):
            hiragana = katakana_to_hiragana(rd)
        else:
            hiragana = rd
    elif not kanji:
        if has_hiragana(jp):
            hiragana = jp
        elif katakana:
            hiragana = katakana_to_hiragana(katakana)

    return kanji, hiragana, katakana


def kana_to_romaji(text: str) -> str:
    """Convert Hiragana/Katakana string to Hepburn Romaji."""
    if not text:
        return ""
    hira = katakana_to_hiragana(text)
    result: list[str] = []
    i = 0
    n = len(hira)
    while i < n:
        ch = hira[i]
        # Sokuon (small tsu) doubles next consonant
        if ch == "っ":
            if i + 1 < n:
                nxt = _DIGRAPHS.get(hira[i + 1 : i + 3]) or _MONOGRAPHS.get(hira[i + 1], "")
                if nxt and nxt[0].isalpha():
                    result.append("t" if nxt.startswith("ch") else nxt[0])
            i += 1
            continue
        # Long vowel mark ー repeats previous vowel
        if ch == "ー":
            if result:
                prev = result[-1]
                if prev and prev[-1] in "aeiou":
                    result.append(prev[-1])
            i += 1
            continue
        # Digraph check
        if i + 1 < n and hira[i : i + 2] in _DIGRAPHS:
            result.append(_DIGRAPHS[hira[i : i + 2]])
            i += 2
            continue
        # Monograph
        if ch in _MONOGRAPHS:
            rom = _MONOGRAPHS[ch]
            # Handle syllabic 'n' before vowels or 'y'
            if ch == "ん" and i + 1 < n:
                nxt = _DIGRAPHS.get(hira[i + 1 : i + 3]) or _MONOGRAPHS.get(hira[i + 1], "")
                if nxt and nxt[0] in "aiueoy":
                    rom = "n'"
            result.append(rom)
            i += 1
            continue
        result.append(ch)
        i += 1
    return "".join(result).strip()


def normalize_dedup_key(japanese: str, reading: str = "") -> str:
    """Canonical key for deduplicating vocabulary entries."""
    jp = unicodedata.normalize("NFKC", clean_japanese_term(japanese))
    jp = _SPACE_RE.sub("", jp).replace("～", "~").replace("〜", "~")
    rd = unicodedata.normalize("NFKC", clean_japanese_term(reading))
    rd = _SPACE_RE.sub("", katakana_to_hiragana(rd)).replace("～", "~").replace("〜", "~")
    if jp and rd and jp != rd:
        return f"{jp}|{rd}"
    return jp or rd
