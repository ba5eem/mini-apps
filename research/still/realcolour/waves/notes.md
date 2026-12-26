# How much fine colour a real iPhone photo of a screen keeps, wave by wave

25 December 2026. MEASURED means from real published photos. SIMULATED means from made-up photos. COMPUTED means a sum.
All sizes are in pixels of the photo, 1x camera, 12 megapixels. Everything is in linear light, white = 1.

## The short answer

- MEASURED. Colour is much softer than brightness in these photos. Written as the sigma of a bell-shaped blur, everything together:

  | set | photos | brightness | red minus brightness | blue minus brightness |
  |---|---|---|---|---|
  | iPhone 14 Pro | 14 (12 for each colour) | 1.15 (0.89 to 1.27) | 3.4 (2.9 to 3.9) | 3.5 (3.1 to 4.0) |
  | iPhone XR or 13 | 14 (13 and 14) | 0.73 (0.64 to 1.01) | 2.4 (1.8 to 3.4) | 2.75 (2.1 to 3.6) |

  The first number is the middle photo. In brackets: one photo in ten lies below, one in ten above.
- The extra smoothing of colour, on top of what brightness gets: 3.2 (14 Pro), 2.2 to 2.5 (XR or 13).
- The pretend camera with smoothed colour uses 2.2. That fits the XR or 13 set. It is too kind for the 14 Pro set.
- The pretend camera without it ("plain") keeps far more fine colour than any photo here.
- COMPUTED. The code needs 5.69 bits a cell (100,000 bytes in 375 x 375 cells). At 4.4 camera pixels a cell the rough ceiling is 6.1 for the 14 Pro photos and 10.1 for the XR or 13 photos.
  If the faults grow with the detail, as they do inside these photos, it is 3.5 and 6.2. The pretend cameras get 11.7 and 10.4 (8.9 and 7.9 with growing faults) from the same sum.
- What this does not settle: a code's colours are stronger than a picture's, and the phone smooths strong colour less. See "What is in doubt".

## What was measured, exactly

Y = .25 R + .6 G + .15 B. The colour differences are R - Y and B - Y.

1. **Share that comes through, G(f).** The shown picture is laid on the photo. Both are split by fineness f (cycles a pixel: 0.1 means one light and one dark stripe in 10 pixels).
   G(f) is how much of the shown detail of that fineness is in the photo, against the coarsest detail. The 3 x 3 mix of the colours and the tone curve are taken out first.
   Colour detail that only follows the brightness does not count: only the colour's own detail does.
   Sigma is that of the bell-shaped blur whose curve exp(-2 (pi sigma f)^2) fits best.
2. **Not explained, N(f).** What is in the photo at that fineness and not in the shown picture, after the best fit. Noise, moire, grain, wrong colour, and also every fault of the fit.
   Taken in places with middling detail (rule 6 in `rule.txt`). Given as a share of white (rms) between two finenesses, and as an amplitude for each cycle a pixel.
3. **Ceiling.** `ceiling.py`, COMPUTED from 1 and 2. What red, green and blue of a cell could carry between them if the reader were perfect.
   Taken for granted: each colour of each cell drawn evenly between 0.02 and 1 in linear light; blur the same in all directions; what is not explained behaves like plain noise.
   Left out: known cells, the map, clipping, and how far a real reader and a real error-correcting code stay behind. So it is a ceiling, and a rough one.
   Check by hand with plain white noise: 14.46 against 14.50, 9.72 against 9.76.

Two ways were used for the share.

- **In light** (`waves.py`): plain least squares, ring by ring. Good for brightness. For colour good only up to about 0.10, because the files round faint fine colour to nothing.
- **In the file's own numbers** (`steps.py`): the files store two colour numbers, Cr (red against brightness) and Cb (blue against brightness), at half size and in coarse steps.
  This way treats each stored number as "somewhere inside this step". Good to about 0.17. **This is the main answer for colour.** Cr stands for R - Y, Cb for B - Y. They are close relatives, not the same.

## Photos

Chosen by `rule.txt`, which was written before any photo was fetched: the 14 photos of each set whose shown pictures have the most tiles with fine colour (`results/choose.txt`).

