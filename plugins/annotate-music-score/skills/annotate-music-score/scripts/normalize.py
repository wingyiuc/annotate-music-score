"""Make a working copy of a part PDF whose pages are upright and unrotated.

usage: normalize.py IN.pdf OUT.pdf

Scanned parts often carry a /Rotate flag (the scanner stored the image sideways). Drawing on such
pages means every coordinate has to be rotated, so every later step works on this copy instead:
the rotation is folded into the page content (no re-rendering, no quality loss), so the page
looks the same but its coordinates are the ones the reader sees.
"""
import sys
import fitz

src, out = sys.argv[1:3]
d = fitz.open(src)
for p in d:
    if p.rotation:
        p.remove_rotation()
d.save(out, garbage=3, deflate=True)
print(f'{len(d)} pages -> {out}')
