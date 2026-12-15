"""Draw what detect_bars found (and, if given, the bar numbers barmap assigned) on page images.

usage: overlay.py PART.pdf bars.json OUTDIR [barmap.json] [--pages 3,4]

Each staff is labelled S0, S1 ... at its left; each detected barline is a red line with its index
(0 = the staff's left edge) above it. With a barmap, every bar shows its number in blue, so a
reviewer can compare it with the printed numbers at a glance.
"""
import json, os, sys
import fitz
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from geom import Geometry

args = sys.argv[1:]
pages = None
if '--pages' in args:
    i = args.index('--pages'); pages = {int(x) for x in args[i + 1].split(',')}; del args[i:i + 2]
pdf, bars_json, out = args[:3]
G = Geometry(pdf, bars_json, args[3] if len(args) > 3 else None)
os.makedirs(out, exist_ok=True)
S = 2.0
try:
    F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 15)
except OSError:
    F = ImageFont.load_default()
names = {}
for r in G.map:
    names.setdefault((r['page'], r['staff'], r['k']), []).append(str(r['bar']))
for pno, P in G.pages.items():
    if pages and pno not in pages:
        continue
    pix = G.d[pno - 1].get_pixmap(matrix=fitz.Matrix(S, S))
    im = Image.frombytes('RGB', (pix.w, pix.h), pix.samples)
    dr = ImageDraw.Draw(im)
    tp = lambda x, y: tuple(v * S for v in G.to_page(pno, x, y))
    for si, s in enumerate(P['staves']):
        dr.text(tp(max(s['x0'] - 22, 1), s['top']), f'S{si}', fill=(0, 140, 0), font=F)
        for i, x in enumerate(s['bars']):
            dr.line([tp(x, s['top'] - 6), tp(x, s['bot'] + 6)], fill=(230, 0, 0), width=3)
            dr.text(tp(x - 4, s['top'] - 26), str(i), fill=(230, 0, 0), font=F)
        for k in range(len(s['bars']) - 1):
            nm = names.get((pno, si, k))
            if nm:
                lab = nm[0] if len(nm) == 1 else f'{nm[0]}-{nm[-1]}'
                dr.text(tp((s['bars'][k] + s['bars'][k + 1]) / 2 - 6, s['bot'] + 5), lab, fill=(0, 60, 230), font=F)
    im.save(os.path.join(out, f'p{pno:02d}.png'))
print('overlays ->', out)
