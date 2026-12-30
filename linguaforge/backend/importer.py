import csv
import io
import sqlite3


def import_csv(conn, content: bytes, source='User CSV'):
    try:
        decoded = content.decode('utf-8-sig')
    except UnicodeDecodeError:
        return {'imported': 0, 'errors': [{'line': 1, 'message': 'Use UTF-8 encoding.'}]}
    reader = csv.DictReader(io.StringIO(decoded, newline=''), strict=True)
    if not reader.fieldnames or not {'type', 'japanese', 'english'} <= set(reader.fieldnames):
        return {'imported': 0, 'errors': [{'line': 1, 'message': 'Required columns: type, japanese, english.'}]}
    imported, errors = 0, []
    try:
        for row in reader:
            line = reader.line_num
            row = {k: (v or '').strip() for k, v in row.items() if k is not None}
            missing = [key for key in ('type', 'japanese', 'english') if not row.get(key)]
            if missing:
                errors.append({'line': line, 'message': 'Missing: ' + ', '.join(missing)})
                continue
            if row['type'] not in ('vocab', 'kanji', 'grammar'):
                errors.append({'line': line, 'message': 'type must be vocab, kanji or grammar.'})
                continue
            try:
                strokes = int(row['strokes']) if row.get('strokes') else None
                if strokes is not None and strokes < 1:
                    raise ValueError()
            except ValueError:
                errors.append({'line': line, 'message': 'strokes must be a positive integer.'})
                continue
            try:
                cur = conn.execute('INSERT INTO items(type,japanese,reading,english,level,tags) VALUES(?,?,?,?,?,?)',
                                   (row['type'], row['japanese'], row.get('reading', ''), row['english'],
                                    row.get('level') or 'N5', row.get('tags', '')))
            except sqlite3.IntegrityError:
                errors.append({'line': line, 'message': 'Duplicate type + japanese + reading; skipped.'})
                continue
            item_id = cur.lastrowid
            if row.get('example_ja'):
                conn.execute('INSERT INTO sentences(item_id,ja,en,source) VALUES(?,?,?,?)',
                             (item_id, row['example_ja'], row.get('example_en', ''), source))
            if row['type'] == 'kanji':
                conn.execute('INSERT INTO kanji_info VALUES(?,?,?,?,?,?)',
                             (item_id, row.get('onyomi', ''), row.get('kunyomi', ''), row.get('han_viet', ''),
                              strokes, row.get('radical', '')))
            imported += 1
    except csv.Error as exc:
        errors.append({'line': reader.line_num, 'message': f'Invalid CSV: {exc}'})
    return {'imported': imported, 'errors': errors}
