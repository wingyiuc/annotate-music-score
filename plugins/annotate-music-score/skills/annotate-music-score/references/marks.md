# marks.json

```json
{
  "ink": "red",
  "marks": [
    {"id": "n014", "mvt": "I", "bar": 40, "note": 1, "kind": "circle", "target": "dynamic",
     "why": "notes: m. 40. Circle the p and write sub. next to it."},
    {"id": "n015", "mvt": "I", "bar": 40, "note": 1, "kind": "text", "text": "sub.",
     "place": "below", "why": "same note"}
  ]
}
```

`ink`: `red` (default, like a conductor's pencil), `pencil`, `blue`, `green` or `[r, g, b]`.

## Every mark

| key | |
|---|---|
| `id` | unique and stable (`n014`, `s12-3`); reviewers and comments refer to it |
| `mvt`, `bar` | exactly as in `barmap.json` |
| `kind` | see below |
| `why` | the source's **exact words**, quoted verbatim (with where they come from, e.g. `notes: No. 4 m. 62. <exact sentence>`). Required. Your own reasoning goes in `comment`, never in `why`: the player sees `why` as the source. |
| `note` | which note head in the bar, 1-based, as numbered in `crop_bars.py` images; `-1` = last |
| `at` | instead of `note`: a fraction of the bar (0 = start, 1 = end) |
| `place` | `above` / `below`, when the default is wrong. Not for staccato / tenuto / accent: those always go opposite the stem the renderer reads on the page. |
| `dx`, `dy` | nudge for words and signs placed by position. Ignored for an articulation whose note the renderer reads, because the engraving rules place those. |
| `head`, `stem` | `"head": [x, y]` (points, read off `crop_grid.py`) and `"stem": "up"/"down"`: the note read **by eye**, for dense beamed groups (16ths, tuplets) where the finder takes beam ends for heads. The articulation is then placed straight from it: just past the head, inside any slur. |
| `pin` | `{"dx": .., "dy": ..}`: a correction made **after looking at the rendered image** (for a `CHECK` the renderer couldn't solve). Always applied, and the mark is then trusted. |

## Kinds

| kind | extra keys | drawn |
|---|---|---|
| `staccato` `tenuto` `accent` `marcato` | | on the note-head side, clear of ink |
| `fermata` | | above the staff |
| `breath` | | a comma after the note, above the staff |
| `caesura` | (`at`/`note` optional; default end of bar) | // through the top of the staff |
| `cut` | | a slash through the slur at the note: "break the slur here" |
| `shorten` | `value`: `eighth` (default) / `16th` | a flag on the note's stem and a rest after it, so a quarter becomes eighth + eighth rest. This is a conductor's usual way to write "clip", "short", "8th + 8th rest". Use it instead of words. |
| `dynamic` | `text`: `pp`, `mf`, `sfz` … | handwritten, leaning right, below the staff |
| `text` | `text`, `box: true`, `size` | words, above the staff unless `place: below`. Words that carry a dynamic (`sub. pp`, `pp subito`) go **below**, under the lowest note they run beneath. Split an instruction that mixes the two: the dynamic below, the character word (`ECHO`, `dolce`, `espress.`) above the staff, as two marks. |
| `hairpin` | `dir`: `cresc`/`dim`, `to: {bar, note or at}` | ruled lines, below the staff |
| `line` | `text` (e.g. `rit.`), `to` | words then a dashed extender |
| `circle` | `target`: `dynamic` (printed below), `above` (printed above), `fermata`, `note` | a pen ring round the printed sign |
| `cross` | `target` as for circle; `fermata` finds the fermata anywhere in the bar; `bar` crosses out the whole bar | an X through a printed sign ("NO fermata"), or through a bar that isn't played (a first ending that's skipped) |
| `glasses` | | 👓 the players' "watch the conductor" sign |
| `highlight` | `what`: `staccato` (the printed dots), `accents` (the printed >, found by shape even where they touch a slur), `accidentals` (the printed ♯ ♭ ♮), `passage` (a stroke along the run), `notes` (each head; `notes: [1, 3]` to pick); `to: {bar}` to run on through later bars | yellow highlighter over the printed notation to practise: the mark for "drill this" |

Spanners (`hairpin`, `line`) stop at the end of a staff; for one that runs over a line break, give a
second mark on the next staff.
