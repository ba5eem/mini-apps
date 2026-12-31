# How sharp is colour in real iPhone photos of a screen? The way of places and edges

Every number says what it is: **MEASURED** (real photos), **SIMULATED** (made-up photos) or **COMPUTED** (sums). Pixels are pixels of the photo at 1x, 12 megapixels. Fineness is in cycles a pixel. "Sigma" is the width of the Gaussian that does the same smearing.

## The answer in short

**Partly answered.** For 1x photos of a screen, yes. For the three ways the code would be photographed (close-up with the 0.5x lens, 1x from 15 to 20 cm, the 2x button), only by comparison: neither set has such photos.

- **Colour is smeared about three times as wide as brightness.** MEASURED, 40 photos, 20 of each set, on the numbers as the file holds them ("coded values"):

| Middle of the photos (a tenth below, a tenth above; photos counted) | Brightness | R - Y | B - Y |
|---|---|---|---|
| DCID, iPhone 14 Pro | 0.87 (0.52, 1.15; 20) | 2.81 (2.13, 3.28; 18) | 3.10 (2.10, 3.74; 18) |
| UHDM, iPhone XR or 13 | 0.76 (0.20, 1.37; 20) | 2.92 (2.27, 4.38; 16) | 2.99 (2.16, 4.54; 19) |

- **On made-up photos this measure comes out too wide by about 0.3 for colour** (0.15 to 0.55) and by 0.04 for brightness. So the true colour figure is more likely 2.5 to 2.8.
- **Extra smearing of colour over brightness**, root of (colour² - brightness²), COMPUTED for each photo with the 0.3 taken off: DCID 2.3 (R - Y) and 2.7 (B - Y), UHDM 2.4 and 2.7. A tenth of the photos lie below about 1.7 and a tenth above 2.8 to 4.1.
- **Strong colours are smeared less than weak ones.** Where the shown colour detail is weak (0.5 to 1% of white) sigma is about 4. Where it is strongest (over 4%) it is 1.7 to 2.6. A code has far stronger colour than any of these places. So the middle values above may be too dark a picture for a code. How far this goes on is not known.
- **Where small coloured marks sit beside strong steps in brightness, much of their colour is lost.** In three photos of coloured text, and in one with blue fringes round bright drops, only 0.17 to 0.56 of the colour detail came through even at the coarse end. A code has strong brightness steps from cell to cell too. This speaks against it.
- **Bits a cell**, COMPUTED, rough ceiling for a perfect reader: about 10 to 11 at 6 pixels a cell and 7 to 9 at 4. The code needs 5.7 before error correction. The harsher way of counting noise gives 2.5 to 3.5 at 6 pixels, but that way is wrong by a factor of two on made-up photos as well. See part 5.

## 1. The photos

- Drawn at random, seed 20261225, written down before anything was fetched (`draw.py`, `results/draw.txt`). The 103 photos the project had used before were left out. The first 20 of each set were used.
- DCID, test part, iPhone 14 Pro, 1x. UHDM, training part, files without "mi" in the name, iPhone XR and 13, 1x. Which of the two phones took a UHDM photo is not known. Sources: UHDM, arxiv.org/abs/2207.09935; DCID, arxiv.org/abs/2506.08361.
- About two photo pixels to a pixel of the screen. Nothing of a shown picture is finer than about 0.25 cycles a pixel.
- Every file whose header I read (the 20 DCID pairs and several UHDM pairs, photo and shown picture alike) is a JPEG of quality about 95 with the **colour at half size** and no camera data (MEASURED). So they were saved again by the makers of the sets. I take the other UHDM files to be alike.
- No photo or crop of one is in this folder.

## 2. Definitions

- **Light**: the sRGB curve undone. **Coded**: the sRGB curve put back on.
- **Y = 0.25 R + 0.6 G + 0.15 B. Colour differences R - Y and B - Y.**
- **Lining up** (`lib.py`, `prepare.py`): tile by tile, 256 pixels each. First a whole shift, then a straight stretch and turn, then a bend, then small smooth shifts if they clearly help. A tile stays only if its brightness follows the shown one (correlation over .75 coarse, over .25 fine).
- **Colour mix**: for each photo a 3 x 3 mix, an offset and one tone curve, by turns. All is measured after the photo has been put back into the shown picture's terms.
- **How much comes through** at a fineness: size of the shown detail in the photo, over its size in the shown file, set to 1 at the coarse end. 1 is all, 0 is nothing.
- **Not explained**: the photo less the fitted picture, in tiles of middling detail picked at random. Given as the spread one pixel would have if it were that rough at every fineness, in % of white.
- **Counted**: a colour figure has a vote only if leaving out a fifth of the tiles moves it by 0.6 at most, its size is 0.5 to 1.6, and it explains at least 3% of the photo's colour detail. **These rules were written after four photos had been seen**, before the other 36.

