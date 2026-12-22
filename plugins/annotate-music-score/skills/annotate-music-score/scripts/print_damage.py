"""Find printed ink that marking removed: pixels black in the unmarked PDF but white in the marked one.
Dark pencil the eraser removed on purpose shows up too, so give every hit to a visual reviewer
(SKILL.md "Hand over" step 5) with a before/after crop; this only says where to look.
usage: print_damage.py part.pdf marked.pdf out.json"""
import json, sys
import fitz, numpy as np
from scipy import ndimage


def gray(page, colour):
    pm = page.get_pixmap(dpi=150, colorspace=fitz.csGRAY if not colour else fitz.csRGB)
    a = np.frombuffer(pm.samples, np.uint8).reshape(pm.height, pm.width, pm.n)
    return a[:, :, :3].min(2) if colour else a[:, :, 0]


def main(part, marked, out):
    o, m, Z, hits = fitz.open(part), fitz.open(marked), 150 / 72, []
    for i in range(len(o)):
        lost = (gray(o[i], False) < 110) & (gray(m[i], True) > 200)   # red pen is not white, so it never counts
        lab, _ = ndimage.label(ndimage.binary_dilation(lost, iterations=2))
        for sl in ndimage.find_objects(lab):
            n = int(lost[sl].sum())
            if n >= 12:
                hits.append({'page': i + 1, 'px': n, 'rect': [round(sl[1].start / Z, 1), round(sl[0].start / Z, 1),
                                                             round(sl[1].stop / Z, 1), round(sl[0].stop / Z, 1)]})
    json.dump(hits, open(out, 'w'), indent=1)
    print(f'{len(hits)} spots where ink went missing -> {out}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
