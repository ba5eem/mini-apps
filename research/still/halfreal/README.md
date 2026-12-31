# Half-real photos: is our pretend camera like a real iPhone?

**No, and in one way that matters: a real iPhone smooths colour on the numbers of the file, ours does it in light.** The reader of E79 (`../joint/read.py`) relies on ours. From photos made the way real phones make them it read **nothing: 0 of 6**, one photo each. Two of the six had no noise at all; for one of these the reader was given a simple mend, in vain. The same photo without noise, but with colour smoothed in light, was read.

- **What that means.** The counts of E73 to E79 hold for a camera that real iPhones are not. As the reader stands, I expect it to fail on a real photo of the 100 KB picture.
- **It may be mended.** The colour is not lost: the pixels of the noiseless half-real photo tell as much of a cell as those of `near.py` (4.3 and 3.9 of 9 bits, computed), and yet only the second is read. It is the reader that thinks wrongly.
- **Whether the mend is enough is open.** I made photos about which the reader is right in this point (colour smoothed in light), with the real lens, sharpening and what is left over. At "likely" it read **0 of 7**, three photos together among them. With half as much left over ("kind") it read **2 of 3**: a monitor from one photo, a usual Mac from three. So it is near the edge, and how much of what is left over is noise decides it.
- **The softness towards the sides** is of the size we guessed, but of another kind: a real close-up smears **outwards**, much less across. The finer weights of E79 follow that. Beyond 34 degrees, where about a quarter of our cells lie, no photo told me anything I could trust.
- **What is left over** (question a) can now be parted. Two fifths of it in brightness come back in a second photo, so they are not noise.

Nobody has photographed our code. Everything below that mixes the two is called **half real**.

## 1. Real against pretend

Real: 67 photos of screens whose picture is known (measured). Pretend: 16 photos made with `../zoom/check/near.py` of the same pictures and put through the same scripts (simulated). "Fineness" is in waves a photo pixel; our cells of 4.4 to 6.5 pixels need the first three columns.

| How much of the shown picture comes through | .03 to .05 | .06 to .08 | .09 to .12 | .14 to .19 |
|---|---|---|---|---|
| Brightness: 14 Pro, 0.5x | 1.24 | 1.37 | 1.41 | 1.18 |
| Brightness: `near.py`, close | .97 | .86 | .69 | .40 |
| Brightness: 14 Pro, 1x | 1.21 | 1.23 | 1.08 | .70 |
| Brightness: XR and 13, 1x | 1.41 | 1.42 | 1.23 | .71 |
| Brightness: `near.py`, main15 | 1.01 | .92 | .79 | .55 |
| Red less brightness: 14 Pro 0.5x; 1x; XR and 13 | .66; .61; .77 | .37; .33; .40 | .24; .12; .16 | .26; .05; .05 |
| Red less brightness: `near.py`, close; main15 | .71; .82 | .32; .50 | .04; .19 | 0; .09 |

| What is left over, divided by what comes through (% of white; small is good) | .03 to .05 | .06 to .08 | .09 to .12 | .14 to .19 |
|---|---|---|---|---|
| Brightness: 14 Pro, 0.5x | .87 | .71 | .79 | 1.01 |
| Brightness: `near.py`, close | .54 | .56 | 1.20 | 2.41 |
| Brightness: 14 Pro, 1x; XR and 13, 1x | 1.04; .76 | .81; .64 | .93; .90 | 1.45; 2.24 |
| Brightness: `near.py`, main15 | .44 | .43 | .56 | .94 |
| Red less brightness: 14 Pro 0.5x; 1x; XR and 13 | .88; 2.43; 1.15 | 1.11; 2.18; 1.53 | 1.55; 3.67; 2.90 | |
| Red less brightness: `near.py`, close; main15 | .72; .48 | 1.37; .66 | -; 1.26 | |

(for a picture as busy as the busiest real ones; `results/compare.txt` has blue too)