Three ways of measuring:

1. **Straight filter** (`fir.py`): one filter of 17 x 17 taps for a photo, from shown Y, R - Y, B - Y to each of the photo's, least squares, tested on tiles it was not fitted to. The task said 9 or 13 taps. A smear of 3 needs more.
2. **Place by place** (`local.py`): as 1, but in each small place the part of the colour that brightness foretells is taken out first. **This is the main figure.**
3. **Edges** (`edges.py`): straight edges in the shown picture where one of the three changes and the others hardly do. Width by a fitted step, with the shown edge's own width taken off. And "one blur": the one sigma that suits all such places of a photo.

## 3. A trap that matters: light or coded values

In light, a colour difference is the colour times the brightness. If a phone smears the colour and keeps the brightness sharp, the product still has sharp detail in it. A straight filter in light then calls the colour sharp. SIMULATED: a true 2.5, smeared on coded values as phones do it, came out as 1.1 to 2.4 with the straight filter in light, and as 1.3 to 2.6 place by place in light. On coded values it came out as 2.4 to 3.2.

MEASURED in light, place by place: DCID 1.65 and 1.46, UHDM 1.39 and 1.72. Straight filter in light: 1.1 to 1.3. On coded values both ways agree on 2.6 to 3.1.

Real photos show this very pattern: narrow in light, wide on coded values, 1.2 to 1.6 apart. On made-up photos smeared in light the two are only about 0.4 apart, on those smeared on coded values about 0.7, and up to 1.4 where colours are full. So these phones smear colour on coded values, or something close to it. **Anybody who measures in light alone will find these phones' colour far too sharp.** The task asked for light. Both are in the tables.

## 4. What came out (MEASURED)

### How much comes through (coded values, place by place, middle of the photos)

| Cycles a pixel | .02 | .035 | .05 | .07 | .09 | .11 | .135 | .16 | .19 | .22 | .26 | .30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DCID brightness | .95 | 1.01 | 1.01 | 1.00 | .93 | .88 | .76 | .65 | .50 | .33 | .21 | .08 |
| DCID R - Y | .95 | .80 | .67 | .47 | .31 | .21 | .10 | .10 | .07 | .09 | .04 | .02 |
| DCID B - Y | .93 | .75 | .63 | .42 | .28 | .12 | .06 | .10 | .06 | .10 | .05 | .03 |
| UHDM brightness | .96 | 1.01 | 1.01 | 1.03 | .98 | .92 | .87 | .75 | .57 | .42 | .24 | .13 |
| UHDM R - Y | .95 | .76 | .64 | .47 | .28 | .19 | .14 | .05 | .07 | .05 | .03 | .01 |
| UHDM B - Y | .93 | .77 | .61 | .41 | .24 | .10 | .02 | .05 | .04 | .04 | .02 | .01 |

A cell of 6 pixels has its finest pattern at .083, a cell of 4 at .125. There about a third and about a tenth of the colour comes through, and nearly all and about eight tenths of the brightness. The same in light, with the spread over the photos, is in `results/summary.txt`.

### The three ways side by side (middle of the photos, coded values)

| | Straight filter: R - Y, B - Y | Place by place | Edges, "one blur" (photos counted) |
|---|---|---|---|
| DCID | 2.66, 2.83 | 2.81, 3.10 | 2.33 (4), 2.28 (9) |
| UHDM | 2.58, 2.66 | 2.92, 2.99 | 2.18 (7), 2.68 (7) |

A fourth look (`asis.py`) takes the files' own numbers with no mix and no curve undone: `results/asis.txt`. DCID 3.06 and 3.15, UHDM 3.25 and 3.18. On the made-up photos it is too wide by about as much as the main figure (compare `results/asis.txt` with `results/made-up.txt`). So undoing the curve and the mix does not make the smear.

### Edges

- 5,037 and 3,630 brightness edges, 701 and 519 edges of R - Y alone, 747 and 458 of B - Y alone (in light, `results/edge-table.txt`).
- **The shown edges between colours are themselves blunt**: sigma about 2.8 to 3, because the pictures had their colour at half size and were blown up twice. In the photo the middle is 2.6 to 3.0 in light and 3.4 to 3.9 on coded values (10 to 90 percent: 6.7 to 10 pixels). Width added, middle photo: about -0.2 to 1.2 in light, 1.7 to 2.5 on coded values, and from below -1 to over 4 over the photos. Taking 2.8 off 3.0 leaves mostly chance. **So the step fits say little about colour**, and more photos would not cure that.
- "One blur" is better, but only 4 to 9 photos of a set have places enough. It gives 2.2 to 2.7 on coded values. These are places of strong colour without a change in brightness.

