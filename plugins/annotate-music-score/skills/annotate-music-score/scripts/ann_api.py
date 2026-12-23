"""Change review-app comments while the player may be using the app: every change goes through the
running server one comment at a time, under its lock, exactly like the browser does, so a comment the
player posts at the same moment is never overwritten. Never write annotations.json directly while the
server runs.
  from ann_api import put, delete      put(port, id, annotation)   delete(port, id)
  python ann_api.py PORT note ID 'text' [fixed|todo]   (set a comment's status and Claude's note)"""
import json, sys, urllib.request

KEYS = {'doc', 'page', 'box', 'comment', 'resolved', 'status', 'note'}


def _post(port, body):
    host = f'127.0.0.1:{port}'
    req = urllib.request.Request(f'http://{host}/annotations', data=json.dumps(body).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'Origin': 'http://' + host})
    urllib.request.urlopen(req, timeout=10).read()


def rows(port):
    return json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/annotations', timeout=10))


def put(port, aid, a):
    _post(port, {'id': aid, 'annotation': {k: v for k, v in a.items() if k in KEYS}})


def delete(port, aid):
    _post(port, {'id': aid, 'annotation': None})


def up(port):
    try:
        urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=3); return True
    except Exception:
        return False


if __name__ == '__main__' and sys.argv[2] == 'note':
    port, aid, text = sys.argv[1], sys.argv[3], sys.argv[4]
    cur = rows(port)
    full = next(k for k in cur if k.startswith(aid))       # a short id prefix is enough
    a = dict(cur[full], note=text, status=sys.argv[5] if len(sys.argv) > 5 else 'fixed')
    put(port, full, a); print('updated', full)