- **Sharpening.** Real photos are sharpened much more than ours. That alone helps nobody: it lifts picture and noise alike. But our picture is so strong that sharpening drives 2 % of its numbers off the scale (half real).
- **Where phones smooth.** On 8 real pairs, straight sums on the file's numbers explain the photo better than straight sums in light: brightness on 8 of 8, red less brightness and blue less brightness on 7 of 8 (blue on a typical one: 1.9 % left over for 2.7). The eighth, a 0.5x photo, does not say. On two pretend photos it is the other way round for blue on both and for red on one, as `near.py` was built. So the test can tell (`where-smooth.py`, measured; pretend photos simulated). The data sets' own JPEG files smooth colour on the numbers too, but by about 1 pixel (computed); what was measured is a sigma of 2.5 to 3.7.
- **Does it depend on the picture?** Yes. Where the shown colour is dull, the 14 Pro wipes it out: .10 to .14 of red less brightness comes through at the coarsest fineness, against .70 to .73 where it is strong. XR and 13: .34 against .54 to .88. Dark calm parts lose 15 to 60 % of their brightness detail. From middling busy parts on little changes, but the busiest are sharpened a fifth less. Our code is the strongest and busiest there is, so it is spared (`results/parts.txt`). `near.py` treats all parts alike.
- **How it changes over the frame, far from the screen**: 14 Pro 1x gets softer outwards by a sigma of 1.0 pixel, across not at all; XR and 13 by about 1 both ways; 14 Pro 0.5x from 41 cm by .75 outwards. `near.py`'s 1x camera: 1.1 outwards and .6 across at 18 degrees.

## 2. What is left over, parted (question a)

At the size of a cell of 4.4 pixels, on the busiest parts, medians over the photos:

| | Shown detail | Left over: brightness, red, blue | Brightness, after a further shift | ... and strength and softness |
|---|---|---|---|---|
| 14 Pro 0.5x, real | 9.5 % | 2.5, .8, 1.3 % | 2.0 | 1.7 |
| 14 Pro 1x, real | 9.9 % | 2.2, 1.2, 1.4 % | 1.9 | 1.7 |
| XR and 13 1x, real | 9.1 % | 2.4, .9, 1.3 % | 1.8 | 1.6 |
| `near.py` close (simulated) | 9.2 % | 1.5, .8, 1.0 % | 1.5 | 1.3 |
| `near.py` main15; the same with UHDM's pictures (simulated) | 11.6; 9.7 % | 1.3, .6, .8; 2.2, .9, 1.1 % | 1.3; 2.1 | 1.1; 1.8 |

1. **Error of the fit, or the phone's own wobble: 30 to 42 %** of the brightness (as mean square). A further shift of .2 to .25 pixel, in windows of 24 pixels, still explains that much. I cannot tell whose fault it is: the data set that bent the shown picture to the photo, my map, or the phone laying several shots on each other.
2. **Not noise: 44 %** of the brightness in 0.5x photos, 35 % of the colours (as mean square, busiest parts). It is found again, at the same place of the screen, in the 1x photo taken from the same place (24 screens, `twice.py`). It overlaps with 1.
3. **Moire in sharp peaks: a tenth to a fifth** of what then remains with UHDM, less with DCID.
4. **The rest** is 1.4 to 1.5 times what `near.py` leaves in brightness for the 14 Pro, and no more than `near.py`'s for XR and 13.
5. **It grows with the picture.** By about .09 of the shown brightness detail (as mean square) with the 14 Pro, .04 with XR and 13, .01 to .04 in `near.py`. Coloured detail leaves brightness over too: .20 of it with the 0.5x lens, whose pixels were as large as the monitor's, .01 at 1x. At 5 cm a Mac's pixel is 3 photo pixels wide, so the second is nearer to our case.

