"""Find the conductor's coloured marks on a score (scan or PDF) and say which staff and bar each is in.

usage: red_ink.py SCORE.pdf score_bars.json OUT.json [--barmap score_barmap.json] [--pages 3-10] [--hue red|blue|green|any]

Coloured = clearly saturated pixels of the chosen hue (pencil-grey marks can't be told from print;
for those, agents read the score crops directly). Nearby strokes are grouped into one mark. For each
mark: page, bbox (PDF points), the nearest staff (index in score_bars.json) and whether it lies
above, inside or below it, the bar index in that staff, and whether it runs through several staves
(a mark through a whole system is usually meant for everyone).
"""
import json
import sys

import fitz
import numpy as np
from scipy import ndimage

Z = 2.0


def colour_mask(pix, hue):
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3].astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) > 60
    if hue == 'red':
        return sat & (r > g + 50) & (r > b + 40)
    if hue == 'blue':
        return sat & (b > r + 40) & (b > g + 10)
    if hue == 'green':
        return sat & (g > r + 30) & (g > b + 10)
    return sat


def main():
    args = sys.argv[1:]
    pages, hue = None, 'red'
    if '--pages' in args:
        i = args.index('--pages'); a, _, b = args[i + 1].partition('-'); pages = range(int(a), int(b or a) + 1); del args[i:i + 2]
    if '--hue' in args:
        i = args.index('--hue'); hue = args[i + 1]; del args[i:i + 2]
    bm = None
    if '--barmap' in args:
        i = args.index('--barmap'); bm = json.load(open(args[i + 1])); del args[i:i + 2]
    src, bars_json, out = args
    d = fitz.open(src)
    geo = {p['page']: p for p in json.load(open(bars_json))}
    names = {}
    if bm:
        geo.update({p['page']: p for p in bm.get('pages', [])})
        for r in bm['bars']:
            names.setdefault((r['page'], r.get('system', r['staff']), r['k']), []).append((r['mvt'], r['bar']))
    res = []
    for pno in (pages or range(1, len(d) + 1)):
        page = d[pno - 1]
        pix = page.get_pixmap(matrix=fitz.Matrix(Z, Z), alpha=False)
        m = colour_mask(pix, hue)
        staves = geo.get(pno, {}).get('staves', [])
        sp = float(np.median([s['sp'] for s in staves])) if staves else 5.0
        grow = ndimage.binary_dilation(m, np.ones((max(int(.8 * sp * Z), 1),) * 2))
        lab, n = ndimage.label(grow)
        for k, sl in enumerate(ndimage.find_objects(lab), 1):
            ink = m[sl] & (lab[sl] == k)
            if ink.sum() < 6:
                continue
            ys, xs = np.nonzero(ink)
            r = fitz.Rect((sl[1].start + xs.min()) / Z, (sl[0].start + ys.min()) / Z,
                          (sl[1].start + xs.max() + 1) / Z, (sl[0].start + ys.max() + 1) / Z)
            cy, cx = (r.y0 + r.y1) / 2, (r.x0 + r.x1) / 2
            near = sorted(range(len(staves)), key=lambda i: abs((staves[i]['top'] + staves[i]['bot']) / 2 - cy))
            item = dict(page=pno, bbox=[round(v, 1) for v in r], w=round(r.width, 1), h=round(r.height, 1))
            if near:
                s = staves[near[0]]
                item['staff'] = near[0]
                item['where'] = 'above' if cy < s['top'] else 'below' if cy > s['bot'] else 'on'
                item['bar_index'] = max(0, sum(1 for x in s['bars'] if x <= cx) - 1)
                item['spans_staves'] = sum(1 for t in staves if r.y0 < t['bot'] and r.y1 > t['top'])
                nm = names.get((pno, s.get('system', near[0]), item['bar_index']))
                if nm:
                    item['mvt'], item['bar'] = nm[0][0], nm[0][1] if len(nm) == 1 else f'{nm[0][1]}-{nm[-1][1]}'
                if 'system' in s:
                    item['system'] = s['system']
            res.append(item)
    json.dump(res, open(out, 'w'), indent=1)
    print(f'{len(res)} coloured marks -> {out}')


if __name__ == '__main__':
    main()
