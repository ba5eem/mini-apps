# The test picture and the photo checker

The simulations in `../sim/` cannot say how many levels of red, green and blue a real iPhone can tell apart in one cell of a real screen. This folder is the kit that measures it: a picture to put on a screen, and a script that reads a photo of the picture and says how much data a picture like it could carry.

It is a measuring tool. It is not a code, nothing scans it, and the iPhone app has no reader for it.

**Where it stands, 22 December 2026.** The page draws the picture exactly, checked pixel by pixel in Chromium. The checker has read pretend photos only, and on those it agrees with the direct simulation within 0.17 bits a cell. No real photo has been taken. Taking them is the next step: `../photos/README.md`.

The picture is at version 2. Version 1 was never photographed. What changed, and why, is in "Version 2" below.

## What is here

| File | What it is |
|---|---|
| `chart.html` | The test picture as one page with nothing else to load. Open it on the screen to be photographed. It is built, so don't edit it. |
| `chart.src.html` | The page's source |
| `pattern.js` | The picture as numbers: what every cell shows. The page and the checker both use this one file, so the screen and the answer sheet can't disagree. |
| `build.js` | Puts `pattern.js` into `chart.src.html` to make `chart.html` |
| `test-picture.js` | Checks that a browser draws every screen pixel of the picture as `pattern.js` says |
| `check.py` | Reads photos of the picture |
| `place.py` | Says whether a file says where it was taken. Needs nothing installed. Run it before a photo is committed, because this repository is public. |
| `place-test.py` | Tests `place.py` on made files, on files exiftool wrote, and against exiftool on other people's files, which are not kept here. Results in `results/place/`. |
| `pretend.py` | Makes pretend photos, to test `check.py`. Simulation. |
| `selftest.py` | Runs `check.py` on pretend photos and compares it with `../sim/sim375.py` |
| `rescale.py` | Pretend photos of a Mac at its usual and its exact display setting. Simulation, with a guess in it. |
| `expect.py` | What the model expects of the first real photos, written down before they are taken. Simulation. |
| `dense-photo.py`, `dense-photo.js` | The project's own dense-code reader (`tools/dense.js`) on pretend photos of the dense codes a real iPhone was shown. Simulation. Results in `results/dense-photo/`. |
| `results/v2/` | What the self-test, `rescale.py` and `expect.py` found with version 2 of the picture, and one example of what `check.py` writes for a photo |
| `results/v1/`, `results/v2-tiles-of-32/` | The same for version 1, and for a first try at version 2 that was dropped. Kept as they came out. |
| `requirements.txt` | The Python packages, and the versions the self-test ran with |

## The picture

The page offers four sizes of cell. The goal is set in page pixels (a picture 375 wide), so the sizes are too:

| On the page | Cells across | Wide on the page | What it is for |
|---|---|---|---|
| One to a page pixel | 375 | 375 page pixels | The main question: the smallest cell a page normally draws |
| One to a real screen pixel | 750 on a screen with two real pixels to a page pixel | 375 | The finest the screen can show |
| Two page pixels to a cell | 375 | 750 | The size of cell at which a real iPhone missed a dense code (E17 in `../log.md`) |
| Three page pixels to a cell | 250 | 750 | The size at which it read one |

Each comes square or tall (667 down for every 375 across). The two bigger ones are twice as wide on the screen, and a 13-inch laptop can show them only as squares.

- **Four corner marks.** Small ordinary QR codes. Each says which picture this is, which corner it is, and what the browser said about the screen, including how many screen pixels the page gave each cell. The checker finds the picture by them whichever way up the photo is.
- **Noise, in tiles of 16 cells.** Each tile is one of ten kinds. The first is 8 colours: 2 levels of each of red, green and blue. Then 64, 512 and 4,096 colours (4, 8 and 16 levels), each with its levels spaced three ways: evenly in light; "dark-weighted", closer together at the dark end, where a camera's noise is smaller; and "as dense codes", evenly in the number a page writes from 0 to 255, which is how `tools/dense.js` spaces them and crowds the dark end most of all. Every cell's levels come from a fixed scramble of where it is, so the picture is the same every time.
- **A strip of plain patches** along the bottom: 16 greys, 8 steps each of red, green and blue, the 8 corner colours, and stripes and checks one cell wide.

