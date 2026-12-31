# The first version 2 of the test picture: ten kinds of cell in tiles of 32. Dropped.

Simulation only. These are the self-test's results from 22 December 2026 for a picture that no longer exists: version 2 as it was first made, with the three "as dense codes" kinds added to version 1's seven and the tiles left at 32 cells. They are kept because the run failed in a way worth knowing about. The picture now has tiles of 16 cells, and its results are in `../v2/`.

## What went wrong

`selftest.txt` ends "1 thing not as expected": in the out-of-focus pretend photo, 4,096 dark-weighted colours read 7.65 bits a cell where the direct simulation gave 7.88. Version 1 had read the same pretend photo at 7.77 (`../v1/selftest.txt`). The other kinds had moved by 0.05 at most.

## Why (`why/`)

Three guesses, each tested on that one pretend photo with `why/why.py`:

| Guess | Test | 4,096 dark-weighted, bits a cell | File |
|---|---|---|---|
| | As it was | 7.65 | `all-kinds.txt` |
| The three new kinds spoil the rule every kind shares | Learn the rule without them | 7.64 | `without-the-new-kinds.txt` |
| | Learn it from the 512 and 4,096 colour kinds only | 7.66 | `only-512-and-4096.txt` |
| | Learn it from the 4,096 colour kinds only | 7.61 | `only-4096.txt` |
| | Learn it from that kind alone | 7.45 | `one-kind-alone.txt` |
| With ten kinds there are fewer cells of each to learn its levels from | Learn the levels from 73% of them | 7.65 | `levels-from-73-percent.txt` |
| | From 40% | 7.64 | `levels-from-40-percent.txt` |
| The kind's tiles sit in the worse parts of the photo | A photo with no dark corners | 7.70 | `no-dark-corners.txt` |
| | A photo taken square on | 7.73 | `square-on.txt` |
| | Both | 7.76 | `flat-photo.txt` |

The first two guesses were wrong. Learning the rule from fewer kinds made it worse, because the rule needs many cells: from one kind alone it had about 4,500 cells for some 500 numbers. The third was right. With ten kinds in tiles of 32, a kind had only 13 tiles in the whole picture, and a pretend photo is darker at its corners and has fewer camera pixels to a cell on its far side. Where a kind's few tiles fell decided a tenth of a bit.

With tiles of 16, each kind has 45 or more in the 375 × 375 picture, and the same pretend photo reads 7.77 (`../v2/selftest.txt`).

A real photo is much less even than a pretend one: a real lens is softer towards its corners and a real screen is not evenly lit. So this would have misled more with real photos than it did here.

`one-kind-alone.txt` was copied from the terminal: that run's script printed its answer and saved nothing.

To run `why/why.py` again, `pattern.js` must have `TILE = 32`. Its opening lines list the commands.
