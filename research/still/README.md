# Still codes: a picture 375 wide, read back from the photo file

A still code is a square of 375 × 375 coloured cells, one page pixel each. A script makes it from bytes, and another gets the bytes back from a photo, given the photo file and nothing else.

**Everything here is simulated.** The photos are pretend ones, made by `../chart/pretend.py`. No real phone has photographed one of these codes, the reader is a Python script that takes about a minute and has never run on a phone, and nothing on the site or in the app uses it.

## What came back

<!-- TABLE -->

The two things that decide the size are how sharp the photo is and whether the Mac draws the page at its exact display setting (1280 × 832 on a 13-inch Air, for example) or at its usual one, which shrinks the page to fit. How sharp a real photo is, nobody has measured. What one phone did with dense codes looked like a blur of 3.5 (E19 in `../log.md`), and that is worse than any row here. The specifications of an iPhone in good focus suggest 0.5 to 1.3.

## What is here

| File | What it is |
|---|---|
| `cellcode.py` | Bytes to picture. `python3 cellcode.py list` lists the sizes. |
| `read.py` | Photo to bytes. `python3 read.py photo.heic out.bin` |
| `talk.py` | The last part of the reader: judges each cell with its neighbours in view, in rounds with the error-correcting code |
| `show.html` | A page that shows the codes, to photograph from a real screen. One file, nothing to load. Built by `page.py` from `show.src.html`. |
| `page-test.js` | Checks that a browser draws every screen pixel of every code right |
| `shoot.py` | Draws a code and takes a pretend photo of it |
| `trials.py`, `run-climb.sh`, `climb2.jobs` | Many pretend photos, and the biggest code read from each kind |
| `results/` | Every photo tried, one line each, with what the reader said. Runs that were stopped are kept and say so in their names. |
| `tries/` | Experiments on parts of the reader, and what they printed. As they were left. |
| `check/` | A separate check of all this, with harder pretend photos |

The Python packages are those in `../chart/requirements.txt`.

## The code

- Two rings of black cells round the outside, for the reader to find.
- Every cell inside shows one of 2, 4, 8 or 16 levels of red, of green and of blue, evenly spaced in light.
- One cell in sixteen has a level the reader knows beforehand. Those teach it the camera.
- The bytes and their SHA-256 (32 bytes, not counted in the sizes) go through an error-correcting code and are scattered over the whole picture. The bytes only come out if the SHA-256 matches.
- There are fixed sizes, and the reader works out from the photo which one it is looking at. A real format would also carry the true length of what is inside.

## The reader

The seven steps are at the top of `read.py`. The one that made big codes possible is the fourth. Every cell has to be placed to within a thirtieth of its width, and marks in the corners can't do that. If the reader looks slightly to one side, what it gets wrong goes with how steeply the picture changes at that spot, so the slip can be solved for over the whole picture at once, first with the known cells and then with the reader's own guesses.

The second is `talk.py`, described in E32.

## Not done

- A real photo. That comes before anything else here.
- Any sort of speed. A phone would need this rewritten.
- Photos softer than a blur of about 2.5.
- Cells one real screen pixel wide, 750 across in the same 375 page pixels. In a sharp photo they could carry more (E30).