"2 to 3 times as much in brightness, 1.3 to 2.5 in colour" becomes: **1.3 to 1.6 times in brightness and .8 to 1.4 in colour for the 0.5x lens; 1.9 to 2.4 and 1.1 to 5 for the 14 Pro's 1x; 1.1 to 1.4 and 1.4 to 2.3 for XR and 13.** That is at .03 to .08 waves a pixel, divided by what comes through, against `near.py` on the same kind of pictures. In finer brightness the real 0.5x lens is better than ours.

**A rule of mine failed.** `rule.txt` said a pair counts only if a further shift explains less than .1 pixel. Only 12 of 67 photos pass, nearly all of them calm ones. So by my own rule there are no good pairs of busy pictures. I used all 67. A smearing of .2 pixel takes 1 to 3 % off the kernels at .16 waves a pixel (computed), which is little. For what is left over it does matter, so 1. is given as a part of its own.

## 3. The 0.5x lens close up

Extra softness on top of the middle, sigma in pixels of the whole 12-megapixel photo, **outwards / across**:

| Degrees off the axis | 13 | 18 to 20 | 23 to 25 | 28 | 32 to 34 | 45 |
|---|---|---|---|---|---|---|
| Trunks from 5 to 10 cm, 16 Pro Max, 24 photos (measured) | .5 / .3 | .9 / .35 | 1.3 / .45 | 1.6 / .7 | 2.4 / .9 | - |
| Printed card from 1.5 cm, iPhone 16, 1 photo, the mean of two parts that differ by up to 1.9 (measured, unsure) | .6 / .6 | 1.4 / .7 | 2.0 / .6 | 2.3 / .7 | - | - |
| Banknote from 1.3 cm, 13 Pro Max, 1 photo (measured) | 2 / 0 | 3 to 4 / 0 | 4 to 5 / 0 | 6 / 0 | 8 to 10 / 0 | 15 / not to be told |
| `near.py`, close (computed from its settings; the same scripts found .6 / .5 at 15, .9 / .7 at 21, 1.1 / 1.0 at 25) | .5 / .4 | .8 / .6 | 1.1 / .8 | 1.3 / 1.0 | 1.7 / 1.3 | 2.9 / 2.2 |
| What `halfreal.py` uses, "likely" | .5 / .3 | .9 / .35 | 1.3 / .45 | 1.6 / .7 | 2.4 / .9 | **3.5 / 1.3, a guess** |

- Our code reaches 29 to 42 degrees at the middles of its sides and 38 to 54 at its corners. **Nothing flat and known was found from 5 cm, and nothing at that distance beyond 34 degrees.** What lies beyond is a guess: about a quarter of our cells (computed for hold 9201).
- The cause is a focus that lies on a bowl, not a plane. A review site says so too. Far away the lens is nearly as sharp at 45 degrees as in the middle (edges .3 to .5 pixel wide, 38 photos outdoors, 13 Pro and 14 Pro). So photos from afar say nothing here.
- **The 13 Pro's lens (f/1.8) is far worse up close than the 14 Pro's (f/2.2).** From 1.3 cm it loses the sides altogether. How much is left of that at 5 cm I do not know.
- Edges in 34 published close-ups: .5 to 1.2 pixel wide near the middle, 1.2 to 2.2 beyond 44 degrees. Those things are not flat, and the sharpest edges are those that happen to lie on the bowl, so this is the best case. It says the guess of 3.5 for the corners may be too harsh; the card and the banknote say it may be too kind. `near.py`: 1.2 in the middle, 1.8 at 30.
- **E44 has to be corrected.** It found no loss towards the sides on the trunk photos. It looked at edges, and nearly every clean edge there is a trunk's outline, which shows only the smear **across**. The grain of the bark shows the other one.
- For `finer.py`: among its 27 shapes are softening along and softening across apart, and each may change over the picture as a surface of the fourth order. So it can follow such a lens. A `near.py` with the right shape would be about `blur=.9 blur_corner=2.6 stretch=.4` (computed, not tried).

## 4. The model

`halfreal.py` takes our picture and gives a photo. `kernels.json` holds the numbers.