The tiles are small so that every kind of cell is spread over the whole picture. A photo is never equally good everywhere, and a kind that happened to sit in the worse parts would look worse than it is. In the 375 × 375 picture each kind has 45 to 48 tiles.

The 375 × 375 picture has 114,495 cells of noise. A cell is scored only if every cell within two of it is the same kind, which leaves 63,580, about 6,400 of each kind. The 250 × 250 picture has 42,120 and 22,748, about 2,300 of each kind.

Anything that changes a cell needs a new `VERSION` in `pattern.js`, because photos of the old picture must still be checked against the old answers.

**How it relates to a dense code.** A tile of "512 colours, as dense codes" is the data of a dense code at 9 bits a cell, and "64 colours, as dense codes" at 6. Drawn three page pixels to a cell, it is the cell the dense codes on the colour page use. The difference is what comes out. A dense code either opens or doesn't. The test picture says how many bits each cell really carried in that photo, for ten kinds of cell at once, so it shows how close to the edge a code was, and which kind of cell would have carried most.

## The page

```bash
node research/chart/build.js           # after changing chart.src.html or pattern.js
node research/chart/test-picture.js    # needs Playwright, as npm test does
```

Open `chart.html` straight from the folder. Choose the shape and the cells and press **Show the picture**: it fills the screen on white, and Esc comes back. Under "This screen" the page says how many screen pixels it has to a page pixel and what the picture will be. Four grey squares show at a glance whether the screen draws exact pixels: three of them are stripes and checks one screen pixel wide, and on an exact screen all four look the same flat grey.

A browser can't see everything. A Mac at its usual display setting draws the page at one size and then re-scales the whole screen to fit the glass, and no page can tell. The page knows the screen sizes Macs report when they do this and says so. The checker repeats the warning from what the corner marks say.

`test-picture.js` opens the page at eight numbers of screen pixels to a page pixel, from 1 to 3, in both shapes and all four sizes of cell (the two bigger sizes at five of the eight), and compares a screenshot with `pattern.js` one pixel at a time: 52 pictures. It ran in Chromium. Safari has not been checked.

For tests, the page takes `?shape=tall&cells=screen&show=1&full=0`. `cells` is `page`, `screen`, `page2` or `page3`.

## Checking photos

```bash
python3 research/chart/place.py photos/                    # first, and it needs nothing installed: does any file say where it was taken?

python3 -m venv .venv && . .venv/bin/activate
pip install -r research/chart/requirements.txt

python3 research/chart/check.py --facts photos/*           # quick: what each file says about itself
python3 research/chart/check.py photos/* --out checked     # about a minute a photo
```

`check.py` needs Node as well, for `pattern.js`. It has run on Linux with Python 3.13. It has not been run on a Mac yet.

`--facts` reads nothing but the file's own details: size, camera, exposure, and whether it says where it was taken. Every result also keeps the photo's size in bytes and its SHA-256 fingerprint, so a result can be tied to its photo when the photo is kept somewhere else, as RAW files are.

### The check for a place

This repository is public and the original photos are kept in it (`../photos/README.md`), and an iPhone writes where a photo was taken into the file unless it is told not to. So nothing goes into `../photos/` until `place.py` has passed it:

```bash
python3 research/chart/place.py research/photos/2026-12-23-macbook-air-13
```

It needs only Python 3.9 or later, which a Mac with Xcode's tools has, so it can run before anything else is set up. It prints one line a file and fails unless it can pass every file. It never prints or keeps the place. `check.py` uses the same code, so its results carry the same warning. It takes a tenth of a second for a 5 MB photo and under three seconds for a 79 MB file (timed here, once).