- DCID set, iPhone 14 Pro, 1x: 14 photos, 37 to 58 tiles of 256 x 256 pixels each.
- UHDM set, iPhone XR or iPhone 13 (the files do not say which), 1x: 14 photos, 44 to 59 tiles each.

A screen pixel is 2.0 to 2.7 camera pixels wide in all of them, so rule 7 (over 3) never came up.

Five colour fits out of 56 failed: the coarsest colour detail did not come through at a believable strength. They are both colours of iphone_1_0085 (snow under strong moire), Cr of iphone_2_0077 and of pair_03_0031,
and Cb of iphone_3_0070. The limit (0.4 to 1.4 times) was set **after** the results were seen. The failed numbers are still in the `.jsonl` files.

## What halved colour does by itself

MEASURED from the files: every photo and every shown picture in both sets is a JPEG of quality 95 with colour at half size (4:2:0).

COMPUTED (`half.py`, `results/half.txt`): keeping colour at half size and reading it with an ordinary reader lets through 0.81 at 0.10, 0.63 at 0.15 and 0.43 at 0.20.
That is like a blur of sigma 1.02. Done twice it is 1.34 to 1.40. So halved colour explains only a small part of 2.4 to 3.5.
In squares: 1.4 of 3.4 is about a sixth. The rest is something else, most likely the phone's own smoothing of colour noise and the filling in of colours between the sensor's pixels.

## How right the measures are (SIMULATED)

Three shown pictures of the sets were blurred by known amounts, given noise, a tone curve, a colour mix, red and blue a little beside green, and saved as the sets are (`test.py`, `results/test.txt`).

| | put in | found |
|---|---|---|
| brightness | 0.90 | 0.84 to 0.94 |
| colour, file's numbers, as found | 0.9 | 0.96 to 1.14 |
| | 1.5 | 1.64 to 1.66 |
| | 2.0 | 1.94 to 2.04 |
| | 3.0 | 2.70 to 3.20 |
| | 3.6 | 3.28 to 3.60 |
| colour, in light | 0.9 | 1.08 to 1.52 |
| | 2.0 | 1.80 to 2.26 |
| | 3.0 | 2.50 to 3.18 |

- All sigmas of colour in `results/table.txt` are put right by a small table made from these same tests. After that the tests are off by at most 0.1 at 2.0 and at most 0.36 at 3.0.
  That is not an independent check, because the table was made from the same tests.
- An independent check: the project's own pretend camera with colour smoothed by 2.2. By hand it should come to about 2.3 to 2.4 with the rest of the camera. Found 2.43 to 2.73. So up to 15 in 100 too wide.
- Moire of 3% of white, a wobble of half a pixel and three times the noise changed the colour sigma by less than 0.1.
- Colour as sharp as brightness can be told from colour at 3 without any doubt. 3.0 and 3.4 cannot be told apart in one photo.
- **The noise measure reads too high for colour** (`noisetest.py`, `results/noisetest.txt`). Brightness: 1.1 to 1.4 times what was put in. Colour: 1.4 to 2.6 times at 0.05, and many times above 0.10.
  It has a floor of its own, from the rounding of the files. Between 0.10 and 0.20 the floor is about 0.8% of white for R - Y and 0.55% for B - Y.

## What came out (MEASURED)

All photos, a line each: `results/table.txt`. Fuller lines: `results/photos-14pro.txt`, `results/photos-xr13.txt`. Everything: the `.jsonl` files.

Share that comes through, middle photo:

| cycles a pixel | .05 | .086 | .10 | .125 | .15 | .20 | .25 | .30 |
|---|---|---|---|---|---|---|---|---|
| 14 Pro, brightness | 1.06 | 1.01 | .96 | .79 | .60 | .36 | .20 | .10 |
| 14 Pro, Cr | .59 | .22 | .13 | .04 | .01 | 0 | | |
| 14 Pro, Cb | .63 | .23 | .12 | .03 | .01 | 0 | | |
| XR or 13, brightness | 1.06 | 1.06 | 1.04 | .99 | .92 | .73 | .49 | .29 |
| XR or 13, Cr | .63 | .33 | .25 | .16 | .11 | .05 | | |
| XR or 13, Cb | .65 | .31 | .22 | .12 | .07 | .03 | | |

