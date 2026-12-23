# What went wrong with this photo?

`explain.py` looks at one photo of a code on `../show.html` and says in plain words what the phone, the hand and the screen did to it: whether the code is there and whole, how soft and how grainy the photo is in each part, what is blown out, where the bits were lost, and the one thing to change in the next photo. It is meant above all for a photo that `../nearer/read.py` could not read.

**Tested on pretend photos only.** There is no real photo of these codes yet. What was set and what the tool measured is in `results.txt`.

From this folder's parent, `research/still`:

```bash
python3 explain/explain.py photo.heic                       # about a minute a photo
python3 explain/explain.py a.heic b.heic --json out.json    # everything it measured, too
python3 explain/explain.py photo.heic --read                # also runs nearer/read.py: 2 minutes more, or many if it struggles
python3 explain/explain.py photo.heic --corners 890,300,3150,430,3020,2560,900,2560
```

`--corners` is for a code that you can see and the tool can't find. Give its four corners in camera pixels from the photo's top left, going round. About ten pixels off is fine, and they may lie outside the photo.

## How it can tell

The page's bytes are made from seed 1, so the true colour of every cell is known. The tool takes the pictures out of `show.html`, finds where every cell lies in the photo, and in 25 places works out which blur, which mix of colours and which grain turn the true cells into the camera pixels that are there. The steps are at the top of `explain.py`.

It uses the truth to measure, never to claim that a photo can be read. It says "read" only if `nearer/read.py`, which is not told the truth, gave the bytes back (`--read`).

## How to read what it says

- **Bits carried.** Two numbers. The first judges each cell by itself. The second is what it would be if the colours of the cells around it were known. The reader judges cells together, but has to learn the camera from the known cells alone: it came out between the two once (0.83, where the tool said 0.65 to 0.93) and under the first once (0.32, where it said 0.36 to 0.71). p100 needs 0.67.
- **Soft.** How far a point of light spreads, in camera pixels, along the worst direction and across it. If it is longer the same way in every part, that is the hand. If it grows towards the corners, that is the lens.
- **Grain.** What is left over once blur and colour are accounted for, as a share of white. Saving the photo leaves about 0.05 by itself.
- **How sure.** "Sure", "likely", "a guess", or "no" for "can't tell". The limits it goes by are quoted from the log, and all of them come from pretend photos.
- **A pretend photo like this one.** The settings with which `../nearer/close.py` makes a photo with the same flaws, so that trials can be run with a real camera's numbers.

## Before a photo is committed

The tool says whether the file holds a position, never which. `../../chart/place.py` is the check that counts.

## What it can't do

- **Without `--read` the verdict is a forecast.** The two numbers of bits are far apart when a photo is soft, shaken or far, and the reader has come out between them and also a little below. The first number alone is too gloomy: a photo with a smear of 19 camera pixels carried 0.65 by that count, and the reader read it.
- **It has never seen a real photo.** The limits for "too soft", "too dark" and the rest were set with the same pretend photos it was then tested on. Only the ones from `../other-camera/camera.py`, a camera someone else wrote, are a small check from outside. Expect to move the limits after the first real photo.
- **A little shake.** A smear under 3 camera pixels looks like a lens that is softer one way.
- **Where shake becomes too much.** The log only knows shaken photos that were read. The limit here is set above the worst of them and is a guess.
- **A little too bright.** It sees clipping by the brightest cells coming out alike. White that has only just reached the top is not called blown. The share of pixels at the very top of the scale is printed too, but says little by itself: it was 0% in the photo that was blown the most, whose white came out flat a little below the top.
- **Slow bands.** Bands more than about half the photo's height apart are taken for light falling off, and weak ones (under 1.2% from dark to bright) are not reported. One strong case was tried.
- **The phone repainting small colours.** It compares small steps between cells with big ones, and has met only one invented kind of repainting. Nothing in the log says how much of that a code stands, so the verdict is never more than "a guess".
- **Two causes at once.** It names the one furthest past its limit and mentions the next when it is close behind.
- **Codes other than p100.** One photo of k100 was tried and came out right. The finer codes, with 750 cells a side, have not been tried, and no bits are counted for them. `--read` knows p100 alone.
- **Finding a code whose frame can't be seen.** It looks for sizes from 2.2 to 12 camera pixels to a cell, turned by up to 15 degrees from upright, sideways or upside down, and gives up after a minute. Then it says so and asks for `--corners`.

## Files

| File | What it is |
|---|---|
| `explain.py` | The tool |
| `pretend_page.py` | Makes the pretend photos it was tested on, and the table |
| `results.txt` | Set against measured, for every one of them |