**What it looks for**, in every file whatever its name: a position in the photo's details (EXIF GPS, in HEIC, JPEG and RAW), a position or a place name in notes that programs add (XMP and IPTC, also where a PNG squeezes them), and a position in a video's details (the video half of a Live Photo), wherever in the file any of them is.

**What it passes**: a HEIC, JPEG, PNG or TIFF picture (an iPhone's RAW file is a TIFF) or a file of plain words, in which it found none of that. It passes nothing else. Not a video, even one with no position: it has only met made ones, and a video carries the sound of the room. Not a kind of file it does not know, such as another maker's RAW format. Not a file whose details it cannot follow to their end.

**What it does not look for**, so a file it passes can still hold one: a place name in a camera maker's own private notes, anything squeezed or scrambled other than a PNG's text, a place in plain words, and what the picture shows. The whole list is at the top of `place.py`.

How it was tested (`place-test.py`, `results/place/place-test.txt` and `.json`). All of it is a test of a script on files, none of it a measurement of codes, and none of it used a photo from the owner's phone.

- **Made files.** 73 small files of every kind that could end up in the folder: a position in either byte order, a blank position as a Samsung phone writes when it may not know the place, an empty GPS list as a Xiaomi phone writes, two sets of details in one file, files cut short, seventy lists of details in a row, details where none are expected, letters that only look like the start of some, a file made like a Canon RAW file, notes, results, videos, a photo in a folder whose name starts with a dot. `place.py` says what it should of each. The tests were written first and seen to fail: 43 against an empty script, and 13 more when a second read of the script found ways a file could slip past.
- **Files exiftool wrote.** 28 more: a position and place names written by exiftool 13.69 into JPEG, HEIC, PNG, RAW-like TIFF and MOV files, and taken out again. exiftool was also asked about all 101 files as a second opinion. It has one for 97, and wherever `place.py` should say that a file does or does not say where, the two agree. Of the 16 files `place.py` must refuse to pass, exiftool has an opinion on 13 and would pass 12.
- **Other people's files.** The 1,153 pictures that Pillow, pillow-heif and piexif keep for their own tests. exiftool finds a place in 11 of them, among them photos from an iPhone XS, an iPhone 13 Pro, an Apple Vision Pro, a Samsung, a Xiaomi and a Google Pixel 6. `place.py` finds all 11, and none that exiftool does not. It passes 716 of the files and does not pass 426, nearly all of them kinds it does not know.
- **A wider net.** exiftool was then asked for everything it can name in each file, and every name that sounds like a place, in a file `place.py` passes, was looked at. There are four. Two are the city a camera's clock is set to, in the private notes of five Casio photos and one Canon: `place.py` does not look there, as it says. Two are not places (where a Sony focused, and whether a Panasonic's clock was on travel time). In the five files from Apple's cameras every such name is in the GPS list, and exiftool's list of what an iPhone keeps in its private notes has no place in it.
- **Cut short.** The photos with a position, cut at every byte for 6,000 bytes from where the details that hold it begin: 44,098 files from 9 photos. None was passed once the start of those details was in the file.
- **Run as a person would**, with Python 3.9.25, the version a Mac's Xcode tools have: the command fails on the folder, names all 66 files that should stop it, does not print the place, and passes once they are taken away. It has not been run on a Mac.
- **What the checker writes.** Once, by hand: a pretend photo of the test picture with the made-up place in its details went through `check.py`. Its result says in capitals that the photo says where it was taken. The three files it wrote pass `place.py`, and the place's digits are nowhere in them.

Two things the test found that matter when a photo does have a place in it:

- **A position cannot always be taken out afterwards.** `exiftool '-gps*='` took it out of 7 of the 9 photos it could write, leaving the picture the same pixel for pixel in each of the 8 that could be compared. The iPhone XS photo holds its details twice, and exiftool reaches only the first set, so the position stayed in the file. `place.py` still refuses that file, and so does exiftool when asked again. Turning Location Services off for the Camera before taking the photos is the only dependable way.
- **`place.py` is the stricter of the two.** After the recipe it still would not pass the Xiaomi photo, in which a second, cut-off set of details promises a GPS list that is not there. exiftool finds nothing in it. A file that `place.py` cannot follow does not go in.

