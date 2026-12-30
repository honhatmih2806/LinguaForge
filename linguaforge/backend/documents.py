"""Index only user-provided local documents; render and OCR without changing originals."""
import csv
import hashlib
import io
import json
import os
import re
import struct
import subprocess
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from .db import ROOT, connect
from .scheduler import utcnow

CACHE = ROOT / 'data' / 'document-cache'


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def guess_info(filename):
    name = filename.casefold()
    explicit_level = re.search(r'n([1-5])', name)
    level = 'N'+explicit_level.group(1) if explicit_level else 'N4'
    match = re.search(r'(?<!\d)(2[4-9]|3[0-9]|[4-5][0-9])(?!\d)', name)
    lesson = match.group(1) if match else ''
    if lesson and not explicit_level:
        level = 'N5' if int(lesson)<=25 else 'N4'
    category = 'grammar' if 'pháp' in name or '文法' in name else 'kanji' if 'han tu' in name or 'chu n5' in name else 'vocabulary' if '言葉' in name else 'workbook' if 'random' in name else 'textbook'
    return level, lesson, category


def lesson_in(text):
    match = re.search(r'第\s*([0-9０-９]{1,2})\s*課', text[:500]) or re.search(r'(?:Bài|bài|Lesson)\s*(\d{1,2})\b', text[:400])
    if match:
        import unicodedata
        return unicodedata.normalize('NFKC', match.group(1))
    return ''


def section_in(text):
    if re.search(r'解答|答え|đáp án', text, re.I):
        return 'answer-key'
    if re.search(r'練習|問題|れんしゅう|もんだい|bài tập|luyện tập', text, re.I):
        return 'exercise'
    if re.search(r'文法|ngữ pháp', text, re.I):
        return 'grammar'
    return 'reference'


def legacy_slides(path):
    import olefile
    with olefile.OleFileIO(path) as ole:
        raw = ole.openstream('PowerPoint Document').read()
    slides = []
    def records(start, end, output):
        offset = start
        while offset + 8 <= end:
            flags, kind, size = struct.unpack_from('<HHI', raw, offset)
            begin, finish = offset + 8, offset + 8 + size
            if finish > end or finish < begin:
                break
            if kind == 1006:
                parts = []
                records(begin, finish, parts)
                slides.append('\n'.join(parts))
            elif flags & 15 == 15:
                records(begin, finish, output)
            elif kind in (4000, 4008):
                encoding = 'utf-16le' if kind == 4000 else 'cp1252'
                text = raw[begin:finish].decode(encoding, errors='replace').strip('\x00\r\n')
                if text:
                    output.append(text)
            offset = finish
    parts = []
    records(0, len(raw), parts)
    return slides or ['\n'.join(parts)]


