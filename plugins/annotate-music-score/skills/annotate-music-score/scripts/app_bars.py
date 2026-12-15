"""Pair the score's bars with the part's for the review app's "Follow pointer" (score mode).

usage: app_bars.py part.pdf part_bars.json part_barmap.json score.pdf score_bars.json score_barmap.json WORKDIR

Writes WORKDIR/app_bars.json: [[mvt, bar, score_page, score_box, part_page, part_box, rest, k], ...]
with boxes as page fractions [x, y, w, h]; a bar in a multi-bar rest has rest = its length and k = its
place in it. Bars are paired by movement and number.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import Geometry  # noqa: E402

pp, pb, pm, sp_, sb, sm, W = sys.argv[1:8]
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


out, ks = [], {}
for r in P.map:
    g, s = P.bar(r['mvt'], r['bar']), S.bar(r['mvt'], r['bar'])
    if not g or not s:
        continue
    key = (r['page'], r['staff'], r['k'])
    k = ks.get(key, 0); ks[key] = k + 1
    out.append([r['mvt'], r['bar'], s['page'], box(S, s), g['page'], box(P, g), g['rest'], k])
json.dump(out, open(os.path.join(W, 'app_bars.json'), 'w'), separators=(',', ':'))
print(f'{len(out)} bars paired -> {W}/app_bars.json')
