"""Local review app: the annotated part (and, in score mode, the conductor's score beside it), with
comment boxes and the list of findings to review underneath.

usage: server.py WORKDIR [PORT]      then open http://127.0.0.1:PORT/?view=side-by-side

WORKDIR holds:
  part/p-1.jpg ...         rendered pages of the annotated part        (render_pages.py)
  score/p-1.jpg ...        optional: the marked score; without it the score side is hidden
  app.json                 optional: {"title": "Symphony No. 2 · Horn 3", "part": "Horn 3",
                                      "score": "Conductor"}
  app_bars.json            optional, score mode: score bar <-> part bar boxes (app_bars.py). With it,
                           the score and part are linked by a pointer: hover a bar in one pane and
                           the other turns to it and boxes the same bar; clicking a comment points
                           at its bars in the other pane ('Follow pointer' toggles the page turning)
  annotations.json         comments / review boxes (review_boxes.py writes the first ones)
  annotations-archive.json resolved ones
The bar pointer is required: the server refuses to start without app_bars.json (or with an empty
one), shows a red banner when it is stale or misses part pages, and GET /health reports it.
Two levels, then the archive:
  todo   level 1 — a finding, fix needed (the player's comment, or a reviewer's finding)
  fixed  level 2 — Claude (or an agent) made the fix; the player checks it. Wrong again -> todo.
                   Right -> resolved, which moves it to annotations-archive.json (shown on request).
Agent-made marks that already went through an agent review start at fixed.
Only answers requests to localhost.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit
import datetime, json, math, os, re, shutil, sys, uuid

app = Path(__file__).resolve().parent
base = Path(sys.argv[1]).resolve()
port = int(sys.argv[2]) if len(sys.argv) > 2 else 18770
state = base / 'annotations.json'
archive = base / 'annotations-archive.json'
lock = Lock()


def page_file(d, n):
    for name in (f'p-{n}.jpg', f'p-{n:02d}.jpg'):
        if (base / d / name).exists():
            return base / d / name
    return None


def count(d):
    n = 0
    while page_file(d, n + 1):
        n += 1
    return n


def config():
    c = json.loads((base / 'app.json').read_text()) if (base / 'app.json').exists() else {}
    part, score = c.get('part', 'Part'), c.get('score', 'Conductor')
    title = c.get('title', f'{part} · annotations')
    return title, part, score


def pointer_status():
    """Is the bar pointer usable? It must exist, cover the part's pages and be newer than them."""
    f = base / 'app_bars.json'
    if not f.exists():
        return {'ok': False, 'error': 'no app_bars.json: run scripts/app_bars.py before starting the app'}
    try:
        rows = json.loads(f.read_text())
    except ValueError:
        return {'ok': False, 'error': 'app_bars.json is not valid JSON: rerun scripts/app_bars.py'}
    if not rows:
        return {'ok': False, 'error': 'app_bars.json has no bars: build the bar map (step 2), then rerun app_bars.py'}
    n = count('part')
    covered = {r[4] for r in rows if r[4]}
    missing = [k for k in range(1, n + 1) if k not in covered]
    paired = sum(1 for r in rows if r[2]) if count('score') else len(rows)
    imgs = [g.stat().st_mtime for d in ('part', 'score') if (base / d).exists() for g in (base / d).glob('p-*.jpg')]
    stale = bool(imgs) and max(imgs) > f.stat().st_mtime + 1
    warn = []
    if missing:
        warn.append(f'part pages with no bars: {missing}')
    if stale:
        warn.append('page images are newer than app_bars.json: rerun app_bars.py after every rebuild')
    unnamed = sorted({r[2] for r in rows if len(r) > 8 and r[2] and not r[8]})
    if unnamed:
        warn.append(f"the player's staff is not named on score pages {unnamed}: add it to score_staves.json, rerun app_bars.py")
    return {'ok': not warn, 'bars': len(rows), 'paired': paired, 'part_pages': n, 'warnings': warn}


def page_html():
    title, part, score = config()
    counts = {'score': count('score'), 'part': count('part')}
    js = lambda s: s.replace('\\', '\\\\').replace("'", "\\'").replace('<', '\\u003c')
    html = (app / 'index.html').read_text(encoding='utf-8')
    bars = (base / 'app_bars.json').read_text() if (base / 'app_bars.json').exists() else '[]'
    html = html.replace('__BARS__', bars, 1)
    html = (html.replace('__COUNTS__', json.dumps(counts)).replace('__SCORENAME__', js(score))
            .replace('__STOREKEY__', js('ams-' + re.sub(r'\W+', '-', title.lower()) + '-drafts-v1'))
            .replace('__FILE__', js(f'{title} - boxed comments.json'))
            .replace('__NSCORE__', str(max(counts['score'], 1))).replace('__SCORESTART__', '1' if counts['score'] < 3 else '3')
            .replace('__NPART__', str(counts['part'])).replace('__SCORELONG__', f'{score}’s score').replace('__TITLE__', title).replace('__PART__', part))
    st = pointer_status()
    if not st['ok']:  # never let a broken pointer pass silently: a red banner the player can't miss
        msg = st.get('error') or '; '.join(st['warnings'])
        banner = json.dumps('Bar pointer not ready: ' + msg).replace('<', '\\u003c')
        html = html.replace('</title>', '</title><script>addEventListener("DOMContentLoaded",()=>{const b=document.createElement("div");'
                            'b.id="pointer-banner";b.style.cssText="background:#b00020;color:#fff;padding:8px 14px;font:600 14px system-ui";'
                            'b.textContent=' + banner + ';document.body.prepend(b)})</script>', 1)
    if not counts['score']:  # notes or self mode: part only
        html = html.replace('</title>', '</title><style>.duo{grid-template-columns:minmax(0,1fr)!important}#score{display:none!important}</style>', 1)
    return html.encode('utf-8'), counts


