# The two ordinary ways, counted again with colour as soft as in real photos

25 December 2026. **Everything here is simulated.** The photos and the screens are pretend ones. No real photo of a 100,000-byte code exists.

[`../realcolour/`](../realcolour/README.md) measured how far real iPhone photos of screens smear colour. The pretend camera behind the big counts (`../worst/`, `../desk/`) was far too sharp there. So the two ways that are left for an ordinary photo were counted again with the camera that fits, and with the one reader, `../trust/read.py`.

- `colour=1.5` is the middle of the real photos.
- `colour=2.2` is about where the softest tenth of them begins.

The list, [`count.jobs`](count.jobs), was written before any line of it was run. Every line was run once, and all are in [`results.txt`](results.txt).

## The count: 21 of 38 read, no wrong bytes

One photo of p100 (100,128 bytes) unless it says three.

| Taken from | Screen | `colour=1.5` | `colour=2.2` | Three photos, `colour=2.2` |
|---|---|---|---|---|
| Close-up, 0.5x from 5 cm | A Mac at its exact setting | **3 of 3** | **2 of 2** | 1 of 1 |
| | A tablet | **3 of 3** | **2 of 2** | 1 of 1 |
| | A Mac at its usual setting | 0 of 3 | 0 of 2 | 1 of 1 |
| | Another phone | 0 of 3 | 0 of 2 | 0 of 1 |
| 1x from 15 cm | A 24-inch monitor, 1920 x 1080 | **3 of 4** | **3 of 4** | not tried |

- **Softer still** (`colour=3.0`): the monitor 1 of 2.
- **A quarter of the light,** so the noise doubled: the monitor was read, a Mac at its exact setting was not. One try each.
- **The other code** (k100, which asks less of red and blue): 0 of 2, a Mac at its usual setting and the monitor, both at 2.2.

## What it means

- **An ordinary photo is enough for a tablet, a Mac at its exact setting and a desk monitor.** One is enough from most holds. That held with the colour of the softest tenth too.
- **For a Mac at its usual setting take three photos.** One alone was not read in five tries. That three are enough rests on one set here and on the 6 of 6 of E61, which had sharper colour.
- **For another phone's screen an ordinary close-up is not enough**, not even three. E61 had read a phone 4 times out of 4, with colour that was too sharp.
- The counts of E61, E64 and those after them flattered. For a phone's screen E61 was wrong, not just a little kind.

What I had expected was written at the head of the list: the monitor each time at 1.5 (it was 3 of 4), the close-up in two of three (it was 6 of 12), and mostly not at 2.2 (it was 4 of 8). The close-up does not fail by chance. It goes by the screen.

## The lower limit

Under 5.2 camera pixels to a cell the reader leaves its newest steps out (`../trust/README.md`). The phone's cells have 4.8 in these photos and the monitor's 5.0. With the limit at 4, six photos or sets of the count that had not been read were tried once more (`limit.jobs`; chosen because they had failed, so no count). After the same number of rounds all six carried more, by 0.01 to 0.16 of the bits, and one was read: the three photos of a phone. The limit had been drawn from photos with sharper colour. That did not hold up. A second list with ten fresh sets, written down before it was run, was read with both limits (`fresh.jobs`): the old limit read 9, the new one 8, and the one that parted them was a set of three photos of a phone at 2.2. So the limit makes no difference that can be seen, and it stays at 5.2.

**The same list says something better: three ordinary photos are enough for a phone's screen.** With the old limit all five sets were read, three at 1.5 and two at 2.2. The first list had only one such set, and it was the one that failed. **And for a Mac at its usual setting:** five of five fresh sets (`fresh-usual.jobs`), three at 1.5 and two at 2.2, after one or two rounds with the code. (They were run with the limit at 4, but their photos have more than 5.2 camera pixels to a cell, so it changes nothing there.)

So, with both lists together, three ordinary photos were enough on every kind of small screen: a Mac at its usual setting 6 of 6, a phone 5 of 6, a tablet and a Mac at its exact setting 1 of 1 each.

## Caution

One to four tries a line, so no rates. The camera is the project's own, and the only thing in it set by real photos of screens is colour. Real photos also hold 2 to 3 times as much in brightness that the shown picture does not explain. How much of that is noise is not known, and the two lines with a quarter of the light are all that was tried for it. Nothing measures the 0.5x lens from 5 cm.

## Files

`count.jobs` and `count.jsonl` the count. `limit.jobs` and `limit.jsonl` the trials with the lower limit. `trial.py` runs them: it is `../zoom/check/trial.py` with the one reader put in. `table.py` makes `results.txt`.