Not tested: a photo from the owner's own iPhone, a real RAW file from an iPhone, and a real Live Photo video. The first time a real photo with a place meets `place.py` should be on purpose (`../photos/README.md` says how), because the test photos themselves should have no place to find. And nothing makes anyone run it: it is a command, not a lock on the repository.

For each photo the checker:

1. finds the four corner marks;
2. works out where every cell landed in the photo, to a fraction of a camera pixel, by sliding the cells it knows over the photo in small windows. A lens bends straight lines and puts red and blue in slightly different places from green, so the corners alone are not enough;
3. learns, from the cells it knows, how this screen and this camera turn a cell's colour into camera pixels;
4. reads cells it was **not** told about, and measures how much of what they showed can be told apart.

It writes three files for each photo: `.check.txt` (below), `.check.json` (every number), and `.check.png`, which shows the photo straightened to one pixel a cell, then what was shown, then how far off each reading was (green: right; red: off by a sixteenth of full brightness or more).

This is the `.check.txt` for a pretend photo (`results/v2/selftest-raw.check.txt`):

```
raw.dng: 4032 x 3024, raw photo
Picture: 375 x 375 cells. The page drew each cell as 1 x 1 screen pixel, on a screen that said it was 2560 x 1440 at 1 screen pixel to a page pixel.
In the photo: 5.49 camera pixels to a cell (5.25 to 5.97 across the picture). The picture fills 53% of the photo's width and 71% of its height.
Sharpness: blur of 1.5 to 1.8 camera pixels (0.28 to 0.32 of a cell); in the simulation's terms, blur 1.3 to 1.5. One-cell stripes keep 89% (across) and 80% (down) of their contrast.
Brightness: white is at 58% of the most the photo can hold; nothing is blown out. Black is 3.1% of white. Tones: power 1.00.
Flicker bands: none found.
Bits a cell carried, for a reader that learnt from half the cells and for one that knew 6% of them, and the KB a picture of such cells would hold at three sizes (first reader):
                                   half    few   most      375 x 375   375 x 500   375 x 667 page pixels
  8 colours                        3.00   3.00    3.0          41 KB       55 KB       73 KB
  64 colours                       6.00   6.00    6.0          82 KB      110 KB      147 KB
  64 colours, dark-weighted        6.00   6.00    6.0          82 KB      110 KB      147 KB
  64 colours, as dense codes       6.00   6.00    6.0          82 KB      110 KB      147 KB
  512 colours                      8.99   8.98    9.0         124 KB      165 KB      220 KB
  512 colours, dark-weighted       8.96   8.95    9.0         123 KB      164 KB      219 KB
  512 colours, as dense codes      8.60   8.52    9.0         118 KB      158 KB      210 KB
  4,096 colours                   11.24  11.16   12.0         155 KB      206 KB      275 KB
  4,096 colours, dark-weighted    11.39  11.27   12.0         157 KB      209 KB      278 KB
  4,096 colours, as dense codes   10.81  10.71   12.0         149 KB      198 KB      264 KB
Across the picture: a typical part was read to within 1.3% of the range from black to white, the best parts 1.2%, the worst 1.4%. Every kind of cell is spread over the whole picture.
Best: 4,096 colours, dark-weighted, 11.39 bits a cell; knowing few cells, 4,096 colours, dark-weighted, 11.27. 100 KB needs 7.27 at 375 x 375, 5.46 at 375 x 500, 4.09 at 375 x 667.
```

Reading it:

