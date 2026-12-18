"""Pen-and-ink drawing primitives: strokes that taper and wobble a little, ink blobs, handwritten words.

Everything is seeded, so the same mark always comes out the same way.
"""
import math
import os
import random
import re
import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
INKS = {'red': (0.80, 0.07, 0.10), 'pencil': (0.30, 0.30, 0.32), 'blue': (0.10, 0.25, 0.70), 'green': (0.05, 0.45, 0.20)}
# Handwriting font: Petaluma Script (SIL Open Font License, from Steinberg). get_fonts.sh fetches it.
FONT_CANDIDATES = [os.path.join(HERE, '..', 'fonts', 'PetalumaScript.otf'),
                   os.path.expanduser('~/.annotate-music-score/fonts/PetalumaScript.otf'),
                   '/Applications/MuseScore 4.app/Contents/Resources/fonts/PetalumaScript.otf',
                   '/usr/share/fonts/opentype/petaluma/PetalumaScript.otf']
# Round-topped handwritten digits where the system has them (macOS); otherwise the script font's own.
DIGIT_CANDIDATES = ['/System/Library/Fonts/Noteworthy.ttc']
DYN = {'p', 'pp', 'ppp', 'pppp', 'f', 'ff', 'fff', 'mp', 'mf', 'fp', 'sf', 'sfz', 'sfp', 'fz', 'rf', 'rfz'}


def first(paths):
    return next((p for p in paths if os.path.exists(p)), None)


FONT = first(FONT_CANDIDATES)
DIGIT_FONT = first(DIGIT_CANDIDATES) or FONT


def rng_for(*key):
    return random.Random('/'.join(str(k) for k in key))


def bez(p0, p1, p2, p3, n=12):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def resample(pts, step=0.35):
    if len(pts) < 2:
        return pts
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out


def rot(pts, c, ang, sc=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + sc * ((x - c[0]) * ca - (y - c[1]) * sa), c[1] + sc * ((x - c[0]) * sa + (y - c[1]) * ca)) for x, y in pts]


