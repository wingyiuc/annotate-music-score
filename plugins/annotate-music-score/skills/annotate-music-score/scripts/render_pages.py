"""Render a PDF's pages as JPEGs for the review app (and write their sizes in points).

usage: render_pages.py IN.pdf WORKDIR/part|WORKDIR/score [height_px=2400]
"""
import json, os, sys
import fitz

src, out = sys.argv[1:3]
H = int(sys.argv[3]) if len(sys.argv) > 3 else 2400
os.makedirs(out, exist_ok=True)
d = fitz.open(src)
sizes = {}
for i, p in enumerate(d, 1):
    z = H / p.rect.height
    p.get_pixmap(matrix=fitz.Matrix(z, z)).pil_save(os.path.join(out, f'p-{i}.jpg'), quality=88)
    sizes[i] = [p.rect.width, p.rect.height]
if os.path.basename(os.path.normpath(out)) == 'part':
    json.dump(sizes, open(os.path.join(os.path.dirname(os.path.normpath(out)), 'pagesize.json'), 'w'))
print(f'{len(d)} pages -> {out}')
