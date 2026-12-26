"""Shared geometry: where a bar is on the page, and where its notes are.

    from geom import Geometry
    G = Geometry('part.pdf', 'bars.json', 'barmap.json')
    b = G.bar('No. 4', 62)      # dict(page, x0, x1, top, bot, sp, staff) in the deskewed frame
    G.heads(b)                  # [(x, y), ...] note heads, left to right (deskewed frame)
    G.to_page(b['page'], x, y)  # -> page point for drawing

bars.json comes from detect_bars.py; barmap.json (build_barmap.py) names every detected bar:
  {"bars": [{"page", "staff", "k", "mvt", "bar"}, ...]}   k = index of the bar inside the staff
A multi-bar rest is one detected bar that carries several numbers; barmap lists each number with the
same (page, staff, k).
"""
import json
import math
import fitz
import numpy as np
from scipy import ndimage

Z = 3.0


class Geometry:
    def __init__(self, pdf, bars_json, barmap_json=None):
        self.d = fitz.open(pdf)
        self.pages = {p['page']: p for p in json.load(open(bars_json))}
        self.map = []
        if barmap_json:
            bm = json.load(open(barmap_json))
            self.map = bm['bars']
            self.pages.update({p['page']: p for p in bm.get('pages', [])})  # barlines as corrected
        self._dark = {}

    # ---- frames -------------------------------------------------------------------------------
    def to_page(self, pno, x, y):
        """deskewed frame -> page coordinates (inverse of the rotation detect_bars applied)."""
        p = self.pages[pno]
        a = math.radians(p.get('skew', 0))
        cx, cy = p.get('centre', (0, 0))
        dx, dy = x - cx, y - cy
        # detect_bars rotated by +a: rotated = R(a)(orig - c) + c, with (row, col) = (y, x)
        oy = dy * math.cos(a) + dx * math.sin(a)
        ox = -dy * math.sin(a) + dx * math.cos(a)
        return fitz.Point(cx + ox, cy + oy)

    # ---- bars ---------------------------------------------------------------------------------
    def bar(self, mvt, bar):
        rows = [r for r in self.map if str(r['mvt']) == str(mvt) and str(r['bar']) == str(bar)]
        if not rows:
            return None
        r = rows[0]
        s = self.pages[r['page']]['staves'][r['staff']]
        x0, x1 = s['bars'][r['k']], s['bars'][r['k'] + 1]
        n_rest = sum(1 for q in self.map if (q['page'], q['staff'], q['k']) == (r['page'], r['staff'], r['k']))
        # a staff whose line spacing was mis-measured (e.g. every other line) would make marks the wrong
        # size: use the page's usual spacing when this one is far off it
        sps = sorted(t['sp'] for t in self.pages[r['page']]['staves'])
        med = sps[len(sps) // 2]
        top, bot, sp = s['top'], s['bot'], s['sp']
        if not 0.75 * med <= sp <= 1.3 * med:
            top, bot, sp = self._refit(r['page'], s, med)
        return dict(page=r['page'], staff=r['staff'], k=r['k'], x0=x0, x1=x1, top=top, bot=bot,
                    sp=sp, rest=n_rest, first_in_staff=r['k'] == 0)

    def _refit(self, pno, s, sp):
        """Find the real five lines (spacing sp) inside a band detected too tall: the window whose line
        rows are darkest across the staff."""
        d = self.dark(pno)
        xa, xb = int(s['x0'] * Z), int(s['x1'] * Z)
        best = None
        y = s['top'] - sp
        while y + 4 * sp <= s['bot'] + sp:
            score = sum(d[int((y + k * sp) * Z) - 1:int((y + k * sp) * Z) + 2, xa:xb].any(0).mean() for k in range(5))
            if best is None or score > best[0]:
                best = (score, y)
            y += 0.25
        t = best[1] if best else (s['top'] + s['bot']) / 2 - 2 * sp  # a slanted scan can leave a band too thin to search
        return t, t + 4 * sp, sp

    # ---- pixels -------------------------------------------------------------------------------
    def dark(self, pno):
        if pno not in self._dark:
            pix = self.d[pno - 1].get_pixmap(matrix=fitz.Matrix(Z, Z), colorspace=fitz.csGRAY, alpha=False)
            g = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w) < 150
            a = self.pages[pno].get('skew', 0)
            if abs(a) >= 0.1:
                g = ndimage.rotate(g.astype(np.uint8), a, reshape=False, order=0).astype(bool)
            self._dark[pno] = g
        return self._dark[pno]

    def stem(self, b, head):
        """'up' / 'down' / None for the note at `head`. See stem_info."""
        return self.stem_info(b, head)[0]

    def stem_tip(self, b, head):
        """(x, y) of the free end of the note's stem (where a flag goes), or None."""
        sd, hh = self.stem_info(b, head)
        return self._tip if sd else None

    def stem_info(self, b, head):
        """Which way the note's stem points, and where its head really is, read the way a musician
        reads it: find the stem (the long thin vertical line at the note) and look at its two ends -
        the end with the round, filled head is the note; the other end is the beam or flag.
        Head at the bottom -> stem up; head at the top -> stem down.
        Returns (direction, (x, y) of the head), or (None, head) for a whole note / unclear.
        Never guess the direction from the note's height: beams decide it, so a low note can have
        its stem down and a high one up, and a flag or beam can be mistaken for the head."""
        d, k, sp = self.dark(b['page']), Z, b['sp']
        X, Y = head
        best = None
        for c in range(int((X - 1.3 * sp) * k), int((X + 1.3 * sp) * k) + 1):
            if not 0 <= c < d.shape[1]:
                continue
            y0, y1 = max(int((Y - 6 * sp) * k), 0), min(int((Y + 6 * sp) * k), d.shape[0] - 1)
            col = d[y0:y1, c]
            runs, start, gap = [], None, 0
            for i, v in enumerate(col):  # contiguous dark runs, bridging one-pixel scan gaps
                if v:
                    start = i if start is None else start; gap = 0
                elif start is not None:
                    gap += 1
                    if gap > 1:
                        runs.append((start, i - gap)); start, gap = None, 0
            if start is not None:
                runs.append((start, len(col) - 1))
            for a, z in runs:
                ya, yb = (y0 + a) / k, (y0 + z) / k
                score = abs(c / k - X) - .05 * (yb - ya)  # the nearest stem, not just the longest
                if yb - ya >= 2.5 * sp and ya - sp <= Y <= yb + sp and (best is None or score < best[3]):
                    best = (ya, yb, c / k, score)
        if best is None:
            return None, head
        ya, yb, cx, _ = best

        def mass(x0, x1, yt, ybm):
            a = d[max(int(yt * k), 0):int(ybm * k), max(int(x0 * k), 0):int(x1 * k)]
            return float(a.mean()) if a.size else 0.0
        # an up-stem has its head at the bottom, to the LEFT of the stem; a down-stem at the top, to the RIGHT
        low = mass(cx - 1.3 * sp, cx - .15 * sp, yb - .8 * sp, yb + .4 * sp)
        high = mass(cx + .15 * sp, cx + 1.3 * sp, ya - .4 * sp, ya + .8 * sp)
        if max(low, high) < .3 or abs(low - high) < .1:
            return None, head
        if low > high:
            self._tip = (cx, ya)
            return 'up', (cx - .6 * sp, yb - .2 * sp)
        self._tip = (cx, yb)
        return 'down', (cx + .6 * sp, ya + .2 * sp)

    def heads(self, b, need_stem=True):
        """Filled or open note heads in a bar, left to right, as (x, y) in the deskewed frame."""
        dark, k = self.dark(b['page']), Z
        top, bot, sp = b['top'], b['bot'], b['sp']
        x0 = b['x0'] + (5.5 * sp if b['first_in_staff'] else 0)  # skip clef / key signature
        x1 = b['x1']
        y0, y1 = int((top - 4 * sp) * k), int((bot + 4 * sp) * k)
        X0, X1 = int((x0 + .4 * sp) * k), int((x1 - .4 * sp) * k)
        if X1 <= X0:
            return []
        sub = dark[y0:y1, X0:X1].copy()
        for i in range(5):  # thin the staff lines out so they don't look like heads
            ly = top + i * (bot - top) / 4
            a_ = int((ly - .1 * sp) * k) - y0; b_ = int((ly + .1 * sp) * k) - y0 + 1
            keep = sub[max(a_ - 3, 0)] & sub[min(b_ + 2, sub.shape[0] - 1)]
            sub[a_:b_] = sub[a_:b_] & keep
        sub = ndimage.binary_fill_holes(sub)  # open heads (half / whole notes) become solid
        D = ndimage.uniform_filter(sub.astype(np.float32), size=(max(int(.8 * sp * k), 1), max(int(1.1 * sp * k), 1)))
        mx = ndimage.maximum_filter(D, size=max(int(.9 * sp * k), 1))

        def stem_len(X, Y, a, c, step):
            yy, n, gap = int((Y + step * .3 * sp) * k), 0, 0
            while 0 < yy < dark.shape[0] - 1 and n < 4 * sp * k:
                if dark[yy, int((X + a * sp) * k):int((X + c * sp) * k)].any():
                    n += 1 + gap; gap = 0
                else:
                    gap += 1
                    if gap > .15 * sp * k:
                        break
                yy += step
            return n / k / sp

        out = []
        for yy, xx in zip(*np.nonzero((D == mx) & (D >= .3))):
            sh = int(1.25 * sp * k)
            if D[yy, max(0, xx - sh)] >= .4 and D[yy, min(D.shape[1] - 1, xx + sh)] >= .4:
                continue  # a beam
            X, Y = (xx + X0) / k, (yy + y0) / k
            if need_stem and max(stem_len(X, Y, .35, .8, -1), stem_len(X, Y, -.8, -.35, 1)) < 2.2:
                continue
            out.append((X, Y))
        out.sort()
        out = [h for h in out if not any(0 < o[0] - h[0] < 1.9 * sp and abs(o[1] - h[1]) < .7 * sp for o in out)]
        merged = []
        for h in out:
            if merged and abs(h[0] - merged[-1][0]) < .9 * sp:
                continue
            merged.append(h)
        return merged
