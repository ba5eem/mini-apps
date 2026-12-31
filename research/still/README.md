# Still codes: a picture 375 wide, read back from the photo file

A still code is a square of 375 × 375 coloured cells, one page pixel each. A script makes it from bytes, and another gets the bytes back from a photo, given the photo file and nothing else.

**Everything here is simulated.** The photos are pretend ones, made by `../chart/pretend.py`. No real phone has photographed one of these codes, the reader is a Python script that takes about a minute and has never run on a phone, and nothing on the site or in the app uses it.

## The best way found so far: a close-up

A code of 375 × 375 cells that holds **100,128 bytes** (size p100), photographed by hand from about 5 cm with the iPhone's 0.5× camera. From that near, every cell is six camera pixels wide, where the main camera at 20 cm gives two or three.

**Read this first (31 December, E80 to E83).** One reader, `whole/`, now joins everything. With our main pretend camera and holds drawn by lot it reads 62 of 84 with one photo and 74 of 84 with up to three. **But real iPhones seem to smooth colour in another way than that camera, and on photos made their way the 100 KB code was read 0 times of 13** (`halfreal/`). So expect a real photo to fail for now. A desk monitor is the likeliest screen, and the size c with 58,035 bytes the likeliest to be read. The counts below are older and hold for the pretend cameras only.

**Take three photos of it, not one.** In December 2026 the softness of colour in real iPhone photos of screens was measured (`realcolour/`, E73). Our pretend camera had been too kind, so the count was done again with colour as soft as the middle of the real photos, and as soft as the softest tenth of them (`recount/`, E74, E75):

| Screen | One ordinary photo, middle | One, softest tenth | Three ordinary photos, both |
|---|---|---|---|
| A Mac at its exact display setting | 3 of 3 | 2 of 2 | 1 of 1 |
| A tablet | 3 of 3 | 2 of 2 | 1 of 1 |
| A Mac at its usual display setting | 0 of 3 | 0 of 2 | 6 of 6 |
| Another phone's screen | 0 of 3 | 0 of 2 | 5 of 6 |

The older counts said more: 14 of 14 with one photo (E46), 8 of 8 by a second camera (E51). They are kept, and they hold for a camera with colour sharper than most real ones. What else stops it: a softer lens, a blown-out middle (E51), a dim screen.

To try it for real:

1. Open `show.html` on another screen and press the blue button. The page says how to take the photo.
2. `python3 whole/read.py photo1.heic photo2.heic photo3.heic out.bin`, with all the photos you took of it. It is the one reader for close-ups, for a desk monitor and for photos from 20 cm, ordinary or raw. It joins the finding of `anylens/` (E77), the speed of `quick/` (E78) and the better weights and code of `joint/` (E79, E80). Only a flickering backlight and some older TVs need `desk/mended/read.py` in its place.
3. If it isn't read: `python3 explain/explain.py photo.heic --failed` says what it saw. Keep the photo either way.

A phone needs the camera that focuses up close: 13 Pro, 14 Pro, 15 Pro, any 16 but the 16e, 17, 17 Pro or 18 Pro (E44).

## The second way: a desk monitor and the ordinary camera

The same code, p100, on a desk monitor of 1920 × 1080 that is 24 or 27 inches, photographed with the 1× camera that every iPhone has, from 15 to 20 cm. A monitor's pixels are 0.28 to 0.31 mm where a laptop's are 0.2, so that camera sees each cell with 3.6 to 6 of its own pixels. In simulation it came back from 29 of 29 photos with every likely flaw in them, and from 40 of 40 made by a checker with the second pretend camera (E64, E65). With colour as soft as in real photos one photo from 15 cm was read 5 times of 6, and 4 of 6 at the softest tenth (E74, E75). From 15 cm it has more to spare than the close-up. From 20 cm at 24 inches it has less, and a slightly soft lens stops it: take three photos, or use a 27-inch monitor.

It did not work from an older TV of 1920 × 1080, from a laptop set to 125%, or with a backlight that flickers strongly. `desk/README.md` has the counts, what breaks it, and a reader with two mends for TVs and flicker (`desk/mended/read.py`). `show.html` says how to take the photo.

