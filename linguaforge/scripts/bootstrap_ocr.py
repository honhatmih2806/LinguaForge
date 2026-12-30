"""Install a self-contained Tesseract environment inside tools/, without OS changes."""
import io
import os
import subprocess
import tarfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]

if __name__ == '__main__':
    tools = ROOT / 'tools'
    tools.mkdir(exist_ok=True)
    exe = tools / 'micromamba.exe'
    if not exe.exists():
        with urlopen('https://micro.mamba.pm/api/micromamba/win-64/latest', timeout=90) as response:
            blob = response.read()
        with tarfile.open(fileobj=io.BytesIO(blob), mode='r:bz2') as archive:
            exe.write_bytes(archive.extractfile('Library/bin/micromamba.exe').read())
    prefix = tools / 'ocr'
    if not (prefix / 'Library/bin/tesseract.exe').exists():
        subprocess.run([str(exe), '--no-rc', '--root-prefix', str(tools / 'mamba-cache'), 'create',
                        '-p', str(prefix), '-c', 'conda-forge', 'tesseract', '-y'], check=True)
    tessdata = tools / 'tessdata'
    tessdata.mkdir(exist_ok=True)
    for lang in ('jpn', 'eng', 'vie'):
        path = tessdata / f'{lang}.traineddata'
        if not path.exists():
            with urlopen(f'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/{lang}.traineddata', timeout=90) as response:
                path.write_bytes(response.read())
    print('Local OCR ready: tools/ocr/Library/bin/tesseract.exe; languages jpn+eng+vie', flush=True)
