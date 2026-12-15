"""Give every detected bar its movement and bar number, from the bar-mapping agents' page notes.

usage: build_barmap.py [--pdf part.pdf] bars.json notes.json [more_notes.json ...] OUT_barmap.json

--pdf: snap barlines the agents added (read off an image by eye) onto the printed barline.

notes.json (written by the agents that read the overlays; one entry per staff, in page order):
  [{"page": 6, "staff": 0,
    "mvt": "No. 4",          # only where a new movement starts (numbering restarts there)
    "first_bar": 1,          # the printed number at the staff's start, if any (used as a check)
    "drop": [3],             # detected barline indices that are not barlines (stems, letters ...)
    "add": [182.5],          # x (page points = overlay pixels / 2) of real barlines the detector missed
    "rests": {"0": 18},      # bar index (after drop/add) -> how many bars a multi-bar rest counts
    "pickup": true,          # the staff's first bar is an incomplete pickup, numbered 0
    "set": {"4": 30},        # bar index -> number, for printed renumbering (repeats, endings)
    "skip": true,            # not part of the music (a cue staff, an ossia)
    "missing_staff_after": {"first_bar": 61, "bars": 3}   # a printed staff below this one wasn't detected
  }, ...]
For a full score (bars.json from detect_bars --score) give one entry per *system* (any staff of it,
usually S0 of the system): its corrections apply to every staff of the system, and the rows name
the system's first staff plus "system".
Bars are numbered on through staves and pages; a "first_bar" that disagrees with the running count is
reported (and wins), because it nearly always means a missed or false barline in the staff before.
Writes {"bars": [{"page", "staff", "k", "mvt", "bar"}], "pages": [...bars.json with the corrected
barlines...]}. bars.json itself is left as detected, so the notes can be edited and this re-run.
"""
import json
import math
import sys


def deskew_x(page, x, y):
    """overlay / page coordinates -> the deskewed frame bars.json uses (the inverse of geom.to_page)."""
    a = math.radians(page.get('skew', 0))
    cx, cy = page.get('centre', (0, 0))
    dx, dy = x - cx, y - cy
    return cx + dy * math.sin(a) + dx * math.cos(a)

def snapper(pdf_path, pages):
    """Agents read x positions off an image by eye; move each added barline to the darkest
    full-staff column within a staff space of it."""
    if not pdf_path:
        return lambda pno, s, x: x
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from geom import Geometry, Z
    G = Geometry(pdf_path, bars_path)

    def snap(pno, s, x):
        d = G.dark(pno)
        t, b = int(s['top'] * Z), int(s['bot'] * Z) + 1
        lo, hi = int((x - 1.2 * s['sp']) * Z), int((x + 1.2 * s['sp']) * Z)
        cols = [(d[t:b, c].mean(), -abs(c - x * Z), c) for c in range(max(lo, 0), min(hi, d.shape[1]))]
        best = max(cols) if cols else None
        return best[2] / Z if best and best[0] > .8 else x
    return snap


args = sys.argv[1:]
pdf = None
if '--pdf' in args:
    i = args.index('--pdf'); pdf = args[i + 1]; del args[i:i + 2]
bars_path, *note_paths, out = args
pages = {p['page']: p for p in json.load(open(bars_path))}
snap = snapper(pdf, pages)
notes = {}
for path in note_paths:
    for n in json.load(open(path)):
        if n.get('page'):
            notes[(n['page'], n['staff'])] = n

rows, problems = [], []
mvt, count = None, 0
for pno in sorted(pages):
    staves = pages[pno]['staves']
    score = any('system' in st for st in staves)
    for si, s in enumerate(staves):
        if score:
            members = [i for i, t in enumerate(staves) if t.get('system') == s.get('system')]
            if si != members[0]:
                continue  # numbered once per system (below), via its first staff
            n = next((notes[(pno, i)] for i in members if (pno, i) in notes), {})
        else:
            n = notes.get((pno, si), {})
        if n.get('skip'):
            s['skip'] = True
            continue
        xs = [x for i, x in enumerate(s['bars']) if i not in set(n.get('drop', []))]
        mid = (s['top'] + s['bot']) / 2
        xs = sorted(xs + [snap(pno, s, deskew_x(pages[pno], x, mid)) for x in n.get('add', [])])
        s['bars'] = xs
        if score:
            for i in members:
                staves[i]['bars'] = list(xs)
        if n.get('mvt') is not None and n.get('mvt') != mvt:
            mvt, count = n['mvt'], 0
        if mvt is None:
            problems.append(f'p{pno} S{si}: no movement named yet'); mvt = '?'
        fb = n.get('first_bar')
        start = 0 if n.get('pickup') else 1
        if fb is not None and fb != count + start and not (n.get('pickup') and fb == count + 1):
            problems.append(f'p{pno} S{si} ({mvt}): printed {fb}, running count says {count + start}')
            count = fb - start
        rests = {int(k): v for k, v in n.get('rests', {}).items()}
        sets = {int(k): v for k, v in n.get('set', {}).items()}
        for k in range(len(xs) - 1):
            if k in sets:
                count = sets[k] - 1
            if k == 0 and n.get('pickup'):
                rows.append(dict(page=pno, staff=si, k=k, mvt=mvt, bar=0, **({'system': s['system']} if score else {})))
                continue
            for _ in range(rests.get(k, 1)):
                count += 1
                rows.append(dict(page=pno, staff=si, k=k, mvt=mvt, bar=count, **({'system': s['system']} if score else {})))
        ms = n.get('missing_staff_after')
        if ms:  # a staff the detector missed: keep the count right; marks there can't be placed yet
            count = ms.get('first_bar', count + 1) + ms.get('bars', 0) - 1
            problems.append(f'p{pno} after S{si}: staff not detected (bars {ms.get("first_bar")}-{count}); '
                            'marks in it need detect_bars tuning or hand placement')

json.dump({'bars': rows, 'pages': list(pages.values())}, open(out, 'w'), indent=1)
mv = {}
for r in rows:
    mv[r['mvt']] = max(mv.get(r['mvt'], 0), r['bar'])
print(f'{len(rows)} bars in {len(mv)} movements: ' + ', '.join(f'{m}: {b}' for m, b in mv.items()))
if problems:
    print(f'{len(problems)} places where the printed number and the count disagree:')
    print('\n'.join('  ' + p for p in problems))
