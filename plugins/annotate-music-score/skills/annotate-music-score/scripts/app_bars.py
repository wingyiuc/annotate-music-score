"""The bar map the review app's pointer uses: hover anywhere and see which bar you are on.

usage: app_bars.py part.pdf part_bars.json part_barmap.json WORKDIR                     (part only)
       app_bars.py part.pdf part_bars.json part_barmap.json score.pdf score_bars.json score_barmap.json WORKDIR

With a score, every part bar is paired with its score bar (by movement and number), so hovering a
bar in one pane turns the other to the same bar. Without one, the part's bars alone give the
"<movement> · bar <n>" label and box under the mouse. Always run it before starting the app.

Writes WORKDIR/app_bars.json: [[mvt, bar, score_page, score_box, part_page, part_box, rest, k], ...]
with boxes as page fractions [x, y, w, h]; a bar in a multi-bar rest has rest = its length and k = its
place in it. Bars are paired by movement and number.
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


out, ks = [], {}
for r in P.map:
    g = P.bar(r['mvt'], r['bar'])
    s = S.bar(r['mvt'], r['bar']) if S else None
    if not g or (S and not s):
        continue
    key = (r['page'], r['staff'], r['k'])
    k = ks.get(key, 0); ks[key] = k + 1
    out.append([r['mvt'], r['bar'], s['page'] if s else None, box(S, s) if s else None, g['page'], box(P, g), g['rest'], k])
json.dump(out, open(os.path.join(W, 'app_bars.json'), 'w'), separators=(',', ':'))
print(f"{len(out)} bars {'paired' if S else 'mapped'} -> {W}/app_bars.json")