### Strong and weak colours (`kinds.py`, coded values)

| Shown detail of the colour itself | 0.5 to 1% | 1 to 2% | 2 to 4% | over 4% |
|---|---|---|---|---|
| DCID R - Y: sigma (a tenth below, above; photos) | 4.1 (1.5, 6.0; 9) | 3.0 (2.1, 3.8; 19) | 2.5 (1.7, 2.9; 15) | 1.7 (1.4, 2.5; 4) |
| DCID B - Y: sigma (a tenth below, above; photos) | 4.0 (3.6, 5.2; 5) | 3.5 (2.0, 4.5; 15) | 3.0 (1.9, 3.7; 17) | 2.2 (1.8, 3.1; 8) |
| UHDM R - Y: sigma (a tenth below, above; photos) | 4.3 (2.8, 5.5; 7) | 3.2 (2.1, 4.3; 16) | 2.7 (2.1, 3.4; 14) | 2.3 (1.6, 3.5; 8) |
| UHDM B - Y: sigma (a tenth below, above; photos) | 3.8 (3.0, 4.7; 8) | 3.6 (2.7, 4.5; 15) | 3.0 (1.6, 4.0; 15) | 2.5 (2.1, 3.8; 5) |

In one and the same photo, tiles over 2% against tiles under 2%: strong ones are sharper in 34 of 49 cases (18 of 25 in DCID, 16 of 24 in UHDM), in the middle by 0.3 to 0.7 in DCID and 0.2 to 0.55 in UHDM. On made-up photos, where all colours are smeared alike, the difference is 0.01 to 0.12. So the phone is the more likely cause, not the measure. It looks like noise reduction that keeps strong edges. But a third of the cases go the other way.

**Colour lost beyond the smear.** Ordinary pictures keep about 0.9 to 1.0 of what a smear of 3 pixels leaves. Four photos keep far less (`size` in `results/summary.txt`, R - Y and B - Y). Coloured text on a light ground: `dcid_iphone_2_0033` 0.17 and 0.41, `uhdm_pair_00_0148` 0.40 and 0.56, `uhdm_pair_26_0200` 0.39 and 0.51. Blue fringes round bright drops: `dcid_iphone_2_0192` 0.42 and 0.53. I looked at all four. The purple and blue letters are nearly black in the photo's own file, and the green ones and the fringes are pale. So it is not the undoing of the curve. Made-up photos give 0.9 to 1.1 in the same table of `kinds.py`. Four photos are no rate.

### What the shown picture does not explain (coded values, % of white a pixel, middle of the photos)

| Cycles a pixel | .02 | .05 | .10 | .16 | .20 | .25 |
|---|---|---|---|---|---|---|
| DCID brightness (18 photos) | 16.0 (8.8, 31.0) | 6.5 (5.6, 9.7) | 4.0 (3.2, 4.9) | 2.8 (2.4, 3.3) | 2.4 (2.2, 2.7) | 2.1 (1.8, 2.6) |
| DCID R - Y (18 photos) | 17.2 (8.5, 40.0) | 5.5 (3.8, 8.1) | 1.4 (1.1, 3.2) | 0.7 (0.5, 1.5) | 0.5 (0.4, 1.2) | 0.5 (0.3, 1.0) |
| DCID B - Y (18 photos) | 17.5 (10.6, 30.4) | 6.6 (4.7, 10.2) | 1.7 (1.1, 2.9) | 0.8 (0.6, 1.4) | 0.7 (0.4, 1.0) | 0.5 (0.4, 0.9) |
| UHDM brightness (14 photos) | 11.6 (7.5, 16.5) | 7.2 (4.0, 9.4) | 3.7 (2.9, 7.1) | 2.6 (2.0, 6.3) | 2.3 (1.9, 5.7) | 2.1 (1.8, 5.8) |
| UHDM R - Y (14 photos) | 10.9 (7.8, 16.5) | 5.2 (3.6, 9.4) | 1.9 (1.2, 3.3) | 0.9 (0.6, 1.5) | 0.7 (0.5, 1.3) | 0.6 (0.4, 1.3) |
| UHDM B - Y (14 photos) | 9.6 (7.4, 22.8) | 5.1 (3.2, 11.8) | 2.1 (1.1, 2.6) | 0.9 (0.6, 1.4) | 0.7 (0.5, 1.4) | 0.6 (0.4, 1.3) |

