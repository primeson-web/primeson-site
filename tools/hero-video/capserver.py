"""Отдаёт файлы из www/ и сохраняет присланные кадры (POST /frame?i=N, тело = PNG) в frames/."""
import base64, os, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
WWW = os.path.join(ROOT, 'www')
FRAMES = os.path.join(ROOT, 'frames')
os.makedirs(FRAMES, exist_ok=True)


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=WWW, **k)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != '/frame':
            self.send_error(404)
            return
        i = int(parse_qs(u.query)['i'][0])
        name = parse_qs(u.query).get('name', ['f'])[0]
        body = self.rfile.read(int(self.headers['Content-Length']))
        if body.startswith(b'data:'):
            body = base64.b64decode(body.split(b',', 1)[1])
        with open(os.path.join(FRAMES, f'{name}{i:05d}.png'), 'wb') as f:
            f.write(body)
        self.send_response(204)
        self.end_headers()

    def log_message(self, *a):
        pass


ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8123), H).serve_forever()
