"""Draw marks.json onto the part in pen-and-ink handwriting.

usage: render_marks.py PART.pdf bars.json barmap.json marks.json OUT.pdf [--placed placed.json]

PART.pdf is the normalised clean part; it is never changed. Every render starts from it, so editing
marks.json and re-running is the whole edit loop.

marks.json:
  {"ink": "red" | "pencil" | "blue" | [r, g, b],
   "marks": [{"id": "n12", "mvt": "No. 4", "bar": 62, "kind": "accent", ...}, ...]}

Where a mark goes (all optional):
  "note": 2       the 2nd note head in the bar (-1 = last)
  "at": 0.5       a fraction of the way through the bar (when there is no note to hang it on)
  "place": "above" | "below"     default: articulations on the note-head side, dynamics below,
                                 words above
  "to": {"bar": 64, "note": -1, "at": 1.0}   where a hairpin / bracket / line ends (same movement)
  "dx", "dy"      a final nudge in points, for the rare hand correction

Kinds:
  staccato, accent, tenuto, marcato, fermata, breath, caesura          small signs at a note
  dynamic  {"text": "pp"}          written dynamic (leans right)
  text     {"text": "sub. p", "box": true}   words; "box" draws a pen box round them
  hairpin  {"dir": "cresc" | "dim", "to": {...}}
  line     {"to": {...}, "text": "rit."}      a dashed extender after optional words
  circle   {"target": "dynamic" | "above" | "fermata" | "note"}   ring a printed sign (found in the scan)
  cross    {"target": "fermata" | "above" | "dynamic" | "note"}   strike a printed sign out
  cut      a short slash through a slur, at a note ("break the slur here")
  shorten  {"value": "eighth" | "16th"}  a flag on the note's stem and a rest after it (a quarter
           becomes eighth + eighth rest): the conductor's "clip it", "short", "8th + rest"
  glasses  the players' "watch the conductor" sign
  highlight {"what": "staccato" | "accents" | "accidentals" | "notes" | "passage", "to": {"bar": n}, "notes": [..]}
           yellow highlighter over printed notation, for "drill this"
Every placed mark avoids the printed ink and the marks already placed; where it ended up is written to
--placed (page rectangles), for the review app and the reviewers.
"""
import re, json
import math
import os
import sys

import fitz
import numpy as np
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import Geometry, Z  # noqa: E402
from ink import DYN, Pen, rng_for, text_width, bez, rot  # noqa: E402

SMALL = {'staccato', 'accent', 'tenuto', 'marcato', 'fermata'}


class Layout:
    def __init__(self, G):
        self.G = G
        self.taken = {}  # page -> [Rect] (deskewed frame) of marks placed so far

    def ink_frac(self, pno, r):
        d = self.G.dark(pno)
        a = d[max(int(r.y0 * Z), 0):max(int(r.y1 * Z), 0), max(int(r.x0 * Z), 0):max(int(r.x1 * Z), 0)]
        return float(a.mean()) if a.size else 1.0

    def free(self, pno, r, tol=0.02):
        if any(r.intersects(t) for t in self.taken.get(pno, [])):
            return False
        return self.ink_frac(pno, r) <= tol

    def take(self, pno, r):
        self.taken.setdefault(pno, []).append(fitz.Rect(r))

    def spot(self, pno, r, step, limit, sp, tol=0.02):
        """Free place for words: first straight away from the staff (at most `limit`), then sideways
        (right first, then left, up to 10 spaces) at each height, so words never wander off into the
        next staff. Falls back to the least-inked try."""
        tries = []
        n_v = int(limit / abs(step)) + 1
        pad = .35 * sp  # a little air round words, so they never touch print
        for dx in [0] + [s_ * k * sp for k in range(1, 11) for s_ in (1, -1)]:
            for i in range(n_v):
                q = r + (dx, i * step, dx, i * step)
                if self.free(pno, q + (-pad, -pad, pad, pad), tol):
                    return q
                tries.append((self.ink_frac(pno, q) + .2 * (abs(dx) / sp + i) / 10, q))
        return min(tries, key=lambda t: t[0])[1]

    def near(self, pno, r, step, limit, tol=0.02, pad=0.0):
        """Like search, but stays within `limit`: the first free spot (with `pad` of clearance all
        round), else the least-inked one close to where it started (closer wins a tie)."""
        best = None
        for i in range(int(limit / abs(step)) + 1):
            q = r + (0, i * step, 0, i * step)
            if self.free(pno, q + (-pad, -pad, pad, pad), tol):
                return q
            f = self.ink_frac(pno, q) + .01 * i
            if best is None or f < best[0]:
                best = (f, q)
        return best[1]

    def search(self, pno, r, step, limit, tol=0.02):
        """Move rect r by `step` (dy, signed) until it is free; give up after `limit` points."""
        q = fitz.Rect(r)
        moved = 0.0
        while not self.free(pno, q, tol) and abs(moved) < limit:
            q = q + (0, step, 0, step)
            moved += step
        return q


def heads(G, b):
    return G.heads(b) or G.heads(b, need_stem=False)


def anchor(G, b, m, hs=None):
    """x of the note (or the fraction of the bar) a mark hangs on, and the head if there is one."""
    sp = b['sp']
    hs = heads(G, b) if hs is None else hs
    n = m.get('note')
    if n is not None and hs:
        i = n - 1 if n > 0 else n
        if -len(hs) <= i < len(hs):
            return hs[i][0], hs[i]
    start = b['x0'] + (5.5 * sp if b['first_in_staff'] else .8 * sp)
    if 'at' in m:
        x = start + m['at'] * (b['x1'] - .5 * sp - start)
        # a mark placed by position still belongs to the note under it: find that head, so the
        # articulation rules (opposite the stem, right at the head) apply to it too
        near = [h for h in hs if abs(h[0] - x) < .8 * sp]
        if near:
            h = min(near, key=lambda h: abs(h[0] - x))
            return x, (x, h[1])
        return x, head_at(G, b, x)
    if hs:
        return hs[0][0], hs[0]
    return start + sp, None


def ideal_y(G, b, head, side, kind, half):
    """Where an articulation's centre goes (side -1 = above, +1 = below), the way engravers and the
    player's approved parts do it: from the note's outer ink edge on that side, a dot or tenuto sits
    0.45 space further out and, inside the staff, in the nearest space (never on a line); an accent
    sits 0.5 space out and outside the staff."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    d = G.dark(b['page'])
    lines = [top + i * (bot - top) / 4 for i in range(5)]
    hx, hy = head
    X, nw = int(hx * Z), int(.6 * sp * Z)
    yy = edge = int(hy * Z); gap = 0
    while 0 < yy < d.shape[0] - 1 and abs(yy - hy * Z) < .7 * sp * Z:  # the head's own edge - not a slur, tie or the next note
        yy += side
        if any(abs(yy / Z - l) < .2 * sp for l in lines):
            continue
        if d[yy, max(X - nw, 0):X + nw].any():
            edge, gap = yy, 0
        else:
            gap += 1
            if gap > .2 * sp * Z:
                break
    edge = edge / Z
    if kind in ('staccato', 'tenuto') and top - .3 * sp <= hy <= bot + .3 * sp:
        # inside the staff, engravers go by staff position, not ink (a slur or tie under the head
        # would look like part of it): a note on a line -> the next space; in a space -> the space beyond
        half_sp = (bot - top) / 8
        pos = round((hy - top) / half_sp)          # 0 = top line, 1 = first space, ... 8 = bottom line
        target = pos + side * (1 if pos % 2 == 0 else 2)
        if 1 <= target <= 7:
            return top + target * half_sp
        return top - .6 * sp if side < 0 else bot + .6 * sp
    if kind in ('staccato', 'tenuto'):
        ty = edge + side * (.45 * sp + half)
        if top - .3 * sp < ty < bot + .3 * sp:
            spaces = [top + (i + .5) * (bot - top) / 4 for i in range(4)]
            ok = [s_ for s_ in spaces if (s_ - edge) * side > half + .08 * sp]
            ty = min(ok, key=lambda s_: abs(s_ - ty)) if ok else (top - .6 * sp if side < 0 else bot + .6 * sp)
        return ty
    ty = edge + side * (.5 * sp + half)
    if top - .5 * sp < ty < bot + .5 * sp:
        ty = top - .5 * sp - half if side < 0 else bot + .5 * sp + half
    return ty


def printed_parts(G, b):
    """Connected bits of printed ink in a bar with the staff lines taken out: (rect, ink count)."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    d = G.dark(b['page'])
    x0, x1 = b['x0'] + (5.5 * sp if b['first_in_staff'] else .3 * sp), b['x1'] - .2 * sp
    y0, y1 = top - 5 * sp, bot + 5 * sp
    sub = d[int(y0 * Z):int(y1 * Z), int(x0 * Z):int(x1 * Z)].copy()
    for i in range(5):  # remove the staff lines (keep pixels that continue above and below them)
        ly = int((top + i * (bot - top) / 4) * Z - y0 * Z)
        a_, c_ = ly - int(.12 * sp * Z), ly + int(.12 * sp * Z) + 1
        if 0 < a_ and c_ < sub.shape[0] - 1:
            keep = sub[a_ - 2] & sub[c_ + 1]
            sub[a_:c_] &= keep
    lab, n = ndimage.label(sub)
    out = []
    for k_, sl in enumerate(ndimage.find_objects(lab), 1):
        r = fitz.Rect(x0 + sl[1].start / Z, y0 + sl[0].start / Z, x0 + sl[1].stop / Z, y0 + sl[0].stop / Z)
        out.append((r, int((lab[sl] == k_).sum()), (lab[sl] == k_)))
    return out


