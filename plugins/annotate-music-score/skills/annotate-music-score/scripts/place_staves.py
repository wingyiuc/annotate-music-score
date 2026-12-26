"""Put newly engraved staves on a page of the part in place of the old ones (transposed passages).

usage: place_staves.py IN.pdf SPEC.json OUT.pdf

SPEC.json (all positions in points on IN.pdf, y down):
{"erase":  [{"page": 16, "box": [50, 116, 684, 262]}],                      whited out first
 "staves": [{"page": 16, "pdf": "v1-1.pdf", "x": 95.3, "y": 132.3,          top-left of the old staff lines
             "height": 19, "width": 537}],                                  old staff: line 1 to line 5; left to right
 "text":   [{"page": 16, "xy": [48, 144], "text": "in B-flat", "size": 10, "bold": true}]}

Each staves "pdf" holds one engraved system (see references/transpose.md). It is scaled so its staff
matches "height"; if its width then misses "width" by more than 1%, that is reported: engrave it again
with another line-width rather than stretching it. IN.pdf is never changed.
"""
import json, os, sys
import fitz

src, spec, out = sys.argv[1:4]
if os.path.abspath(src) == os.path.abspath(out):
    sys.exit('OUT must be a new file')
S = json.load(open(spec))
here = os.path.dirname(os.path.abspath(spec))
d = fitz.open(src)
for e in S.get('erase', []):
    d[e['page'] - 1].draw_rect(fitz.Rect(*e['box']), color=None, fill=(1, 1, 1))
bad = 0
for s in S.get('staves', []):
    q = fitz.open(os.path.join(here, s['pdf']))
    if len(q) != 1:
        sys.exit(f"{s['pdf']} has {len(q)} pages: one engraved system per file")
    pg = q[0]
    lines = [x['rect'] for x in pg.get_drawings() if x['rect'].width > .5 * pg.rect.width and x['rect'].height < 2]
    ys = sorted({round((r.y0 + r.y1) / 2, 1) for r in lines})
    if len(ys) != 5:
        sys.exit(f"{s['pdf']}: found {len(ys)} staff lines, not 5: the music must fit on one system")
    x0, x1 = min(r.x0 for r in lines), max(r.x1 for r in lines)
    z = s['height'] / (ys[4] - ys[0]) if s.get('height') else 1.0
    r = pg.rect
    d[s['page'] - 1].show_pdf_page(fitz.Rect(s['x'] - x0 * z, s['y'] - ys[0] * z, s['x'] + (r.width - x0) * z, s['y'] + (r.height - ys[0]) * z), q, 0, overlay=True)
    w = (x1 - x0) * z
    msg = f"{s['pdf']} -> page {s['page']}, scale {z:.3f}, width {w:.1f}"
    if s.get('width') and abs(w - s['width']) > .01 * s['width']:
        msg += f"  CHECK: the old staff is {s['width']} wide; set line-width to {s['width'] / z:.0f}\\pt"; bad += 1
    print(msg)
for t in S.get('text', []):
    d[t['page'] - 1].insert_text(fitz.Point(*t['xy']), t['text'], fontname='tibo' if t.get('bold') else 'tiro', fontsize=t.get('size', 10))
d.save(out, garbage=3, deflate=True)
print(f'{out}: ' + ('fix the CHECK lines' if bad else 'ok'))
