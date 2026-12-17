# annotate-music-score

A Claude Code plugin that puts rehearsal markings on a musician's part, in clean pen-style
handwriting:

- **from a conductor's marked score**: red marks on the full score are copied onto your part;
- **from a conductor's written notes**: "m. 40: circle the p and write sub.", "m. 96: no fermata, cross it out";
- **from your own requests**: "breath after the first note of 34", "write *in 1* at the Presto".

Your part stays exactly as printed. Marks are drawn on top, in the right bar and on the right note,
clear of the printed ink. Before you see anything, a fan-out of reviewer agents checks the result:

1. **bar by bar**: is every mark on the right note, legible, and saying what the source says?
2. **vertically**: the same bar across the orchestra (or every note addressed to your section).
   Did your part miss what your neighbours got?
3. **globally**: tempo, "in 1", repeats, cuts, Da Capo routes and other instructions written once
   for everyone.

An independent judge agent then decides each finding, so you get a clean part, not a list of 100
questions. With a marked score, the review app puts the score and your part side by side, linked by a pointer:
hover a bar in one and the other jumps to the same bar. A local review app shows every mark with the source's own words: you resolve what's right,
or send back what's wrong. Findings go from **to do** (fix needed) to **fixed** (please check)
to **resolved & archived**.

**[Read the illustrated guide →](https://claude.ai/artifact/Khv5rJqRFsd6JxPkuFGEzs)** An interactive
page on what the skill does, the linked score ↔ part pointer, the review flow, and how it's built with
harness engineering.

## Install

In Claude Code:

```
/plugin marketplace add wingyiuc/annotate-music-score
/plugin install annotate-music-score@annotate-music-score
```

The skill sets up its Python environment on first use (PyMuPDF, NumPy, SciPy, Pillow) and fetches
the handwriting font (Petaluma Script).

## Use

Just ask, with your files:

> Here's my horn 3 part and the conductor's rehearsal notes. Put everything meant for me into the part.

> Transfer the conductor's red marks from this score onto my Viola part.

> Circle every pp in the second movement and add "in 1" at the Scherzo.

## Your music stays yours

Printed parts and scores are usually under copyright even when the composer isn't, and a
conductor's markings and notes are their own work. The skill keeps everything in a work folder on
your machine, never uploads or commits it, and this repository contains no music.

## Credits and licences

- Code: MIT (see `LICENSE`).
- Handwriting font: [Petaluma Script](https://github.com/steinbergmedia/petaluma) by Steinberg,
  SIL Open Font License 1.1. It is downloaded at setup, not bundled.
- PDF engine: [PyMuPDF](https://pymupdf.readthedocs.io), AGPL-3.0 (installed separately).
