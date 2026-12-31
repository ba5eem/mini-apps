# Finer cells

An experiment, simulated only. The other still codes have 375 × 375 cells, one for every page pixel. A MacBook or a tablet draws each page pixel as 2 × 2 real ones. So a picture of 750 × 750 cells still takes up 375 page pixels, and every cell is one real pixel of the screen.

Four times as many cells need only a quarter of the bits each. With every colour just off or on, and half of the bits spare, they hold 100,192 bytes. Off and on are far apart, so noise, uneven light and a wrong tone curve do less harm than with 8 or 16 levels.

**What it costs.** The picture file is 750 pixels wide, not 375. Cells this small need a screen that really draws them one to one, and the close-up camera.

| File | What it is |
|---|---|
| `room.py` | Works out how much noise each kind of code could stand, in theory: `results/room.txt` |
| `cellcode.py` | Bytes to picture. `python3 cellcode.py list` lists the sizes |
| `read.py` | Photo to bytes: the front part of the close-up reader, then `quilt.py` |
| `quilt.py` | The last part: judges the picture patch by patch, so that it fits in memory and follows light and blur that change quickly |
| `close.py` | The pretend close-up camera, for any number of cells |
| `trial.py`, `jobs.sh`, `first.jobs`, `second.jobs` | Whole trials with fresh bytes: `results/first.jsonl` |
| `tryout.py` | Tries ways of judging on one kept photo: `results/usual.txt` |
