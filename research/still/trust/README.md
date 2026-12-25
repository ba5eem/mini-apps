# The one reader, with trust by place

**Everything here is simulated.** The photos are pretend ones. No real phone has photographed one of these codes, and nothing on the site or in the app uses this.

```bash
python3 read.py photo.heic out.bin              # .heic .jpg .png, or a raw .dng
python3 read.py 1.heic 2.heic 3.heic out.bin    # several photos of the same code, read together
```

It takes the same words as `../reader/read.py`, is given the photos and nothing else, and imports what it does not change. It was made because a check had found that the one reader carries fewer bits than the older `../crooked/` on screens that show the page pixel for pixel (`../reader/check/results.txt`).

## The count

The list of photos was written down first, with fresh numbers. Then both readers got the same photos, and nothing was left out. **Before: 5 of 14 read. Now: 11 of 14.** No wrong bytes from either. All 14 were made hard on purpose, and each is one try, so this is no rate.

| Seed | Code, taken from | Screen | Put in | Before | Now |
|---|---|---|---|---|---|
| 3501 | p100, 5 cm | tablet | everything, darker edges | **no**, 0.58, 12 rounds, 183 s | yes, 0.68, 3 rounds, 140 s |
| 3502 | p100, 5 cm | tablet | everything, darker edges | **no**, 0.57, 12 rounds, 177 s | yes, 0.67, 3 rounds, 154 s |
| 3503 | p100, 5 cm | tablet | everything, darker edges | **no**, 0.56, 12 rounds, 168 s | yes, 0.66, 4 rounds, 144 s |
| 3504 | p100, 5 cm | tablet | everything, darker edges | **no**, 0.53, 6 rounds, 129 s | **no**, 0.62, 10 rounds, 196 s |
| 3511 | p100, 5 cm | usual Mac | everything | **no**, 0.59, 49 rounds, 616 s | yes, 0.66, 4 rounds, 254 s |
| 3512 | p100, 5 cm | usual Mac | everything | **no**, 0.60, 50 rounds, 583 s | yes, 0.66, 4 rounds, 249 s |
| 3513 | p100, 5 cm | usual Mac | everything | yes, 0.61, 14 rounds, 277 s | yes, 0.67, 3 rounds, 234 s |
| 3514 | p100, 5 cm | usual Mac | everything | yes, 0.62, 10 rounds, 266 s | yes, 0.69, 2 rounds, 201 s |
| 3521 | p100, 5 cm | phone | a dim screen (60 nits), a short exposure | **no**, 0.58, 6 rounds, 123 s | **no**, 0.63, 13 rounds, 198 s |
| 3522 | p100, 5 cm | exact Mac | everything, darker edges | **no**, 0.55, 9 rounds, 155 s | yes, 0.66, 4 rounds, 145 s |
| 3531 | k100, 5 cm | usual Mac | a short exposure | yes, 0.75, 21 rounds, 288 s | yes, 0.81, 3 rounds, 230 s |
| 3541 | k100, 20 cm | exact Mac | nothing | yes, 0.71, 45 rounds, 293 s | yes, 0.69, 111 rounds, 397 s |
| 3542 | p100, 20 cm, a raw photo | usual Mac | nothing | **no**, 0.45, 6 rounds, 269 s | **no**, 0.49, 6 rounds, 261 s |
| 3551 | k100, 5 cm, three photos | usual Mac | everything | yes, 0.72, 75 rounds, 696 s | yes, 0.79, 4 rounds, 507 s |

The numbers are the share of all the code's bits that the guesses carried when the error-correcting code was first asked, how often it was asked, and the seconds. p100 needs 0.668 and k100 0.751; the rounds can make up for some of it. "Everything" is `all time=.0083`: noise taken out by the phone, softer red and blue, brightness evened out in places, glare, a small bend and a short exposure. Darker edges is `fall=4 lcdscale=1.2`.

**One got harder, and that was mended after the count.** 3541, from 20 cm, was still read, but it took 111 rounds in place of 45. From that far the new steps do a little harm. So an ordinary photo with fewer than 5.2 camera pixels to a cell is now judged as before. Then a second list of four fresh photos was written down and run. Before: 2 of 4. Now: 3 of 4.