## What came back from 20 cm, with the first reader

The biggest size read from all three of three pretend photos, each by itself, with the reader told nothing. "Blur" is how soft the photo is, in camera pixels: 1 is a very sharp photo, 3.5 is what one real phone's trouble with dense codes looked like (E19 in `../log.md`).

| Ordinary photo (HEIC) of | Taken at | Blur 1.0 | 1.5 | 2.0 | 2.5 | 3.5 | 5.0 |
|---|---|---|---|---|---|---|---|
| A Mac at its exact display setting | 1× | 131,265 | 110,296 | 77,391 | 38,679 | none | |
| | 2× | | | 131,265 | 117,070 | 92,876 | 38,679 |
| A Mac at its usual display setting | 1× | 85,133 | 77,391 | 38,679 | 24,162 | | |
| | 2× | | 101,586 | 92,876 | 77,391 | 58,035 | |
| A tablet | 1× | 110,296 | 92,876 | | | | |
| Another phone's screen | 1× | 101,586 | 67,713 | | | | |
| | 2× | | | 110,296 | | 38,679 | |

An empty box was not tried. Raw photos at 1× do about as well or one size better: 101,586 at the usual setting at blur 1.0. `python3 trials.py table v5 phone tablet close1` prints everything, with the next size up and how it did. 131,265 is the biggest size there is, so where it was read a bigger one might be too.

**This table is for a kinder camera than a real one** (E37, E38). Its photos were saved more finely than an iPhone saves them, and its blur is a Gaussian where a lens out of focus makes a disc. With both put right, one photo each, the exact setting gave 110,296 at a blur of 1.0 and 85,133 at 1.5. Real iPhone photos of screens, in good focus, sit between the columns 1.0 and 1.5 (measured on photos others have published, E38), and none looked like 3.5.

"2×" is the camera's 2× button from the same place: twice as many camera pixels to a cell, each with twice the noise. It is exactly twice as soft too if the blur comes from the lens, the focus or the hand (computed), and then 2× gains little. Real photos did not settle it (E39).

Three photos of the same code, read together: 101,586 at the usual setting and blur 1.0, which one photo doesn't manage (three of three tries; two tries with earlier versions of the reader failed). At 2× and blur 3.5, 110,296 (one try). See E34 and E36.

Three things decide the size: how sharp the photo is, how many camera pixels see each cell, and whether the screen draws the page exactly. A Mac at its usual setting does not: it draws the page big and shrinks it to fit. How many camera pixels see a cell comes down to how near the phone can focus (E39).

## What is here