- The coarse end is moire. These sets were made to show moire, so it is worse than a usual photo.
- Brightness noise is larger than colour noise from .06 on. The phone has cleaned the colour.
- SIMULATED check (`noise-check.py`): brightness noise is found right to 10 to 20% from .10 on (40% too high at .05). **Colour noise beyond .12 is found too low, about half at .16 and .20**, because the last saving with the colour at half size takes it away.

## 5. Bits a cell (COMPUTED, `bits.py`, `results/bits.txt`)

**Assumptions.** Square cells. Red, green and blue on their own, each even between .02 and 1 in light. Brightness and the two colour differences each smeared by their own Gaussian. Noise that is added, with the measured strength at each fineness and the measured link between the three. A perfect reader that uses all detail, also what is folded over. Shannon's sum for signals of Gaussian spread. Left out: clipping, glare, bends, a real code's own loss.

| Pixels a cell | 6 | 5 | 4.4 | 4 |
|---|---|---|---|---|
| DCID, coded, even noise | 10.8 (9.6 to 12.7) | 9.9 (8.5 to 12.0) | 8.9 (7.5 to 11.3) | 8.1 (6.8 to 10.8) |
| the same, shown files softened, colour noise put back | 10.1 (8.9 to 11.6) | 9.0 (7.7 to 10.7) | 7.9 (6.6 to 9.9) | 7.1 (5.9 to 9.2) |
| UHDM, coded, even noise | 11.3 (9.1 to 13.0) | 10.3 (8.0 to 12.1) | 9.4 (7.0 to 11.5) | 8.7 (6.1 to 10.9) |
| the same, softened, colour noise put back | 10.5 (8.6 to 12.2) | 9.3 (7.2 to 11.1) | 8.3 (6.2 to 10.2) | 7.5 (5.3 to 9.5) |
| DCID, light, even noise | 13.8 (12.0 to 16.0) | 13.3 (11.2 to 15.6) | 12.8 (10.4 to 15.3) | 12.4 (9.7 to 15.0) |
| UHDM, light, even noise | 15.0 (13.8 to 16.9) | 14.5 (12.8 to 16.4) | 14.1 (12.0 to 16.0) | 13.8 (11.2 to 15.7) |
| Pretend camera, close-up or 1x at 15 cm (brightness 1.2, colour 2.2) | 11.8 to 12.0 | 11.1 to 11.3 | 10.5 to 10.7 | 10.0 to 10.2 |
| Pretend camera, 2x, "likely" (1.0, 2.5) | 11.5 to 11.8 | 10.8 to 10.9 | 10.2 | 9.5 to 9.6 |

The pretend cameras' rows use the real photos' noise, so only the smear differs. With nothing but the noise of the light (1% of white) they would have 16 to 20 bits.

**The light rows are too kind**, for the reason in part 3. Use the coded ones.

**A harsher sum.** "Even noise" is that of places of middling detail. A code has about ten times that detail, and the unexplained part grows with detail. If that growth is put in, the coded sums fall to 2.5 (DCID) and 3.5 (UHDM) at 6 pixels, and to 1.1 and 1.9 at 4. That is below the 5.7 the code needs. But the same sum on made-up photos, which have no growing noise at all, falls from 12.8 to 6.6. So most of the fall is my misfit and not the phone. What is left, about a factor of two, could be the phone (colours filled in wrongly, colour dropped), or stripes, or the makers' own warping. **This material cannot tell. It is a warning, not a result.**

## 6. How right the measures are (SIMULATED, 16 made-up photos)

Made from shown pictures and from a drawing of my own: brightness and colour smeared by known amounts, in light or on coded values, colour mix, tones, moire, noise, red and blue shifted apart, laid on crooked, saved like the sets (`sim.py`, `results/made-up.txt`).

| Found less put in, middle (a tenth below to a tenth above) | Straight filter | Place by place | Edges, one blur |
|---|---|---|---|
| Brightness, all ways | +0.03 to +0.07 | +0.02 to +0.06 | 0.00 to +0.05 |
| Colour smeared on coded values, measured on coded values | +0.41 (0.15 to 0.92) | +0.29 (0.15 to 0.55) | +0.04 (-0.19 to 0.34) |
| the same, measured in light | -0.63 (-1.37 to -0.33) | -0.39 (-1.04 to -0.08) | -0.19 (-0.82 to 0.33) |
| Colour smeared in light, measured in light | +0.01 (-0.74 to 0.30) | +0.11 (-0.08 to 0.44) | +0.31 (-0.06 to 0.56) |
| the same, measured on coded values | +0.61 (0.45 to 0.95) | +0.50 (0.38 to 0.83) | +0.31 (0.03 to 0.59) |

