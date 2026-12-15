"""Find staves and barlines on every page of a (normalized) part PDF.

usage: detect_bars.py PART.pdf OUT.json [--score]      (then overlay.py to see what it found)

--score: a full score. Staves are grouped into systems and barlines are found per system (dark
through most of its staves), and every staff gets its system's barlines and a "system" index.

Works on scans and on engraved PDFs alike: each page is rendered to grey pixels and
  * staff lines are rows that are dark across most of the line's length, grouped in fives;
  * barlines are thin dark columns that span the staff exactly (top line to bottom line) and do not
    run on past it the way note stems do.
Output (PDF points, page numbers 1-based):
  [{"page": 1, "skew": deg, "centre": [cx, cy], "staves": [{"top", "bot", "sp", "x0", "x1", "bars": [x, ...]}]}]
Staff coordinates are in the page's *deskewed* frame (scans are often tilted a fraction of a degree);
geom.to_page() turns them back into page coordinates for drawing.
"bars" are barline x positions including the staff's left edge (x0) and right end, so bar k of a
staff spans bars[k]..bars[k+1]. Detection is a proposal: build_barmap.py and the bar-mapping agents
check it against the printed bar numbers.
"""
import json, os, sys
import fitz
import numpy as np
from scipy import ndimage

Z = 3.0  # pixels per point
FULL = 0.97  # how much of the staff height a barline column must cover
CLUTTER = 0.22  # how busy a barline's ends may be (beams / note heads mean a stem)
SIDE_HEADS = True  # reject columns with a note head beside them


def render(page):
    pix = page.get_pixmap(matrix=fitz.Matrix(Z, Z), colorspace=fitz.csGRAY, alpha=False)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w)


def deskew_angle(dark):
    """Small rotation (degrees) that makes staff lines horizontal, by maximising row-projection peaks."""
    small = dark[::4, ::4]
    best, best_a = -1, 0.0
    for a in np.arange(-1.2, 1.21, 0.05):
        r = ndimage.rotate(small.astype(np.uint8), a, reshape=False, order=0)
        prof = r.sum(1).astype(float)
        score = (prof ** 2).sum()
        if score > best:
            best, best_a = score, a
    return best_a


def staff_lines(dark):
    h, w = dark.shape
    # keep only long horizontal runs (staff lines, beams), so text and notes don't count
    hor = ndimage.binary_opening(dark, structure=np.ones((1, int(20 * Z))))
    prof = hor.sum(1) / w
    rows = np.nonzero(prof > 0.12)[0]
    lines, cur = [], []
    for y in rows:
        if cur and y - cur[-1] > 2:
            lines.append(cur); cur = []
        cur.append(y)
    if cur:
        lines.append(cur)
    return [(np.mean(l), len(l), l[0], l[-1]) for l in lines]


def group_staves(lines):
    """Five evenly spaced lines = a staff. Beams and hairpins also survive the opening and sometimes merge
    with a staff line into one thick band, so a line "matches" when the expected height falls inside a
    band; the best evenly spaced five among nearby candidates wins."""
    L = sorted(lines)
    ys = [l[0] for l in L]

    def hit(y, tol):
        best = None
        for m, (c, th, a, b) in enumerate(L):
            e = 0 if a - 1 <= y <= b + 1 else min(abs(y - a), abs(y - b))
            if e <= tol and (best is None or e < best[1]):
                best = (m, e)
        return best

    used, staves = set(), []
    for i, (y0, th0, a0, b0) in enumerate(L):
        if i in used or th0 > 3.5 * Z:
            continue
        best = None
        for j in range(i + 1, len(L)):  # j = the bottom line; spacing from the full height is stable
            if L[j][1] > 3.5 * Z: continue
            s_ = (ys[j] - y0) / 4
            if s_ < 2 * Z: continue  # staff space 2-10 pt
            if s_ > 10 * Z: break
            idx, err = [i], 0.0
            for k in (1, 2, 3):
                h = hit(y0 + k * s_, max(1.5, .15 * s_))
                if not h:
                    idx = None; break
                idx.append(h[0]); err += h[1]
            if idx:
                idx.append(j)
                if best is None or err < best[0]:
                    best = (err, idx, s_)
        if best:
            _, idx, s_ = best
            if not used & set(idx):
                used |= set(idx)
                staves.append((ys[idx[0]], ys[idx[4]], (ys[idx[4]] - ys[idx[0]]) / 4))
    # second pass for staves crowded with beams: the page's own staff space, any 4 of the 5 lines
    if staves:
        sp = float(np.median([st[2] for st in staves]))
        taken = [(st[0] - sp, st[1] + sp) for st in staves]
        for i, (y0, th0, a0, b0) in enumerate(L):
            if i in used or any(a <= y0 <= b for a, b in taken):
                continue
            for top in ([y0] if th0 <= 3.5 * Z else [a0 + 1, b0 - 1]):
                hits = [hit(top + k * sp, .25 * sp) for k in range(5)]
                if sum(h is not None for h in hits) >= 4 and not any(a <= top + 4 * sp <= b for a, b in taken):
                    staves.append((top, top + 4 * sp, sp))
                    taken.append((top - sp, top + 5 * sp))
                    used |= {h[0] for h in hits if h}
                    break
        staves.sort()
    return staves