def printed_dots(G, b, hs):
    """Printed staccato dots: small round blobs just above or below a note head."""
    sp = b['sp']
    found = []
    for r, n, _ in printed_parts(G, b):
        if not (.25 * sp <= r.width <= .75 * sp and .25 * sp <= r.height <= .75 * sp and n >= .5 * r.width * r.height * Z * Z):
            continue
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if any(abs(cx - hx) < .9 * sp and .45 * sp < abs(cy - hy) < 2.6 * sp for hx, hy in hs):
            found.append(r)
    return found


def true_heads(G, b, hs):
    """Note heads corrected by their stems (a beam or flag end is not a head), one per note."""
    out = []
    for h in hs:
        sd, hh = G.stem_info(b, h)
        if not sd and not (b['top'] - .5 * b['sp'] < h[1] < b['bot'] + .5 * b['sp']) is False and h[1] < b['top'] - 1.5 * b['sp']:
            continue
        if not sd:  # no stem confirms it: keep it only if it is a stemless (whole / half-rest-like) head inside the staff area
            if not (b['top'] - 3 * b['sp'] < h[1] < b['bot'] + 3 * b['sp']) or G.stem_info(b, (h[0], h[1]))[0] is None and any(
                    abs(h[0] - o[0]) < 1.2 * b['sp'] for o in hs if o is not h):
                continue
        hh = hh if sd else h
        if not any(abs(hh[0] - o[0]) < .7 * b['sp'] and abs(hh[1] - o[1]) < .7 * b['sp'] for o in out):
            out.append(hh)
    return out