- **Camera pixels to a cell** is the number that matters most in every simulation. In the model, 512 colours stop paying somewhere between 3.4 and 2.9.
- **Blown out** means part of the picture hit the most the photo can hold, so its brightest levels can't be told apart. Take it again darker.
- **Flicker bands** are stripes across the photo from the screen's light pulsing while the camera reads its sensor a row at a time. The checker measures them and takes them out.
- **The table** has one row for each kind of cell. `most` is what that many colours could carry if every cell were read perfectly. The KB columns are for a picture of that many page pixels made of such cells, whatever size of cell was photographed. With cells two page pixels wide a picture 375 wide has a quarter as many cells, and with cells three wide a ninth, so the same bits a cell give a quarter or a ninth of the KB. The corner marks say which size it was.
- **Across the picture** says how evenly the photo was read, from blocks of 32 cells: how far off a reading typically was in the middling parts, the best and the worst. A lens is softer and darker towards its corners, and a big difference here means the photo was held back by its worst parts.
- **100 KB needs** 7.27 bits a cell in a square with cells one page pixel wide, and less in a taller picture. With cells two page pixels wide it would need 29, which no cell here can carry: the most is 12.

If a corner mark can't be read, three are enough. With fewer, give the picture's corners by hand: `--corners "x,y x,y x,y x,y" --size 375x375`, in the order top left, top right, bottom right, bottom left, and add `--page 2` or `--page 3` if the cells were that many page pixels wide (`--size 250x250 --page 3` for the picture with the biggest cells).

If part of the picture is outside the photo, the answer comes from the cells that are well inside, and the checker says what share that is. It needs the strip of plain patches to be all in.

The checker can be given a whole folder (`photos/*`). It leaves alone anything that is not a photo.

## The two readers

The checker reads each photo twice, as two readers, and never tests either on a cell it was told.

- **half** is told half of the cells. With that many to learn from it gets close to the most any reader could get from the photo. In the self-test it matches the direct simulation.

Both learn one rule for the whole picture from every cell they were told, of every kind, and then the levels of each kind from the cells of that kind.
- **few** is told 6% of the cells, spread about, which is roughly what a real code could afford to spend on cells the reader already knows. This is closer to what a reader would get on its first look at a code.

A real code would land between the two: it could know few cells at first and then learn from the cells it has just read.

## What the numbers mean

**Bits a cell** is how much the readings narrow down which level each cell showed, added up over red, green and blue. From the cells it knows, the reader learns the average reading for each level and how much readings vary. Then, for each test cell, it asks how likely the true level is given the reading. That is a floor on what an error-correcting code built on this reader could carry, not a guess at it.

**KB** uses the same two assumptions as `../sim/`: 8% of a picture's cells go on the frame, the marks and known cells, and a practical error-correcting code keeps 85% of what is there. So KB = cells × 0.92 × bits × 0.85 ÷ 8,000. Neither number has been tested. The test picture itself spends more than 8% on marks and patches, because it is a test picture.

**What it is not.** No code of this kind exists, nor a reader in the app. The answer is what a well-made reader could get from this one photo. And the readers here are simple: one straight-line rule for the whole picture, a small local correction, and a brightness map. A low answer means these readers could not, not that no reader could. The photos are kept so that better readers can be tried on them later.

## How the checker was tested

Simulation only. `selftest.py` makes eighteen pretend photos with `pretend.py`, where everything is known, runs `check.py` on each as if it were real, and compares. The whole report is `results/v2/selftest.txt`. A run takes eleven to thirteen minutes on four cores.

```bash
python3 research/chart/selftest.py
```

`pretend.py` is the screen and camera of `../sim/sim.py` with a real photo's geometry added: the picture seen at a slight angle, a lens that bends lines, puts colours in slightly different places and darkens the corners, flicker bands, a 12-bit sensor, and either a RAW file or a photo that has been through sharpening, a tone curve and lossy saving.

Bits a cell for 4,096 dark-weighted colours, where the differences show most:

