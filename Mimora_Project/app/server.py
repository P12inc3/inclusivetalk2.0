"""Mimora local & mobile-ready server (stdlib + optional cloudflared public tunnel).
Run:  python app/server.py [port]   (default 8765)
"""
import datetime
import gzip
import json
import mimetypes
import re
import socket
import subprocess
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'app'))
sys.path.insert(0, str(ROOT / 'tools'))

import db as DBM
from engine import Engine, detect_lang

PUBLIC = ROOT / 'app' / 'public'
PUBLIC_ROOT = PUBLIC.resolve()
ENGINE = Engine()
SERVER_PORT = 8765
PUBLIC_TUNNEL_URL: str | None = None
_TLS = threading.local()
_STATIC_CACHE: dict[str, tuple[ float, bytes, bytes | None, str, bool ]] = {}
_CACHE_LOCK = threading.Lock()
_COMPRESSIBLE_SUFFIXES = {'.js', '.html', '.css', '.json', '.svg', '.xml', '.txt', '.sigml'}


def safe_print(msg: str) -> None:
    try:
        if sys.stdout is not None:
            print(msg, flush=True)
    except Exception:
        pass
    try:
        log_file = ROOT / 'docs' / 'server.log'
        with open(log_file, 'a', encoding='utf-8', errors='replace') as f:
            f.write(msg + '\n')
    except Exception:
        pass


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'


def conn():
    c = getattr(_TLS, 'db_conn', None)
    if c is None:
        c = DBM.connect()
        _TLS.db_conn = c
    return c


