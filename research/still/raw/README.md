# Raw photos: how often do the 100 KB come back?

25 December 2026. **Everything here is SIMULATED unless it says otherwise: pretend photos made by a program. No phone took a picture of the code.**

"Raw" means the bare numbers of the camera's sensor, one for each light spot (a photosite), before the phone fills in the colours, cleans and squeezes them. "Ordinary" means the photo the Camera app saves.
"Close-up" means the 0.5x camera from about 5 cm. The code p100 holds 100,128 bytes. How an app gets raw photos, and from which phones, is in [`facts.md`](facts.md).

## The answer

**On pretend photos, yes. Raw carries the 100 KB where the ordinary photo of the very same moment often fails.**

| Taken | Screen | One raw photo, likely lens, 1/120 s | The ordinary photo of the same moments, colour as soft as real ones |
|---|---|---|---|
| 0.5x from 5 cm | Mac at its exact setting, Mac at its usual setting, tablet, another phone; two holds each | **8 of 8** | 2 of 4 (with a little less smear 3 of 4, at the soft end 0 of 3) |
| 1x from 15 cm (13 Pro) | cheap 24-inch monitor | **2 of 2** | 0 of 1 (with a little less smear 1 of 1) |
| 1x from 20 cm (14, 15 Pro) | Mac at its exact setting, Mac at its usual setting, tablet | **4 of 4** | 0 of 2 (one of them with a little less smear) |
| | another phone, after a mend in the reader | **2 of 2** | 0 of 1 |

"Likely" is the lens as sharp and the light as strong as the real files speak for. "Careful" is a softer lens, a dimmer screen and more noise, all at once. There it goes by the light:

| Careful, raw | Screen | One photo, 1/120 s | Three, 1/120 s | One, longer | Three, longer |
|---|---|---|---|---|---|
| 0.5x from 5 cm (longer: 1/40 s) | exact Mac, tablet, phone | **0 of 4** | 2 of 3 | **4 of 4** | 1 of 1 |
| | usual Mac | **0 of 2** | 0 of 1 | 0 of 1 | 2 of 3 |
| 1x from 20 cm (longer: 1/60 s) | exact Mac | 0 of 1 | 1 of 1 | 0 of 1 | |
| | usual Mac, tablet, phone | | 0 of 1 | 0 of 1 | 0 of 2 |
| 1x from 15 cm (13 Pro) | 24-inch monitor | **2 of 2** | | | |
| | usual Mac | 0 of 1 | | | |
| 1x from 12 cm (12 Pro) | exact Mac, usual Mac | 1 of 2 (the exact one) | | | |

An empty box was not tried. A box is one to eight tries: that shows what can happen, not how often it will. 113 lines were run in four lists, 62 were read, and no read gave wrong bytes. The first list has a
fault in it that real phones do not have (below); its raw lines are in [`results.txt`](results.txt) and not in these tables.

## What follows, if the pretend camera is right

1. **The app should take raw photos and set the time itself: about 1/40 s, the lowest sensitivity, three in one press.** Light is what is short in a dim, soft close-up. With three times the time one photo was
   enough on four of five holds. Three of these five were also tried at 1/120 s, and none was read there. The hand smears more at 1/40 s, and that matters less.
2. **The way with the most to spare is the 1x camera from 15 cm in front of a desk monitor:** one raw photo was enough even with the careful lens, in about a minute.
3. **A phone without a near 0.5x camera is not left out.** From 20 cm one raw photo of each kind of small screen was enough with the likely lens, although a cell is only 2.2 to 2.9 camera pixels wide there. The ordinary
   photo of such a moment is far from it (first look 0.24 to 0.33 where 0.67 is needed). With the careful lens it mostly fails, raw too.
4. **The Mac at its usual setting stays the hardest.** It squeezes the page before the camera sees it. Its exact setting is worth asking for.
5. **The bend of the lens, left in raw photos, did not stop the reader,** neither our guess nor the stronger one that a 15 Pro writes into its files. It found the places each time (in photos without the fault of the first list). Of the four holds with the 15 Pro's bend
   three were read. The fourth hung (below), and once mended it fell just short; with our guess of the bend the same hold was read, but only just.