def barlines(dark, top, bot, sp):
    t, b = int(round(top)), int(round(bot))
    band = dark[t:b + 1]
    # scanned barlines break up and lean a pixel: allow one pixel either side, and a few gaps
    band = band | np.roll(band, 1, axis=1) | np.roll(band, -1, axis=1)
    full = band.mean(0) > FULL
    # where the staff exists: columns where most of the five lines are dark
    rows = [int(round(top + k * (bot - top) / 4)) for k in range(5)]
    w_ = max(1, int(.25 * sp))  # scans bow a little: look a quarter space either side of each line
    on = np.mean([dark[max(r - w_, 0):r + w_ + 1].any(0) for r in rows], axis=0) >= 0.8
    on = ndimage.binary_closing(on, np.ones(int(2 * sp)))
    xs = np.nonzero(on)[0]
    if not len(xs):
        return None
    x0, x1 = xs.min(), xs.max()
    lab, n = ndimage.label(full)
    out = []
    for k in range(1, n + 1):
        cols = np.nonzero(lab == k)[0]
        a, c = cols.min(), cols.max()
        if c - a + 1 > 0.9 * sp:  # too wide for a barline (a beam stack or a block)
            continue
        ext = int(0.6 * sp)
        above = dark[max(t - ext, 0):t - int(.15 * sp), a:c + 1].mean() if t - int(.15 * sp) > 0 else 0
        below = dark[b + int(.15 * sp):b + ext, a:c + 1].mean()
        if above > 0.6 or below > 0.6:  # runs on past the staff: a stem
            continue
        # a stem ends in a beam or a note head; a barline's ends only meet the staff lines
        def clutter(yc):
            y0_, y1_ = int(yc - .5 * sp), int(yc + .5 * sp) + 1
            win = dark[max(y0_, 0):y1_, max(a - int(sp), 0):c + int(sp) + 1].copy()
            win[:, (a - max(a - int(sp), 0)):(c - max(a - int(sp), 0) + 1)] = False
            rows_ = [i for i in range(win.shape[0]) if win[i].mean() < 0.85]  # drop staff-line rows
            return win[rows_].mean() if rows_ else 0
        if clutter(t) > CLUTTER or clutter(b) > CLUTTER:
            continue
        # a stem carries a note head next to it inside the staff: look for a fat blob beside the column
        side = dark[t:b + 1, max(a - int(1.3 * sp), 0):a].mean(0) if a > 0 else np.zeros(1)
        side2 = dark[t:b + 1, c + 1:c + 1 + int(1.3 * sp)].mean(0)
        if SIDE_HEADS and ((side > 0.45).sum() > 0.5 * sp or (side2 > 0.45).sum() > 0.5 * sp):
            # still a barline if it's part of a double/final bar (another full column close by)
            near = [o for o in range(1, n + 1) if o != k and abs(np.nonzero(lab == o)[0].mean() - (a + c) / 2) < 1.2 * sp]
            if not near:
                continue
        out.append((a + c) / 2)
    merged = []
    for x in sorted(out):  # double / final barlines -> one position (the last stroke)
        if merged and x - merged[-1] < 1.2 * sp:
            merged[-1] = x
        else:
            merged.append(x)
    return x0, x1, merged