```python
from halfreal import photo
picture, notes = photo(cells, seed=1, lens='close', screen='usual', kind='likely')     # cells: 375 x 375 x 3, 0 to 255
```

`lens`: `close`, `close13`, `main`, `main13`. `kind`: `kind`, `likely`, `harsh`. `shot=1, 2`: more photos of the same screen. `colour_in_light=1`: the old, wrong way, to compare. `cells.py SEED OUT.npy` makes our picture. One seed is the same hold as in `../zoom/check/`. One photo takes 60 seconds and 3 GB.

| Measured in real photos | From `near.py` | Guessed |
|---|---|---|
| What comes through at each fineness, sharpening and colour smoothing in it; that this happens on the numbers | Hold, screen, stripes, fall of light, shake, stray light, HEIC at 60 | That the middle is as sharp at 5 cm as at 41 cm |
| Softness of the sides to 34 degrees | | Beyond 34 degrees; all of `close13` |
| How much is left over at each fineness and how it grows | | That it falls at random; that it goes on growing up to our picture, which is 2 to 10 times as strong; how much of it is noise (`left`) |
| Tone curve | | How bright the phone makes our picture |

**The checks** (`results/check.txt`).
- **The measuring gives back what a known camera had.** Extra softness of `near.py`: 1.12 outwards and .97 across for 1.1 and .8 put in, at 25 degrees. Edges: 1.23 for 1.15, and 1.77 for 1.76 (simulated).
- **`halfreal.py` gives back what was put in, but for one thing.** On a calm version of our picture (its numbers times .3, plus 95), 0.5x, outwards comes back 9 to 15 % too small (1.84 for 2.05 at 32 degrees), across .2 to .35 pixel too small. The curve of what comes through falls off too fast: against its coarse end it is 8 to 17 % too low at .06 to .09 waves a pixel and a quarter to a third too low at .16. I think shake, defocus and stripes are the cause, which come on top of a kernel that has some of them already. So the model is somewhat too harsh. (Half real.)
- **May one go from ordinary pictures to ours?** Only roughly. Tried with `near.py`, whose photo of our picture can be had (simulated, `carry.py`). For the 0.5x camera the law foretold colour rightly, coarse brightness half as strong as it came, and the finer waves up to 1.7 times too strong. At 1x our picture left 1.4 to 4 times as much as foretold.

## 5. The reader of E79 on half-real photos

One line, one try. Every list was written before it was run, with what I expected. "First" is the share of the bits that the first look carries, "end" that of the last round. E79 needed .60 to .61 when the code was first asked. No wrong byte was given out.

| Screen, hold | Camera | Left over | Photos | First | End | Read |
|---|---|---|---|---|---|---|
| **As real phones do it (half real)** | | | | | | |
| usual Mac, 9201 | 0.5x | likely, first version (too harsh) | 1 | .27 | .20 | no |
| usual Mac, 9201 | 0.5x | no noise | 1 | .40 | .17 | no |
| usual Mac, 9201 | 0.5x | no noise, reader given the numbers | 1 | .37 | .29 | no |
| usual Mac, 9201 | 0.5x | likely | 1 | .33 | .15 | no |
| monitor, 9211 | 1x, 14 Pro | likely | 1 | .35 | .33 | no |
| exact Mac, 9213 | 0.5x | likely | 1 | .43 | .27 | no |
| **Colour smoothed in light, all else real (half real)** | | | | | | |
| usual Mac, 9201 | 0.5x | no noise | 1 | .47 | .78 | **yes** |
| usual Mac, 9201 | 0.5x | likely, first version (too harsh) | 1 | .38 | .39 | no |
| usual Mac, 9201 | 0.5x | likely | 1 | .40 | .44 | no |
| monitor, 9211 | 1x, 14 Pro | likely | 1 | .59 | .64 | no |
| usual Mac, 9201 | 0.5x | likely | 3 | .41, .39, .40 | .56 | no |
| usual Mac, 9202 | 0.5x | likely | 1 | .39 | .41 | no |
| exact Mac, 9213 | 0.5x | likely | 1 | .50 | .50 | no |
| phone, 9205 | 0.5x | likely | 1 | .45 | .48 | no |
| monitor, 9211 | 1x, XR and 13 | likely | 1 | .60 | .64 | no |
| usual Mac, 9201 | 0.5x | kind | 1 | .48 | .55 | no |
| usual Mac, 9201 | 0.5x | kind | 3 | .49, .47, .48 | .74 | **yes** |
| monitor, 9211 | 1x, 14 Pro | kind | 1 | .69 | .76 | **yes** |
| **Pretend (simulated)** | | | | | | |
| usual Mac, 9201 | `near.py`, 0.5x | - | 1 | .48 | .79 | **yes** |