## How much better raw is

The first look is the share of its bits that the code carries before any slow step. p100 needs 0.668. The slow steps have got there from as little as 0.46 with one photo and 0.33 with three. Same holds, likely lens, 1/120 s:

| | usual Mac (8001) | exact Mac (8003) | tablet (8005) | phone (8007) | red | green | blue |
|---|---|---|---|---|---|---|---|
| raw | **0.70** | **0.74** | **0.76** | **0.80** | 0.68 to 0.74 | 0.81 to 0.95 | 0.63 to 0.69 |
| ordinary, `colour=2.2` | 0.53, not read | 0.60 | 0.64 | 0.64 | 0.48 to 0.57 | 0.72 to 0.92 | 0.41 to 0.47 |
| ordinary, `colour=2.5` | 0.49, not read | 0.56, not read | 0.60 | 0.61 | 0.42 to 0.51 | 0.70 to 0.93 | 0.35 to 0.41 |
| ordinary, `colour=3.2` | 0.40, not read | not tried | 0.50, not read | 0.52, not read | 0.30 to 0.38 | 0.67 to 0.90 | 0.24 to 0.28 |

`colour=` says how far the pretend phone smears colour. 2.5 is the middle of the published photos for this camera, 1.2 to 3.2 their range ([`../realcolour/`](../realcolour/README.md), measured on photos of others).
The gain is in red and blue. On this computer, shared with other work, one raw photo took one to seven minutes to read, three took three to fifteen, with up to 2.5 GB of memory. An app has to do much better.

## Three things went wrong, and are worth knowing

**1. We had put in a fault that real iPhones do not have.** The first list gave every raw photo one wrong photosite in 50,000, as a guess. That alone took the first look from 0.70 to 0.41 (seed 8001), and only 5 of
the 8 likely close-ups were read. A few wild numbers spoil the plain fits that learn how the photo makes a cell: red was typically off by a whole level, and by a third to a half without them ([`why.txt`](why.txt)).
Then we measured 220 real raw photos of iPhones that others published: **no photosite is wrong twice** ([`dead-spots.txt`](dead-spots.txt); of 100 wrong ones planted as a test 93 to 99 were found). The phone mends them
before it hands the photo over. So from the second list on they are left out; the reader stayed the same. The first list was still run to its end. If such spots ever turn up, [`read2.py`](read2.py) fills
them in first. With them left in it read 3 of 3 likely close-ups, two of which had failed, as if they were not there.

