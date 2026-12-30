import json
import random
import re
import unicodedata
from .sentence_display import sentence_display
from functools import lru_cache

KINDS = ('flashcard', 'mcq', 'typing', 'cloze', 'matching', 'ordering', 'dictation')
DIRECTIONS = ('ja_en', 'en_ja', 'reading')


def normalize(value):
    value = unicodedata.normalize('NFKC', str(value)).strip().casefold()
    value = re.sub(r'[.!?。！？、,\s]+$', '', value)
    return re.sub(r'\s+', '' if re.search(r'[\u3040-\u30ff\u3400-\u9fff]', value) else ' ', value)


@lru_cache(maxsize=1)
def tokenizer():
    from sudachipy import dictionary
    return dictionary.Dictionary().tokenizer()


def unpack(row):
    result = dict(row)
    for field in ('answers', 'choices', 'metadata'):
        result[field] = json.loads(result[field])
    return result


def public_question(row):
    q = unpack(row)
    q.pop('answers', None)
    q.pop('explanation', None)
    meta = q['metadata']
    if q['direction'] == 'ja_en' and q['kind'] in ('flashcard', 'mcq') and 'reading' in q:
        meta['reading'] = q['reading']
    q.pop('reading', None)
    # Audio text must be exposed to local speech synthesis, never rendered on the card.
    if q['kind'] == 'matching':
        meta = {'left': meta['left'], 'right': meta['right']}
    q['metadata'] = meta
    return q


def generate(conn, item_id, kind, direction='ja_en'):
    if kind not in KINDS or direction not in DIRECTIONS:
        raise ValueError('Unsupported exercise or direction.')
    item = conn.execute('SELECT * FROM items WHERE id=?', (item_id,)).fetchone()
    if not item:
        raise ValueError('Study item not found.')
    item = dict(item)
    ja, en, reading = item['japanese'], item['english'], item['reading']
    prompt = ja if direction != 'en_ja' else en
    answers = [en] if direction == 'ja_en' else [ja] + ([r for r in reading.split('|') if r] if kind == 'typing' else [])
    if direction == 'reading':
        if not reading:
            raise ValueError('A reading is required for this direction.')
        answers = reading.split('|')
    choices, meta = [], {}
    sentence = conn.execute('SELECT * FROM sentences WHERE item_id=? ORDER BY id LIMIT 1', (item_id,)).fetchone()
    if sentence:sentence=sentence_display(sentence)
    explanation = f'{ja}（{reading}） — {en}'
    if sentence:
        explanation += f"\n{sentence['ja']}\n{sentence['en']}"
        if sentence.get('vi'):explanation+='\n'+sentence['vi']
    if kind == 'typing' and not reading:
        raise ValueError('Typing exercises require a reading.')
    if kind == 'mcq':
        candidates = conn.execute('SELECT * FROM items WHERE type=? AND level=? AND id!=?',
                                  (item['type'], item['level'], item_id)).fetchall()
        random.shuffle(candidates)
        seen = {normalize(a) for a in answers}
        # Exclude overlapping English senses, even when testing Japanese or reading.
        senses = {normalize(s) for s in re.split(r'[;|/]', en)}
        for other in candidates:
            if other['japanese'] == ja:
                continue
            if senses & {normalize(s) for s in re.split(r'[;|/]', other['english'])}:
                continue
            value = other['english'] if direction == 'ja_en' else other['japanese'] if direction == 'en_ja' else other['reading'].split('|')[0]
            if value and normalize(value) not in seen:
                choices.append(value)
                seen.add(normalize(value))
            if len(choices) == 3:
                break
        if len(choices) < 3:
            raise ValueError('Need 3 distinct distractors of the same type and level (4 items total).')
        choices.append(answers[0])
        random.shuffle(choices)
    if kind in ('cloze', 'ordering', 'dictation'):
        if not sentence:
            raise ValueError('An example sentence is required.')
        direction = 'en_ja'
        if kind == 'cloze':
            target = ja.removeprefix('〜').removeprefix('～')
            if target not in sentence['ja']:
                raise ValueError('The example must contain the exact study item or grammar pattern.')
            prompt = sentence['ja'].replace(target, '＿＿＿', 1)
            answers = [target]
            meta['hint'] = sentence['en']
        else:
            answers = [sentence['ja']]
            prompt = sentence['en'] if kind == 'ordering' else 'Listen and write the Japanese sentence.'
            if kind == 'ordering':
                tokens = [m.surface() for m in tokenizer().tokenize(sentence['ja']) if m.surface().strip()]
                if len(tokens) < 3:
                    raise ValueError('Need at least 3 sentence fragments.')
                choices = list(tokens)
                random.shuffle(choices)
                if choices == tokens:
                    choices = choices[1:] + choices[:1]
            else:
                meta['audio_text'] = sentence['ja']
    if kind == 'matching':
        direction = 'ja_en'
        pool = conn.execute('SELECT * FROM items WHERE type=? AND level=? AND id!=?',
                            (item['type'], item['level'], item_id)).fetchall()
        pool = list(pool)
        random.shuffle(pool)
        selected, seen_en, seen_ja = [item], {normalize(en)}, {normalize(ja)}
        for candidate in pool:
            if normalize(candidate['english']) not in seen_en and normalize(candidate['japanese']) not in seen_ja:
                selected.append(dict(candidate))
                seen_en.add(normalize(candidate['english']))
                seen_ja.add(normalize(candidate['japanese']))
            if len(selected) == 4:
                break
        if len(selected) < 4:
            raise ValueError('Need 4 items with distinct Japanese and English values.')
        pairs = {str(i['id']): i['english'] for i in selected}
        meta = {'left': [{'id': str(i['id']), 'text': i['japanese']} for i in selected],
                'right': list(pairs.values())}
        random.shuffle(meta['right'])
        prompt = 'Match each Japanese word to its English meaning.'
        answers = [json.dumps(pairs, ensure_ascii=False)]
    cur = conn.execute('''INSERT INTO questions(item_id,direction,kind,prompt,answers,choices,explanation,metadata)
                          VALUES(?,?,?,?,?,?,?,?)''',
                       (item_id, direction, kind, prompt, json.dumps(answers, ensure_ascii=False),
                        json.dumps(choices, ensure_ascii=False), explanation, json.dumps(meta, ensure_ascii=False)))
    return unpack(conn.execute('SELECT * FROM questions WHERE id=?', (cur.lastrowid,)).fetchone())


def grade(question, answer):
    q = unpack(question)
    if q['kind'] == 'matching':
        expected = json.loads(q['answers'][0])
        return isinstance(answer, dict) and answer == expected
    if isinstance(answer, (dict, list)):
        return False
    return normalize(answer) in {normalize(a) for a in q['answers']}
