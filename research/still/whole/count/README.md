# The big count: out of a hundred tries, how often do the 100 KB come back?

31 December 2026. **Everything here is simulated, and the count is not finished and was not attacked by a second worker.** It ran until 27 December, 02:43 UTC, and was cut off by a usage limit. All 227 lines that were run are in [`count.jsonl`](count.jsonl) and [`results.txt`](results.txt). The table is what `python3 table.py` prints.

**With our main pretend camera: 74 of 100 with one ordinary photo, 82 with up to two, 88 with up to three.** No wrong bytes in 227 reads. **But this camera smooths colour in light, and real iPhones seem to do it on the numbers of the file** ([`../../halfreal/`](../../halfreal/README.md)). The reader fails on photos made that way. So this is not a forecast for a real phone.

| Screen | One photo | Up to two | Up to three |
|---|---|---|---|
| Mac, usual setting | 7 of 14 | 9 of 14 | 10 of 14 |
| Mac, exact setting | 10 of 14 | 10 of 14 | 12 of 14 |
| Tablet | 8 of 14 | 12 of 14 | 12 of 14 |
| Another phone | 10 of 14 | 11 of 14 | 13 of 14 |
| 24-inch monitor, 1x from 15 cm | 14 of 14 | 14 of 14 | 14 of 14 |
| 27-inch monitor, 1x from 15 cm | 13 of 14 | 13 of 14 | 13 of 14 |
| **All** | **62 of 84 (64 to 82 %)** | **69 of 84 (73 to 89 %)** | **74 of 84 (79 to 93 %)** |

With the harsher pretend camera ("first"): one photo 5 of 16, up to three 6 of 16. (Usual Mac 4 of 8 and 4 of 8, a phone 1 of 8 and 2 of 8.)

**Photos of one hold share their luck.** Of 28 holds whose three photos were each read alone, all three were read in 17 and none in 8. A hold with a soft lens stays bad. More photos help by adding up, not by a lucky one.

**A desk monitor is the surest screen** in this count: 27 of 28 with one photo.

## How it was made

Every hold was drawn by lot from ranges written down beforehand with their sources ([`ranges.txt`](ranges.txt)); the plan and what was expected are in [`plan.txt`](plan.txt). Code z100, reader `../read.py`.

## Not run

- The last two rounds of the main part (14 of 16 were run, the least the plan allowed) and four rounds of the harsher part (8 of 12).
- All of `extra.jsonl` and `more.jsonl`: "numbers" (the same holds with colour smoothed on the file's numbers, **the line that matters most**) and "nearer" (a phone's screen from 43 to 49 mm).
- The fit of which drawn numbers decide (`decide.py`).
- The attack by a second worker.