**2. The reader can hang for ever.** One raw close-up (8002, usual Mac, the 15 Pro's bend) was stopped after 30 minutes. A sum had come out as no number, and a library's arithmetic then never returned
(`../final/pixels.py`, line 619). [`read3.py`](read3.py) goes on instead. **The reader in `../trust/` has this fault too. It should be mended there before it goes into an app.**

**3. The reader could not find the code on another phone's screen from 20 cm.** The small screen left most of the photo dark, and the step that looks for the code took the code's own light for white. [`read4.py`](read4.py)
looks again with a stricter idea of white, and both holds were read. `../trust/` has this fault too.

The mends were tried on one to three photos each, partly the very ones they were made for.

## Why the others failed

- **Careful close-up at 1/120 s:** first look 0.31 to 0.44, red 0.20 to 0.30, blue 0.18 to 0.25. There are 5.6 to 6 camera pixels to a cell, which is plenty. The corners are the trouble: a third of the middle's light and a blur
  of half a cell or more (computed).
- **Careful from 20 cm:** 2.2 to 2.9 pixels a cell, first look 0.19 to 0.36, red 0.11 to 0.21, blue 0.13 to 0.23.
- **Usual Mac with the 1x camera from 12 or 15 cm, careful:** first look 0.47 and 0.43, with 4.5 and 3.6 pixels a cell.
- **Ordinary photos:** red and blue, as the table shows.
- One line is odd: the ordinary photo of the monitor with `colour=2.5` had a first look of 0.74, enough by the rule, and still did not come out. The slow steps made it worse (0.64). Not looked into.

The code k100 (4, 16 and 4 levels, 100,146 bytes; needs 0.751) was read from one likely raw close-up of a usual Mac, and not from a careful one of a phone.

## Is the pretend raw photo honest?

[`camera.py`](camera.py) is our own copy of the camera of the big counts, made harder where real files showed how. Its first lines name every change and where each number comes from.

- **Kept:** one number a photosite, 12 bits, no cleaning, no sharpening, nothing filled in, the bend left in, stray light, uneven leftover bend, a hand that moves 2 to 8 mm a second, focus missed by up to 2 mm (5 at 1x), tips of up to 10 degrees.
- **Now as in real files:** the dark corners that a 15 Pro writes down for each camera (published); noise by the rule that fits five iPhones, 1.4 times what we had, with green spots alike as they really are (measured; [`check-camera.txt`](check-camera.txt)
  shows it comes out so); red and blue landing further out than green (measured, for 0.5x on a Huawei); how the red, green and blue filters mix (computed from a 13 Pro's own table); how far the light fills the range (computed: 0.15 at 0.5x and
  1/120 s, not 0.6 as before); a black that is a little off (guess); the file laid out as an iPhone lays it out.
- **Looked for in real files and left out:** wrong photosites, striped noise, spots for focusing.
- **The reader gets the photo and nothing else.** It is started in a folder that holds only the photos. `strace`, a program that writes down every file another program opens, saw it open the photo, its own code and system files
  (one raw photo, one ordinary; the ordinary one was also watched for the network, and there was none). It also opens real iPhone raw files, of a 13 Pro, 13, 11 and XR (measured; opening only, there is no code in them).

## What is not known

- **No raw photo taken at 5 cm with an iPhone's 0.5x camera has been found.** Its sharpness here rests on ordinary close-ups and a Huawei's lens. This decides between "likely" and "careful", and so nearly everything.
- Whether the bend is like our guess, like the 15 Pro's numbers (the published copy may not be whole) or neither.
- Screens that flicker, moire between the screen's own dots and the camera beyond what the camera program draws, a cover glass with scratches.
- Our ordinary photo is one photo, cleaned. A real phone may join several, and could do better than ours.
- Raw and ordinary share one pretend camera, made by the same hands as the reader. No second camera has been tried for raw, and nobody else has checked this count. Ordinary photos with the second camera are counted in [`../recount/`](../recount/README.md).

**The first thing to do on a real phone:** the free app Bayer Cam ([`facts.md`](facts.md)), 0.5x, 5 cm, lowest ISO, 1/40 s, three photos of the code on a tablet or a Mac at its exact setting.

## Files

- `count.jobs`, `count2.jobs`, `count3.jobs`, `count4.jobs` the four lists, each written before any line of it was run, the later ones after seeing the earlier results. `*.jsonl` every result. `results.txt` all of it
  as a table, made by `table.py`. `dev.jsonl` tries made to see that things run; not counted. Two lines were broken off when the lists were changed over, and run again
  from the start. One was started twice at once by mistake; one of the two was stopped.
- `camera.py` the pretend camera, `trial.py` runs a list, `read.py` the reader of `../trust/` unchanged but for saying its first look by colour, `read2.py`, `read3.py` and `read4.py` with the mends above, each on top of the one before.
- `dead-spots.py`, `.txt` wrong photosites in real files. `check-camera.py`, `.txt` the noise. `why.py`, `.txt` how the wrong spots spoiled the first look.
- `light.py`, `.txt` a sum of how much the code could carry for each time and number of photos. It came out far too hopeful (at least 0.74 for a careful close-up; the count found 0.37 to 0.55), but showed that light alone could not explain the bad first list.
- `facts.md`, `sources.txt`, `falloff.py`, `files/` are the work of others in this folder: what is published, and what real files show.