| File | What it is |
|---|---|
| `cellcode.py` | Bytes to picture. `python3 cellcode.py list` lists the sizes. |
| `read.py` | Photo to bytes. `python3 read.py photo.heic out.bin` |
| `talk.py` | The last part of the reader: judges each cell with its neighbours in view, in rounds with the error-correcting code |
| `nearer/` | The close-up camera: its pretend version, the reader for it, and the counts (E44, E46) |
| `show.html` | A page that shows the codes, to photograph from a real screen. One file, nothing to load. Built by `page.py` from `show.src.html`. |
| `page-test.js` | Checks that a browser draws every screen pixel of every code right |
| `shoot.py` | Draws a code and takes a pretend photo of it |
| `trials.py`, `run-climb.sh`, `final.jobs`, `extra.jobs`, `close.jobs` | Many pretend photos, and the biggest code read from each kind. The other `.jobs` files are earlier lists. |
| `results/` | Every photo tried, one line each, with what the reader said. Runs that were stopped are kept and say so in their names. |
| `tries/` | Experiments on parts of the reader, and what they printed. As they were left. |
| `check/` | A separate check of all this, with harder pretend photos (E33), and the same for 2× photos (E36) |
| `finer/` | Four times as many cells on the same 375 page pixels (E45) |
| `quick/` | The same reader, 4 to 8 times faster and with about half the memory, and what that says about an iPhone (E78), and an attack on it |
| `anylens/` | The reader before that, near and far: `trust/` and a better way of finding the code, whatever smooth bend the lens has (E77), and an attack on it |
| `trust/` | The reader it is built on: it learns place by place how far to trust its guesses (E66 to E68, E72) |
| `crooked/` | The close-up reader before it: also for photos that the phone has not straightened evenly (E57) |
| `explain/` | Says in words what went wrong with a photo of the page, when it can't be read (E56, E58) |
| `worst/` | Every flaw at once, with one, three and six photos, and raw ones (E59), and counts written down before they were run (E61, E63) |
| `reader/` | One reader for both codes, near and far, that also stands a bend (E60), and an attack on it (E62) |
| `desk/` | A desk monitor or a TV with the ordinary 1× camera (E64), and an attack on that (E65) |
| `zoom/` | The 2× button from 20 cm (E70), and an attack on that (E71) |
| `realcolour/` | How soft colour is in real iPhone photos of screens, measured on photos others have published (E73) |
| `recount/` | The close-up and the monitor counted again with colour as soft as that (E74, E75) |
| `raw/` | Raw photos, as an app can take them, and an attack on that (E76). In simulation one is enough where ordinary ones take three. Whether a phone hands out a raw photo from 5 cm at all, nobody has shown |
| `shared/` | Noise that neighbouring pixels share, and a reader with more patience: neither helps (E75) |
| `joint/` | The two of the next line put together: 16 of 17 fresh holds read where the older way read 5, and 10 of 16 for 3 in an attack on it (E79). One ordinary photo is often enough now, but not in every light and not with both pretend cameras |
| `stronger/`, `weights/` | A stronger error-correcting code of the same size, z100, and a reader that learns better how the photo makes a cell (E79) |
| `whole/` | **The reader to use**: everything in one (E80), and a big count with every hold drawn by lot (E81, unfinished) |
| `halfreal/` | **What real iPhones do to a photo**, measured, our code put through that, and an unfinished mend (E82, E83) |
| `shape/` | Two ideas for photos with soft colour, worked out and put away (E69) |
| `rough/` | Troubles of real photos that the other pretend cameras leave out (E47), and the count at the time an iPhone picks by itself (E50, E53) |
| `other-camera/` | A second pretend close-up camera, written without looking at the first, to see whether the reader depends on it (E51) |
| `real/`, `real2x/`, `realnoise/` | How soft and how noisy real iPhone photos are, measured on photos others have published (E37 to E39) |
| `realcam/` | The size table again, with cameras set by those photos (E43) |
| `focus/`, `coding/`, `joined/`, `mac/`, `final/` | Better readers and codes, each built on the one before (E40, E41, E49, E52) |
| `check2/`, `check3/` | Two more separate checks (E37, E42) |

The Python packages are those in `../chart/requirements.txt`.

## The code

- Two rings of black cells round the outside, for the reader to find.
- Every cell inside shows one of 2, 4, 8 or 16 levels of red, of green and of blue, evenly spaced in light.
- One cell in sixteen (one in 32 in the bigger sizes, p100 and k100 among them) has a level the reader knows beforehand. Those teach it the camera.
- The bytes and their SHA-256 (32 bytes, not counted in the sizes) go through an error-correcting code and are scattered over the whole picture. The bytes only come out if the SHA-256 matches.
- There are fixed sizes, and the reader works out from the photo which one it is looking at. A real format would also carry the true length of what is inside.

## The reader

The seven steps are at the top of `read.py`. The one that made big codes possible is the fourth. Every cell has to be placed to within a thirtieth of its width, and marks in the corners can't do that. If the reader looks slightly to one side, what it gets wrong goes with how steeply the picture changes at that spot, so the slip can be solved for over the whole picture at once, first with the known cells and then with the reader's own guesses.

The second is `talk.py`, described in E32 and E34. The third is for photos taken close, where several camera pixels lie between the places the reader looks at: it averages over them first (E36).

## Not done

- A real photo. That comes before anything else here.
- Any sort of speed. A phone would need this rewritten.
- Photos at 1× softer than a blur of about 2.5.
- A real size for the format: the code should carry the true length of what is inside, and the app should set the camera itself (a longer time open, E46).
