# A close-up that the phone has not straightened evenly

Everything here is simulated or computed. No real photo of a code exists yet.

A wide-angle lens bends straight lines. The phone straightens its photos, but perhaps not perfectly, and how much an iPhone leaves behind from this near is not known. With 12 camera pixels of bend left in (`wave=12`: out and in again from the middle to the corner, half a per cent), `../nearer/read.py` could not read a pretend photo that it reads without the bend. The reader here can.

```bash
python3 read.py photo.heic out.bin
```

`results.txt` has every trial. `trial.py` makes such a photo and reads it with both readers.

## The cause: the reader's map of where the cells are

The true place of every cell was taken from the pretend camera and compared with the place the reader looks at. Simulated: seed 102, a Mac at its usual setting, green, in cells. A constant shift is left out, because it does no harm.

| After this step of `../nearer/read.py` | `wave=12`: on average | at worst | No bend: on average | at worst |
|---|---|---|---|---|
| The four sides | 0.65 | 1.05 | 0.07 | 0.20 |
| The known cells, order 2, 3 and 4 | 0.25 | 1.96 | 0.02 | 0.07 |
| Its own guesses, order 5 | 0.17 | 1.31 | 0.03 | 0.07 |
| Its own guesses, order 6 | 0.14 | 1.10 | 0.03 | 0.10 |

In an earlier simulation, of another code, a slip of 0.05 cost a fourteenth of the bytes and 0.1 more than a quarter (E29). At the end 41% of the picture was off by more than 0.1. The bits were lost there: half of the extra mistakes lay in a ring round the middle, at 0.2 to 0.6 of the way to a side, where the map was off by 0.16, and an eighth in the corners.

Why the map stays wrong:

- **Order 4 cannot bend that far.** The best surface of order 4 there could be still misses by 0.24 cells on average and 1.6 at worst. Order 5 misses by 0.02, order 6 by 0.016, order 8 by 0.0004 (computed).
- **The first guesses are made at that point,** with the map up to a third of a cell off in that ring, and in the corners from the wrong cells altogether.
- **The later steps learn from those guesses.** A guess made in the wrong place agrees with the wrong place, and too little pulls the map back. The steps die out (the last moved it by 0.002 cells) with the map still off by 0.14. That is why `../nearer/verify/deeper/`, which adds orders 7 and 8 after that point, changed nothing.

**The smallest mend is to let the known cells alone go on to order 6 before the first guess.** In `../focus/read.py`, line 538, that is `(2, 3, 4, 5, 6)` in place of `(2, 3, 4)`, with six rounds for the last two. By itself it read both photos it was tried on, `wave=12` and `wave=20` of seed 102. `../final/read.py` has the same line (459).

The other suspects are cleared. The looks round a cell are spaced by the map's own local scale already. The screen's repeat was found in the same place with the bend and without (0.2585 cycles a cell). Nothing was changed in the light, the neighbours' weights or the rounds, and once the map is right they do as well as without the bend.

## What `read.py` does

It finishes the map with the known cells alone, one cell in sixteen, before anything is guessed.

1. **Search.** The picture is cut into 15 × 15 patches. In each, the known cells are looked for up to four cells to every side of where they should be, and a smooth surface is laid through what was found. Following the slope of the picture only works from less than about half a cell away, and a big bend leaves the map further off than that.
2. **Follow.** The old way of following the slope, up to order 8.
3. **Net.** What is left over is solved for on a net of 15 × 15 points, held smooth. This is for bends that no lens makes. It is done again after each round of guesses, always pulled by the known cells alone.

The search, the orders above 6 and every step of the net are kept only if known cells that had no part in fitting the levels say it is better. They had already helped to move the map, though, so this is a weak guard: a checker found that it said yes 100 times out of 100, and that asked fairly the cells vote against orders 7 and 8 on photos without a bend (`check/gate.py`). The harm is small, 0.002 and 0.007 cells. If no plain bend fits the four sides to 0.3 cells, up to 1.2 will do, because the search can start from there. All of it takes about 10 to 20 seconds more on this computer.

## Results

| Seed, screen, camera | Bend put in | Before | After |
|---|---|---|---|
| 102, usual Mac | none | yes, 0.73, 0.81 | yes, 0.73, 0.81 |
|  | `wave=4` | yes, 0.71, 0.77 | yes, 0.73, 0.75 |
|  | `wave=12` | **no**, 0.65, 0.69 | yes, 0.73, 0.82 |
|  | `wave=20` | **no**, 0.55, 0.55 | yes, 0.73, 0.81 |
|  | `wave=40` | **no**, no picture found | yes, 0.74, 0.81 |
|  | a dent of 6 pixels, and rows that swing by 3 | **no**, 0.46, 0.46 | yes, 0.71, 0.77 |
| 311, usual Mac | none | yes, 0.73, 0.74 | yes, 0.72, 0.74 |
|  | `wave=4` | yes, 0.71, 0.77 | yes, 0.72, 0.74 |
|  | `wave=12` | **no**, 0.65, 0.69 | yes, 0.73, 0.74 |
|  | `wave=20` | **no**, 0.53, 0.53 | yes, 0.73, 0.74 |
| 312, another phone's screen | `wave=12` | **no**, 0.70, 0.74 | yes, at once |
|  | `wave=20` | **no**, no picture found | yes, at once |
| 313, usual Mac, `../other-camera/` | 1 per cent | yes, 0.65, 0.77 | yes, 0.66, 0.86 |
|  | 2.5 per cent | **no**, 0.62, 0.79 | yes, 0.65, 0.78 |
| 314, tablet | `wave=20` | not tried | yes, at once |
| 315, tablet, `../other-camera/` | 2.5 per cent | not tried | yes, 0.80, 0.85 |

Before is `../nearer/read.py`, after is `read.py` here. Numbers are the share of the known cells' bits carried when first judged and at best; the code needs 0.67. "At once" means the code held before any rounds.

- **Photos without a bend did not get worse.** Both were read in the same number of rounds as before, with the same share carried to 0.002.
- **The search was needed at 1.6 per cent** (`wave=40`). Without it the known cells alone leave the map off by 0.55 cells there, with it by 0.04 (the map only). The looser limit for the four sides was needed too: the reader before did not find the picture at all, nor on the phone's screen at `wave=20`.
- **The dent needs more than the smallest mend,** which did not read that photo (0.48). What made the difference was not tried part by part. On the map, orders 7 and 8 brought what the known cells leave over from 0.138 to 0.091, and the net from there to 0.066. In the lens-shaped bends of the first camera the net found nothing left to do.

## Checked by another

Ten new photos with bends of other shapes (`check/results.txt`): seven were read here, four by `../nearer/read.py`, none by the old reader alone. A picture with one half bent, rows that slid, and a weak ripple of two waves were read only here. A strong ripple of two waves (6 camera pixels) was read by neither: no surface up to order 8 can follow it, and the net starts too late. Two ordinary photos that were dark, or dark and soft, were read by neither. On photos without a bend both readers do the same.

## Not known

- What a real iPhone leaves behind, in size or in shape.
- One photo a line is not a rate, and seeds 102 and 311 are both holds that are read without the bend. How often it works for a phone held at random was not counted.
- Both cameras bend all colours alike but for a plain fringe.
- Several photos read together, and raw photos, were not tried with this reader.
- `../final/read.py` has the same order of steps in its own copy of the reader and was not changed or tried here.