def slide_shapes(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from slide_shapes(shape.shapes)
        else:
            yield shape


def render_slide(presentation, slide, output):
    width = 1440
    height = int(width * presentation.slide_height / presentation.slide_width)
    image = Image.new('RGB', (width, height), '#ffffff')
    sx, sy = width / presentation.slide_width, height / presentation.slide_height
    draw = ImageDraw.Draw(image)
    for shape in slide_shapes(slide.shapes):
        x, y = int(shape.left * sx), int(shape.top * sy)
        w, h = max(1, int(shape.width * sx)), max(1, int(shape.height * sy))
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            try:
                picture = Image.open(io.BytesIO(shape.image.blob)).convert('RGBA')
                # Respect PowerPoint image crops before placing the shape.
                pw, ph = picture.size
                picture = picture.crop((int(shape.crop_left * pw), int(shape.crop_top * ph),
                                        int((1-shape.crop_right) * pw), int((1-shape.crop_bottom) * ph)))
                picture = picture.resize((w, h), Image.Resampling.LANCZOS)
                image.paste(picture, (x, y), picture)
            except (ValueError, OSError):
                pass
        elif shape.has_text_frame:
            y_offset = y
            for paragraph in shape.text_frame.paragraphs:
                if not paragraph.text:
                    continue
                size = int((paragraph.runs[0].font.size or 24*12700) / 12700 * 1.5) if paragraph.runs else 30
                size = min(max(size, 15), 90)
                try:
                    font = ImageFont.truetype('C:/Windows/Fonts/YuGothM.ttc', size)
                except OSError:
                    font = ImageFont.load_default(size=size)
                draw.text((x, y_offset), paragraph.text, fill='#1c302a', font=font)
                y_offset += size + 9
    image.save(output)


def index_document(path, level=None, category=None, series='Minna no Nihongo'):
    path = Path(path).resolve()
    sha = digest(path)
    with connect() as conn:
        existing = conn.execute('SELECT id,path FROM documents WHERE sha256=?', (sha,)).fetchone()
        if existing:
            if not Path(existing['path']).is_file():
                conn.execute('UPDATE documents SET path=? WHERE id=?',(str(path),existing['id']))
            return existing['id'], False
    guessed_level, lesson, guessed_category = guess_info(path.name)
    directory = CACHE / sha[:20]
    directory.mkdir(parents=True, exist_ok=True)
    pages = []
    ext = path.suffix.casefold()
    if ext == '.pdf':
        with pymupdf.open(path) as doc:
            for index, page in enumerate(doc):
                text = page.get_text(sort=True).strip()
                # Ignore isolated page numbers when deciding whether OCR is needed.
                meaningful = len(re.sub(r'[\W\d_]', '', text, flags=re.UNICODE)) >= 30
                pages.append((index+1, text, 'embedded' if meaningful else 'empty', ''))
    elif ext == '.pptx':
        presentation = Presentation(path)
        for index, slide in enumerate(presentation.slides):
            text = '\n'.join(sh.text for sh in slide_shapes(slide.shapes) if sh.has_text_frame).strip()
            output = directory / f'{index+1}.png'
            render_slide(presentation, slide, output)
            pages.append((index+1, text, 'embedded' if len(text) >= 60 else 'empty', str(output)))
    elif ext == '.ppt':
        pages = [(i+1, text, 'embedded' if len(text) >= 30 else 'empty', '') for i, text in enumerate(legacy_slides(path))]
    else:
        raise ValueError('Supported books: PDF, PPTX, PPT.')
    with connect() as conn:
        doc_id = conn.execute('''INSERT INTO documents(sha256,title,filename,path,format,level,series,lesson,category,page_count)
            VALUES(?,?,?,?,?,?,?,?,?,?)''', (sha, path.stem, path.name, str(path), ext[1:], level or guessed_level, series,
                                           lesson, category or guessed_category, len(pages))).lastrowid
        for number, text, origin, image_path in pages:
            conn.execute('''INSERT INTO document_pages(document_id,page_number,text,origin,lesson,section,image_path)
                VALUES(?,?,?,?,?,?,?)''', (doc_id, number, text, origin, lesson_in(text) or lesson, section_in(text), image_path))
    return doc_id, True


def page_image(doc, page):
    metadata=json.loads(doc.get('metadata') or '{}')
    native=metadata.get('rendered_pdf')
    if native and Path(native).exists():
        directory=CACHE/doc['sha256'][:20]/'native'
        directory.mkdir(parents=True,exist_ok=True)
        output=directory/f'{page["page_number"]}.png'
        if not output.exists():
            with pymupdf.open(native) as pdf:
                pdf[page['page_number']-1].get_pixmap(dpi=150).save(output)
        return output
    if page['image_path'] and Path(page['image_path']).is_file():
        return Path(page['image_path'])
    directory = CACHE / doc['sha256'][:20]
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / f'{page["page_number"]}.png'
    if output.exists():
        return output
    if doc['format'] == 'pdf':
        with pymupdf.open(doc['path']) as pdf:
            pdf[page['page_number']-1].get_pixmap(dpi=170).save(output)
    else:
        image = Image.new('RGB', (1440, 1000), 'white')
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype('C:/Windows/Fonts/YuGothM.ttc', 27)
        except OSError:
            font = ImageFont.load_default(size=25)
        lines = []
        for line in page['text'].splitlines():
            lines.extend(line[i:i+48] for i in range(0, len(line), 48))
        draw.multiline_text((40, 40), '\n'.join(lines[:26]) or 'Legacy PPT: download the original to view all graphics.', fill='#233b2e', font=font, spacing=10)
        image.save(output)
    return output


def ocr_image(image_path, languages='jpn+eng+vie'):
    cache = ROOT / 'data/ocr-cache'
    cache.mkdir(parents=True, exist_ok=True)
    fingerprint=digest(image_path)
    cached = cache / f'{fingerprint}-tsv3.json'
    if cached.exists():
        return json.loads(cached.read_text(encoding='utf-8'))
    binary_dir = ROOT / 'tools/ocr/Library/bin'
    env = dict(os.environ, PATH=str(binary_dir)+os.pathsep+os.environ.get('PATH',''),
               TESSDATA_PREFIX=str(ROOT/'tools/tessdata'), OMP_THREAD_LIMIT='1')
    binary = binary_dir / 'tesseract.exe'
    legacy=cache/f'{fingerprint}-tsv2.json'
    result=json.loads(legacy.read_text(encoding='utf-8')) if legacy.exists() else {'text':'','confidence':0}
    modes=[11,6] if legacy.exists() and not result['text'] else [] if result['text'] else [3,11,6]
    for mode in modes:
        command = [str(binary) if binary.exists() else 'tesseract', str(image_path), 'stdout', '-l', languages,
                   '--psm', str(mode), '-c', 'tessedit_create_tsv=1']
        process = subprocess.run(command, capture_output=True, env=env, timeout=180, encoding='utf-8', errors='replace')
        if process.returncode:
            raise RuntimeError(process.stderr[-700:])
        if not process.stdout.startswith('level\tpage_num\t'):
            raise RuntimeError('OCR did not return the expected TSV format: '+process.stderr[-300:])
        rows = list(csv.DictReader(io.StringIO(process.stdout), delimiter='\t', quoting=csv.QUOTE_NONE))
        lines, confidences = {}, []
        for row in rows:
            text = (row.get('text') or '').strip()
            if not text:
                continue
            line_key = tuple(row.get(k) for k in ('page_num','block_num','par_num','line_num'))
            lines.setdefault(line_key, []).append(text)
            try:
                conf = float(row.get('conf', -1))
                if conf >= 0:
                    confidences.append(conf)
            except ValueError:
                pass
        candidate={'text':'\n'.join(' '.join(line) for line in lines.values()),
                   'confidence':round(sum(confidences)/len(confidences),1) if confidences else 0}
        if len(candidate['text'])>len(result['text']):
            result=candidate
        if len(result['text'])>=8:
            break
    cached.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
    return result


def ocr_document(doc_id):
    name=f'ocr-document-{doc_id}'
    errors=[]
    with connect() as conn:
        doc=dict(conn.execute('SELECT * FROM documents WHERE id=?',(doc_id,)).fetchone())
        pages=[dict(r) for r in conn.execute("SELECT * FROM document_pages WHERE document_id=? AND origin='empty' AND reviewed=0",(doc_id,))]
    for index,page in enumerate(pages,1):
        try:
            result=ocr_image(page_image(doc,page))
            with connect() as conn:
                conn.execute("UPDATE document_pages SET text=?,origin='ocr',confidence=?,lesson=?,section=? WHERE document_id=? AND page_number=? AND reviewed=0",
                    (result['text'],result['confidence'],lesson_in(result['text']) or page['lesson'],section_in(result['text']),doc_id,page['page_number']))
        except Exception as exc:
            errors.append(f'Page {page["page_number"]}: {str(exc)[:200]}')
        with connect() as conn:
            conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',(name,'running',f'{index}/{len(pages)} pages; {len(errors)} errors.',utcnow().isoformat()))
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',(name,'partial' if errors else 'done',
            '; '.join(errors[:5]) if errors else f'{len(pages)} image pages recognized.',utcnow().isoformat()))