class Pen:
    def __init__(self, page, ink='red'):
        self.page = page
        self.ink = INKS.get(ink, ink) if isinstance(ink, str) else tuple(ink)
        self.sh = page.new_shape()

    def commit(self):
        self.sh.commit()
        self.sh = self.page.new_shape()

    def stroke(self, pts, width, rng, profile='taper', wobble=0.12):
        """A pen stroke along pts: a filled outline whose width follows a profile, with a gentle wobble.
        profile: taper (pressed then lifted), slur (thin ends, full middle), even, flat (same width)."""
        pts = resample(pts)
        n = len(pts)
        if n < 2:
            return
        L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) or 1
        ph1, ph2, f1, f2 = rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(.6, 1.4), rng.uniform(1.5, 2.6)
        left, right, s = [], [], 0.0
        for i, (x, y) in enumerate(pts):
            if i:
                s += math.dist(pts[i - 1], pts[i])
            t = s / L
            a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
            tx, ty = b[0] - a[0], b[1] - a[1]
            tl = math.hypot(tx, ty) or 1
            nx, ny = -ty / tl, tx / tl
            if profile == 'slur':
                w = width * (0.18 + 1.0 * math.sin(math.pi * t) ** 0.8)
            elif profile == 'flat':
                w = width
            elif profile == 'even':
                w = width * (0.75 + 0.25 * math.sin(math.pi * t))
            else:
                w = width * min(1.0, 0.55 + 2.2 * t) * min(1.0, 0.35 + 1.6 * (1 - t))
            if profile != 'flat':
                w *= 1 + 0.08 * math.sin(f2 * 6.28 * t + ph2)
            off = wobble * math.sin(f1 * 3.14 * t + ph1) * min(1.0, L / 12)
            cx, cy = x + nx * off, y + ny * off
            left.append(fitz.Point(cx + nx * w / 2, cy + ny * w / 2))
            right.append(fitz.Point(cx - nx * w / 2, cy - ny * w / 2))
        self.sh.draw_polyline(left + right[::-1])
        self.sh.finish(fill=self.ink, color=None, closePath=True)
        caps = (width, width) if profile == 'flat' else (width * 0.5, width * 0.3)
        for (x, y), w in zip((pts[0], pts[-1]), caps):
            self.sh.draw_circle(fitz.Point(x, y), max(w / 2, 0.12))
            self.sh.finish(fill=self.ink, color=None)

    def line(self, a, b, width=1.3):
        """A ruled-looking straight line (hairpins): drawn exactly, round caps."""
        self.sh.draw_line(fitz.Point(*a), fitz.Point(*b))
        self.sh.finish(color=self.ink, width=width, lineCap=1)

    def blob(self, c, rx, ry, rng, ang=None):
        ang = rng.uniform(-0.6, 0.6) if ang is None else ang
        pts = []
        for i in range(16):
            a = 6.2832 * i / 16
            rr = 1 + rng.uniform(-0.08, 0.08)
            x, y = rx * rr * math.cos(a), ry * rr * math.sin(a)
            pts.append(fitz.Point(c[0] + x * math.cos(ang) - y * math.sin(ang), c[1] + x * math.sin(ang) + y * math.cos(ang)))
        self.sh.draw_polyline(pts)
        self.sh.finish(fill=self.ink, color=None, closePath=True)

    def words(self, origin, text, size, rng, dynamic=False):
        """Handwritten words at a baseline origin; dynamics lean right like written italics.
        Returns the width written."""
        self.commit()
        text = text.replace('\xa0', ' ').replace('—', ' - ').replace('–', '-').replace('→', '->')  # the script font has no long dashes
        org = fitz.Point(origin[0] + (1.0 if dynamic else 0), origin[1] + rng.uniform(-.2, .2))
        m = fitz.Matrix(rng.uniform(-2.0, 1.5))
        if dynamic:
            m = fitz.Matrix(1, 0, 0.22, 1, 0, 0) * m
        x = 0.0
        for run in re.findall(r'♩|\d+|[^\d♩]+', text):
            if run == '♩':  # the script font has no note symbol: draw a quarter note by hand (tempo marks)
                self.blob((org.x + x + .3 * size, org.y - .17 * size), .27 * size, .19 * size, rng, ang=-.35)
                self.stroke([(org.x + x + .55 * size, org.y - .22 * size), (org.x + x + .55 * size, org.y - 1.0 * size)], .07 * size, rng, 'flat', .01)
                self.commit()
                x += .68 * size
                continue
            digits = run[0].isdigit()
            f = DIGIT_FONT if digits else FONT
            fs = size * (0.98 if digits else 1.0)
            if f:
                name = 'HandDigits' if digits else 'HandScript'
                self.page.insert_text(org + (x, 0), run, fontsize=fs, fontname=name, fontfile=f, color=self.ink, fill=self.ink,
                                      render_mode=2, border_width=0.035 if dynamic else (0.045 if digits else 0.02), morph=(org, m))
                x += fitz.Font(fontfile=f).text_length(run, fontsize=fs)
                x += fs * 0.22 * (len(run) - len(run.rstrip()))  # the script font's space is narrow
            else:  # no handwriting font installed: an italic face still reads as written
                self.page.insert_text(org + (x, 0), run, fontsize=fs, fontname='Times-BoldItalic' if dynamic else 'Helvetica-Oblique',
                                      color=self.ink, morph=(org, m))
                x += fitz.get_text_length(run, fontname='Times-BoldItalic' if dynamic else 'Helvetica-Oblique', fontsize=fs)
        return x


def text_width(text, size, dynamic=False):
    text = text.replace('\xa0', ' ').replace('—', ' - ').replace('–', '-').replace('→', '->')
    w = .68 * size * text.count('♩')
    text = text.replace('♩', '')
    for run in re.findall(r'\d+|\D+', text):
        digits = run[0].isdigit()
        f = DIGIT_FONT if digits else FONT
        fs = size * (0.98 if digits else 1.0)
        if f:
            w += fitz.Font(fontfile=f).text_length(run, fontsize=fs) + fs * 0.22 * (len(run) - len(run.rstrip()))
        else:
            w += fitz.get_text_length(run, fontname='Helvetica-Oblique', fontsize=fs)
    return w + (1.0 if dynamic else 0)
