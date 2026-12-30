import json
import re
import unicodedata

from .db import connect


def key(text):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', text).strip().casefold())


def lookup(conn, text):
    word = key(text)
    own=conn.execute("SELECT meaning_vi FROM user_entries WHERE word=? AND lang='en'",(word,)).fetchone()
    if own:return [{'headword':text,'pos':'','vietnamese':[own['meaning_vi']],'source':'Nghĩa của bạn'}]
    override = conn.execute('SELECT vietnamese FROM translation_overrides WHERE english=?', (word,)).fetchone()
    if override:
        return [{'headword': text, 'pos': '', 'vietnamese': [override['vietnamese']], 'source': 'Your saved translation'}]
    rows = conn.execute('''SELECT DISTINCT e.* FROM dictionary_entries e WHERE e.headword=? OR e.headword IN
        (SELECT headword FROM dictionary_forms WHERE form=?) LIMIT 12''', (word, word)).fetchall()
    return [{'headword': r['headword'], 'pos': r['pos'], 'vietnamese': json.loads(r['senses_vi']),
             'source': 'thichhoc-dict · CC BY-SA 4.0'} for r in rows]


def translate(text):
    with connect() as conn:
        exact = lookup(conn, text)
        if not exact:
            stripped = re.sub(r'^to\s+', '', key(text))
            stripped = re.sub(r'\s*\([^)]*\)', '', stripped).strip(' .;')
            exact = lookup(conn, stripped)
        if exact:
            return {'text': text, 'mode': 'phrase', 'entries': exact}
        # Show a word-by-word glossary, never present it as a fluent sentence translation.
        parts = []
        for part in dict.fromkeys(re.findall(r"[a-zA-Z]+(?:[-'][a-zA-Z]+)*", text)):
            found = lookup(conn, part)
            if found:
                parts.extend(found[:2])
        return {'text': text, 'mode': 'glossary' if parts else 'missing', 'entries': parts[:40]}