| Pretend photo | `check.py`, half | `check.py`, few | Direct simulation |
|---|---|---|---|
| RAW, 8 camera pixels to a cell, so close that a corner of the picture is cut off | 11.82 | 11.75 | 11.71 |
| RAW, 7 | 11.51 | 11.44 | 11.56 |
| RAW, 5.5 | 11.39 | 11.27 | 11.39 |
| RAW, tall picture, phone turned on its side, 4.4 | 10.45 | 10.29 | 10.51 |
| RAW, 3.4 | 8.30 | 7.64 | 8.42 |
| RAW, 2.9 | 6.30 | 5.83 | 6.34 |
| RAW, 750 cells across, 2.75 | 5.53 | 5.13 | 5.61 |
| RAW, out of focus (blur 3) | 7.77 | 7.02 | 7.88 |
| RAW, flicker bands of 5% | 11.36 | 11.14 | 11.39 (no bands) |
| RAW, cells 2 page pixels wide, 7 | 11.56 | 11.37 | |
| RAW, 250 cells 3 page pixels wide, 10 | 11.87 | 11.72 | |
| Ordinary photo, JPEG, sharpened, extra contrast, 5.5 | 10.23 | 9.91 | |
| Ordinary photo, HEIC, the same | 10.69 | 10.33 | |

Across the nine kinds of cell with more than 8 colours and all nine photos that have a direct simulation, the furthest apart they came is 0.17 bits a cell (4,096 colours in the out-of-focus photo: 7.60 against 7.77). The pretend photos have dark corners and are taken at a slight angle, and the direct simulation has neither, so part of that is the photo and not the checker.

It also checks that the checker:

- finds the size of the cells within 0.4%, the colour mixing within 0.005, where the screen's red and blue lights sit, and the strength of flicker bands;
- gives a range for the lens blur that holds the true figure (at widest 1.21 to 1.54 camera pixels for a true 1.5);
- gives the KB for a picture 375 page pixels wide whatever the cells: 304 KB at 5.53 bits a cell with 750 cells across, 40 KB at 11.56 with cells two page pixels wide, 18 KB at 11.87 with cells three wide;
- says so when white is blown out;
- gives the same answer with only three corner marks, and with corners given by hand 12 pixels out;
- reads the part that is in the photo when the picture runs off its edge;
- refuses a photo of something else and a file that is not a photo, and leaves a result file that says why;
- notices a file that says where it was taken, in JPEG, HEIC and RAW (through `place.py`, which has a fuller test of its own, above).

Outside the self-test, version 1 read a pretend 48-megapixel RAW file (`pretend.py big.dng --sensor 8064 6048 --m 8`) and a 24-megapixel HEIC (`pretend.py big.heic --sensor 5712 4284 --m 5.6 --contrast 0.8`), each in about a minute and a half and 1.5 GB of memory. Version 2 read a 48-megapixel RAW file of the picture with the biggest cells at 20 camera pixels to a cell (`pretend.py huge.dng --cells 250 --sub 6 --page 3 --m 20 --sensor 8064 6048`): 12.00 of 12 bits a cell, in under a minute. With corners given by hand and `--page 2`, it gave the same answer as from the marks (11.85 bits a cell both ways; the reader told few cells 11.67 against 11.69).

### Wrong turns, kept

