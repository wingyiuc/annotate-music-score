"""Put a box round every group of marks, carrying the source's own words, so the player can check
each annotation against what the conductor actually wrote. The marks have already been made by
an agent and reviewed by others, so each box starts at level 2, "fixed — please check & resolve".

usage: review_boxes.py WORKDIR [--who "the conductor's name"] [--items items_a.json ...] [--dropped dropped_a.json ...]

Each box shows the source's own words, verbatim, and nothing else to read:
    Conductor — II m. 12
    “Short and light, every note. …”
    Marked: staccato ×8 (bar 12)
--items: the split source (items*.json, each {"mvt", "bars", "to", "text"}) the quotes come from.

Reads WORKDIR/part.pdf, bars.json, barmap.json, marks.json, placed.json, pagesize.json and writes
"fixed" boxes into WORKDIR/annotations.json for the review app:
  * one box per source instruction per staff, round all the marks made for it, with the note
    "<who>: <the source text>" and what was marked;
  * with --dropped, one box at the first bar of every instruction that was deliberately NOT
    marked, with the reason, so the player can catch anything skipped wrongly.
Box ids are stable, so re-running updates the boxes; boxes the player has already commented on
(their comment, or status to do) are left alone (the ids it made are kept in review_boxes_ids.json), and boxes for marks that no longer exist are removed.
"""
import json
import os
import re
import sys
import uuid

import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import Geometry  # noqa: E402

args = sys.argv[1:]
W = args.pop(0)
who = 'Source'
if '--who' in args:
    i = args.index('--who'); who = args[i + 1]; del args[i:i + 2]
lists = {'--items': [], '--dropped': []}
cur_flag = None
for a in args:
    if a in lists:
        cur_flag = a
    elif cur_flag:
        lists[cur_flag].append(a)
dropped = lists['--dropped']
source_items = []
for f in lists['--items']:
    d = json.load(open(f))
    source_items += [it for it in (d if isinstance(d, list) else d.get('items', [])) if it.get('text')]
J = lambda n: json.load(open(os.path.join(W, n)))
G = Geometry(os.path.join(W, 'part.pdf'), os.path.join(W, 'bars.json'), os.path.join(W, 'barmap.json'))
marks = {m['id']: m for m in J('marks.json')['marks']}
sizes = J('pagesize.json')
NS = uuid.UUID('6b1d7a52-58c4-4f0e-9a51-6a3d0c2e9b11')


def norm(page, r, pad=4):
    w, h = sizes[str(page)]
    r = fitz.Rect(r.x0 - pad, r.y0 - pad, r.x1 + pad, r.y1 + pad) & fitz.Rect(0, 0, w, h)
    return [round(r.x0 / w, 5), round(r.y0 / h, 5), round(r.width / w, 5), round(r.height / h, 5)]


def describe(ms):
    out = []
    for m in ms:
        out.append(f"“{m['text']}”" if m.get('text') else
                   f"{m['kind']} ({m.get('target', '')})".replace(' ()', '') if m['kind'] in ('circle', 'cross') else
                   f"{m.get('dir', 'cresc')} hairpin" if m['kind'] == 'hairpin' else m['kind'])
    seen = {}
    for o in out:
        seen[o] = seen.get(o, 0) + 1
    return ', '.join(f'{o} ×{n}' if n > 1 else o for o, n in seen.items())


PREFIX = re.compile(r'^notes:?\s*')
clean = lambda t: PREFIX.sub('', t)
squash = lambda t: re.sub(r'\s+', ' ', t or '').strip()


def where_of(it):
    bars = ', '.join(map(str, it.get('bars') or []))
    to = [t for t in (it.get('to') or []) if t != 'everyone']
    return f"{it.get('mvt', '')}{' m. ' + bars if bars else ''}{' [' + ', '.join(to) + ']' if to else ''}".strip()


WORD = re.compile(r"[a-z0-9]+")


def source_of(why, mark=None):
    """The source instruction a mark came from, so the box can quote it verbatim: an exact match of
    its opening words, else (agents sometimes shorten a quote) the instruction of the same movement
    whose words the mark's note shares most."""
    w = squash(why)
    best = None
    for it in source_items:
        t = squash(it['text'])
        if t and t[:60] in w and (best is None or len(t) > len(squash(best['text']))):
            best = it
    if best or not mark:
        return best
    ww = set(WORD.findall(w.lower()))
    scored = []
    for it in source_items:
        if str(it.get('mvt')) != str(mark.get('mvt')):
            continue
        tw = set(WORD.findall(it['text'].lower()))
        if not tw:
            continue
        sc = len(ww & tw) / len(tw) + (.2 if int(mark.get('bar', -1)) in [int(b) for b in (it.get('bars') or []) if str(b).isdigit()] else 0)
        scored.append((sc, it))
    if scored:
        sc, it = max(scored, key=lambda t: t[0])
        if sc >= .45:
            return it
    return None


