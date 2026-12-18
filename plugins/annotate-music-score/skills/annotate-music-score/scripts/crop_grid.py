"""A bar with a coordinate grid, for reading note heads by eye where the head finder fails
(dense beamed sixteenths, ledger lines, flags). Ticks every 5 points, labels every 10, in the
renderer's own frame, so a head read off the image goes straight into a mark as
"head": [x, y] (with "stem": "up"/"down").

usage: crop_grid.py PART.pdf bars.json barmap.json MVT BAR OUT.png [--grey]

--grey: the page as it is (grey levels kept), to tell faint pencil from print. Exact on pages with
no skew (an assembled part); on a skewed scan the grid is approximate.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import Geometry, Z  # noqa: E402


def main(part, bars, barmap, mvt, bar, out, grey=False):
    G = Geometry(part, bars, barmap)
    b = G.bar(mvt, int(bar))
    if not b:
        sys.exit(f"{mvt} bar {bar} is not in the bar map")
    d = G.dark(b['page'])
    x0, x1 = b['x0'] - 2 * b['sp'], b['x1'] + 2 * b['sp']
    y0, y1 = b['top'] - 5 * b['sp'], b['bot'] + 5 * b['sp']
    sub = d[int(y0 * Z):int(y1 * Z), max(int(x0 * Z), 0):int(x1 * Z)]
    im = Image.fromarray(((1 - sub.astype(float)) * 255).astype('uint8')).convert('RGB')
    if grey:
        pix = G.d[b['page'] - 1].get_pixmap(matrix=fitz.Matrix(Z, Z), clip=fitz.Rect(max(x0, 0), y0, x1, y1))
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    dr = ImageDraw.Draw(im)
    for xv in np.arange(np.ceil(x0 / 5) * 5, x1, 5):
        X = int((xv - x0) * Z)
        dr.line([(X, 0), (X, 4 if xv % 10 else 8)], fill=(220, 0, 0))
        if xv % 10 == 0:
            dr.text((X + 1, 0), str(int(xv)), fill=(220, 0, 0))
    for yv in np.arange(np.ceil(y0 / 5) * 5, y1, 5):
        Y = int((yv - y0) * Z)
        dr.line([(0, Y), (4 if yv % 10 else 8, Y)], fill=(0, 0, 220))
        if yv % 10 == 0:
            dr.text((9, Y - 5), str(int(yv)), fill=(0, 0, 220))
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(out)
    print(f"{out}: page {b['page']}, bar x0 {b['x0']:.1f}, x1 {b['x1']:.1f}, staff top {b['top']:.1f}, "
          f"bottom {b['bot']:.1f}, space {b['sp']:.2f}  (erase_rel = ((x - x0) / space, (y - top) / space))")


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--grey']
    if len(args) != 6:
        sys.exit(__doc__)
    main(*args, grey='--grey' in sys.argv)
