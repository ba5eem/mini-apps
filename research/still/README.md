# Still codes: a picture 375 wide, read back from the photo file

A still code is a square of 375 × 375 coloured cells, one page pixel each. A script makes it from bytes, and another gets the bytes back from a photo, given the photo file and nothing else.

**Everything here is simulated.** The photos are pretend ones, made by `../chart/pretend.py`. No real phone has photographed one of these codes, the reader is a Python script that takes about a minute and has never run on a phone, and nothing on the site or in the app uses it.

## What came back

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
| `show.html` | A page that shows the codes, to photograph from a real screen. One file, nothing to load. Built by `page.py` from `show.src.html`. |
| `page-test.js` | Checks that a browser draws every screen pixel of every code right |
| `shoot.py` | Draws a code and takes a pretend photo of it |
| `trials.py`, `run-climb.sh`, `final.jobs`, `extra.jobs`, `close.jobs` | Many pretend photos, and the biggest code read from each kind. The other `.jobs` files are earlier lists. |
| `results/` | Every photo tried, one line each, with what the reader said. Runs that were stopped are kept and say so in their names. |
| `tries/` | Experiments on parts of the reader, and what they printed. As they were left. |
| `check/` | A separate check of all this, with harder pretend photos (E33), and the same for 2× photos (E36) |

The Python packages are those in `../chart/requirements.txt`.

## The code

- Two rings of black cells round the outside, for the reader to find.
- Every cell inside shows one of 2, 4, 8 or 16 levels of red, of green and of blue, evenly spaced in light.
- One cell in sixteen has a level the reader knows beforehand. Those teach it the camera.
- The bytes and their SHA-256 (32 bytes, not counted in the sizes) go through an error-correcting code and are scattered over the whole picture. The bytes only come out if the SHA-256 matches.
- There are fixed sizes, and the reader works out from the photo which one it is looking at. A real format would also carry the true length of what is inside.

## The reader

The seven steps are at the top of `read.py`. The one that made big codes possible is the fourth. Every cell has to be placed to within a thirtieth of its width, and marks in the corners can't do that. If the reader looks slightly to one side, what it gets wrong goes with how steeply the picture changes at that spot, so the slip can be solved for over the whole picture at once, first with the known cells and then with the reader's own guesses.

The second is `talk.py`, described in E32 and E34. The third is for photos taken close, where several camera pixels lie between the places the reader looks at: it averages over them first (E36).

## Not done

- A real photo. That comes before anything else here.
- Any sort of speed. A phone would need this rewritten.
- Photos at 1× softer than a blur of about 2.5.
- Cells one real screen pixel wide, 750 across in the same 375 page pixels. In a sharp photo they could carry more (E30).
