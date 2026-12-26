# Resetting a passage in another instrument key

For a player whose part changes key where they won't change instrument: a bass clarinettist with
"in A" movements and only a B-flat instrument, a horn player with parts in E or D, a trumpeter in A.
This is the one case where music is re-engraved. Everything else stays as printed.

## The interval
Written notes move opposite to the instrument. From an instrument sounding pitch P for written C to
one sounding Q, move the written notes by P − Q:

| printed for | player has | written notes move | `\transpose` |
|---|---|---|---|
| A | B-flat | down a minor second | `f e` |
| B-flat | A | up a minor second | `e f` |
| C | B-flat | up a major second | `c d` |
| E (horn) | F | down a minor second | `f e` |
| D (horn) | F | down a minor third | `f d` |
| E-flat (horn) | F | down a major second | `f ees` |

Choose the letter names so the key is readable: G major a half step down is F-sharp (six sharps,
`f e`) or G-flat (six flats, `f fes`). If the player has a transposed copy, use the key it uses.
Check the range: the low end may leave the instrument. **Ask before moving any octave.** Old bass
clarinet parts in bass clef may sound an octave apart from treble-clef ones; ask, don't assume.

## Do it
1. `pip install lilypond` (the wheel includes the program; find it with
   `find <venv> -name lilypond -type f`).
2. Copy `assets/transpose.ly` to the work folder. Transcribe each system **as printed**, in the old
   key, one `\book` per system, with the same bars per line. Work from crops at 200 dpi or more. Keep
   slurs, dynamics, rests, rehearsal letters and accidentals. Let LilyPond transpose.
3. Measure the old staves from `overlay.py` (2 pixels per point) and write the spec for
   `place_staves.py`: white boxes over the old systems, the new ones in place, "in A" changed to
   "in B-flat", bar numbers put back, "change to A / B-flat" notes removed on this page **and where
   the movement before or after mentions the change**.
   ```bash
   $PY $SK/place_staves.py $W/part_src.pdf $W/staves.json $W/part_bb.pdf
   ```
   Then `normalize.py part_bb.pdf part.pdf` and go on with the workflow. Map the bars after this
   step, not before.

## Check it, note by note
A wrong note here is worse than a missing mark.
1. Compare the new staves with the printed ones: every note is the right interval away, every
   accidental, tie, slur and dynamic is there, bar counts are equal, no trace of the old print is left.
2. If any transposed copy exists (the player's old part), compare every note with it too. Where they
   differ, work out which is right from the original, and tell the player.
3. If there is no second copy, transcribe the passage a second time from the crops without looking at
   the first, and compare.
4. Add a note for the player on the passage (`notes_extra.json`): what was printed, what it is now.