def load():
    rows = json.loads(state.read_text()) if state.exists() else {}
    for a in rows.values():  # older files: "review" findings are fixes waiting for the player
        if a.get('status') == 'review':
            a['status'] = 'fixed'
    return rows


def load_archive():
    return json.loads(archive.read_text()) if archive.exists() else {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def allowed(self):
        return self.headers.get('Host') in {f'localhost:{port}', f'127.0.0.1:{port}'}

    def send(self, content, typ):
        self.send_response(200)
        self.send_header('Content-Type', typ)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path == '/':
            return self.send(page_html()[0], 'text/html; charset=utf-8')
        if path == '/annotations':
            return self.send(json.dumps(load()).encode(), 'application/json')
        if path == '/archive':
            return self.send(json.dumps(load_archive()).encode(), 'application/json')
        if path == '/health':
            return self.send(json.dumps(pointer_status()).encode(), 'application/json')
        if path == '/version':
            imgs = [f.stat().st_mtime_ns for d in ('part', 'score') if (base / d).exists() for f in (base / d).glob('p-*.jpg')]
            ann = str(state.stat().st_mtime_ns) if state.exists() else '0'
            return self.send(json.dumps({'img': str(max(imgs, default=0)), 'ann': ann}).encode(), 'application/json')
        m = re.fullmatch(r'/page/(part|score)/(\d{1,4})', path)
        if m:
            f = page_file(m.group(1), int(m.group(2)))
            if f:
                self.send_response(200); self.send_header('Content-Type', 'image/jpeg')
                self.send_header('Cache-Control', 'no-cache')
                self.send_header('Content-Length', str(f.stat().st_size)); self.end_headers()
                with f.open('rb') as src:
                    shutil.copyfileobj(src, self.wfile)
                return
        self.send_error(404)

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin') != 'http://' + self.headers['Host']:
            return self.send_error(403)
        if self.path != '/annotations':
            return self.send_error(404)
        counts = {'score': count('score'), 'part': count('part')}
        try:
            size = int(self.headers['Content-Length'])
            if not 0 < size <= 60000 or self.headers.get_content_type() != 'application/json':
                raise ValueError
            data = json.loads(self.rfile.read(size))
            key = str(uuid.UUID(data['id']))
            a = data['annotation']
            if a is not None:
                if not isinstance(a, dict) or not {'doc', 'page', 'box', 'comment'} <= set(a) <= {'doc', 'page', 'box', 'comment', 'resolved', 'status', 'note'}:
                    raise ValueError
                if a.get('status') not in (None, 'fixed', 'todo') or not isinstance(a.get('note', ''), str) or len(a.get('note', '')) > 4000:
                    raise ValueError
                if 'resolved' in a and a['resolved'] is not True:
                    raise ValueError
                if a['doc'] not in counts or type(a['page']) is not int or not 1 <= a['page'] <= counts[a['doc']]:
                    raise ValueError
                if not isinstance(a['comment'], str) or len(a['comment']) > 8000:
                    raise ValueError
                if not isinstance(a['box'], list) or len(a['box']) != 4:
                    raise ValueError
                x, y, w, h = a['box']
                if not all(type(v) in (int, float) and math.isfinite(v) for v in a['box']):
                    raise ValueError
                if min(x, y) < 0 or min(w, h) <= 0 or x + w > 1.000001 or y + h > 1.000001:
                    raise ValueError
        except (TypeError, ValueError, KeyError, AttributeError):
            return self.send_error(400)
        with lock:
            rows = load()
            if a is None:
                rows.pop(key, None)
            elif a.get('resolved'):
                rows.pop(key, None)
                arch = load_archive()
                a['resolved'] = {'date': datetime.date.today().isoformat(), 'by': 'player'}
                arch[key] = a
                tmp = archive.with_suffix('.tmp'); tmp.write_text(json.dumps(arch, ensure_ascii=False, indent=2)); os.replace(tmp, archive)
            else:
                rows[key] = a
                arch = load_archive()
                if arch.pop(key, None) is not None:  # reopened
                    tmp = archive.with_suffix('.tmp'); tmp.write_text(json.dumps(arch, ensure_ascii=False, indent=2)); os.replace(tmp, archive)
            tmp = state.with_suffix('.tmp'); tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2)); os.replace(tmp, state)
        self.send(b'{}', 'application/json')


if __name__ == '__main__':
    st = pointer_status()
    if 'error' in st:  # the pointer is part of every hand-over: refuse to start without it
        sys.exit('REFUSING TO START: ' + st['error'] + '\n(see SKILL.md, "Hand over": bar map -> app_bars.py -> server)')
    for w in st['warnings']:
        print('WARNING:', w)
    print(f"pointer: {st['bars']} bars, {st['paired']} paired, {st['part_pages']} part pages")
    print(f'review app on http://127.0.0.1:{port}/?view=side-by-side  (work dir {base})')
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