def printed_accents(G, b, hs):
    """Printed accents (>): a short wide wedge just above or below a note head."""
    sp = b['sp']
    found = []
    th = true_heads(G, b, hs)
    def wedge(mask):
        """'>' or '<': two separate arms at the open end, one point at the other. A tie or slur
        is one curved stroke, a single run of ink at both ends."""
        h, w = mask.shape
        def runs(col):
            c = mask[:, col]; n_ = 0; prev = False
            for v in c:
                if v and not prev:
                    n_ += 1
                prev = v
            return n_
        left = max(runs(i) for i in range(0, max(1, w // 6)))
        right = max(runs(i) for i in range(w - max(1, w // 6), w))
        tall = mask.any(1).sum() >= .7 * h
        return tall and ((left >= 2 and right == 1) or (right >= 2 and left == 1))
    for r, n, mask in printed_parts(G, b):
        if not (.9 * sp <= r.width <= 2.3 * sp and .45 * sp <= r.height <= 1.6 * sp and r.width >= 1.1 * r.height):
            continue
        if not wedge(mask):
            continue
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if any(abs(cx - hx) < 1.3 * sp and .6 * sp < abs(cy - hy) < 4 * sp for hx, hy in th):
            found.append(r)
    return found


def accent_template(G, b, r):
    """The ink of a found accent, to look for the same shape where it touches a slur or a tie."""
    d = G.dark(b['page'])
    return d[int(r.y0 * Z):int(r.y1 * Z) + 1, int(r.x0 * Z):int(r.x1 * Z) + 1].copy()


def accents_like(G, b, hs, templates):
    """Accents that touch other ink (a slur under a group): scan the bands above and below the staff
    for this part's own accent shape. Score = share of the shape's pixels present, minus half the
    extra ink in the window; a real accent scores ~0.75+, look-alikes stay under ~0.65. One per spot."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    d = G.dark(b['page'])
    cands = []
    for t in templates:
        th_, tw_ = t.shape
        n_t = t.sum()
        if n_t < 10:
            continue
        for y_lo, y_hi in ((top - 6 * sp, top - .5 * sp), (bot + .5 * sp, bot + 6 * sp)):
            for cy in np.arange(y_lo, y_hi, .1 * sp):
                for cx in np.arange(b['x0'], b['x1'], .1 * sp):
                    y0, x0 = int(cy * Z - th_ / 2), int(cx * Z - tw_ / 2)
                    win = d[y0:y0 + th_, x0:x0 + tw_]
                    if win.shape != t.shape:
                        continue
                    score = (win & t).sum() / n_t - .5 * (win & ~t).sum() / n_t
                    if score >= .68:
                        cands.append((score, fitz.Rect(x0 / Z, y0 / Z, (x0 + tw_) / Z, (y0 + th_) / Z)))
    out = []
    for sc, r in sorted(cands, key=lambda c: -c[0]):  # keep the peak, drop its neighbours
        if not any(abs(r.x0 - o.x0) < 1.0 * sp and abs(r.y0 - o.y0) < 1.0 * sp for o in out):
            out.append(r)
    th = true_heads(G, b, hs) + list(hs)
    return [r for r in out if any(abs((r.x0 + r.x1) / 2 - hx) < 1.4 * sp for hx, _ in th)]


def printed_accidentals(G, b, hs):
    """Printed sharps / flats / naturals: a column of ink just left of a note head (they often touch
    ledger lines, so look at the ink left of each head rather than for a separate shape)."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    d = G.dark(b['page'])
    lines = [top + i * (bot - top) / 4 for i in range(5)]
    found = []
    bls = G.pages[b['page']]['staves'][b['staff']]['bars'] if 'staff' in b else []
    for hx, hy in true_heads(G, b, hs):
        x0, x1 = hx - 1.9 * sp, hx - .75 * sp
        x0 = max([x0] + [bl + .3 * sp for bl in bls if bl < hx])  # never across a barline
        y0, y1 = hy - 1.6 * sp, hy + 1.6 * sp
        a = d[int(y0 * Z):int(y1 * Z), int(x0 * Z):int(x1 * Z)].copy()
        if not a.size:
            continue
        rows = np.arange(a.shape[0]) / Z + y0
        for l in lines:  # staff lines and ledger lines are horizontal; drop thin full-width rows
            a[np.abs(rows - l) < .12 * sp] = False
        a[a.mean(1) > .85] = False
        cols = a.any(0)
        wide = (a.sum(1) >= .45 * sp * Z).sum()  # crossbars / a bowl; a stem or barline is one thin line
        if a.mean() > .12 and cols.sum() > .25 * sp * Z and (a.any(1)).sum() > 1.4 * sp * Z and wide >= .2 * sp * Z:
            xs = np.nonzero(cols)[0]; ys = np.nonzero(a.any(1))[0]
            found.append(fitz.Rect(x0 + xs.min() / Z, y0 + ys.min() / Z, x0 + (xs.max() + 1) / Z, y0 + (ys.max() + 1) / Z))
    return found


def highlighter(P, tp, r, rng, pad):
    """A stroke of yellow highlighter over r: soft rounded ends, slightly uneven, see-through."""
    q = fitz.Rect(r.x0 - pad, r.y0 - pad, r.x1 + pad, r.y1 + pad)
    rad = min(q.height, q.width) / 2
    pts = []
    for i in range(9):  # right end
        a = -math.pi / 2 + math.pi * i / 8
        pts.append((q.x1 - rad + rad * math.cos(a), (q.y0 + q.y1) / 2 + q.height / 2 * math.sin(a) + rng.uniform(-.15, .15)))
    for i in range(9):  # left end
        a = math.pi / 2 + math.pi * i / 8
        pts.append((q.x0 + rad + rad * math.cos(a), (q.y0 + q.y1) / 2 + q.height / 2 * math.sin(a) + rng.uniform(-.15, .15)))
    P.sh.draw_polyline([tp(p) for p in pts])
    P.sh.finish(fill=(1.0, 0.86, 0.1), color=None, closePath=True, fill_opacity=.42)


def find_slur(G, b, x, head, above):
    """Height of the slur passing over (or under) x: the thin dark run nearest the head on the slur
    side, looked for a little to the side of the stem so the stem itself isn't found."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    d = G.dark(b['page'])
    hy = head[1] if head is not None else (top if above else bot)
    best = None
    for off in (-.6, .6, -1.0, 1.0):
        X = int((x + off * sp) * Z)
        if above:
            ys = range(int((hy - .9 * sp) * Z), int((top - 6 * sp) * Z), -1)
        else:
            ys = range(int((hy + .9 * sp) * Z), int((bot + 6 * sp) * Z))
        run = 0
        for y in ys:
            if 0 <= y < d.shape[0] and d[y, max(X - 1, 0):X + 2].any():
                run += 1
            elif run:
                if run < .5 * sp * Z and not (top * Z <= y <= bot * Z and run < 2):  # thin, and not a staff line
                    yc = (y - (run / 2 if above else -run / 2) * (1 if above else -1)) / Z
                    yc = (y + run / 2) / Z if above else (y - run / 2) / Z
                    if best is None or abs(yc - hy) < abs(best - hy):
                        best = yc
                    break
                run = 0
    return best


def head_at(G, b, x):
    """The note head in the column at x (for a mark placed by position where the head finder
    missed the note): the most solid head-sized blob within half a space of x, or None."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    d = G.dark(b['page'])
    x0, x1 = int((x - .7 * sp) * Z), int((x + .7 * sp) * Z)
    y0, y1 = int((top - 4 * sp) * Z), int((bot + 4 * sp) * Z)
    sub = d[y0:y1, x0:x1].astype(np.float32)
    if not sub.size:
        return None
    rows = np.arange(sub.shape[0]) / Z + y0 / Z
    for i in range(5):  # staff lines aren't heads
        sub[np.abs(rows - (top + i * (bot - top) / 4)) < .1 * sp] = 0
    D = ndimage.uniform_filter(sub, size=(max(int(.75 * sp * Z), 1), max(int(1.0 * sp * Z), 1)))
    full = d[y0:y1]
    for _ in range(6):  # best head-shaped blob; a beam is solid too, but runs on sideways
        yy, xx = np.unravel_index(np.argmax(D), D.shape)
        if D[yy, xx] < .5:
            return None
        Y, X = y0 + yy, x0 + xx
        row = full[yy, max(X - int(1.6 * sp * Z), 0):X + int(1.6 * sp * Z)]
        if row.mean() < .75:  # not a beam
            return (X / Z, Y / Z)
        D[max(yy - int(.4 * sp * Z), 0):yy + int(.4 * sp * Z), :] = 0
    return None


def find_printed(G, b, x, where, whole_bar=False, hs=None):
    """Bounding box (deskewed frame) of the printed sign nearest x, below or above the staff.
    where: dynamic/below, above, or fermata (an arc with a dot, above the staff, anywhere in the bar)."""
    sp, top, bot = b['sp'], b['top'], b['bot']
    if where == 'note':
        return None
    shape = None
    if where == 'fermata':
        where, shape, whole_bar = 'above', 'fermata', True
    if where == 'above':
        y0, y1 = top - 6 * sp, top - (.05 if shape else .25) * sp  # a fermata's dot can sit right on the top line
        want_y = top - 2 * sp
    else:
        y0, y1 = bot + .25 * sp, bot + 6 * sp
        want_y = bot + 2.5 * sp
    x0, x1 = (b['x0'] - sp, b['x1'] + 2 * sp) if whole_bar else (x - 4 * sp, x + 6 * sp)
    d = G.dark(b['page'])
    sub = d[int(y0 * Z):int(y1 * Z), max(int(x0 * Z), 0):int(x1 * Z)]
    if not sub.size:
        return None
    lab, n = ndimage.label(ndimage.binary_dilation(sub, np.ones((int(.5 * sp * Z), int(.5 * sp * Z)))))
    best = None
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        r = fitz.Rect(x0 + sl[1].start / Z, y0 + sl[0].start / Z, x0 + sl[1].stop / Z, y0 + sl[0].stop / Z)
        if r.width < .6 * sp or r.height < .6 * sp or r.width > 12 * sp:
            continue
        if hs and any(r.x0 - .2 * sp <= hx <= r.x1 + .2 * sp and r.y0 - .2 * sp <= hy <= r.y1 + .2 * sp for hx, hy in hs):
            continue  # a note (low notes and ledger lines sit where dynamics do): not the sign wanted
        if shape == 'fermata' and not (1.5 * sp <= r.width <= 4 * sp and .7 * sp <= r.height <= 2.6 * sp and 1.1 <= r.width / r.height <= 4):
            continue
        dist = math.hypot((r.x0 + r.x1) / 2 - x, ((r.y0 + r.y1) / 2 - want_y) * 1.5)
        if shape == 'fermata':  # prefer the widest arc-shaped thing nearest the staff
            dist = abs(r.y1 - top) - r.width
        if best is None or dist < best[0]:
            best = (dist, r)
    return best[1] if best else None


def render(part, bars_json, barmap_json, marks_json, out, placed_out=None):
    G = Geometry(part, bars_json, barmap_json)
    spec = json.load(open(marks_json))
    ink = spec.get('ink', 'red')
    L = Layout(G)
    pens = {}
    placed, problems, checks = [], [], []

    def pen(pno):
        if pno not in pens:
            pens[pno] = Pen(G.d[pno - 1], ink)
        return pens[pno]

    # pencil eraser first. A mark that re-inks the player's pencil carries "erase": boxes (deskewed
    # points) drawn generously round the pencil. Every ink blob lying wholly inside a box is erased;
    # blobs that cross its edge are print (staff lines, clefs, stems) and stay. The mark is then centred
    # on what was erased, unless it gives "xy".
    erased_at = {}
    INK = spec.get('erase_ink', 228)        # lighter than this is paper; faint pencil is ~200-228
    for m in spec['marks']:
        b = G.bar(m['mvt'], m['bar']) if (m.get('erase') or m.get('erase_rel')) else None
        if not b:
            continue
        pno = b['page']; pg = G.d[pno - 1]; z = 300 / 72; found = []
        # erase_rel: [x0, y0, x1, y1] in staff spaces from the bar's left barline and the top staff
        # line, so the boxes move with the bar when the part is laid out again
        rel = [[b['x0'] + q[0] * b['sp'], b['top'] + q[1] * b['sp'], b['x0'] + q[2] * b['sp'], b['top'] + q[3] * b['sp']] for q in m.get('erase_rel', [])]
        for e in list(m.get('erase', [])) + rel:
            a_, c_ = G.to_page(pno, e[0], e[1]), G.to_page(pno, e[2], e[3])
            box_ = fitz.Rect(min(a_.x, c_.x), min(a_.y, c_.y), max(a_.x, c_.x), max(a_.y, c_.y))
            rr = (box_ + (-3, -3, 3, 3)) & pg.rect
            pix = pg.get_pixmap(dpi=300, clip=rr, colorspace=fitz.csGRAY)
            g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width).copy()
            ix0, iy0 = int((box_.x0 - rr.x0) * z), int((box_.y0 - rr.y0) * z)
            ix1, iy1 = int((box_.x1 - rr.x0) * z), int((box_.y1 - rr.y0) * z)
            inside = np.zeros_like(g, bool); inside[iy0:iy1, ix0:ix1] = True
            # several ink levels: dark pencil stands free at 200; very faint pencil only shows at a
            # lighter level, where a grey halo may join it to nearby print. Erase whatever stands free
            # (lies wholly inside the box) at any level; what crosses the box edge is print and stays.
            gone = np.zeros_like(inside); keep = np.zeros_like(inside)
            for lvl in (200, 215, INK):
                lab, n = ndimage.label(g < lvl, structure=np.ones((3, 3)))
                cross = set(np.unique(lab[~inside & (lab > 0)])) - {0}
                gone |= np.isin(lab, [i for i in range(1, n + 1) if i not in cross])
                if lvl == 200:
                    keep = np.isin(lab, list(cross))
            gone &= ~keep
            if m.get('wipe'):  # the box holds no print at all (checked by eye): clear every stroke in it,
                # except long horizontal runs crossing the whole box (staff lines, a "cresc. - - -" line),
                # which are always print and are kept even when a wipe box reaches them
                gone = inside & (g < INK)
                rows = (g < 200)[:, ix0:ix1].mean(1) > .6
                gone[ndimage.binary_dilation(rows, iterations=1)] = False
                keep = np.zeros_like(gone)
            if not gone.any():
                problems.append(f"{m.get('id')}: nothing to erase in {e} (pencil touches print, or the box misses it)")
                continue
            g[ndimage.binary_dilation(gone, iterations=2) & ~keep] = 255
            pg.insert_image(rr, pixmap=fitz.Pixmap(fitz.csGRAY, pix.width, pix.height, g.tobytes(), False))
            ys, xs = np.nonzero(gone)
            found.append((rr.x0 + xs.min() / z, rr.y0 + ys.min() / z, rr.x0 + xs.max() / z, rr.y0 + ys.max() / z))
        if found:
            x0_, y0_ = min(f[0] for f in found), min(f[1] for f in found)
            x1_, y1_ = max(f[2] for f in found), max(f[3] for f in found)
            erased_at[m.get('id')] = ((x0_ + x1_) / 2, (y0_ + y1_) / 2, x1_ - x0_, y1_ - y0_)

    # "clean": [{"page": p, "rect": [x0, y0, x1, y1]}] in page points: faint pencil ghosts a reviewer
    # found (left beside a re-ink that moved, or never re-inked). Only blobs with no black core are
    # removed, so printed ink (always black at its centre) is never touched, whatever the box holds.
    for c in spec.get('clean', []):
        pg = G.d[c['page'] - 1]; z = 300 / 72
        rr = (fitz.Rect(c['rect']) + (-3, -3, 3, 3)) & pg.rect
        pix = pg.get_pixmap(dpi=300, clip=rr, colorspace=fitz.csGRAY)
        g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width).copy()
        if c.get('whiten'):  # lift a highlighter wash: every pixel lighter than the level turns white, print stays
            lift = g > c['whiten']
            if c['whiten'] < 100 and not c.get('lines_too'):   # a full wipe still keeps staff lines: dark rows
                rows = (g < 200).mean(1) > .6                   # running right across the box
                lift[ndimage.binary_dilation(rows, iterations=1)] = False
            g[lift] = 255
            pg.insert_image(rr, pixmap=fitz.Pixmap(fitz.csGRAY, pix.width, pix.height, g.tobytes(), False)); continue
        inside = np.zeros_like(g, bool)
        inside[int(3 * z):int((rr.height - 3) * z), int(3 * z):int((rr.width - 3) * z)] = True
        lab, n = ndimage.label(g < c.get('ink', 246), structure=np.ones((3, 3)))   # ghosts are fainter than live pencil
        dark = set(np.unique(lab[g < c.get('core', 120)])) - {0}
        gone = np.isin(lab, [i for i in range(1, n + 1) if i not in dark]) & inside
        if not gone.any():
            problems.append(f"clean p{c['page']} {c['rect']}: no faint pencil there"); continue
        g[ndimage.binary_dilation(gone, iterations=1) & (g >= c.get('core', 120))] = 255
        pg.insert_image(rr, pixmap=fitz.Pixmap(fitz.csGRAY, pix.width, pix.height, g.tobytes(), False))

    # small signs first (they sit closest to the notes), then words, then spanners and rings
    order = {'highlight': -1, 'staccato': 0, 'tenuto': 0, 'accent': 1, 'marcato': 1, 'fermata': 2, 'breath': 2, 'caesura': 2, 'cut': 2,
             'dynamic': 3, 'circle': 4, 'cross': 4, 'hairpin': 5, 'line': 5, 'text': 6, 'glasses': 6, 'star': 6}
    for m in sorted(spec['marks'], key=lambda m: order.get(m['kind'], 9)):
        b = G.bar(m['mvt'], m['bar'])
        if not b:
            problems.append(f"{m.get('id')}: {m['mvt']} bar {m['bar']} is not in the bar map"); continue
        pno, sp, top, bot = b['page'], b['sp'], b['top'], b['bot']
        mid = (top + bot) / 2
        hs = heads(G, b)
        x, head = anchor(G, b, m, hs)
        if m.get('head'):  # the head read off a gridded crop (crop_grid.py) where the finder misreads dense beams
            head = tuple(m['head']); x = head[0]
        if m.get('head_rel'):  # the same in staff spaces from the bar's left barline / top line: survives re-layout
            head = (b['x0'] + m['head_rel'][0] * sp, top + m['head_rel'][1] * sp); x = head[0]
        P = pen(pno)
        pin = m.get('pin') or {}  # a correction made after looking at the rendered image; always applied
        tp = lambda q: G.to_page(pno, q[0] + m.get('dx', 0) + pin.get('dx', 0), q[1] + m.get('dy', 0) + pin.get('dy', 0))
        rng = rng_for(m.get('id'), m['kind'], m['mvt'], m['bar'])
        k = m['kind']
        if k == 'erase_only':   # pencil to remove with nothing drawn (its meaning moved into another mark)
            continue
        box = None
        if k in SMALL or k in ('breath', 'cut'):
            # Articulations go on the note-head side, opposite the stem: stem down -> above the note,
            # stem up -> below. The stem is read from the scan, never guessed from the note's height
            # (beams decide stem direction), and this rule beats a "place" written in marks.json.
            sd = None
            if head is not None and k in ('staccato', 'tenuto', 'accent') and m.get('stem') in ('up', 'down'):
                sd = m['stem']  # read by eye together with "head"
            elif head is not None and k in ('staccato', 'tenuto', 'accent'):
                sd, head = G.stem_info(b, head)  # also corrects a "head" that was really the flag / beam end
                x = head[0]  # and the mark follows the corrected head
            if head is not None and k in ('staccato', 'tenuto', 'accent') and not sd:
                problems.append(f"{m.get('id')}: {k} at {m['mvt']} bar {m['bar']} - stem direction unclear "
                                "(whole note or unreadable); side guessed from height, check it by eye")
            if sd:
                above = sd == 'down'
                # the rules place it (opposite the stem, right at the head): hand nudges written
                # for an earlier, cruder placement would only push it off its note
                tp = lambda q: G.to_page(pno, q[0] + pin.get('dx', 0), q[1] + pin.get('dy', 0))
            else:
                above = m.get('place', 'above' if (head is None or head[1] <= mid or k in ('fermata', 'breath', 'accent', 'marcato')) else 'below') == 'above'
            # sizes in staff spaces, measured from a conductor's marks the player approved (references/marking-patterns.md)
            w, h = {'staccato': (.5, .5), 'tenuto': (1.34, .3), 'accent': (1.24, .66), 'marcato': (1.0, 1.2),
                    'fermata': (2.0, 1.1), 'breath': (1.0, 1.66), 'cut': (.6, 1.6)}[k]
            w, h = w * sp, h * sp
            if k == 'breath':  # just after the note, above the staff
                nxt = [q for q in hs if q[0] > x + 1.2 * sp]  # the next real note (detection can double a head)
                # ~60% of the way from its note to the next one, its foot ~0.6 space above the top line
                cx = x + .6 * (nxt[0][0] - x) if nxt else min(x + 1.6 * sp, (x + b['x1']) / 2)
                r = fitz.Rect(cx - w / 2, top - .6 * sp - h, cx + w / 2, top - .6 * sp)
                r = L.search(pno, r, -.3 * sp, 3 * sp)
            elif k == 'cut':  # through the slur at the note: find the curve in the column beside the head
                yc = find_slur(G, b, x, head, above)
                if yc is None:
                    yc = top - 2.2 * sp if above else bot + 2.2 * sp
                r = fitz.Rect(x - w / 2, yc - h / 2, x + w / 2, yc + h / 2)
            else:
                side = -1 if above else 1
                if head is not None and k in ('staccato', 'tenuto', 'accent') and m.get('head') and not top - .3 * sp <= head[1] <= bot + .3 * sp:
                    # a head read by eye outside the staff: just past it (half a head + the measured gap),
                    # inside any slur; no searching through ink, which would pull it to the slur
                    ty = head[1] + side * (.5 * sp + (.45 if k != 'accent' else .5) * sp + h / 2)
                    r = fitz.Rect(x - w / 2, ty - h / 2, x + w / 2, ty + h / 2)
                elif head is not None and k in ('staccato', 'tenuto', 'accent'):
                    ty = ideal_y(G, b, head, side, k, h / 2)
                    r = fitz.Rect(x - w / 2, ty - h / 2, x + w / 2, ty + h / 2)
                else:
                    hy = head[1] if head is not None else (top if above else bot)
                    y = hy - .9 * sp - h if above else hy + .9 * sp
                    if k in ('fermata', 'accent', 'marcato'):  # outside the staff
                        y = min(y, top - .7 * sp - h) if above else max(y, bot + .7 * sp)
                    r = fitz.Rect(x - w / 2, y, x + w / 2, y + h)
                if k in ('staccato', 'tenuto', 'accent') and m.get('head'):
                    pass  # placed from a head read by eye: trusted
                elif k in ('staccato', 'tenuto', 'accent'):
                    # an articulation belongs right at its note head: it may move a little to clear
                    # print, but never past a dynamic or other text - those sit further out.
                    r = L.near(pno, r, (.2 if k == 'accent' else .25) * sp * side, 1.0 * sp, tol=.06, pad=(.2 if k == 'staccato' else .1) * sp)
                    def bad(q):  # on a note, or (a dot) touching one
                        cx_, cy_ = (q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2
                        if L.ink_frac(pno, fitz.Rect(cx_ - .15 * sp, cy_ - .15 * sp, cx_ + .15 * sp, cy_ + .15 * sp)) > .5:
                            return True
                        return k == 'staccato' and L.ink_frac(pno, fitz.Rect(cx_ - .45 * sp, cy_ - .45 * sp, cx_ + .45 * sp, cy_ + .45 * sp)) > .22 \
                            and not any(abs(cy_ - (top + i_ * (bot - top) / 4)) < .3 * sp for i_ in range(5))
                    if head is not None and bad(r):
                        # the head finder can read a note from the wrong end: place it again from the
                        # head blob actually under the mark, by the outside-the-head rule
                        blob = head_at(G, b, x)
                        if blob is not None and sd and abs(blob[1] - head[1]) > 1.0 * sp:
                            blob = None  # it found something else (a beam, a neighbour): keep the stem's reading
                        if blob is not None:
                            ty_ = ideal_y(G, b, blob, side, k, h / 2)
                            q = L.near(pno, fitz.Rect(x - w / 2, ty_ - h / 2, x + w / 2, ty_ + h / 2), .25 * sp * side, .75 * sp, tol=.06, pad=.15 * sp)
                            if not bad(q):
                                r = q
                    if k == 'accent' and bad(r):  # no room before the dynamic: tuck it in closer to the note
                        for f_ in (.25, .5, .75):
                            q = r + (0, -side * f_ * sp, 0, -side * f_ * sp)
                            if not bad(q):
                                r = q; break
                else:
                    r = L.search(pno, r, -.25 * sp if above else .25 * sp, 4 * sp, tol=.04)
            c = ((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            C = tp(c)
            if k in ('staccato', 'tenuto', 'accent') and not pin:  # the checks a player would make, on every mark (a pinned mark was checked by eye)
                where = f"{m.get('id')} {k} at {m['mvt']} bar {m['bar']}"
                hh_ = head if head is not None else head_at(G, b, c[0])
                if hh_ is None:
                    checks.append(f"{where}: no note head under it - is it on a note at all?")
                else:
                    gap_ = abs(c[1] - hh_[1]) / sp
                    if L.ink_frac(pno, fitz.Rect(c[0] - .15 * sp, c[1] - .15 * sp, c[0] + .15 * sp, c[1] + .15 * sp)) > .5:
                        checks.append(f"{where}: sits on printed ink (a note head, stem or beam)")
                    elif k == 'staccato':
                        ring = fitz.Rect(c[0] - .45 * sp, c[1] - .45 * sp, c[0] + .45 * sp, c[1] + .45 * sp)
                        if L.ink_frac(pno, ring) > .22 and not any(abs(c[1] - (top + i * (bot - top) / 4)) < .3 * sp for i in range(5)):
                            checks.append(f"{where}: touches printed ink - move it clear of the note")
                    if gap_ > (2.4 if k != 'accent' else 4.5) and not (k == 'accent' and (c[1] < top or c[1] > bot)):
                        checks.append(f"{where}: {gap_:.1f} spaces from its note head - too far")
                    if sd and ((c[1] < hh_[1]) != (sd == 'down')):
                        checks.append(f"{where}: on the stem side")
            if k == 'staccato':
                P.blob(C, .27 * sp, .24 * sp, rng)
            elif k == 'tenuto':
                pts = [(c[0] - w / 2, c[1]), (c[0], c[1] + rng.uniform(-.1, .05)), (c[0] + w / 2, c[1])]
                P.stroke([tp(q) for q in rot(pts, c, rng.uniform(-.1, .06))], .28 * sp, rng, 'flat', .03)
            elif k == 'accent':
                apex = (r.x1, c[1])
                arms = [[(r.x0, r.y0), apex], [apex, (r.x0, r.y1)]]
                a2 = rng.uniform(-.12, .12)
                for arm in arms:
                    P.stroke([tp(q) for q in rot(arm, apex, a2)], .24 * sp, rng, 'taper', .03)
            elif k == 'marcato':
                tipy = r.y0 if above else r.y1
                basey = r.y1 if above else r.y0
                P.stroke([tp(q) for q in [(r.x0, basey), (c[0], tipy), (r.x1, basey)]], .3 * sp, rng, 'taper', .03)
            elif k == 'fermata':
                arc = bez((r.x0, r.y1), (r.x0, r.y0 - .2 * sp), (r.x1, r.y0 - .2 * sp), (r.x1, r.y1), 14)
                P.stroke([tp(q) for q in arc], .3 * sp, rng, 'slur', .05)
                P.blob(tp((c[0], r.y1 - .2 * sp)), .25 * sp, .22 * sp, rng)
            elif k == 'breath':
                P.blob(tp((r.x0 + w * .62, r.y0 + h * .26)), w * .36, w * .34, rng, 0)
                tail = bez((r.x0 + w * .86, r.y0 + h * .3), (r.x0 + w * .88, r.y0 + h * .55), (r.x0 + w * .6, r.y0 + h * .82), (r.x0 + w * .2, r.y1), 10)
                P.stroke([tp(q) for q in tail], w * .42, rng, 'taper', .03)
            elif k == 'cut':
                P.stroke([tp((r.x0, r.y1)), tp((r.x1, r.y0))], .3 * sp, rng, 'taper', .02)
            box = r
        elif k == 'highlight':
            # a yellow highlighter over printed notation to drill: "what" = staccato | accidentals |
            # notes | passage, over this bar or through to {"to": {"bar": n}} (same movement);
            # "notes": [1, 3] limits it to those notes of the first bar.
            what = m.get('what', 'notes')
            last = int((m.get('to') or {}).get('bar', m['bar']))
            boxes_ = []
            templates = []
            if what == 'accents':  # learn this part's accent shape from the clean ones in the range
                for bn in range(int(m['bar']), last + 1):
                    g = G.bar(m['mvt'], bn)
                    if g and g['rest'] <= 1:
                        templates += [accent_template(G, g, r_) for r_ in printed_accents(G, g, heads(G, g))[:2]]
                    if len(templates) >= 2:
                        break
            for bn in range(int(m['bar']), last + 1):
                g = G.bar(m['mvt'], bn)
                if not g or g['rest'] > 1:
                    continue
                gh = heads(G, g)
                if 'notes' in m and bn == int(m['bar']):
                    gh = [h_ for i_, h_ in enumerate(gh, 1) if i_ in m['notes']]
                Pg = pen(g['page'])
                tpg = lambda q, g=g: G.to_page(g['page'], q[0], q[1])
                if what == 'staccato':
                    rects = printed_dots(G, g, heads(G, g))
                    if 'notes' in m and bn == int(m['bar']):
                        rects = [r_ for r_ in rects if any(abs((r_.x0 + r_.x1) / 2 - h_[0]) < .9 * g['sp'] for h_ in gh)]
                    pad = .35 * g['sp']
                elif what == 'accents':
                    rects, pad = printed_accents(G, g, heads(G, g)), .25 * g['sp']
                    if not rects and templates:
                        rects = accents_like(G, g, heads(G, g), templates)
                elif what == 'accidentals':
                    rects, pad = printed_accidentals(G, g, heads(G, g)), .25 * g['sp']
                elif what == 'passage':
                    th = true_heads(G, g, gh) or gh
                    xs_ = [h_[0] for h_ in th] or [g['x0'] + g['sp'], g['x1'] - g['sp']]
                    ys_ = [h_[1] for h_ in th]
                    # cover the staff and every note of the run, ledger-line notes included
                    # the whole bar, barline to barline (a passage is continuous, even over long notes),
                    # deep enough for every note of the run, ledger-line notes included
                    rects = [fitz.Rect(min([g['x0'] + .3 * g['sp']] + [x_ - .7 * g['sp'] for x_ in xs_]), min([g['top'] - .4 * g['sp']] + [y_ - .7 * g['sp'] for y_ in ys_]),
                                       max([g['x1'] - .3 * g['sp']] + [x_ + .7 * g['sp'] for x_ in xs_]), max([g['bot'] + .4 * g['sp']] + [y_ + .7 * g['sp'] for y_ in ys_]))]
                    pad = 0
                else:  # notes: each head
                    rects = [fitz.Rect(hx - .55 * g['sp'], hy - .45 * g['sp'], hx + .55 * g['sp'], hy + .45 * g['sp']) for hx, hy in true_heads(G, g, gh)]
                    pad = .15 * g['sp']
                for r_ in rects:
                    highlighter(Pg, tpg, r_, rng, pad)
                    boxes_.append((g['page'], r_))
            if not boxes_:
                problems.append(f"{m.get('id')}: nothing found to highlight ({what}) at {m['mvt']} bar {m['bar']}"); continue
            for pg_, r_ in boxes_:
                pr = fitz.Rect(G.to_page(pg_, r_.x0, r_.y0), G.to_page(pg_, r_.x1, r_.y1))
                placed.append(dict(id=m.get('id'), page=pg_, rect=[round(v, 2) for v in pr], kind=k, mvt=m['mvt'], bar=m['bar']))
            continue
        elif k == 'shorten':
            # a conductor's way to shorten a note in the part: a flag on its stem and a rest after it
            # (quarter -> eighth + eighth rest). "value": "eighth" (default) or "16th" (two flags).
            if head is None:
                problems.append(f"{m.get('id')}: no note to shorten at {m['mvt']} bar {m['bar']}"); continue
            sd, hh = G.stem_info(b, head)
            tip = G._tip if sd else None
            n_flags = 2 if str(m.get('value', 'eighth')).startswith('16') else 1
            if tip:
                sgn = 1 if sd == 'up' else -1  # flags hang down from an up-stem, curl up from a down-stem
                for f in range(n_flags):
                    ty = tip[1] + sgn * f * .8 * sp
                    q = bez((tip[0], ty), (tip[0] + .25 * sp, ty + sgn * .9 * sp), (tip[0] + 1.25 * sp, ty + sgn * 1.1 * sp), (tip[0] + .85 * sp, ty + sgn * 2.3 * sp), 16)
                    P.stroke([tp(p) for p in q], .3 * sp, rng, 'taper', .05)
            else:
                problems.append(f"{m.get('id')}: {m['mvt']} bar {m['bar']}: no stem found for the flag, rest drawn only")
            nxt = [q for q in hs if q[0] > head[0] + 1.2 * sp]
            rx = head[0] + max(1.6 * sp, min(2.2 * sp, .5 * ((nxt[0][0] if nxt else b['x1']) - head[0])))
            my = (top + bot) / 2
            for f in range(n_flags):  # an eighth rest: a ball and a slanted stem (a 16th rest has two balls)
                by_ = my - .5 * sp + f * .9 * sp
                P.blob(tp((rx - .3 * sp, by_)), .24 * sp, .22 * sp, rng)
                P.stroke([tp(p) for p in bez((rx - .3 * sp, by_ + .1 * sp), (rx - .05 * sp, by_ + .25 * sp), (rx + .25 * sp, by_ + .05 * sp), (rx + .35 * sp, by_ - .15 * sp), 6)], .18 * sp, rng, 'taper', .02)
            P.stroke([tp((rx + .35 * sp, my - .65 * sp)), tp((rx - .15 * sp, my + (1.1 + .9 * (n_flags - 1)) * sp))], .2 * sp, rng, 'taper', .02)
            box = fitz.Rect(min(head[0], rx - .6 * sp), top - .5 * sp, rx + .6 * sp, bot + .5 * sp)
        elif k == 'caesura':
            xr = b['x1'] - .9 * sp if 'note' not in m and 'at' not in m else x + 1.2 * sp
            for off in (-1.6, 0):
                a, c2 = (xr + off - 1.0, top - .6 * sp), (xr + off + 1.0, top - 2.4 * sp)
                P.stroke([tp((a[0], c2[1])), tp((c2[0], a[1]))], .35 * sp, rng, 'taper', .02)
            box = fitz.Rect(xr - 2.8, top - 2.4 * sp, xr + 1.2, top - .6 * sp)
        elif k == 'accidental':  # a pen ♭ ♯ ♮ just left of its note head: a note fix or a courtesy reminder
            if head is None:
                problems.append(f"{m.get('id')}: accidental at {m['mvt']} bar {m['bar']} needs its note (note/at or head)"); continue
            hx, hy = head
            sign = m.get('sign', 'flat')
            xr = hx - .95 * sp                      # right edge: clear of the head (half-width ~.65 sp)
            sp0, sp = sp, sp * m.get('size', 1.25)   # a re-inked fix should be easy to see: a little larger than print
            if m.get('xy'):                         # the sign's centre, where the reviewer found room
                half = {'flat': .43, 'sharp': .55}.get(sign, .38)
                xr = m['xy'][0] + half * sp; hy = m['xy'][1] + (.65 * sp if sign == 'flat' else 0)
            elif m.get('place') == 'above':           # over the note, clear of the staff, so it never hides the head
                half, below = {'flat': (.43, .7), 'sharp': (.55, 1.5)}.get(sign, (.38, 1.5))
                xr = hx + half * sp
                hy = min(hy - .8 * sp0, top - .6 * sp0) - below * sp
            elif m.get('place') == 'below':         # under the note, clear of the staff: when the space above is taken
                half, above_ = {'flat': (.43, 2.0), 'sharp': (.55, 1.5)}.get(sign, (.38, 1.5))
                xr = hx + half * sp
                hy = max(hy + .8 * sp0, bot + .6 * sp0) + above_ * sp
            if sign == 'flat':
                xl = xr - .85 * sp
                P.stroke([tp((xl, hy - 2.0 * sp)), tp((xl, hy + .55 * sp))], .2 * sp, rng, 'flat', .02)
                bowl = bez((xl, hy - .2 * sp), (xl + .6 * sp, hy - .75 * sp), (xr + .25 * sp, hy - .15 * sp), (xl, hy + .55 * sp), 10)
                P.stroke([tp(q) for q in bowl], .22 * sp, rng, 'even', .03)
                r = fitz.Rect(xl - .2 * sp, hy - 2.0 * sp, xr + .2 * sp, hy + .7 * sp)
            elif sign == 'sharp':
                xl = xr - 1.1 * sp
                for vx, dy0 in ((xl + .3 * sp, .15 * sp), (xr - .3 * sp, -.15 * sp)):
                    P.stroke([tp((vx, hy - 1.3 * sp + dy0)), tp((vx, hy + 1.3 * sp + dy0))], .17 * sp, rng, 'flat', .02)
                for oy in (-.45 * sp, .45 * sp):
                    P.stroke([tp((xl, oy + hy + .2 * sp)), tp((xr, oy + hy - .2 * sp))], .3 * sp, rng, 'flat', .02)
                r = fitz.Rect(xl - .1 * sp, hy - 1.5 * sp, xr + .1 * sp, hy + 1.5 * sp)
            else:  # natural
                xl = xr - .75 * sp
                P.stroke([tp((xl, hy - 1.4 * sp)), tp((xl, hy + .45 * sp))], .18 * sp, rng, 'flat', .02)
                P.stroke([tp((xr, hy - .45 * sp)), tp((xr, hy + 1.4 * sp))], .18 * sp, rng, 'flat', .02)
                for oy in (-.45 * sp, .45 * sp):
                    P.stroke([tp((xl, hy + oy + .15 * sp)), tp((xr, hy + oy - .15 * sp))], .3 * sp, rng, 'flat', .02)
                r = fitz.Rect(xl - .1 * sp, hy - 1.5 * sp, xr + .1 * sp, hy + 1.5 * sp)
            box = r
        elif k == 'star':  # a player's practice star: in the right margin beside the staff, or at xy / note / at
            h = 2.8 * sp * m.get('size', 1.0)
            if m.get('xy'):
                cx, cy = m['xy']
            elif 'note' in m or 'at' in m:
                r = L.spot(pno, fitz.Rect(x - h / 2, top - 1.2 * sp - h, x + h / 2, top - 1.2 * sp), -.3 * sp, 3.5 * sp, sp)
                cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
            else:
                cx = min(G.pages[pno]['staves'][b['staff']]['x1'] + 1.2 * sp + h / 2, G.d[pno - 1].rect.width - h / 2 - 2)
                cy = (top + bot) / 2
            cx, cy = cx + m.get('dx', 0), cy + m.get('dy', 0)
            P.stroke([tp((cx + h / 2 * math.sin(i * 4 * math.pi / 5), cy - h / 2 * math.cos(i * 4 * math.pi / 5))) for i in range(6)], .24 * sp, rng, 'even', .02)
            box = fitz.Rect(cx - h / 2, cy - h / 2, cx + h / 2, cy + h / 2)
        elif k in ('dynamic', 'text', 'glasses'):
            txt = m.get('text', '')
            dyn = k == 'dynamic' or txt.strip() in DYN
            # words that carry a dynamic ("sub. pp - echo", "pp subito") are dynamics too: below the staff
            has_dyn = dyn or any(w.strip('.,!-()').lower() in DYN for w in txt.split()) or txt.lower().startswith('sub')
            size = m.get('size', 1.0) * (2.8 if dyn else 2.5) * sp
            w = text_width(txt, size, dyn) if k != 'glasses' else 5.2 * sp
            h = size * (0.8 if dyn else 0.9) if k != 'glasses' else 2.0 * sp
            # tempo and conducting words (♩=, "in 2", Allegro, rit., Tempo ...) always sit above the staff
            tempo = bool(re.search(r'[\u2669\u266a]|^in [1-6]\b|^slow [1-6]\b|\b(tempo|allegro|andante|adagio|moderato|presto|vivo|lento|largo|animando|accel|rit|rall|a tempo|meno|pi\u00f9|piu|poco)\b', txt.strip(), re.I))
            above = m.get('place', 'below' if has_dyn and not tempo else 'above') == 'above'
            x0 = x - (.4 * sp if dyn else .3 * sp)
            if not m.get('xy') and m.get('id') in erased_at and (tempo or 'place' in m) and m.get('anchor') != 'bar':
                x0 = erased_at[m['id']][0] - w / 2     # where the pencil was across, but on its proper side of the staff
            if m.get('xy') or (m.get('id') in erased_at and not (tempo or 'place' in m) and m.get('anchor') != 'bar'):  # exactly where the pencil it re-inks was
                cx_, cy_ = m['xy'] if m.get('xy') else erased_at[m['id']][:2]
                r = fitz.Rect(cx_ - w / 2, cy_ - h / 2, cx_ + w / 2, cy_ + h / 2)
            elif above and head is not None and re.fullmatch(r'[A-G][♯♭♮]?([–-][A-G][♯♭♮]?)?', txt.strip()):
                # a note-name fix ("A♯", "B♮–A♯"): centred over its own note head, just clear of the staff
                # (or of the head, when it sits above the staff), so it is read with that note
                hx_, hy_, top_ = seen_head(G, pno, head, top, sp)   # from the page itself: the bar map can be a few points out
                x0 = hx_ - w / 2 if '–' not in txt and '-' not in txt else hx_ - .3 * sp
                y_base = min(top_ - .5 * sp, hy_ - 1.1 * sp)
                r = fitz.Rect(x0, y_base - h, x0 + w, y_base)
                if os.environ.get('RM_DEBUG'): print('NOTE-NAME', m.get('id'), head, top, r)
            elif above:
                y_base = top - 1.2 * sp
                r = fitz.Rect(x0, y_base - h, x0 + w, y_base)
                if head is not None:
                    r = r + (0, min(0, head[1] - 1.5 * sp - r.y1), 0, min(0, head[1] - 1.5 * sp - r.y1))
                r = L.spot(pno, r, -.3 * sp, 3.5 * sp, sp)
            else:
                y_top = bot + 1.4 * sp
                r = fitz.Rect(x0, y_top, x0 + w, y_top + h)
                low = max([hy for hx, hy in hs if r.x0 - sp <= hx <= r.x1 + sp] + ([head[1]] if head is not None else []), default=None)
                if low is not None:  # under the lowest note it runs beneath, not just the first
                    r = r + (0, max(0, low + 1.5 * sp - r.y0), 0, max(0, low + 1.5 * sp - r.y0))
                r = L.spot(pno, r, .3 * sp, 3.5 * sp, sp)
            if k == 'glasses':
                cy = (r.y0 + r.y1) / 2 + .1 * sp
                rx, ry = 1.15 * sp, .85 * sp
                lx, rxc = r.x0 + .3 * sp + rx, r.x1 - .3 * sp - rx
                for cx in (lx, rxc):
                    ring = [(cx + rx * math.cos(t / 16 * 6.283), cy + ry * math.sin(t / 16 * 6.283)) for t in range(17)]
                    P.stroke([tp(q) for q in ring], .3 * sp, rng, 'even', .03)
                P.stroke([tp(q) for q in bez((lx + rx, cy - .2 * sp), (lx + rx + .3 * sp, cy - .7 * sp), (rxc - rx - .3 * sp, cy - .7 * sp), (rxc - rx, cy - .2 * sp), 8)], .26 * sp, rng, 'flat', .02)
                P.stroke([tp((r.x0 + .3 * sp, cy - .3 * sp)), tp((r.x0, cy - ry))], .24 * sp, rng, 'taper', .02)
                P.stroke([tp((r.x1 - .3 * sp, cy - .3 * sp)), tp((r.x1, cy - ry))], .24 * sp, rng, 'taper', .02)
            else:
                P.commit()
                P.words(tp((r.x0, r.y1 - (0.05 * size if dyn else 0.18 * size))), txt, size, rng, dynamic=dyn)
                if m.get('box'):
                    q = fitz.Rect(r.x0 - .5 * sp, r.y0 - .4 * sp, r.x1 + .5 * sp, r.y1 + .4 * sp)
                    pts = [(q.x0, q.y0), (q.x1, q.y0), (q.x1, q.y1), (q.x0, q.y1), (q.x0, q.y0 + .1)]
                    P.stroke([tp(p) for p in pts], .22 * sp, rng, 'even', .05)
                    r = q
            box = r
        elif k in ('hairpin', 'line'):
            to = m.get('to') or {}
            b2 = G.bar(m['mvt'], to.get('bar', m['bar'])) or b
            x2, _ = anchor(G, b2, {**to, 'at': to.get('at', 1.0)} if 'note' not in to else to)
            if b2['page'] != pno or b2['staff'] != b['staff']:  # runs on to the next staff: end at this staff's end
                x2 = G.pages[pno]['staves'][b['staff']]['x1'] - .5 * sp
                problems.append(f"{m.get('id')}: crosses a line break; drawn to the end of the staff")
            above = m.get('place', 'below') == 'above'
            h = 1.5 * sp
            if above:
                r = L.search(pno, fitz.Rect(x, top - 1.2 * sp - h, x2, top - 1.2 * sp), -.3 * sp, 8 * sp, tol=.03)
            else:
                r = L.search(pno, fitz.Rect(x, bot + 1.6 * sp, x2, bot + 1.6 * sp + h), .3 * sp, 8 * sp, tol=.03)
            cy = (r.y0 + r.y1) / 2
            if k == 'hairpin':
                op = .65 * sp
                if m.get('dir', 'cresc').startswith('cr'):
                    P.line(tp((r.x0, cy)), tp((r.x1, cy - op)), .12 * sp + .7); P.line(tp((r.x0, cy)), tp((r.x1, cy + op)), .12 * sp + .7)
                else:
                    P.line(tp((r.x0, cy - op)), tp((r.x1, cy)), .12 * sp + .7); P.line(tp((r.x0, cy + op)), tp((r.x1, cy)), .12 * sp + .7)
            else:
                xs = r.x0
                if m.get('text'):
                    P.commit()
                    xs += P.words(tp((r.x0, cy + .7 * sp)), m['text'], 2.0 * sp, rng) + .6 * sp
                while xs < r.x1 - .5 * sp:
                    P.stroke([tp((xs, cy)), tp((min(xs + sp, r.x1), cy))], .2 * sp, rng, 'flat', .01)
                    xs += 2 * sp
            box = r
        elif k in ('circle', 'cross'):
            tgt = m.get('target', 'dynamic' if k == 'circle' else 'above')
            if tgt == 'note' and head is not None:
                r = fitz.Rect(head[0] - .9 * sp, head[1] - .8 * sp, head[0] + .9 * sp, head[1] + .8 * sp)
            elif tgt == 'bar':  # the whole bar, e.g. a first ending that is not played
                r = fitz.Rect(b['x0'] + 1.0 * sp, top + .3 * sp, b['x1'] - 1.0 * sp, bot - .3 * sp)
            else:
                r = find_printed(G, b, x, tgt, whole_bar='note' not in m and 'at' not in m, hs=hs)
            if r is None:
                problems.append(f"{m.get('id')}: no printed sign found to {k} near {m['mvt']} bar {m['bar']}"); continue
            if k == 'circle':
                q = fitz.Rect(r.x0 - .6 * sp, r.y0 - .5 * sp, r.x1 + .6 * sp, r.y1 + .5 * sp)
                cx, cy, rx, ry, kk = (q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2, q.width / 2, q.height / 2, .5523
                Pp = lambda a, c: (cx + a * rx, cy + c * ry)
                pts = (bez(Pp(-.2, -1), Pp(-.2 - kk, -1), Pp(-1, -kk), Pp(-1, 0)) + bez(Pp(-1, 0), Pp(-1, kk), Pp(-kk, 1), Pp(0, 1))[1:]
                       + bez(Pp(0, 1), Pp(kk, 1), Pp(1, kk), Pp(1, 0))[1:] + bez(Pp(1, 0), Pp(1, -kk), Pp(kk, -1.05), Pp(-.05, -1.08))[1:])
                P.stroke([tp(p) for p in pts], .28 * sp, rng, 'even', .08)
                r = q
            else:
                q = fitz.Rect(r.x0 - .3 * sp, r.y0 - .3 * sp, r.x1 + .3 * sp, r.y1 + .3 * sp)
                P.stroke([tp((q.x0, q.y0)), tp((q.x1, q.y1))], .32 * sp, rng, 'taper', .03)
                P.stroke([tp((q.x1, q.y0)), tp((q.x0, q.y1))], .32 * sp, rng, 'taper', .03)
                r = q
            box = r
        else:
            problems.append(f"{m.get('id')}: unknown kind {k}"); continue
        if box is not None:
            L.take(pno, box)
            pr = fitz.Rect(tp((box.x0, box.y0)), tp((box.x1, box.y1)))
            placed.append(dict(id=m.get('id'), page=pno, rect=[round(v, 2) for v in pr], kind=k, mvt=m['mvt'], bar=m['bar']))
    for P in pens.values():
        P.commit()
    G.d.save(out, garbage=3, deflate=True)
    if placed_out:
        json.dump(placed, open(placed_out, 'w'), indent=1)
    print(f'{len(placed)} marks drawn -> {out}')
    for p in problems:
        print('  !', p)
    for c_ in checks:
        print('  CHECK', c_)
    print(f'{len(checks)} articulation checks failed' if checks else 'articulation checks: all marks at their note heads, opposite the stem, clear of print')
    return placed, problems



def seen_head(G, pno, head, top, sp):
    """The note head and the staff's top line as printed near a mapped head (page points): the darkest
    compact blob within 1.5 spaces of it once staff lines and stems are thinned away, and the topmost
    long dark row within 1.5 spaces of the mapped top line. Falls back to the mapped values."""
    pg = G.d[pno - 1]; z = 300 / 72
    clip = fitz.Rect(head[0] - 3 * sp, min(top, head[1]) - 2 * sp, head[0] + 3 * sp, max(top, head[1]) + 2 * sp) & pg.rect
    pix = pg.get_pixmap(dpi=300, clip=clip, colorspace=fitz.csGRAY)
    g = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width) < 110
    rows = g.mean(1) > .6
    ty = [i for i in range(len(rows)) if rows[i] and abs(clip.y0 + i / z - top) < 1.5 * sp]
    top2 = clip.y0 + ty[0] / z if ty else top
    core = ndimage.binary_opening(g, structure=np.ones((int(.45 * sp * z), int(.45 * sp * z))))
    lab, n = ndimage.label(core); best = None
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        cy, cx = ((sl[0].start + sl[0].stop) / 2) / z + clip.y0, ((sl[1].start + sl[1].stop) / 2) / z + clip.x0
        d = math.hypot(cx - head[0], cy - head[1])
        if d < 1.6 * sp and (best is None or d < best[0]):
            best = (d, cx, cy)
    return (best[1], best[2], top2) if best else (head[0], head[1], top2)

if __name__ == '__main__':
    a = sys.argv[1:]
    po = None
    if '--placed' in a:
        i = a.index('--placed'); po = a[i + 1]; del a[i:i + 2]
    render(*a[:5], placed_out=po)
