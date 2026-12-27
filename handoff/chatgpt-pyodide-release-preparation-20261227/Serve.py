"""Serve the built static site on loopback with revalidation for fixed assets."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


class StaticAssets(SimpleHTTPRequestHandler):
    def end_headers(self):
        path = urlsplit(self.path).path
        if path.startswith(('/runtime/', '/inputs/')):
            self.send_header('Cache-Control', 'private, max-age=0, must-revalidate')
        else:
            self.send_header('Cache-Control', 'no-store')
        super().end_headers()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    site = args.site.resolve()
    if not (site / 'inputs.json').is_file():
        parser.error('site must be a complete Build_Static.py output')
    bind = ('127.0.0.1', args.port)
    with ThreadingHTTPServer(bind, partial(StaticAssets, directory=site)) as server:
        print(f'http://{bind[0]}:{bind[1]}/', flush=True)
        server.serve_forever()
