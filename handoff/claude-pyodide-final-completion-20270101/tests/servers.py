"""Test servers: static site on 127.0.0.1:<port> and an HTTPS cache standing in for the two fixed CDN hosts."""
import http.server, functools, ssl, sys, threading
from pathlib import Path
site, cache, tls, port, tport, log = sys.argv[1:7]
class Site(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'application/javascript', '.mjs': 'application/javascript', '.wasm': 'application/wasm', '.json': 'application/json'}
    def log_message(self, *a):
        with open(log, 'a') as f: f.write('SITE ' + self.requestline + ' ' + str(a[1] if len(a) > 1 else '') + '\n')
class CDN(http.server.SimpleHTTPRequestHandler):
    extensions_map = Site.extensions_map
    def translate_path(self, p): return str(Path(cache) / p.split('?')[0].rsplit('/', 1)[-1])
    def end_headers(self): self.send_header('Access-Control-Allow-Origin', '*'); super().end_headers()
    def log_message(self, *a):
        with open(log, 'a') as f: f.write('CDN ' + self.headers.get('Host', '') + ' ' + self.requestline + ' ' + str(a[1] if len(a) > 1 else '') + '\n')
a = http.server.ThreadingHTTPServer(('127.0.0.1', int(port)), functools.partial(Site, directory=site))
b = http.server.ThreadingHTTPServer(('127.0.0.1', int(tport)), CDN)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(tls + '/cert.pem', tls + '/key.pem'); b.socket = ctx.wrap_socket(b.socket, server_side=True)
threading.Thread(target=b.serve_forever, daemon=True).start()
a.serve_forever()
