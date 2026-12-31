# Pick the 100 KB work up here

Paused on 31 December 2026. The whole story is in [`notes/2026-12-31-where-100kb-stands.md`](notes/2026-12-31-where-100kb-stands.md).

**New on the same day:** another kind of code, Lux, was read at 32 KB by a real iPhone in one still picture of 380 pixels (E84 in [`log.md`](log.md)). Its own 100 KB size was not. If you go on towards 100 KB, look at both: that work is in [ba5eem/100kb](https://github.com/ba5eem/100kb), `docs/RESEARCH.md`.

**In one line:** 100 KB comes back from pretend photos, not yet from photos made like a real iPhone's, and nobody has taken a real one.

## Do this first: six real photos, about five minutes

It is expected to fail. It will show what to mend, and that is worth more than any further simulation.

**1. The iPhone.** This repository is public and photos record where they were taken. Settings > Privacy & Security > Location Services > Camera > **Never**.

**2. The screen.** Open `research/still/show.html` from this repository in a browser. Zoom 100 %, full brightness, Night Shift and True Tone off. Use a 24-inch or bigger 1080p desk monitor if there is one: it is the likeliest to work. A laptop is second.

**3. The photos.** Take six of the 100,128-byte code (the blue button), and two of the **58,035-byte** one (under "The older sizes"), which is likelier to be read.

| Screen | iPhone camera | Distance |
|---|---|---|
| Desk monitor | 1x | 15 to 20 cm |
| Laptop, tablet, phone | 0.5x, on a 13 Pro, 14 Pro, 15 Pro, any 16 but the 16e, 17, 17 Pro or 18 Pro | 5 to 6 cm |

Hold the phone flat to the screen, white on all four sides of the square. Tap it to focus. Take two as they are, two darker, two darker still (drag the little sun down). The middle must show colours, not plain white.

**4. Get them over whole.** AirDrop with Options > All Photos Data. No chat apps.

**5. Read them,** or give them to Claude in a zip with the iPhone model and the screen.

```bash
python3 -m venv .venv && . .venv/bin/activate
```

```bash
pip install -r research/chart/requirements.txt
```

```bash
python3 research/still/whole/read.py photo1.heic photo2.heic photo3.heic out.bin
```

"read 100128 bytes, SHA-256 matches" means it worked. The reader was only ever run on Linux. If it does not run on a Mac, try `NO_FAST=1` in front, which is slow, or let Claude read the photos.

Before a photo is committed: `python3 research/chart/place.py photo.heic`, and see `photos/README.md`. RAW `.dng` files stay out.

## Then, or without photos

1. **Look at the real photos** with `still/halfreal/`: is colour smoothed on the numbers of the file, as E82 says? How much is left over?
2. **Finish the mend** in `still/halfreal/trials/` (its README has the order). Start with three photos of a monitor.
3. **Better: teach the reader the phone's own order of work,** in place of undoing it beforehand.
4. **Count again** with a camera like a real phone: `still/whole/count/extra.jsonl`, the lines called "numbers".
5. **Have E80 to E83 attacked.** No second worker has looked at them.
6. If 100 KB stays out of reach, find the biggest size that is read. 58,035 bytes was read on 3 of 4 half-real screens.

## A prompt to start with

> Read research/RESUME.md and research/notes/2026-12-31-where-100kb-stands.md, then go on with the 100 KB still code. The goal is 100 KB in one still picture 375 pixels wide, not animated. Keep all research and log every experiment in research/log.md. [I have photos: iPhone model, screen.]

## Where things are

| | |
|---|---|
| `log.md` | Every experiment, E1 to E83 |
| `still/README.md` | The codes and readers, folder by folder |
| `still/whole/` | The reader to use, and the big count |
| `still/halfreal/` | What real iPhones do to a photo, and the unfinished mend |
| `still/stronger/cellcode.py` | Makes a code: `python3 research/still/stronger/cellcode.py z100 out.png file` |
| `photos/` | Where real photos go. Empty so far |