def quote(why, mark=None):
    it = source_of(why, mark)
    if it:
        text = re.sub(r'^(m\.\s*[0-9,\s\-f]+)(\[[^\]]*\])?[.:]?\s*', '', squash(it['text']))  # a bar reference copied into the quote
        return f"{who} — {where_of(it)}\n“{text}”"
    if why.lower().startswith('score'):  # score mode: what the conductor drew, and where
        return f"{who}'s score\n{squash(why)}"
    if why.lower().startswith('player'):
        return f"Your request\n“{squash(why.split(':', 1)[-1])}”"
    return f"{who}\n“{squash(clean(why)).split(' -- ')[0]}”"

groups = {}
for p in J('placed.json'):
    m = marks.get(p['id'])
    if not m:
        continue
    b = G.bar(m['mvt'], m['bar'])
    key = (m.get('why', ''), p['page'], b['staff'] if b else -1)
    groups.setdefault(key, []).append((p, m))

boxes = {}
for (why, page, staff), items in groups.items():
    r = fitz.Rect(items[0][0]['rect'])
    for p, _ in items[1:]:
        r |= fitz.Rect(p['rect'])
    ms = [m for _, m in items]
    bars = sorted({m['bar'] for m in ms}, key=lambda x: int(x) if str(x).isdigit() else 0)
    where = f"{ms[0]['mvt']} bar{'s' if len(bars) > 1 else ''} {', '.join(map(str, bars))}"
    aid = str(uuid.uuid5(NS, f'{why}|{page}|{staff}'))
    boxes[aid] = dict(doc='part', page=page, box=norm(page, r), status='fixed', comment='',
                      note=f"{quote(why, ms[0])}\nMarked: {describe(ms)} (bar{'s' if len(bars) > 1 else ''} {', '.join(map(str, bars))})")

for path in dropped:
    d = json.load(open(path))
    for it in (d.get('dropped', []) if isinstance(d, dict) else d):
        bars = it.get('bars') or []
        b = next((G.bar(it.get('mvt'), x) for x in bars if G.bar(it.get('mvt'), x)), None)
        if not b:
            continue
        r = fitz.Rect(G.to_page(b['page'], b['x0'], b['top'] - 3 * b['sp']), G.to_page(b['page'], b['x1'], b['bot'] + 3 * b['sp']))
        aid = str(uuid.uuid5(NS, f"dropped|{it.get('id') or it.get('item')}|{path}"))
        boxes[aid] = dict(doc='part', page=b['page'], box=norm(b['page'], r, 0), status='fixed', comment='',
                          note=f"Not marked: {squash(it.get('reason', ''))}\n{who} — {where_of(it)}\n“{squash(it.get('text', ''))}”")

path = os.path.join(W, 'annotations.json')
ids_path = os.path.join(W, 'review_boxes_ids.json')  # which boxes this script made (the app allows no extra keys)
cur = json.load(open(path)) if os.path.exists(path) else {}
mine = set(json.load(open(ids_path))) if os.path.exists(ids_path) else set()
keep = {k: v for k, v in cur.items() if k not in mine or v.get('status') == 'todo' or v.get('comment')}
json.dump(sorted(mine | set(boxes)), open(ids_path, 'w'))
arch_path = os.path.join(W, 'annotations-archive.json')
archived = set(json.load(open(arch_path))) if os.path.exists(arch_path) else set()
for k, v in boxes.items():
    if k not in keep and k not in archived:  # never bring back what the player resolved
        keep[k] = v
keep = dict(sorted(keep.items(), key=lambda kv: (kv[1]['doc'] != 'part', kv[1]['page'], round(kv[1]['box'][1], 2), kv[1]['box'][0])))  # the app lists them in this order
port = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--port=')), None)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ann_api import up, put, delete, rows
if port and up(port):  # the player may be posting right now: send only what changed, one by one, via the server
    live = rows(port)
    for k, v in keep.items():
        if k not in live and k in cur and k not in boxes:
            continue                      # the player deleted it meanwhile
        if live.get(k) != v and (k not in live or (k in mine and k in boxes and live[k].get('status') != 'todo' and not live[k].get('comment'))):
            put(port, k, v)               # new box, or a box of ours the player has not touched
    for k in live:
        if k in mine and k not in keep:
            delete(port, k)
else:
    json.dump(keep, open(path, 'w'), indent=2, ensure_ascii=False)
print(f"{sum(1 for v in boxes.values() if not v['note'].startswith('Not marked'))} boxes round marks, "
      f"{sum(1 for v in boxes.values() if v['note'].startswith('Not marked'))} for unmarked instructions -> {path}")
