# annotate-music-score

A skill for Claude Code and the Claude app that puts rehearsal markings on a musician's part, in clean pen-style
handwriting:

- **from a conductor's marked score**: red marks on the full score are copied onto your part;
- **from a conductor's written notes**: "m. 40: circle the p and write sub.", "m. 96: no fermata, cross it out";
- **from your old pencilled part**: your markings move from one edition to another;
- **from your own requests**: "breath after the first note of 34", "write *in 1* at the Presto".

It can also reset passages for another instrument key, such as a part "in A" for a B-flat clarinet.

Apart from passages you ask to have transposed, your part stays exactly as printed. Marks are drawn on top, in the right bar and on the right note,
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

## Two ways to use it

| | Claude Code | Claude app (web, phone, desktop) |
|---|---|---|
| Review page | local app in your browser | private artifact, made for a phone |
| Comments | saved on your computer | saved with the artifact; tell Claude when you're done |
| Your music | work files stay on your computer | uploaded to your chat; page images go in the artifact if you agree |

## Install

### Claude app

Get `annotate-music-score.skill` (from the releases page if there is one, or make it with
`scripts/package_skill.sh`) and add it as a skill in Claude's settings. Your plan or organization
decides whether custom skills are allowed, and code execution with access to package registries must
be on. Then attach your part and ask.

### Claude Code

```
/plugin marketplace add wingyiuc/annotate-music-score
/plugin install annotate-music-score@annotate-music-score
```

The skill sets up its Python environment on first use (PyMuPDF, NumPy, SciPy, Pillow).

## Use

Just ask, with your files:

> Here's my horn 3 part and the conductor's rehearsal notes. Put everything meant for me into the part.

> Transfer the conductor's red marks from this score onto my Viola part.

> Copy the pencil from my old Act II part onto this clean one, and put everything in B-flat.

> Circle every pp in the second movement and add "in 1" at the Scherzo.

### Input and output folders

In a clone of this repository, with Claude Code opened in it, put your part, score and notes in
`input/` and pick up the marked PDF from `output/`. Work files go in `work/`. Git ignores everything
in all three, so your music can't be committed by accident.

These folders are for Claude Code. In the Claude app, attach the files to the chat instead; the marked
PDF comes back there.

## Your music stays yours

Printed parts and scores are usually under copyright even when the composer isn't, and a
conductor's markings and notes are their own work. In Claude Code the skill keeps its work files
in a folder on your machine and never commits them. In the Claude app the review page is an artifact
only you can open; don't share it, and delete it when you're done. This repository contains no music.

## Credits and licences

- Code: MIT (see `LICENSE`).
- Handwriting font: [Petaluma Script](https://github.com/steinbergmedia/petaluma) by Steinberg,
  SIL Open Font License 1.1, bundled unmodified in the skill's `fonts/` with its licence.
- PDF engine: [PyMuPDF](https://pymupdf.readthedocs.io), AGPL-3.0 (installed separately).
- Engraving of transposed passages: [LilyPond](https://lilypond.org), GPL (installed separately, only when needed).