The finest wave a row of cells can make has a period of two cells: 0.083 for cells of 6 pixels, 0.114 for 4.4, 0.125 for 4. At 4.4 pixels the 14 Pro lets less than a tenth of that colour through, the XR or 13 a little under a fifth.

- **The curve is not a bell in most XR or 13 photos.** It falls as fast as sigma 3 at first and then has a long tail. So one sigma does not describe it.
  Taken where half of the detail is left, the blur is 3.0 for both colours. Taken as the best bell with a free height it is 2.4 and 2.75. The 14 Pro photos are close to a bell (half point: 3.3 and 3.0).
- Across and down are much the same (Cr 3.3 and 3.0, Cb 3.4 and 3.4 for the 14 Pro; 2.5 and 2.1, 2.4 and 2.4 for the XR or 13).
- Red lies about 0.2 to 0.3 pixels to one side of green and blue about as much to the other. That is taken out before the colour is measured.
- The coarsest band already comes out at 0.69 to 0.82 of what the photo's overall colour mix says. In made-up photos it is 0.88 to 1.1. So some colour is lost over even wider distances. The cause is not known. It is not in the sigmas.

Not explained, share of white (rms), middle photo:

| | .05 to .10: Y | R - Y | B - Y | .10 to .20: Y | R - Y | B - Y |
|---|---|---|---|---|---|---|
| 14 Pro (11 photos) | 1.05% | 1.20% | 0.88% | 1.39% | 0.94% | 0.79% |
| XR or 13 (13 photos) | 0.75% | 0.57% | 0.65% | 1.13% | 0.66% | 0.69% |
| the measure's own floor (SIMULATED) | 0.14% | 0.37% | 0.32% | 0.24% | 0.78% | 0.55% |
| pretend camera, plain (SIMULATED) | 0.36% | 0.95% | 1.08% | 0.72% | 2.00% | 2.18% |
| pretend camera, colour (SIMULATED) | 0.36% | 0.61% | 0.69% | 0.72% | 0.83% | 0.90% |

Between 0.10 and 0.20 the colour numbers of the real photos are at the floor or little above it. Read them as "not more than".
In brightness the real photos have 2 to 3 times as much that is not explained as the pretend camera at 0.05 to 0.10, and 1.6 to 1.9 times at 0.10 to 0.20.

## Ceiling (COMPUTED), bits a cell, red, green and blue together

| cells of | 6 | 5 | 4.4 | 4 pixels |
|---|---|---|---|---|
| 14 Pro, as measured | 7.9 | 7.0 | 6.1 | 5.4 |
| 14 Pro, the noise measure's floor taken off | 8.2 | 7.4 | 6.4 | 5.7 |
| 14 Pro, faults growing with the detail | 5.4 | 4.3 | 3.5 | 3.0 |
| 14 Pro, brightness alone | 3.0 | 2.8 | 2.7 | 2.5 |
| XR or 13, as measured | 11.9 | 11.0 | 10.1 | 9.4 |
| XR or 13, floor taken off | 12.7 | 11.8 | 11.3 | 10.8 |
| XR or 13, faults growing | 7.8 | 6.9 | 6.2 | 5.6 |
| XR or 13, brightness alone | 3.7 | 3.5 | 3.3 | 3.2 |
| pretend camera, plain | 13.4 | 12.4 | 11.7 | 11.0 |
| pretend camera, plain, faults growing | 10.8 | 9.7 | 8.9 | 8.2 |
| pretend camera, colour | 12.9 | 11.6 | 10.4 | 9.4 |
| pretend camera, colour, faults growing | 10.3 | 9.0 | 7.9 | 7.1 |

"Faults growing": in the places with the most detail, more is unexplained. Here that share is carried on to the code, whose detail is much stronger than any picture's. It is a gloomy guess.
A picture's strongest places also have the most trouble with laying one on the other, so part of this growth is the measure's own.
I expect the truth for a code between the two rows, but nothing here proves it. If strong colour is smoothed much less (below), it can be higher.

## Strong colour is smoothed less, at least by the 14 Pro (MEASURED)

`strength.py`, `results/strength.txt`: small blocks sorted by how strong the shown colour detail is. 14 photos, 7 of each set, picked by hand and not by the rule.

