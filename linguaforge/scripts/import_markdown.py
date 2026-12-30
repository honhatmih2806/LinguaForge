"""Preview Markdown in the inbox; --apply explicitly imports validated batches as drafts."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import init_db
from backend.markdown_import import ingest
from fastapi import HTTPException
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('files',nargs='*')
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();init_db()
    paths=[Path(p) for p in args.files] if args.files else sorted((ROOT.parent/'dataset/incoming/markdown').glob('data_*.md'))
    failed=False
    for path in paths:
        try:
            result=ingest(path.read_bytes(),path.name,args.apply)
            result.pop('items',None)
            print(json.dumps(result,ensure_ascii=True))
        except (HTTPException,OSError) as exc:
            failed=True;print(json.dumps({'file':str(path),'error':str(getattr(exc,'detail',exc))},ensure_ascii=True))
    if not paths:print('No Markdown batch files in dataset/incoming/markdown.')
    sys.exit(1 if failed else 0)
