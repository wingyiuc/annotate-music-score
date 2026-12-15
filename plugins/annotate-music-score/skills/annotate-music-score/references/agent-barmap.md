# Bar-mapping agent brief

You are mapping bar numbers onto a part. `detect_bars.py` has proposed staves and barlines; you check
them against what is printed and write notes that `build_barmap.py` turns into a bar map.

## What you look at

`overlay.py` images, one per page (`p06.png` = page 6). The image is 2 pixels per PDF point.

- Each detected staff is labelled **S0, S1, …** in green at its left.
- Each detected barline is a **red line** with its index above it in red. Index 0 is the staff's left
  edge; the last index is its right end. Bar *k* of the staff lies between red line *k* and *k+1*.
- Staves the detector missed have no green label.

## What you write

A JSON list with one object per staff, in page order. Include every staff, even if it is perfect
(`{"page": 6, "staff": 2}` is enough then):

| key | when |
|---|---|
| `mvt` | a new movement / number starts on this staff. Use the printed name, short: `"II"`, `"Scherzo"`. |
| `first_bar` | the bar number printed at the staff's start, if there is one. |
| `drop` | indices of red lines that are **not** barlines (note stems, rehearsal letters, slashes). |
| `add` | x positions **in PDF points** (overlay pixels ÷ 2) of printed barlines with no red line. |
| `rests` | `{"bar index": n}` for multi-bar rests (the big number over the rest). Indices count *after* your drop/add. |
| `pickup` | `true` if the staff's first bar is an incomplete pickup bar the printed numbers skip (it becomes bar 0). |
| `set` | `{"bar index": number}` where the printed numbering jumps (repeats, first/second endings numbered alike). |
| `skip` | `true` for a staff that isn't this part's music (cue staff, ossia). |
| `missing_staff_after` | if a printed staff has no green label, put it on the staff *above* it, with that staff's printed first bar number and how many bars it has: `{"first_bar": 61, "bars": 3}`. |

Double barlines and final barlines count as one barline. A repeat sign's barline is a barline. Time
and key changes in the middle of a staff are not barlines.

## How to check yourself

Count the bars between two printed bar numbers: the next staff's printed number must equal this
staff's printed number plus its bar count (multi-bar rests counted in full). If it doesn't, look again
for a dropped stem or a missed thin barline. Report anything you could not settle in a final
`{"page": 0, "note": "..."}` entry rather than guessing.

Write only the JSON file you were asked to write. Don't edit any other file.