- What I expected and got wrong: I had bet that the noise is what hurts and that the measured lens alone would be read. That colour is smoothed on the numbers I had not thought of before the first two lines failed.
- The first "likely" was too harsh and was changed after three lists had been begun; the note at the end of `trials3.jobs` says why. The old lines are kept.
- **The simple mend does not work**: giving the reader the file's numbers in place of light (.37 at the first look, .29 at the end).
- **How much is to be won?** A straight sum of the pixels round a cell, learnt with the true cells, tells of 9 bits a cell (computed, half real): 0.5x likely 3.3 in light, 3.5 on numbers; monitor at 1x 3.6 in light, **4.2 on numbers**. `near.py`: 3.9 and **7.2**. So the monitor from 15 cm, our surest way so far, loses most by being made real (`domain.py`, `results/domain.jsonl`). In its two "likely" lines with colour in light the reader got stuck at .64, a little short.

## 6. What to do next

1. Teach the reader that brightness is sharpened and colour smoothed on the numbers, after the lens has smeared the light. Its sums are straight in neither.
2. Count again with `halfreal.py`, `lens='main'` first.
3. When the owner can take photos: one of the code, and one of a page with fine known print from 5 cm. The second answers what no published photo does.
4. Raw photos skip the phone's colour smoothing and sharpening (E76). This result speaks for them.

## What was not done

- **The lists were not run to the end.** `trials.jobs`: 3 lines of 20. `trials2.jobs`: 2 of 6. `trials3.jobs`: 1 of 11. `trials4.jobs`: 10 of 12 (not three photos as real phones do it, nor "harsh"). `trials5.jobs`: all 3. The first three were stopped because something had been found out that changed the question. The lists say what.
- "Harsh", the 13 Pro's sides (`close13`) and three photos made the way real phones do it were never tried. I expect that none is read.
- One hold for most lines, and one try a line. A share of 2 of 3 is no rate.
- `near.py` was not changed and not counted anew with the settings above.
- Of the photos drawn by lot only 3 of 96 were measured with the last version of the scripts. The rest of the 67 are the busiest ones, chosen by a rule that was written first (`rule.txt`).

## Files

`rule.txt`, `draw.py`, `draw.txt`, `draw2.txt` which pairs (all 64 of `draw2.txt`, the busiest; of the random list only 3 with the last version of the scripts). `lay.py`, `learn.py`, `pair.py`, `measure.py`, `run.sh` laying and measuring. `pairs.py`, `rings.py`, `parts.py`, `build.py`, `compare.py`, `twice.py`, `where-smooth.py` the tables. `sides.py`, `bark.py`, `grain.py`, `note.py` the 0.5x lens. `halfreal.py`, `kernels.json`, `cells.py` the model. `pretend.py`, `pretend.sh`, `pretend-edges.py`, `codepair.py`, `back.py`, `carry.py`, `bits.py`, `domain.py` the checks. `trial.py`, `trials*.jobs`, `trials*.jsonl` the reads (what each list left out is said above). `results/` numbers only. `sources.txt` where the photos come from. No photo and no part of one is here.
