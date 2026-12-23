# One reader for near and far photos

A still code is a square of 375 x 375 coloured cells, one page pixel each. This folder reads 100,146 bytes back from a photo of it, given the photo file and nothing else.

**Everything here is simulated.** The photos are pretend ones, with settings taken from real iPhone photos where there were any. No real phone has photographed one of these codes, and nothing on the site or in the app uses this.

How many fresh photos were read: [results/table.md](results/table.md).

## Which code to use

**`k100`: 100,146 bytes, 4 levels of red, 16 of green, 4 of blue, one cell in 32 known beforehand, a chained error-correcting code.** It is the smallest size over 100,000 bytes, so every bit that is left over is margin. A camera sees green best, and an ordinary photo is saved with less detail in its colours. Where red and blue are softer than green, this holds 6 to 7% more than 8 levels of each (`c100`), and where they are not, 2% less. It serves near and far photos alike. `p100` (8 levels each, not chained) is what the first count of close-ups used, in `../nearer/`.

## How to run it

```bash
python3 read.py photo.heic out.bin              # .heic .jpg .png, or a raw .dng
python3 read.py 1.heic 2.heic 3.heic out.bin    # several photos of the same code, read together
python3 frame.py photo.heic                     # is the whole code in the photo? if not, where is it cut off?
python3 cellcode.py k100 code.png file          # draw a code

./count.sh & ./count.sh &                       # the count, two trials at a time; stop and start it as you like
python3 table.py > results/table.md             # the count as a table (count.sh does this too)
python3 trial.py out.jsonl usual close 1        # one trial
```

It needs numpy, scipy, Pillow, pillow-heif and, for raw files, tifffile or rawpy. With a C compiler it is several times quicker. Without one it does the same in numpy.

## What each part does

| File | What it is |
|---|---|
| `frame.py` | Finds the picture in the photo from any distance, and says when it is cut off by the photo's edge |
| `read.py` | The reader. Opens the photo, evens out the light, tells which code it is and how it lies, makes the first guesses, and puts several photos together |
| `pixels.py`, `pixels.c` | Goes back to every single camera pixel of all photos, and judges every cell with all the others in view |
| `glass.py` | A screen that shrinks the page, as a Mac does at its usual setting: works out its real pixels and how they blend the cells |
| `rounds.py` | Goes back and forth between the pixels and the error-correcting code. Finds out whether `glass.py` is needed |
| `cellcode.py` | Bytes to picture, and the sizes there are. The codes themselves are in `../../wave/ldpc.py` and `../coding/chaincode.py` |
| `trial.py`, `count.sh`, `table.py` | A fresh code, fresh photos, a read in a program of its own, a comparison; the list of trials; the table |
| `keep.py`, `carried.py` | For trying changes on a kept photo: what share of the bits the guesses really carry, round by round |
| `same.py` | Checks that `pixels.c` and numpy give the same numbers |

The pretend cameras are elsewhere: `../nearer/close.py` for the close-up camera, `../check2/make.py` with the settings of `../realcam/trial.py` for the main one.

Every photo goes the same way through all of it. Nothing decides whether it was taken from near or far (`results/one-front.txt`). If the first guesses are good enough for the error-correcting code, the pixels are not looked at, and a read takes seconds more than opening and lining up the photo.

## Not tried

- A real photo.
- Photos that mix distances or cameras, or more than three at once.
- Close-ups that are raw, that are three at a time, from more than 6 cm, in poor light or with a short exposure. `../nearer/` has some of these with the reader before this one.
- The main camera with a moving hand, or tipped so far that a corner goes out of focus. Its noise is the same in every trial.
- A Mac that shrinks the page by another amount than 0.8707, or blends in a way that is not on the list in `glass.py`. The pretend Mac draws from the same list.
- A whole read without a C compiler. The parts were compared (`results/same.txt`).
- Running on a phone. This is Python, and takes minutes.