| Seed | Code, taken from | Screen | Put in | Before | Now |
|---|---|---|---|---|---|
| 3505 | p100, 5 cm | tablet | everything, darker edges | **no**, 0.55, 7 rounds, 152 s | yes, 0.65, 7 rounds, 178 s |
| 3515 | p100, 5 cm | usual Mac | everything | yes, 0.60, 29 rounds, 424 s | yes, 0.66, 4 rounds, 250 s |
| 3561 | k100, 20 cm | exact Mac | nothing | yes, 0.70, 65 rounds, 336 s | yes, 0.70, 65 rounds, 342 s |
| 3562 | k100, 20 cm | usual Mac | nothing | **no**, 0.59, 20 rounds, 365 s | **no**, 0.60, 24 rounds, 375 s |

## After the check by others: two faults mended

Others checked this reader (`check/README.md`, E67). On one photo, or several from the same distance, it lost nothing that `../reader/` read. But of five pairs of one photo from near and one from 20 cm it lost three, and it deleted a file it should not have touched. Both are mended (25 December 2026).

- **Pairs from two distances.** One step counted the near photo's pixels as noisier at every look and left the far photo's as they were, and that ran away. Now every photo in such a set has a noise map of its own, found from its own pixels. Leaving the step out for such sets would have done as well (`results.txt`, part 9).
- **The deleted file.** Only a last word that ends in `.bin` is written or deleted. Any other is taken for a photo, and the reader says so.

Then a third list was written down and run: the three lost pairs, six fresh sets from two distances, and nine photos or sets that the check had read, to see that nothing else changed. **18 of 18 read, no wrong bytes.** `../reader/` got the six fresh sets too, and read all six, but asked the error-correcting code 160 times where this reader asked 16 times. The nine others came out as in the check, to the digit.

| Seed | Code, taken from | Screen | Put in | `../reader/` | Before the mend | Now |
|---|---|---|---|---|---|---|
| 4053 | k100, one from 5 cm, one from 20 cm | tablet | everything, darker edges | yes, 0.70, 89 rounds | **no**, 0.75, 30 rounds | yes, 0.77, 4 rounds |
| 4081 | k100, one from 5 cm, one from 20 cm | tablet | everything, darker edges | yes, 0.71, 37 rounds | **no**, 0.76, 56 rounds | yes, 0.78, 3 rounds |
| 4091 | k100, one from 5 cm, one from 20 cm | usual Mac | everything | yes, 0.70, 149 rounds | **no**, 0.69, 17 rounds | yes, 0.75, 5 rounds |
| 3601 | k100, one from 5 cm, one from 20 cm | tablet | everything, darker edges | yes, 0.70, 61 rounds | – | yes, 0.78, 3 rounds |
| 3602 | p100, one from 5 cm, one from 20 cm | tablet | everything, darker edges | yes, 0.64, 5 rounds | – | yes, 0.71, 2 rounds |
| 3603 | k100, one from 5 cm, one from 20 cm | usual Mac | everything | yes, 0.71, 64 rounds | – | yes, 0.77, 4 rounds |
| 3604 | p100, one from 5 cm, one from 20 cm | exact Mac | everything, darker edges | yes, 0.71, 2 rounds | – | yes, 0.75, 1 round |
| 3605 | k100, two from 5 cm, one from 20 cm | tablet | everything, darker edges | yes, 0.72, 13 rounds | – | yes, 0.81, 3 rounds |
| 3606 | k100, a raw one from 5 cm, one from 20 cm | tablet | everything, darker edges | yes, 0.72, 15 rounds | – | yes, 0.80, 3 rounds |

So nothing is known any more that `../reader/` or `../crooked/` reads and this one does not. The list was the maker's own again, and every line is one try.

## Why the one reader carried less

Measured one change at a time, from the same state, on kept photos. The numbers are the share of all the code's bits that the guesses carry when the error-correcting code is first asked. The mends were put in one after the other.

