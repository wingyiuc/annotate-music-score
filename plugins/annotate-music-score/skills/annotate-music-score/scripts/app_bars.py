"""The bar map the review app's pointer uses: hover anywhere and see which bar you are on.

usage: app_bars.py part.pdf part_bars.json part_barmap.json WORKDIR                     (part only)
       app_bars.py part.pdf part_bars.json part_barmap.json score.pdf score_bars.json score_barmap.json WORKDIR

With a score, every part bar is paired with its score bar (by movement and number), so hovering a
bar in one pane turns the other to the same bar. Without one, the part's bars alone give the
"<movement> · bar <n>" label and box under the mouse. Always run it before starting the app.

In a full score the pointer boxes the player's own staff, not the whole system. Which staff that is comes
from WORKDIR/score_staves.json, one entry per system of every page:
    {"page": 4, "system": 0, "staff": 2, "name": "Clarinet", "player": true}
staff = the S number on the score overlay. Where the detector merged or missed the player's staff, add
"top": <y of its top line, in points, in the frame of score_bars.json>. Entries without "player" are ignored.

Writes WORKDIR/app_bars.json: [[mvt, bar, score_page, score_box, part_page, part_box, rest, k, staff_box], ...]
with boxes as page fractions [x, y, w, h]; a bar in a multi-bar rest has rest = its length and k = its
place in it. score_box is the whole system (where the mouse may be), staff_box the player's staff in it (what
is drawn; null when score_staves.json doesn't name it, and the app then falls back to the whole system). Bars are paired by movement and number.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import Geometry  # noqa: E402

args = sys.argv[1:]
if len(args) == 4:
    pp, pb, pm, W = args
    P, S = Geometry(pp, pb, pm), None
else:
    pp, pb, pm, sp_, sb, sm, W = args[:7]
    P, S = Geometry(pp, pb, pm), Geometry(sp_, sb, sm)


def box(G, g):
    """The bar as a page fraction. In a score the box spans the whole system (every instrument)."""
    page = G.d[g['page'] - 1].rect
    top, bot = g['top'], g['bot']
    st = G.pages[g['page']]['staves']
    if 'system' in st[g['staff']]:
        mem = [t for t in st if t.get('system') == st[g['staff']]['system']]
        top, bot = mem[0]['top'], mem[-1]['bot']
    a, b = G.to_page(g['page'], g['x0'], top - 2.5 * g['sp']), G.to_page(g['page'], g['x1'], bot + 2.5 * g['sp'])
    return [round(a.x / page.width, 5), round(a.y / page.height, 5), round((b.x - a.x) / page.width, 5), round((b.y - a.y) / page.height, 5)]


def staff_box(G, g):
    """The bar on the player's own staff of the score."""
    st, page = G.pages[g['page']]['staves'], G.d[g['page'] - 1].rect
    sy = st[g['staff']].get('system')
    if sy is None or sum(t.get('system') == sy for t in st) == 1:
        return box(G, g)                                  # the reference is itself a single part
    e = mine.get((g['page'], sy))
    if not e:
        return None
    sps = sorted(t['sp'] for t in st)
    sp = sps[len(sps) // 2]
    if 'top' in e:
        top = e['top']
    else:
        s = st[e['staff']]
        if s.get('system') != sy:
            sys.exit(f"score_staves.json: page {g['page']} S{e['staff']} is not in system {sy}")
        top, h = s['top'], s['bot'] - s['top']
        if not 3 * sp <= h <= 5 * sp:                     # a band detected too tall or too thin
            top = G._refit(g['page'], s, sp)[0]
    a, b = G.to_page(g['page'], g['x0'], top - 2.5 * sp), G.to_page(g['page'], g['x1'], top + 6.5 * sp)
    return [round(a.x / page.width, 5), round(a.y / page.height, 5), round((b.x - a.x) / page.width, 5), round((b.y - a.y) / page.height, 5)]


sf = os.path.join(W, 'score_staves.json')
mine = {(e['page'], e['system']): e for e in json.load(open(sf)) if e.get('player')} if S and os.path.exists(sf) else {}
out, ks = [], {}
for r in P.map:
    g = P.bar(r['mvt'], r['bar'])
    s = S.bar(r['mvt'], r['bar']) if S else None
    if not g or (S and not s):
        continue
    key = (r['page'], r['staff'], r['k'])
    k = ks.get(key, 0); ks[key] = k + 1
    out.append([r['mvt'], r['bar'], s['page'] if s else None, box(S, s) if s else None, g['page'], box(P, g), g['rest'], k, staff_box(S, s) if s else None])
json.dump(out, open(os.path.join(W, 'app_bars.json'), 'w'), separators=(',', ':'))
print(f"{len(out)} bars {'paired' if S else 'mapped'} -> {W}/app_bars.json")
lost = sorted({r[2] for r in out if r[2] and not r[8]})
if lost:
    print(f"CHECK: the player's staff is not named on score pages {lost}, so the pointer boxes the whole system there: "
          'add "player": true entries to score_staves.json and run this again')
