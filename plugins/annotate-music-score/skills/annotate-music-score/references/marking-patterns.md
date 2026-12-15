# How a conductor marks a part — measured patterns

These come from a real project: a conductor's red marks on a full symphony, copied onto a player's
part and corrected by that player until they signed off every page. They were measured on
1,356 marks. Sizes and distances are in **staff spaces** (sp = the gap between two staff lines), so
they apply to any part at any size. `render_marks.py` uses these numbers; reviewers check against
them. Read [music-basics.md](music-basics.md) first.

## The vocabulary (what a conductor actually draws, by frequency)

| mark | share | how it's written |
|---|---|---|
| staccato dot | ~45% | a small round dot, 0.5 sp |
| accent `>` | ~11% | 1.24 sp wide × 0.66 sp tall, two straight arms |
| breath comma | ~17% | 1.0 sp wide × 1.66 sp tall: a round head and a tail curling down-left |
| **shorten**: flag + rest | ~10% | a flag added to the note's stem plus a rest after it (quarter → eighth + eighth rest). This is how "clip it", "short", "8th + rest" is written; never in words. |
| tenuto dash | ~3% | 1.34 sp wide, even thickness, flat |
| slur / tie | ~1% | a thin curve, thicker in the middle |
| hairpin `<` `>` | <1% | ruled straight lines |
| caesura `//` | <1% | two strokes from top left to bottom right |
| words and dynamics | ~4% | see below |

When the source says to shorten, accent, separate or breathe, use the **sign**, not words. Words
are for what no sign can say.

## Where each one goes

**Staccato dot** (799 measured)
- 100% on the note-head side, opposite the stem (stem down → above; stem up → below).
- Centred on the head (horizontal offset ≈ 0).
- 0.45 sp beyond the head's outer edge, which puts its centre 0.7–1.7 sp from the head's centre.
- Inside the staff it sits **in a space, never on a line** (100%).

**Tenuto** (55): opposite the stem (100%), centred, 1.1–2.1 sp from the head's centre (just past
the head). Never under a dynamic.

**Accent** (202): opposite the stem, centred on the head, **always outside the staff** (0.5 sp
beyond the outer edge of the note, or 0.5 sp outside the staff if the note is inside it). It
stays between the note and any dynamic.

**Breath comma** (300)
- Above the staff, its foot about 0.6 sp above the top line (0.4–1.8 sp).
- About 60% of the way from the note it follows to the next note (30–90%). Never over its own
  note, never over the next one.
- Typically 1.6 sp to the right of the note it follows.

**Shorten**: the flag hangs from the free end of the note's stem: down from an up-stem, curling up
from a down-stem. An eighth rest goes in the middle of the staff, 1.6–2.2 sp after the note.

**Caesura** `//`: two parallel strokes from **top left to bottom right**, through the top of the
staff. They go at the end of the bar unless placed, and at the start of the bar when the caesura
is before its first note.

## Words and dynamics

- **Dynamics**: handwritten at about 2.8 sp, leaning right, below the staff about 1 sp under it.
  A written dynamic sits **beside** a printed one, never on it.
- **sub.** goes just before the dynamic it changes (`sub. p`). **!** goes right after it (`f!`,
  `ff!`) for "really this loud".
- **Tempo / conducting** (`in 3`, `in 2 𝅗𝅥 = 120`) is about 2.3 sp, above the staff, on the line of
  the printed tempo heading, right after it.
- **Short remarks** in the player's language: `(slow build)`, `only one f`, `(2nd time only)`,
  `solo →`. Brackets mark a reminder rather than an
  instruction.

## Corrections the player made (do these right the first time)

- Articulations on the **stem side** were wrong. Always put them on the head side.
- Dots, tenutos and accents **too far** from the note ("too high, I almost couldn't see it", "right
  below the note, not that far below it"). They sit right at the head.
- An articulation **under the dynamic** was wrong. It goes between the note and the dynamic.
- An accent **misaligned** with its note: centre it on the head ("right on top of the note").
- Caesura in the **wrong direction**: top left to bottom right.
- A **redundant** mark that repeats one already printed or already written: remove it. Two breaths
  in one spot, or a dot where the source has only a dash, are errors.
- A **flag that covers a rest**: draw it close to the stem.
- Tempo words **far from the tempo heading**: they go right beside it.
- **Missing** marks were the most common correction: breath commas, staccato dots on every note of a
  figure, accents the score shows. When the instruction covers a passage, mark every note it covers.
- Look at the **neighbouring parts** (e.g. the flute playing the same figure): a mark they have and
  this part lacks is usually missing here too.