- **The match that leaned.** The first way of finding cells scored each try by how alike the photo and the known cells were, whatever their contrast. Its best try sat 0.06 to 0.09 of a cell to one side, towards the neighbouring colour's lights, because camera colours mix. Choosing the place by how the two vary together, and using the other score only to judge whether to believe a match, fixed it: red and blue now land at −0.33 and +0.32 of a cell from green, where the pretend screen has them at a third.
- **Half a pixel.** Averaging over an even number of camera pixels moves everything half a pixel, which was 0.09 of a cell. The averages now have odd sizes, or are put back.
- **The brightness map.** Fitted separately to the noise and to the plain areas, it found half of the darkening towards the corners: 6% where there was 12%. Fitting both together fixed it.
- **The white level.** The RAW library quietly lowers "white" to the brightest thing in the photo. Turned off.
- **Bands that weren't.** A slow drift in brightness was reported as 0.6% flicker bands. Bands are now measured against the slow drift.
- **Looking too near.** The checker first looked 1⅓ cells each way, and read soft pretend photos 0.15 to 0.3 bits a cell lower than the direct simulation, which looked 1½. Looking further helps both: `../sim/reach.py` shows that 2 cells each way reads 0.17 to 0.31 bits a cell more than 1½ in a soft photo. The checker's first reader now looks 2 cells each way and is compared with a direct simulation that does the same. The reader told few cells looks 1⅔, having fewer to learn from. The earlier simulations that looked 1½ cells (E6 to E8 in `../log.md`) are a little low for soft photos.
- **Cells that were not there.** When a corner of the picture was outside the photo, the checker scored the missing cells as if they were there, and a bigger picture read worse than a smaller one (`results/v1/rescale-first-run.txt`). Cells that are not well inside the photo are now left out, and the checker says how much of the picture it used.
- **Tiles too big for ten kinds.** The first version 2 kept version 1's tiles of 32 cells. With ten kinds instead of seven, each kind had only 13 tiles, and the self-test failed: 4,096 dark-weighted colours in the out-of-focus photo read 7.65 bits a cell against 7.88 in the direct simulation, and 0.12 lower than version 1 had read the same pretend photo, while the other kinds had hardly moved (`results/v2-tiles-of-32/selftest.txt`). Three guesses were tested on that photo. Learning the rule without the three new kinds changed nothing (7.64). Learning each kind's levels from fewer cells changed nothing (7.64 with two fifths of them). Taking the dark corners and the tilt out of the photo did: 7.76. So it was where that kind's 13 tiles happened to sit. Tiles are now 16 cells, each kind has 45 or more, and the same photo reads 7.77. A real photo is far less even than a pretend one, so this mattered more than the tenth of a bit suggests.

## A Mac that re-scales (simulated, with a guess)

A 13-inch MacBook Air has 2,560 real pixels across. At its usual setting it draws the page as if it had 2,940 and shrinks the result, so a cell the page drew as 2 × 2 pixels lands on 1.74 real ones, blended with its neighbours.

`pretend.py --rescale 0.8707` models that with the plainest guess at the blend, and `rescale.py` photographs both settings from the same place (`results/v2/rescale.txt`; version 1 of the picture gave the same within 0.07 bits a cell for the first reader and 0.11 for the second, `results/v1/rescale.txt`). The first pair is about what a 12-megapixel photo gets from as close as a phone focuses. The second is the same again as if the camera had twice the pixels each way with the same blur and noise in each, which no real camera quite has.

| Camera | Display setting | Camera pixels to a cell | Best bits a cell | KB at 375 × 375 | Told 6% of cells: bits | KB |
|---|---|---|---|---|---|---|
| 12 megapixels, close up | Usual (1470 × 956), re-scaled | 4.0 | 6.99 | 96 | 6.54 | 90 |
| | Exact (1280 × 832) | 4.6 | 10.41 | 143 | 9.94 | 137 |
| Twice the pixels each way | Usual, re-scaled | 8.0 | 9.66 | 133 | 9.34 | 128 |
| | Exact | 9.2 | 11.93 | 164 | 11.91 | 164 |

In the model that is a big loss. With 4 camera pixels to a cell the usual setting carries a third less than the exact one, and lands just under the 7.27 bits a square 100 KB code needs. With twice the camera pixels it carries a fifth less. Two cautions. Two web searches found nothing that says how a Mac blends pixels when it scales (`../prior-art.md`), so the model may be too hard or too kind. And the readers know nothing about re-scaling: the blend repeats every few cells in a pattern a reader could learn, and these readers treat it as noise. Photographing rows 1 and 3 of `../photos/README.md` settles the first. A reader that learns the pattern is the thing to try if the real loss is like the model's.

## What the model expects of the first photos (simulated, written before any photo)

