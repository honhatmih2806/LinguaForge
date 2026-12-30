"""Single-process local launcher. Ctrl+C shuts down cleanly."""
import argparse
import json
import socket
import threading
import time
import webbrowser
from urllib.request import urlopen
from pathlib import Path
import uvicorn

ROOT = Path(__file__).resolve().parent


def open_when_ready(url):
    for _ in range(60):
        try:
            with urlopen(url + '/health', timeout=1):
                webbrowser.open(url)
                return
        except OSError:
            time.sleep(.5)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, default=None)
    args = parser.parse_args()
    if not (ROOT / 'frontend' / 'dist' / 'index.html').exists():
        raise SystemExit('Build the frontend first: run setup.cmd, or cd frontend && npm run build')
    if args.port is not None and not 1<=args.port<=65535:
        parser.error('--port must be between 1 and 65535')
    candidates=[args.port] if args.port else list(range(8001,8011))+list(range(8012,8020))
    selected=None
    for candidate in candidates:
        with socket.socket() as probe:
            try:
                probe.bind(('127.0.0.1',candidate))
                selected=candidate
                break
            except OSError:
                try:
                    with urlopen(f'http://127.0.0.1:{candidate}/health',timeout=.5) as response:
                        running=json.load(response)
                    if running.get('app')=='linguaforge' and running.get('version')=='2.0':
                        existing=f'http://127.0.0.1:{candidate}'
                        print(f'LinguaForge is already running: {existing}',flush=True)
                        if not args.no_browser:
                            webbrowser.open(existing)
                        raise SystemExit(0)
                except (OSError,ValueError):
                    pass
    if selected is None:
        raise SystemExit('No free local port was found. Choose another with --port.')
    url = f'http://127.0.0.1:{selected}'
    print(f'LinguaForge: {url}\nKeep this terminal open. Press Ctrl+C to stop.',flush=True)
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    uvicorn.run('backend.main:app', host='127.0.0.1', port=selected, app_dir=str(ROOT))
