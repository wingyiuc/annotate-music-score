# Music basics for marking a part

Every agent that plans, places or reviews marks reads this first. These are standard notation
and engraving rules (see Elaine Gould, *Behind Bars*, for the full treatment) and the habits of
orchestral players. When a rule here and a mark disagree, the rule wins unless the player said
otherwise in `rules.md`.

For the measured sizes and positions of each mark, and the corrections players make, see
[marking-patterns.md](marking-patterns.md).

## Reading the page

- **Staff**: five lines; the spaces count as positions too. The **middle line** is the third.
- **Note head**: the oval. **Stem**: the thin vertical line on it. **Flag**: the hook at a single
  eighth or shorter note's stem end. **Beam**: the thick bar joining stems of grouped notes.
- **Stem direction** is not decided by a note alone:
  - a single note below the middle line has its stem up, and one on or above it has its stem down;
  - **beamed notes share one direction**, set by the group (the note farthest from the middle line
    decides). So a low note in a high group has its stem **down**, and a high note in a low group
    has it **up**;
  - in parts with two voices on one staff, the upper voice's stems go up and the lower's go down;
  - **always read the stem from the page.** The stem end with the round filled head is the note;
    the other end is the flag or beam. `geom.stem_info()` does exactly this.
- **Whole notes** have no stem. Half notes have an open (hollow) head.
- **Slur** (a curve over or under different pitches) means legato, one breath or bow. **Tie** (a
  curve joining two notes of the **same pitch**) means one held note. "Clip the slur" shortens the
  slur's last note. "Break the tie" or "ignore the tie" means play the second note again, or don't
  play it.
- **Grace notes** (small notes, often with a slash) come before the beat. **Cue notes** (small
  notes of another instrument, often labelled "Vln. I") are **not played**. Never put playing marks
  on cue notes, and don't count them as this player's notes.
- **Tuplets**: a bracket or slur with a number (3, 5, 6) puts that many notes in the time of a
  smaller number. The "3" is not a note.
- **Accidentals** (♯ ♭ ♮) sit just left of their note and last to the end of the bar.

## Articulations (staccato, tenuto, accent)

- **They go on the note-head side, opposite the stem.** If the stem points **down**, the mark goes
  **above** the note. If the stem points **up**, it goes **below**.
- In a beamed group, every mark goes on the same side (the head side of the group).
- **Staccato dot** and **tenuto dash** sit closest to the head, centred on it. Inside the staff
  they go in a space, never on a line, and the space is chosen by **staff position**, not by
  looking at ink: for a note on a line, the dot goes in the next space; for a note in a space, the
  dot goes one space beyond. A slur or tie under the head doesn't push the dot away; the dot goes
  inside the slur.
- **Accent (>)** goes just outside the staccato/tenuto, usually outside the staff.
- **Marcato (^)** and **fermata** go **above** the staff.
- **Right at the note.** An articulation sits directly above or below its note head, about half a
  space from it. It never drifts away to clear room: not under the dynamic, not below hairpins or
  words. The order outward from the head is: staccato / tenuto, then accent, then slur, then
  dynamics and words. If a printed dynamic is close, the articulation still goes between the note
  and the dynamic.
- A mark belongs to one note. "Every note", "each slur" and "all eighths" mean one mark on each
  of them.

## Dynamics and hairpins

- Dynamics (pp, p, mp, mf, f, ff, sfz, fp …) go **below** the staff, at the note where they take
  effect, centred under it or just to its left.
- **subito** (*sub.*) means suddenly, with no gradual change. Write it next to the dynamic: `sub. p`.
- Hairpins (crescendo <, diminuendo >) go below the staff, from the note where the change starts
  to the note where it ends. They're straight lines.
- **Echo** means very soft, like a distant repeat.

## Breaths, pauses, tempo

- **Breath mark** (comma): above the staff, just **after** the note the breath follows, before
  the next note.
- **Caesura** (//): a complete break, through the top of the staff.
- **Fermata** (𝄐): hold. "No fermata" = cross it out.
- **G.P.** (general pause) means the whole orchestra is silent.
- Tempo words and metronome marks go **above** the staff at the bar they start. "a tempo" or
  "Tempo I" returns to the earlier tempo. *rit./rall.* slows down, *accel./stringendo* speeds up,
  and *poco a poco* means gradually.
- **Conducting pattern** ("in 1", "in 2", "in 3", "in 6") tells players how many beats the
  conductor will show per bar. Write it above the staff at the bar where it starts.

## Bars, numbers, structure

- **Bar numbers** usually appear at the start of each system. Some parts also print rehearsal
  **letters** (A, B, C). A conductor's "m. 73" means bar 73, not letter-related.
- **Multi-bar rest**: one bar with a thick bar and a number on top. It counts as that many bars.
- **Pickup / anacrusis**: an incomplete first bar, usually numbered 0. Bar 1 is the first full bar.
- **Repeats** (‖: :‖) play a passage again. **1st/2nd endings** (volta brackets) end the passage
  differently each time. Editions differ in numbering them: some number both endings with the same
  bar number, and others number straight through. Check the printed numbers.
- **D.C.** (*da capo*) means go back to the beginning, and **D.S.** (*dal segno*) means go back to
  the sign 𝄋. Either way, play to **Fine** (stop) or to the coda sign 𝄌 and jump to the **Coda**.
  Write route marks exactly as printed (D.S. is not D.C.).
- **attacca** means go on to the next movement without a break.

## Instruments

- **Transposing instruments** (clarinet in B♭/A, horn in F, trumpet in B♭/C, …) read notes that
  sound at a different pitch. A conductor who says "the concert B♭" means the sounding pitch, which
  is a different written note in the part (e.g. written C for a B♭ clarinet, written D♭ for an A
  clarinet). Find the note by its place in the passage, not by its written name.
- **a2**: both players play. **1.** / **2.**: only the first / second player. **div.** splits a
  section, and **unis.** joins it again.
- Section names: woodwinds (flutes, oboes, clarinets, bassoons and their relatives), brass
  (horns, trumpets, trombones, tuba), percussion, strings. "Winds" usually means woodwinds and
  brass. "Tutti" or a note with no group named means everyone.

## How players write in their parts

- Short, at the spot, in pencil: `sub. p`, `in 1`, `rit.`, `a tempo`, `3×`, `NO rep.`,
  `breathe`, `short!`, and 👓 ("watch the conductor").
- Circle a printed sign to make it unmissable. Cross out what must not be played.
- Never write over notes, stems or beams. Keep marks clear of printed text.
- Don't re-mark what is already printed.