| sigma, middle photo | strongest 2 in 100 | the faintest 70 in 100 | narrower where strong |
|---|---|---|---|
| 14 Pro, Cr | 2.9 | 3.4 | 6 of 7 photos |
| 14 Pro, Cb | 3.0 | 3.6 | 5 of 6 |
| XR or 13, Cr | 2.1 | 2.3 | 6 of 7 |
| XR or 13, Cb | 2.1 | 2.2 | 5 of 7 |
| made-up, same blur everywhere (SIMULATED) | 2.7 | 2.8 | 3 of 6 |

The strongest blocks have 13 to 22 levels of colour detail (of 255). A code of cells 4 to 6 pixels wide has 25 to 29 (COMPUTED). So a code's colour may come through sharper than 3.4 on a 14 Pro. How much sharper cannot be read from these pictures.

## What is in doubt

1. **No code was photographed.** These are ordinary pictures. A code's colour is stronger, has hard edges and fills the frame. The phone may treat it differently, and strong colour does seem to be smoothed less.
2. **The two ways disagree on the real photos.** In light, colour sigma comes out at 2.0 to 2.3 for both sets, and about 0.2 to 0.3 of the colour still seems to come through at 0.10 to 0.20.
   On made-up photos of colour at 3 that leftover is 0 to 0.15 there. A likely reason, not proved: some colour changes also change the brightness number the file keeps sharp, and so come through that way.
   Such detail is not a third free channel for a code. Up to 0.05 the two ways agree for the XR or 13 (0.67 and 0.63), less well for the 14 Pro (0.73 and 0.59).
3. **What the screen really showed is not known.** The shown files have colour at half size already. If the maker's viewer drew them softer than my reading does, or if they were saved once more after showing, that counts here as the camera's fault.
   At worst it is worth about 0.3 of the 3.2 and 0.4 of the 2.2.
   A link to the screen that sends colour at half size would count too. Across and down being alike speaks against one that halves it across only.
4. **The photos were saved twice**, by the phone and by the makers. A code is read from the phone's own file, so real life is a little kinder.
5. **The screens' own pixels and stripes are inside all of these numbers**, brightness too.
6. **Both sets were made to show moire.** Usual photos may have less of it. The noise numbers include it.
7. XR and 13 cannot be told apart, so that set mixes two phones. The long tail in some of its photos and not in others may be that.
8. Few photos, few screens, and how many phones took them is not known. No rates can be made from them. Nothing here is about the 2x button, a close-up, or raw photos.
9. A photo's own strength of colour (height of the curve) varied from 0.5 to 1.0 for reasons not found.
10. Three 14 Pro photos have a brightness sigma 0.2 to 0.4 wider here than in `../../real/results/match.txt`. The other 25 agree within 0.2. The middle differs by 0.06.

## In what order things were done

1. `rule.txt` written, then the pictures chosen, then the photos fetched.
2. `waves.py` tried on made-up photos. First version let brightness leak into colour. Mended: the brightness, and brightness times local colour, are taken off inside each tile.
3. It still found far too little fine colour where colour was sharp. Two real photos had been looked at by then (a third was used to time the new one). Cause: the files' rounding. `jpeg.py` and `steps.py` were written for that.
4. The run over all 28 photos was then done once. While it ran, the split into across and down was added, so the first three photos of each set do not have it. Nothing else changed.
5. After the results: the rule for failed fits (rule 8), `strength.py`, the "half" sigma, the noise test and the row with the floor taken off.

## Files

`choose.py` picks, `get.py` fetches, `waves.py` measures (with `jpeg.py`, `steps.py`), `runall.sh` does all photos, `table.py` makes `results/table.txt` (with `ceiling.py`), `half.py` halved colour,
`test.py`, `noisetest.py`, `pretendcam.py`, `tests.sh` the made-up photos, `strength.py` strong against faint. The photos belong to others and are not here. They were deleted after the work.

Sources: DCID, huggingface.co/datasets/Mrduckk/DCID (test set). UHDM, Yu and others, "Towards Efficient and Scale-Robust Ultra-High-Definition Image Demoireing", 2022 (training set).
