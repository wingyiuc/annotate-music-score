# Notes → part

The conductor (or section leader, or teacher) has written notes: an email, a rehearsal list, a PDF.
Turn the ones that concern **this** player into marks in the part.

## 1. Split the notes into items

Save the notes as plain text in `W/notes.txt` (never in a repository). Have one agent split them into
`W/items.json`, one entry per instruction, quoting the source exactly:

```json
{"id": "n014", "mvt": "I", "bars": [40, 112], "to": ["Horns"], "flag": "PART CORRECTION",
 "text": "Circle the p and write sub. next to it. Drop the level at once."}
```
- `mvt` must use the part's movement names from `barmap.json` (map the notes' names, e.g. "2. Andante",
  to the part's own headings, e.g. `II`; check the bar counts agree).
- `bars`: every bar it names. "m. 20-36" is a range, so record its start and end. "m. 50ff" starts
  at 50, and the item text says how far it runs. "General." items get `bars: []`.
- `to`: the group in brackets, or `["everyone"]` when there is none.
- `flag`: the notes' own word for "this is a printed-part correction" (e.g. `PART CORRECTION`) is kept.

## 2. Who is it for?

Keep an item when `to` includes this player: their exact name ("Horn 3"), their section
("Horns", "Horn 3, Horn 4"), their family ("Brass"), or everyone. Read exceptions: "Brass (except
trumpets)" includes horns; "Strings: …" sentences inside a kept item are not for a horn. When the
notes put the player's own name on a sentence ("Horns: be ready"), that sentence is for them even
inside a strings item.

Items for other players are dropped, but list them in `W/dropped.json` with the reason. The
vertical reviewer checks this list.

## 3. Turn each kept item into marks — fan out

**Write music, not words.** Every instruction that notation can express becomes notation, on every
note it covers. Words stay only where notation itself uses words (tempo, *in 1*, *rit.*, *a tempo*,
*sub.*, *solo*, repeat routes) or where no sign exists.

| the note says | write |
|---|---|
| "very short", "staccato", "short and pointed", "all eighths short" | a `staccato` on **every** note it covers |
| "clip the slur", "lift at the end of each slur" | a `staccato` on the **last note of every slur** (or `shorten` when a longer value must become shorter) |
| "change to an eighth with an eighth rest", "clip it" | `shorten` |
| "accent", "biting / explosive / pointed attack", "accent each slur", "accent every tie or slur" | an `accent` on every note named: for slurs and ties, **the first note of each one**, head side, inside the slur |
| "long", "full value", "sit on it" | a `tenuto` on each note |
| "crescendo / diminuendo through …" | a `hairpin` over exactly those notes |
| "subito p", "drop suddenly" | `dynamic` with `sub.`; or `circle` the printed one and add `sub.` |
| "breathe", "space", "leave a gap" | `breath` |
| "NO fermata", "ignore the tie" | `cross` |
| "no repeat", "skip the first ending", "always take the 2nd ending" | the words **above** the bar (e.g. `NO repeat – 2nd ending`) and a `cross` with `target: bar` through each first-ending bar |
| "subito pp – echo": a dynamic plus a character word | two marks: `sub. pp` **below** the notes, `ECHO` **above** the staff |
| "watch", "eyes up", "be ready" | `glasses` |
| "drill …", "practise …" | `highlight` exactly what is to be drilled: `staccato` for "drill the staccato", `accidentals` for "drill the accidentals", `passage` for a run or figure ("drill the 16th-note scale"). Use no words. |

Don't write a word next to a sign that already says it (no "short" next to staccato dots, no
"clip slurs" once the slur ends have dots).

Give each agent a movement or two, with [music-basics.md](music-basics.md), `items.json`, `rules.md`, the bar crops
(`crop_bars.py … "II:12-13"`, note heads numbered) and [marks.md](marks.md) /
[conventions.md](conventions.md). For each item the agent decides:

- **Part corrections** (flagged corrections, "change to", "remove the slur", "no fermata", "f instead
  of p") must be marked exactly, on the notes named, with the signs in the table above (`cross`,
  `cut`, `shorten`, `dynamic` …).
- **Explicit marking instructions** ("circle the p and write sub.", "accent every slur start",
  "write 'echo' over the downbeat") are marked as asked, on every note they name.
  "Each slur" means look at the crop and put one on every slur.
- **Playing advice** becomes notation where it can (table above). Otherwise it gets a short cue only
  if it changes what the player does at that spot or must watch for:
  - `eyes` / `watch` → `glasses`;
  - conducting pattern → `in 1`, `in 2`;
  - tempo change → `rit.`, `a tempo`;
  - "SOLO" → `SOLO`.
- **Practice advice** ("drill", "practise", "work on") → `highlight` the notation to be practised.
  Intonation or tone advice with nothing specific to point at gets no mark.
- **Repeats, routes and order** ("play the repeat twice more", "no repeat", "go back to the
  sign and stop at Fine") are written at the repeat sign / ending: `3×`, `NO repeat`, `D.S. → 40`,
  `Fine (2nd time)`. These are global items; the global reviewer double-checks them.

One item can need several marks: give them ids `n014a`, `n014b` … all with the same `why`.
Anything the agent can't place with confidence goes in `W/unsure.json` with the reason, not into
`marks.json`.
