# The test picture and the photo checker

The simulations in `../sim/` cannot say how many levels of red, green and blue a real iPhone can tell apart in one cell of a real screen. This folder is the kit that measures it: a picture to put on a screen, and a script that reads a photo of the picture and says how much data a picture like it could carry.

It is a measuring tool. It is not a code, nothing scans it, and the iPhone app has no reader for it.

**Where it stands, 22 December 2026.** The page draws the picture exactly, checked pixel by pixel in Chromium. The checker has read pretend photos only, and on those it agrees with the direct simulation within 0.12 bits a cell. No real photo has been taken. Taking them is the next step: `../photos/README.md`.

## What is here

| File | What it is |
|---|---|
| `chart.html` | The test picture as one page with nothing else to load. Open it on the screen to be photographed. It is built, so don't edit it. |
| `chart.src.html` | The page's source |
| `pattern.js` | The picture as numbers: what every cell shows. The page and the checker both use this one file, so the screen and the answer sheet can't disagree. |
| `build.js` | Puts `pattern.js` into `chart.src.html` to make `chart.html` |
| `test-picture.js` | Checks that a browser draws every screen pixel of the picture as `pattern.js` says |
| `check.py` | Reads photos of the picture |
| `pretend.py` | Makes pretend photos, to test `check.py`. Simulation. |
| `selftest.py` | Runs `check.py` on pretend photos and compares it with `../sim/sim375.py` |
| `rescale.py` | Pretend photos of a Mac at its usual and its exact display setting. Simulation, with a guess in it. |
| `results/` | What the last self-test and `rescale.py` found, and one example of what `check.py` writes for a photo |
| `requirements.txt` | The Python packages, and the versions the self-test ran with |

## The picture

375 cells across, and 375 or 667 down. With "One to a real screen pixel" it is one cell to every real pixel of the screen instead: 750 across on a screen with two real pixels to a page pixel.

- **Four corner marks.** Small ordinary QR codes. Each says which picture this is, which corner it is, and what the browser said about the screen. The checker finds the picture by them whichever way up the photo is.
- **Noise, in tiles of 32 cells.** Each tile is one of seven kinds: 8, 64, 512 or 4,096 colours, which is 2, 4, 8 or 16 levels of each of red, green and blue. The last three come twice: with the levels evenly spaced in light, and "dark-weighted", closer together at the dark end, where a camera's noise is smaller. Every cell's levels come from a fixed scramble of where it is, so the picture is the same every time.
- **A strip of plain patches** along the bottom: 16 greys, 8 steps each of red, green and blue, the 8 corner colours, and stripes and checks one cell wide.

The square picture has 114,495 cells of noise. A cell is scored only if every cell within two of it is the same kind, which leaves 86,067, about 12,300 of each kind.

Anything that changes a cell needs a new `VERSION` in `pattern.js`, because photos of the old picture must still be checked against the old answers.

## The page

```bash
node research/chart/build.js           # after changing chart.src.html or pattern.js
node research/chart/test-picture.js    # needs Playwright, as npm test does
```

Open `chart.html` straight from the folder. Choose the shape and the cells and press **Show the picture**: it fills the screen on white, and Esc comes back. Under "This screen" the page says how many screen pixels it has to a page pixel and what the picture will be. Four grey squares show at a glance whether the screen draws exact pixels: three of them are stripes and checks one screen pixel wide, and on an exact screen all four look the same flat grey.

A browser can't see everything. A Mac at its usual display setting draws the page at one size and then re-scales the whole screen to fit the glass, and no page can tell. The page knows the screen sizes Macs report when they do this and says so. The checker repeats the warning from what the corner marks say.

`test-picture.js` opens the page at eight numbers of screen pixels to a page pixel, from 1 to 3, in both shapes and both kinds of cell, and compares a screenshot with `pattern.js` one pixel at a time. It ran in Chromium. Safari has not been checked.

For tests, the page takes `?shape=tall&cells=screen&show=1&full=0`.

## Checking photos

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r research/chart/requirements.txt