def systems_of(found):
    """Group a score page's staves into systems: a gap much larger than the usual one starts a new system."""
    if len(found) < 2:
        return [list(range(len(found)))]
    gaps = [found[i + 1][0] - found[i][1] for i in range(len(found) - 1)]
    med = float(np.median(gaps))
    out, cur = [], [0]
    for i, gp in enumerate(gaps):
        if gp > 1.8 * med and gp > 6 * found[i][2]:
            out.append(cur); cur = []
        cur.append(i + 1)
    out.append(cur)
    return out


def system_barlines(dark, staves_px):
    """Barlines of a score system: columns that are dark through (nearly) every staff of the system,
    which note stems never are."""
    w = dark.shape[1]
    full = []
    for top, bot, sp in staves_px:
        full.append(dark[int(round(top)):int(round(bot)) + 1].mean(0) > 0.95)
    cnt = np.sum(full, axis=0)
    need = max(2, int(np.ceil(0.6 * len(staves_px)))) if len(staves_px) > 1 else 1
    cols = cnt >= need
    lab, n = ndimage.label(cols)
    sp = float(np.median([s[2] for s in staves_px]))
    xs = []
    for k in range(1, n + 1):
        c = np.nonzero(lab == k)[0]
        if c.max() - c.min() < 0.9 * sp:
            xs.append((c.min() + c.max()) / 2)
    merged = []
    for x in xs:
        if merged and x - merged[-1] < 1.2 * sp:
            merged[-1] = x
        else:
            merged.append(x)
    return merged


def detect(path, score=False):
    d = fitz.open(path)
    res = []
    for pno, page in enumerate(d, 1):
        g = render(page)
        dark = g < 150
        ang = deskew_angle(dark)
        if abs(ang) >= 0.1:
            dark = ndimage.rotate(dark.astype(np.uint8), ang, reshape=False, order=0).astype(bool)
        staves = []
        found = group_staves(staff_lines(dark))
        sys_bars, sys_of = {}, {}
        if score:
            for si, members in enumerate(systems_of(found)):
                xs = system_barlines(dark, [found[i] for i in members])
                for i in members:
                    sys_bars[i], sys_of[i] = xs, si
        per = {idx: barlines(dark, *f) for idx, f in enumerate(found)}
        sys_x = {}
        if score:  # one left edge per system, so bar k means the same bar on every staff of it
            for idx in per:
                if per[idx]:
                    sys_x.setdefault(sys_of[idx], []).append((per[idx][0], per[idx][1]))
            sys_x = {k: (float(np.median([a for a, _ in v])), float(np.median([b for _, b in v]))) for k, v in sys_x.items()}
        for idx, (top, bot, sp) in enumerate(found):
            r = per[idx]
            if not r:
                continue
            x0, x1, bars = r
            if score:
                x0, x1 = sys_x[sys_of[idx]]
                bars = [x for x in sys_bars[idx] if x0 - sp <= x <= x1 + sp]
                if bars and bars[0] - x0 < 6 * sp:  # the system's opening line, left of the clefs
                    x0 = bars.pop(0)
            bars = [x for x in bars if x - x0 > 3 * sp]  # a barline at the very start is the system bracket (a first bar holds a clef, so is wider)
            if not bars or x1 - bars[-1] > 1.5 * sp:
                bars.append(x1)
            st = dict(top=top / Z, bot=bot / Z, sp=sp / Z, x0=x0 / Z, x1=x1 / Z, bars=[x0 / Z] + [x / Z for x in bars])
            if score:
                st['system'] = sys_of[idx]
            staves.append(st)
        res.append(dict(page=pno, skew=round(float(ang), 2), centre=[(g.shape[1] - 1) / 2 / Z, (g.shape[0] - 1) / 2 / Z], staves=staves))
    return res


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--score']
    r = detect(args[0], score='--score' in sys.argv)
    json.dump(r, open(args[1], 'w'), indent=1)
    print(f"{len(r)} pages, {sum(len(p['staves']) for p in r)} staves, "
          f"{sum(len(s['bars']) - 1 for p in r for s in p['staves'])} bars")
