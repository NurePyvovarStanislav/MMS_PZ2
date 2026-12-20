"""Локальний сервер навчального застосунку «Хвиля»."""
import argparse
import mimetypes
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from sound import convert, SpeechError

ROOT = Path(__file__).resolve().parent
STATIC = {'/'+p.name:p for p in (ROOT/'web').iterdir() if p.is_file()}
STATIC['/'] = STATIC['/index.html']
STATIC.update({'/samples/'+p.name:p for p in (ROOT/'samples').glob('*.wav')})
LIMIT = 25*1024**2
slots = threading.BoundedSemaphore(2)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, data, mime='text/plain; charset=utf-8', code=200):
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get('Host') == '127.0.0.1:'+str(self.server.server_port)

    def do_GET(self):
        file = STATIC.get(urlsplit(self.path).path)
        if not self.local() or not file:
            return self.send_error(404)
        self.answer(file.read_bytes(), mimetypes.guess_type(file.name)[0] or 'application/octet-stream')

    def do_POST(self):
        url = urlsplit(self.path)
        if not self.local() or self.headers.get('Origin') != 'http://'+self.headers['Host'] or url.path != '/api':
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length',0))
            if not 0 < n <= LIMIT:
                return self.send_error(413)
            params = parse_qs(url.query)
            fmt = params['fmt'][0]
            rate = int(params.get('rate',['128'])[0])
            with slots:
                payload = self.rfile.read(n)
                data = convert(payload,fmt,rate)
            self.answer(data,'text/plain; charset=utf-8' if fmt=='txt' else 'application/octet-stream')
        except SpeechError as e:
            print('ASR:',str(e).split()[0],flush=True)
            self.answer(str(e).encode('utf-8'),code=422)
        except (KeyError,ValueError,RuntimeError,subprocess.SubprocessError,OSError):
            self.answer('Не вдалося обробити файл. Перевірте формат і тривалість.'.encode(),code=422)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    settings = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',settings.port),Handler) as server:
        url = 'http://127.0.0.1:'+str(server.server_port)
        print(url, ' | Ctrl+C = stop', flush=True)
        if not settings.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