python3 research/chart/check.py --facts photos/*           # quick: what each file says about itself
python3 research/chart/check.py photos/* --out checked     # about a minute a photo
```

It needs Node as well, for `pattern.js`. It has run on Linux with Python 3.13. It has not been run on a Mac yet.

`--facts` reads nothing but the file's own details: size, camera, exposure, and whether it says where it was taken. It fails if any file does. This repository is public, so run it before photos are committed.

For each photo the checker:

1. finds the four corner marks;
2. works out where every cell landed in the photo, to a fraction of a camera pixel, by sliding the cells it knows over the photo in small windows. A lens bends straight lines and puts red and blue in slightly different places from green, so the corners alone are not enough;
3. learns, from the cells it knows, how this screen and this camera turn a cell's colour into camera pixels;
4. reads cells it was **not** told about, and measures how much of what they showed can be told apart.

It writes three files for each photo: `.check.txt` (below), `.check.json` (every number), and `.check.png`, which shows the photo straightened to one pixel a cell, then what was shown, then how far off each reading was (green: right; red: off by a sixteenth of full brightness or more).

This is the `.check.txt` for a pretend photo (`results/selftest-raw.check.txt`):

```
raw.dng: 4032 x 3024, raw photo
Picture: 375 x 375 cells. The page drew each cell as 1 x 1 screen pixel, on a screen that said it was 2560 x 1440 at 1 screen pixel to a page pixel.
In the photo: 5.49 camera pixels to a cell (5.25 to 5.97 across the picture). The picture fills 53% of the photo's width and 71% of its height.
Sharpness: blur of 1.5 to 1.8 camera pixels (0.28 to 0.32 of a cell); in the simulation's terms, blur 1.3 to 1.5. One-cell stripes keep 89% (across) and 80% (down) of their contrast.
Brightness: white is at 58% of the most the photo can hold; nothing is blown out. Black is 3.1% of white. Tones: power 1.00.
Flicker bands: none found.
Bits a cell carried, for a reader that learnt from half the cells and for one that knew 6% of them, and the KB a whole picture of such cells would hold (first reader):
                                   half    few   most      375 x 375   375 x 500   375 x 667 cells
  8 colours                        3.00   3.00    3.0          41 KB       55 KB       73 KB
  64 colours                       6.00   6.00    6.0          82 KB      110 KB      147 KB
  64 colours, dark-weighted        6.00   6.00    6.0          82 KB      110 KB      147 KB
  512 colours                      8.99   8.98    9.0         124 KB      165 KB      220 KB
  512 colours, dark-weighted       8.97   8.95    9.0         123 KB      164 KB      219 KB
  4,096 colours                   11.28  11.20   12.0         155 KB      207 KB      276 KB
  4,096 colours, dark-weighted    11.36  11.24   12.0         156 KB      208 KB      278 KB
Best: 4,096 colours, dark-weighted, 11.36 bits a cell; knowing few cells, 4,096 colours, dark-weighted, 11.24. 100 KB needs 7.27 at 375 x 375, 5.46 at 375 x 500, 4.09 at 375 x 667.
```

Reading it:

- **Camera pixels to a cell** is the number that matters most in every simulation. In the model, 512 colours stop paying somewhere between 3.4 and 2.9.
- **Blown out** means part of the picture hit the most the photo can hold, so its brightest levels can't be told apart. Take it again darker.
- **Flicker bands** are stripes across the photo from the screen's light pulsing while the camera reads its sensor a row at a time. The checker measures them and takes them out.
- **The table** has one row for each kind of cell. `most` is what that many colours could carry if every cell were read perfectly. The KB columns are for a whole picture of that shape made of such cells.
- **100 KB needs** 7.27 bits a cell in a square, and less in a taller picture.

If a corner mark can't be read, three are enough. With fewer, give the picture's corners by hand: `--corners "x,y x,y x,y x,y" --size 375x375`, in the order top left, top right, bottom right, bottom left.

If part of the picture is outside the photo, the answer comes from the cells that are well inside, and the checker says what share that is. It needs the strip of plain patches to be all in.

The checker can be given a whole folder (`photos/*`). It leaves alone anything that is not a photo.

## The two readers

The checker reads each photo twice, as two readers, and never tests either on a cell it was told.

- **half** is told half of the cells. With that many to learn from it gets close to the most any reader could get from the photo. In the self-test it matches the direct simulation.
- **few** is told 6% of the cells, spread about, which is roughly what a real code could afford to spend on cells the reader already knows. This is closer to what a reader would get on its first look at a code.

A real code would land between the two: it could know few cells at first and then learn from the cells it has just read.

## What the numbers mean

**Bits a cell** is how much the readings narrow down which level each cell showed, added up over red, green and blue. From the cells it knows, the reader learns the average reading for each level and how much readings vary. Then, for each test cell, it asks how likely the true level is given the reading. That is a floor on what an error-correcting code built on this reader could carry, not a guess at it.

**KB** uses the same two assumptions as `../sim/`: 8% of a picture's cells go on the frame, the marks and known cells, and a practical error-correcting code keeps 85% of what is there. So KB = cells × 0.92 × bits × 0.85 ÷ 8,000. Neither number has been tested. The test picture itself spends more than 8% on marks and patches, because it is a test picture.

**What it is not.** No code of this kind exists, nor a reader in the app. The answer is what a well-made reader could get from this one photo. And the readers here are simple: one straight-line rule for the whole picture, a small local correction, and a brightness map. A low answer means these readers could not, not that no reader could. The photos are kept so that better readers can be tried on them later.

## How the checker was tested

Simulation only. `selftest.py` makes sixteen pretend photos with `pretend.py`, where everything is known, runs `check.py` on each as if it were real, and compares. The whole report is `results/selftest.txt`. A run takes about ten minutes.

```bash
python3 research/chart/selftest.py
```

`pretend.py` is the screen and camera of `../sim/sim.py` with a real photo's geometry added: the picture seen at a slight angle, a lens that bends lines, puts colours in slightly different places and darkens the corners, flicker bands, a 12-bit sensor, and either a RAW file or a photo that has been through sharpening, a tone curve and lossy saving.

Bits a cell for 4,096 dark-weighted colours, where the differences show most:

| Pretend photo | `check.py`, half | `check.py`, few | Direct simulation |
|---|---|---|---|
| RAW, 8 camera pixels to a cell, so close that a corner of the picture is cut off | 11.80 | 11.71 | 11.71 |
| RAW, 7 | 11.50 | 11.40 | 11.56 |
| RAW, 5.5 | 11.36 | 11.24 | 11.39 |
| RAW, tall picture, phone turned on its side, 4.4 | 10.46 | 10.27 | 10.51 |
| RAW, 3.4 | 8.37 | 7.63 | 8.42 |
| RAW, 2.9 | 6.32 | 5.84 | 6.34 |
| RAW, 750 cells across, 2.75 | 5.53 | 5.14 | 5.61 |
| RAW, out of focus (blur 3) | 7.77 | 6.99 | 7.88 |
| RAW, flicker bands of 5% | 11.32 | 11.11 | 11.39 (no bands) |
| Ordinary photo, JPEG, sharpened, extra contrast | 10.14 | 9.81 | |
| Ordinary photo, HEIC, the same | 10.61 | 10.25 | |

Across all six kinds of cell and all nine photos that have a direct simulation, the furthest apart they came is 0.12 bits a cell.

It also checks that the checker:

- finds the size of the cells within 0.3%, the colour mixing within 0.005, where the screen's red and blue lights sit, and the strength of flicker bands;
- gives a range for the lens blur that holds the true figure (at widest 1.21 to 1.62 camera pixels for a true 1.5);
- says so when white is blown out;
- gives the same answer with only three corner marks, and with corners given by hand 12 pixels out;
- reads the part that is in the photo when the picture runs off its edge;
- refuses a photo of something else and a file that is not a photo, and leaves a result file that says why;
- notices a file that says where it was taken, in JPEG, HEIC and RAW.

Outside the self-test, it read a pretend 48-megapixel RAW file (`pretend.py big.dng --sensor 8064 6048 --m 8`) and a 24-megapixel HEIC (`pretend.py big.heic --sensor 5712 4284 --m 5.6 --contrast 0.8`), each in about a minute and a half and 1.5 GB of memory.

### Wrong turns, kept

- **The match that leaned.** The first way of finding cells scored each try by how alike the photo and the known cells were, whatever their contrast. Its best try sat 0.06 to 0.09 of a cell to one side, towards the neighbouring colour's lights, because camera colours mix. Choosing the place by how the two vary together, and using the other score only to judge whether to believe a match, fixed it: red and blue now land at −0.33 and +0.32 of a cell from green, where the pretend screen has them at a third.
- **Half a pixel.** Averaging over an even number of camera pixels moves everything half a pixel, which was 0.09 of a cell. The averages now have odd sizes, or are put back.
- **The brightness map.** Fitted separately to the noise and to the plain areas, it found half of the darkening towards the corners: 6% where there was 12%. Fitting both together fixed it.
- **The white level.** The RAW library quietly lowers "white" to the brightest thing in the photo. Turned off.
- **Bands that weren't.** A slow drift in brightness was reported as 0.6% flicker bands. Bands are now measured against the slow drift.
- **Looking too near.** The checker first looked 1⅓ cells each way, and read soft pretend photos 0.15 to 0.3 bits a cell lower than the direct simulation, which looked 1½. Looking further helps both: `../sim/reach.py` shows that 2 cells each way reads 0.17 to 0.31 bits a cell more than 1½ in a soft photo. The checker's first reader now looks 2 cells each way and is compared with a direct simulation that does the same. The reader told few cells looks 1⅔, having fewer to learn from. The earlier simulations that looked 1½ cells (E6 to E8 in `../log.md`) are a little low for soft photos.
- **Cells that were not there.** When a corner of the picture was outside the photo, the checker scored the missing cells as if they were there, and a bigger picture read worse than a smaller one (`results/rescale-first-run.txt`). Cells that are not well inside the photo are now left out, and the checker says how much of the picture it used.

## A Mac that re-scales (simulated, with a guess)

A 13-inch MacBook Air has 2,560 real pixels across. At its usual setting it draws the page as if it had 2,940 and shrinks the result, so a cell the page drew as 2 × 2 pixels lands on 1.74 real ones, blended with its neighbours.

`pretend.py --rescale 0.8707` models that with the plainest guess at the blend, and `rescale.py` photographs both settings from the same place (`results/rescale.txt`). The first pair is about what a 12-megapixel photo gets from as close as a phone focuses. The second is the same again as if the camera had twice the pixels each way with the same blur and noise in each, which no real camera quite has.

| Camera | Display setting | Camera pixels to a cell | Best bits a cell | KB at 375 × 375 | Told 6% of cells: bits | KB |
|---|---|---|---|---|---|---|
| 12 megapixels, close up | Usual (1470 × 956), re-scaled | 4.0 | 6.95 | 96 | 6.51 | 89 |
| | Exact (1280 × 832) | 4.6 | 10.48 | 144 | 9.97 | 137 |
| Twice the pixels each way | Usual, re-scaled | 8.0 | 9.71 | 133 | 9.23 | 127 |
| | Exact | 9.2 | 11.94 | 164 | 11.92 | 164 |

In the model that is a big loss. With 4 camera pixels to a cell the usual setting carries a third less than the exact one, and lands just under the 7.27 bits a square 100 KB code needs. With twice the camera pixels it carries a fifth less. Two cautions. Two web searches found nothing that says how a Mac blends pixels when it scales (`../prior-art.md`), so the model may be too hard or too kind. And the readers know nothing about re-scaling: the blend repeats every few cells in a pattern a reader could learn, and these readers treat it as noise. Photographing rows 1 and 2 of `../photos/README.md` settles the first. A reader that learns the pattern is the thing to try if the real loss is like the model's.

## Not known yet

- Anything about a real screen and a real iPhone. Every number above is from a model.
- Whether Safari draws the picture exactly. The grey squares on the page are the check.
- What an iPhone's own processing does to cells one pixel wide. The model's ordinary photo is sharpened and given a tone curve. A real iPhone also merges several exposures and brightens and darkens different parts of the picture differently.
- Whether the patterns that appear when a camera's grid of pixels meets a screen's grid matter. In the model, blur removes them.
- Whether the checker opens every RAW file. Files saved with JPEG XL compression may not open.
- The two assumptions behind every KB figure.