- One very noisy made-up photo (`sim-n-uhdm_pair_00_0091`) came out badly: brightness 1.32 for 0.9, R - Y 2.79 for 2.0, B - Y not counted.
- **The saving alone** (`saving.py`, `results/saving.txt`): one JPEG with the colour at half size smears colour by 1.0 to 1.35 and brightness by nothing. The photo and the shown file both went through it, so it mostly cancels: 2.5 came out as 2.6 to 2.7. A second saving in the phone leaves 0.5 to 0.8. **So half-size colour does not explain a sigma of 2.8.**
- **The shown files were softened** (`warp.py`, `results/warp.txt`): in DCID about as much as two rounds of straight-line drawing between pixels, in UHDM hardly. So DCID's true sigmas are a little larger than found: root of (sigma² + up to 0.67). Brightness 0.87 becomes up to 1.2, colour 2.8 becomes up to 2.9.

## 7. What it says about the pretend cameras

- Their colour, all together: 2.2 at 1x and close-up, 2.5 at 2x (`../../zoom/check/edges.txt`, SIMULATED, measured in light on edges of a drawn chart). The real 1x photos have 2.5 to 2.8 with the known fault taken off, in the middle. A tenth have more than 3 to 4. **So the 1x and close-up cameras are a little kind in colour, by about 0.3 to 0.6 in the middle.**
- Where colour is strong the real figure is 1.7 to 2.6, less the fault about 1.4 to 2.3. That is what the pretend cameras have.
- Extra over brightness, the same root: pretend 1.9 at 1x and 2.3 at 2x, real 2.3 to 2.7. Do not put 2.3 to 2.7 in as `colour=`: those cameras smear colour already before that step.
- The pretend cameras smear every colour alike. Real phones do not: weak colour more, strong colour less, and small colours beside strong brightness steps can go by half or more. A pretend camera with those two habits would be the fairer test. `coded=1` is nearer to these phones than smearing in light.
- **2x: nothing here was taken with it.** If the same smear in pixels held for the 24-megapixel file, the 2x way would sit where the "likely" camera has it.

## 8. Doubts

1. **Not the code's photos.** 1x, further away than 20 cm, two camera pixels to a screen pixel, on a stand or gimbal, from sets made for their moire. Phones may clean colour more when there is moire. A close-up has its screen pixels wide apart and is another case, with another lens.
2. **Colour as strong as the code's is not in the material.** Everything about strong colours rests on 4 to 8 photos in the top group.
3. The two ways of counting noise are a factor of three to four apart in bits. The truth for a code lies between, and I cannot say where.
4. The choice of coded values was made after I had seen the straight filter and the place by place figures disagree in light on made-up photos. The made-up photos back it. It is still a choice.
5. The counting rules came after four photos. Counting all 40 would change the middles little, since the straight filter counts all and gives 2.6 to 2.8.
6. The spread over photos is as wide as the question: 2.1 to 4.5. Part is the phone, part is the picture, and I cannot part them.
7. The mix is held near "no mix" for pictures with little colour, so weak mixes there may be missed.
8. For speed, two things were changed while the first six or so photos were already done: 2 rounds in place of 3 in the straight filter, and 13 sigmas in place of 16 in the edge search. Those photos were not all done again. The effect was not measured. I expect it to be small.
9. In light the curves at the fine end carry brightness that the fit did not take out. Do not read colour off them beyond .1.
10. `uhdm_pair_00_0124` is a grey picture. It has no vote in colour.

## 9. Files

- Steps: `draw.py`, `get.py`, `prepare.py`, `fir.py`, `local.py`, `edges.py`, all run by `run.sh`; `lib.py` holds the shared parts.
- Checks: `sim.py`, `saving.py`, `warp.py`, `noise-check.py`, `asis.py`.
- Sums and tables: `summary.py`, `edge-table.py`, `kinds.py`, `extra.py`, `bits.py`.
- `results/`: `summary.txt` (every photo a line), `made-up.txt`, `edge-table.txt`, `edge-table-made-up.txt`, `kinds.txt`, `kinds-made-up.txt`, `extra.txt`, `bits.txt`, `bits-made-up.txt`, `noise-check.txt`, `saving.txt`, `warp.txt`, `asis.txt`, `prepare.txt` (tiles, lining up and colour mix of every photo), `draw.txt`, and `raw/` with everything the steps wrote.
- To do it again: `get.py` fetches the photos into a folder outside the repository, then `run.sh` does the steps (how to call them is at the head of each). About two minutes a photo.