| | 2010, a phone | 2011, an exact Mac | 2012, a tablet | 140, a tablet |
|---|---|---|---|---|
| `../crooked/` | 0.617 | 0.827 | 0.632 | not run |
| the one reader | 0.573 | 0.764 | 0.577 | 0.560 |
| noise by place | 0.598 | 0.786 | 0.635 | |
| and weights from four times as many pixels | 0.611 | 0.786 | 0.645 | |
| and answers put right by the known cells | **0.632** | **0.822** | **0.670** | **0.664** |

1. **The noise does not go by brightness alone.** Seen from 5 cm the corners are darker. The phone and the reader brighten them, and their noise with them. The one reader had one curve by brightness, and one number for how far to trust its guesses.
2. **Too few pixels taught the weights.** Close up, a photo has one kind of pixel in place of four, so it got a quarter of the lessons.
3. **Weights learnt from guesses come out a little wrong.** A neighbour is not quite taken away in one place and too much of it in another. `../crooked/` puts that right with the known cells. The one reader had nothing for it. This was what was missing in green on photo 2010.

It was not the map: with the true places in place of the reader's own, photo 2010 carried the same (0.5726 for 0.5729). It was not stopping too early either.

## What is new

| File | What it does |
|---|---|
| `judge.py` | The step on single pixels, for photos from near and raw ones. The noise of a pixel goes by its brightness and its place, for each photo by itself. The held back known cells say how much of that noise reaches the cells, and what is wrong with the answers. |
| `maps.py` | Two fairer votes about the map. |
| `read.py` | Puts them in. Says "cut off at the top" when a corner is missing. Deletes an older `out.bin` before it starts. |
| `trial.py`, `count.jobs`, `count2.jobs`, `results/` | The trials. Both lists were written before any of their photos was made. |
| `trial3.py`, `take.py`, `count3.jobs`, `sums3.py` | The list after the check, and its trials. |
| `check/` | The check by others (E67). |
| `lab/` | What was used to find the reasons, with what was tried and not kept. |
| `results.txt` | Every trial. |

**Not eight rings, and not windows.** Trust now follows a smooth surface of seven terms: even, a tilt two ways, by distance from the middle, and more so one way. On the answers of photo 140 it carried more than eight rings and more than 5 × 5 windows (0.609, 0.606, 0.596; one number for all gives 0.560). It does not follow noise: learnt from the 2,150 known cells that are held back it is 0.001 short of what the true levels of all cells would give.

**The map.** The net is now judged by cells that had no say in the map underneath. It was kept on two of seven photos, and helped a little on both. The two times that guesses move the map are now voted on as well. That kept photo 2004 from getting worse (0.057 cells off, not 0.075) and it carried 0.711 for 0.687 at the same point. On 140 it turned down a move that was a small gain, which cost nothing (0.666 for 0.664). On 2002 it did not see that a move did harm.

## Not known, and what is still wrong

- **Anything about a real photo.** The pretend camera and this reader come from the same hands and may share mistakes.
- **What is still not read.** 3521, a phone at 60 nits, came to 0.668 at best and stopped there; the code needs a little more than that. 3504, one tablet of five, came to 0.659. 3542, a p100 as a raw photo from 20 cm of a usual Mac, came to 0.50, and 3562, a k100 from 20 cm of a usual Mac, to 0.61: no small mend will read those. Of the older photos 2010, the other phone at 60 nits, is not read either: 0.681 at best.
- **From 20 cm next to nothing was gained**: 0.006 on 3562 and 0.036 on the raw 3542, and neither is read. The rule that leaves ordinary photos from there alone was drawn from one photo. It was right on one fresh one (0.703 for 0.679) and made no difference on another.
- The photos 2010, 2011, 2012 and 140 to 143 were used to work all this out. 2004 decided about the second vote. They say nothing about how often it reads.
- The true weights would still carry a little more: 0.834 on photo 2011, where the reader gets 0.822.
- With the true places it would carry 0.007 more on photo 140 and 0.003 more on 2012. No better map was looked for.
- Not tried: k100 on a tablet or a phone from near, more than three photos, the desk screens of `../desk/`, and distances between 5 and 20 cm. Under 5.2 camera pixels to a cell an ordinary photo gets none of the new steps, and where exactly they stop helping was not looked for.
