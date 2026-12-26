# Old part → part

The player has an older part covered in their pencil, often another edition, and wants the markings
on a clean one. The older part is the reference (`ref.pdf`).

1. **Look at every page of both.** Note which movements each has, crossed-out pages and duplicates
   (use the copy that isn't crossed out), and the **instrument key of every movement in both**.
   Editions often differ: one prints "in A" what the other has already transposed to B-flat.
2. **Map both** (SKILL.md step 2), each with its own `*_bars.json` and `*_barmap.json`. Give the
   movements the same names in both. Every movement must have the same number of bars; editions group
   rests differently (18 + 10 against 19 + 5), so compare totals. Slanted scans hide barlines from the
   detector: expect to `add` many.
3. **Read the pencil from enlarged crops**, 300 dpi or more with the contrast raised. `red_ink.py`
   can't find grey pencil. Write one item per marking with its bar and note.
4. **Sort each one:**
   - *Copy:* tempos, "in 1", dynamics, accents, breaths, cues, rings, stars, and reminders if the
     player wants them.
   - *Skip:* what the new part already prints (rehearsal letters, bar numbers, rest counts), page
     numbers, large crosses over unused pages. List what you skipped.
   - *Different instrument key:* note names, accidentals and fingerings are only right in the key
     they were written for. Transpose the passage first ([transpose.md](transpose.md)), or leave
     them out and say so. Tempos, dynamics and breaths always carry over.
   - *Corrected note:* the pencil may fix a misprint in the old edition. Check whether the new
     edition already has the right note; then no accidental is needed, only a note to the player.
   - *Editions disagree* (*mp* against *mf*): keep the printed one, and ask.
   - *Can't read it, or don't know what it means:* copy what is there and ask (`ask: true`). Never
     guess at a digit, a letter or a fingering.
5. `why` = where the pencil is and what it says: `pencil above bar 51: pitch!`.
6. Review as usual. For the vertical lens, compare each bar with the **old part**: is every pencil
   mark copied, skipped for a stated reason, or asked about?