def start_public_tunnel(port: int) -> None:
    """Automatically start a free Cloudflare Quick Tunnel (cloudflared.exe) so phones can connect from ANY network (4G/5G/other Wi-Fi)."""
    global PUBLIC_TUNNEL_URL
    cf_bin = ROOT / 'tools' / 'cloudflared.exe'
    if not cf_bin.exists():
        return

    def _runner():
        global PUBLIC_TUNNEL_URL
        try:
            cflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0x08000000) if sys.platform == 'win32' else 0
            proc = subprocess.Popen(
                [str(cf_bin), 'tunnel', '--url', f'http://127.0.0.1:{port}', '--no-autoupdate'],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                errors='replace',
                creationflags=cflags
            )
            url_re = re.compile(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com')
            if proc.stdout:
                for line in proc.stdout:
                    m = url_re.search(line)
                    if m and not PUBLIC_TUNNEL_URL:
                        PUBLIC_TUNNEL_URL = m.group(0)
                        try:
                            (ROOT / 'docs' / 'PUBLIC_MOBILE_URL.txt').write_text(PUBLIC_TUNNEL_URL + '\n', encoding='utf-8')
                        except Exception:
                            pass
                        safe_print(f'Mimora Public Mobile URL (4G/5G/Any Network): {PUBLIC_TUNNEL_URL}/')
        except Exception as e:
            safe_print(f'Public tunnel warning: {e}')

    t = threading.Thread(target=_runner, daemon=True)
    t.start()


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def _accepts_gzip(self) -> bool:
        return 'gzip' in (self.headers.get('Accept-Encoding') or '').lower()

    def _json(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode('utf8')
        use_gz = len(raw) > 1024 and self._accepts_gzip()
        b = gzip.compress(raw, compresslevel=5) if use_gz else raw
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        if use_gz:
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        g = lambda k, d='': q.get(k, [d])[0]

        if u.path == '/api/health':
            return self._json({'ok': True, 'time': datetime.datetime.now().isoformat()})
        if u.path == '/api/lan_info':
            ip = get_lan_ip()
            lan_url = f'http://{ip}:{SERVER_PORT}/'
            pub_url = (PUBLIC_TUNNEL_URL + '/') if PUBLIC_TUNNEL_URL else None
            return self._json({
                'lan_ip': ip,
                'port': SERVER_PORT,
                'lan_url': lan_url,
                'public_url': pub_url,
                'mobile_url': pub_url or lan_url
            })
        if u.path == '/api/stats':
            return self._json(DBM.stats(conn()))
        if u.path == '/api/detect':
            return self._json({'lang': detect_lang(g('text'))})
        if u.path == '/api/categories':
            c = conn()
            sl = g('sl', 'asl')
            if sl not in DBM.LANGS:
                return self._json({'error': 'bad sl'}, 400)
            cats = set()
            for k in DBM.KINDS:
                cats |= {r[0] for r in c.execute('SELECT DISTINCT category FROM %s' % DBM.table(sl, k))}
            return self._json(sorted(cats))
        if u.path == '/api/search':
            sl = g('sl', 'asl')
            if sl not in DBM.LANGS:
                return self._json({'error': 'bad sl'}, 400)
            rows = DBM.search(conn(), sl, g('q'), g('kind') or None, g('category') or None, int(g('limit', '60')))
            if g('light', '1') == '1':
                for r in rows:
                    r.pop('transcription', None)
            return self._json(rows)
        if u.path == '/api/entry':
            sl = g('sl')
            eid = g('id')
            if sl not in DBM.LANGS:
                return self._json({'error': 'bad sl'}, 400)
            c = conn()
            for k in DBM.KINDS:
                r = c.execute('SELECT * FROM %s WHERE id=?' % DBM.table(sl, k), (eid,)).fetchone()
                if r:
                    d = dict(r)
                    d['kind'] = k
                    return self._json(d)
            return self._json({'error': 'not found'}, 404)
        if u.path == '/api/history':
            rows = [dict(r) for r in conn().execute('SELECT * FROM history ORDER BY id DESC LIMIT 50')]
            return self._json(rows)
        if u.path == '/download/Mimora_Project.zip':
            zip_path = ROOT / 'docs' / 'Mimora_Project.zip'
            if zip_path.is_file():
                data = zip_path.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'application/zip')
                self.send_header('Content-Disposition', 'attachment; filename="Mimora_Project.zip"')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        return self._static(u.path)

    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(n) or b'{}')
        if self.path == '/api/translate':
            text = (body.get('text') or '').strip()
            if not text:
                return self._json({'error': 'empty text'}, 400)
            sl = body.get('target_sl', 'asl')
            src = body.get('source_lang') or None
            mode = body.get('mode') or 'hybrid'
            ui_lang = body.get('ui_lang') or None
            if sl not in DBM.LANGS or (src and src not in ('ru', 'kk', 'en')) or mode not in ('hybrid', 'letters', 'sign') or (ui_lang and ui_lang not in ('ru', 'kk', 'en')):
                return self._json({'error': 'bad params'}, 400)
            MAX_CHARS = 5000
            r = ENGINE.translate(text[:MAX_CHARS], src, sl, mode, ui_lang)
            if len(text) > MAX_CHARS:
                r = dict(r)
                r['notes'] = list(r.get('notes') or []) + [f'Текст длиннее {MAX_CHARS} символов: переведены только первые {MAX_CHARS}.']
            try:
                c = conn()
                c.execute(
                    'INSERT INTO history (ts, source_text, source_lang, target_sl, gloss_line, playable, missing) VALUES (?,?,?,?,?,?,?)',
                    (datetime.datetime.now().isoformat(timespec='seconds'), text[:500], r['source_lang'], sl, r['gloss_line'], r['playable'], r['missing'])
                )
                c.commit()
            except Exception:
                pass
            return self._json(r)
        if self.path == '/api/history/clear':
            c = conn()
            c.execute('DELETE FROM history')
            c.commit()
            return self._json({'ok': True})
        return self._json({'error': 'not found'}, 404)

    def _static(self, path: str):
        raw_unquoted = urllib.parse.unquote(path)
        p = (PUBLIC / raw_unquoted.lstrip('/')).resolve()
        if raw_unquoted in ('', '/'):
            p = (PUBLIC / 'index.html').resolve()
        if PUBLIC_ROOT not in p.parents and p != PUBLIC_ROOT or not p.is_file():
            # Also allow serving /assets/signs/... directly from ROOT / 'assets' / 'signs' if requested
            alt_p = (ROOT / raw_unquoted.lstrip('/')).resolve()
            assets_root = (ROOT / 'assets').resolve()
            if (assets_root in alt_p.parents or alt_p == assets_root) and alt_p.is_file():
                p = alt_p
            else:
                self.send_response(404)
                self.send_header('Content-Length', '9')
                self.end_headers()
                self.wfile.write(b'not found')
                return

        key = str(p)
        mtime = p.stat().st_mtime
        cached = _STATIC_CACHE.get(key)
        if cached is None or cached[0] != mtime:
            raw = p.read_bytes()
            t = mimetypes.guess_type(key)[0] or 'application/octet-stream'
            if p.suffix == '.js':
                t = 'text/javascript'
            ctype = t + ('; charset=utf-8' if t.startswith('text') or 'json' in t else '')
            gz_bytes = gzip.compress(raw, compresslevel=6) if (p.suffix.lower() in _COMPRESSIBLE_SUFFIXES and len(raw) > 512) else None
            is_cwa_asset = '/cwa/avatars/' in path or path.endswith('/allcsa.js') or path.endswith('.png')
            with _CACHE_LOCK:
                _STATIC_CACHE[key] = (mtime, raw, gz_bytes, ctype, is_cwa_asset)
            cached = _STATIC_CACHE[key]

        _, raw, gz_bytes, ctype, is_cwa_asset = cached
        use_gz = gz_bytes is not None and self._accepts_gzip()
        payload = gz_bytes if use_gz else raw

        self.send_response(200)
        self.send_header('Content-Type', ctype)
        if use_gz:
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'public, max-age=3600' if is_cwa_asset else 'no-cache')
        self.end_headers()
        self.wfile.write(payload)


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    SERVER_PORT = port
    lan_ip = get_lan_ip()
    start_public_tunnel(port)
    safe_print(f'Mimora on http://localhost:{port}/  (Local Wi-Fi: http://{lan_ip}:{port}/)')
    srv = ThreadingHTTPServer(('0.0.0.0', port), H)
    srv.daemon_threads = True
    srv.serve_forever()
