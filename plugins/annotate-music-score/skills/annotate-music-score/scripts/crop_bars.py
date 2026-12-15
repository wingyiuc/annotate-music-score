"""Cut out bars as images, with the note heads numbered, so an agent can say "accent on note 3".

usage: crop_bars.py PDF bars.json barmap.json OUTDIR "II:12-13" ["I:40" ...] [--placed placed.json]

With a score's bars.json/barmap.json (detect_bars --score) each crop is the whole system, so a reviewer
sees the same bars in every instrument.
PDF can be the clean part (to plan marks) or a rendered one (to review them). Each request becomes
OUTDIR/<mvt>_<first>-<last>.png: the bars with a little context either side, bar numbers in blue
under each bar, note heads numbered 1, 2, 3 ... in green above them (the "note" a mark refers to),
and, with --placed, a thin box and id around each placed mark.
"""
import json
import os
import re
import sys

import fitz
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import Geometry  # noqa: E402

args = sys.argv[1:]
placed = []
if '--placed' in args:
    i = args.index('--placed'); placed = json.load(open(args[i + 1])); del args[i:i + 2]
pdf, bars_json, barmap_json, out, *reqs = args
G = Geometry(pdf, bars_json, barmap_json)
os.makedirs(out, exist_ok=True)
S = 3.0
try:
    F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 20)
except OSError:
    F = ImageFont.load_default()

for req in reqs:
    mvt, rng_ = req.rsplit(':', 1)
    a, _, b = rng_.partition('-')
    a, b = int(a), int(b or a)
    by_staff = {}
    for n in range(a, b + 1):
        g = G.bar(mvt, n)
        if g:
            by_staff.setdefault((g['page'], g['staff']), []).append((n, g))
    if not by_staff:
        print(f'{req}: no such bars'); continue
    tiles = []
    for (pno, si), items in by_staff.items():
        sp = items[0][1]['sp']
        x0 = max(min(g['x0'] for _, g in items) - 4 * sp, 0)
        x1 = max(g['x1'] for _, g in items) + 4 * sp
        top, bot = items[0][1]['top'], items[0][1]['bot']
        stv = G.pages[pno]['staves']
        if 'system' in stv[si]:  # a score: show the whole system, every instrument
            mem = [t for t in stv if t.get('system') == stv[si]['system']]
            clip = fitz.Rect(G.to_page(pno, x0, mem[0]['top'] - 7 * sp), G.to_page(pno, x1, mem[-1]['bot'] + 6 * sp)).normalize()
        else:
            clip = fitz.Rect(G.to_page(pno, x0, top - 9 * sp), G.to_page(pno, x1, bot + 9 * sp)).normalize()
        pix = G.d[pno - 1].get_pixmap(matrix=fitz.Matrix(S, S), clip=clip)
        im = Image.frombytes('RGB', (pix.w, pix.h), pix.samples)
        dr = ImageDraw.Draw(im)
        to_im = lambda x, y: ((G.to_page(pno, x, y).x - clip.x0) * S, (G.to_page(pno, x, y).y - clip.y0) * S)
        for n, g in items:
            dr.text(to_im((g['x0'] + g['x1']) / 2 - sp, bot + 6.5 * sp), f'{mvt} {n}', fill=(0, 60, 230), font=F)
            dr.line([to_im(g['x0'], top - 8 * sp), to_im(g['x0'], top - 6.5 * sp)], fill=(0, 60, 230), width=2)
            for i, (hx, hy) in enumerate(G.heads(g) or G.heads(g, need_stem=False), 1):
                dr.text(to_im(hx - .4 * sp, top - 6 * sp), str(i), fill=(0, 150, 0), font=F)
                dr.line([to_im(hx, top - 4.4 * sp), to_im(hx, hy - .9 * sp)], fill=(0, 170, 0), width=1)
        for p in placed:
            if p['page'] != pno:
                continue
            r = fitz.Rect(p['rect'])
            if r.intersects(clip):
                q = [(r.x0 - clip.x0) * S, (r.y0 - clip.y0) * S, (r.x1 - clip.x0) * S, (r.y1 - clip.y0) * S]
                dr.rectangle(q, outline=(255, 140, 0), width=2)
                dr.text((q[0], q[3] + 2), str(p['id']), fill=(255, 120, 0), font=F)
        tiles.append(im)
    W = max(t.width for t in tiles)
    sheet = Image.new('RGB', (W, sum(t.height for t in tiles)), 'white')
    y = 0
    for t in tiles:
        sheet.paste(t, (0, y)); y += t.height
    name = re.sub(r'[^A-Za-z0-9]+', '_', f'{mvt}_{a}-{b}').strip('_') + '.png'
    sheet.save(os.path.join(out, name))
    print(os.path.join(out, name))