`expect.py` makes a pretend photo of each of the first three rows of `../photos/README.md`, as an ordinary photo and as RAW, at the few distances a phone is likely to be held, and reads each with `check.py` (`results/v2/expect.txt`). It is there so that the real photos are held against figures that were not chosen afterwards. The whole table is in E18 of `../log.md`. In short, for an ordinary photo at 1× and a picture 375 × 375 page pixels:

| Row | Picture | Camera pixels to a cell | Best bits a cell | KB | The dense codes' 9-bit cell |
|---|---|---|---|---|---|
| 1 | Usual setting, cells 1 page pixel wide | 3.0 to 4.0 | 4.87 to 6.75 | 67 to 93 | 4.79 to 6.50 |
| 2 | Usual setting, cells 3 page pixels wide | 10 | 11.88 | 18 | 8.71 |
| 2 | Usual setting, cells 2 page pixels wide | 6.75 | 10.78 | 37 | 8.29 |
| 3 | Exact setting, cells 1 page pixel wide | 3.5 to 4.5 | 7.70 to 9.52 | 106 to 131 | 6.85 to 7.72 |

Row 2 is where the model can be held against a real phone, and the phone has already done much worse than this. A real iPhone opened a dense code of 9-bit cells 3 page pixels wide only at the third press, with half the code spare, and did not open one with cells 2 wide (E17). The model says both would open easily. On that day the app's reader shrank its picture to 2,400 pixels on the longer side before reading it. The same pretend photos shrunk the same way still read 8.71 and 8.29, so in the model that is not the reason.

## The dense reader on pretend photos (simulated)

`dense-photo.py` makes the four dense codes the phone was shown, photographs them with `pretend.py` and reads them with the decoder in `tools/dense.js`, which the app's reader follows step for step (`results/dense-photo/dense-photo.txt`, E19 in `../log.md`). At the sharpness every other pretend photo here has, it reads all four in all 24 photos. So the reader is not what failed, and the real stills were worse than the pretend ones.

With more blur in the pretend lens the phone's pattern appears, one code at its edge and the other not opening, at about 3.5 camera pixels where the model has assumed 1.5. The same table says what that would mean for a picture 375 × 375 page pixels (KB with the best kind of cell, reader told half the cells / told 6%):

| Lens blur, camera pixels | Cells 1 page pixel wide | Cells 2 wide | Cells 3 wide |
|---|---|---|---|
| 1.5 | 84 / 77 | 37 / 36 | 18 / 18 |
| 2.5 | 39 / 34 | 34 / 32 | 18 / 18 |
| 3.5 | 17 / 13 | 26 / 23 | 17 / 16 |
| 4.5 | corner marks not found | 16 / 13 | 15 / 13 |
| 6.0 | corner marks not found | 8 / 6 | 10 / 8 |

So the sharpness of the real photo decides both how much a picture holds and which size of cell is best. The "Sharpness" line of the checker's report gives that blur for any real photo, in the same units.

It also says something about the reader. It opened codes that asked for up to 0.65 of what the checker measured in the cells and failed above that, where every KB figure in this folder assumes a code keeps 0.85. Most of that loss comes before error correction.

## Not known yet

- Anything about a real screen and a real iPhone. Every number above is from a model.
- Why a real iPhone only just read dense codes that the model says are easy. In the model it is not the reader (E19 in `../log.md`), which leaves the real photo: how sharp it is, and how big the still is that the app is given.
- Whether Safari draws the picture exactly. The grey squares on the page are the check.
- What an iPhone's own processing does to cells one pixel wide. The model's ordinary photo is sharpened and given a tone curve. A real iPhone also merges several exposures and brightens and darkens different parts of the picture differently.
- Whether the patterns that appear when a camera's grid of pixels meets a screen's grid matter. In the model, blur removes them.
- Whether the checker opens every RAW file. Files saved with JPEG XL compression may not open.
- The two assumptions behind every KB figure.
