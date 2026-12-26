# Raw photos: how often do the 100 KB come back?

25 December 2026. **Everything here is SIMULATED unless it says otherwise: pretend photos made by a program. No phone took a picture of the code.** Another person tried to refute it the same day; what changed is in ["What was put right"](#what-was-put-right).

"Raw" means the bare numbers of the camera's sensor, one for each light spot (a photosite), before the phone fills in the colours, cleans and squeezes them. "Ordinary" means the photo the Camera app saves.
"Close-up" means the 0.5x camera from about 5 cm. The code p100 holds 100,128 bytes. How an app gets raw photos, and from which phones, is in [`facts.md`](facts.md).

## The answer

**On pretend photos, yes. Raw carries the 100 KB where the ordinary photo of the very same moment often fails.** A second pretend camera, written by somebody else, agrees (4 of 4).

**Whether a phone gives an app such a photo from 5 cm is not shown.** The only makers who say so wrote it of the 13 Pro in 2021. Others report that raw from the 0.5x camera ends in an error when it is focused near ([`facts.md`](facts.md), "The weak spot"). The ways with the 1x camera have no such reports.

**Two things since (E77, `../anylens/`).** The three faults of the reader that are told below are mended, and all eight tries that were lost because the sides of the code bowed inwards are read now. And one line of the check below is wrong: in photo 8516 the code was not partly outside the photo. It was wholly inside, and the trial mend missed it.

| Taken | Screen | One raw photo, likely lens, 1/120 s | The ordinary photo of the same moments, colour as soft as real ones |
|---|---|---|---|
| 0.5x from 5 cm | Mac at its exact setting, Mac at its usual setting, tablet, another phone; two holds each | **8 of 8** (three of the holds again with another bend of the lens: 2 of 3) | 2 of 4 (with a little less smear 3 of 4, at the soft end 0 of 3) |
| 1x from 15 cm (13 Pro) | cheap 24-inch monitor | **2 of 2** | 0 of 1 (with a little less smear 1 of 1) |
| 1x from 20 cm (14, 15 Pro) | Mac at its exact setting, Mac at its usual setting, tablet | **4 of 4** | 0 of 2 (one of them with a little less smear) |
| | another phone, after a mend in the reader | **2 of 2** | 0 of 1 |

"Likely" is the lens as sharp and the light as strong as the real files speak for. "Careful" is a softer lens, a dimmer screen and more noise, all at once. There it goes by the light:

| Careful, raw | Screen | One photo, 1/120 s | Three, 1/120 s | One, longer | Three, longer |
|---|---|---|---|---|---|
| 0.5x from 5 cm (longer: 1/40 s) | exact Mac, tablet, phone | **0 of 4** | 2 of 3 | **4 of 4** | 1 of 1 (with the other bend) |
| | usual Mac | **0 of 2** | 0 of 1 | 0 of 1 | 2 of 3 |
| 1x from 20 cm (longer: 1/60 s) | exact Mac | 0 of 1 | 1 of 1 | 0 of 1 | |
| | usual Mac, tablet, phone | | 0 of 1 | 0 of 1 | 0 of 2 |
| 1x from 15 cm (13 Pro) | 24-inch monitor | **2 of 2** | | | |
| | usual Mac | 0 of 1 | | | |
| 1x from 12 cm (12 Pro) | exact Mac, usual Mac | 1 of 2 (the exact one) | | | |

An empty box was not tried. The checker's lines are not in these two tables but in [one of their own](#the-checkers-lists). A box is one to eight tries: that shows what can happen, not how often it will. 113 lines were run in four lists, 62 were read, and no read gave wrong bytes. The first list has a
fault in it that real phones do not have (below); its raw lines are in [`results.txt`](results.txt) and not in these tables.

## What follows, if the pretend camera is right

1. **The app should take raw photos and set the time itself: about 1/40 s, the lowest sensitivity, three in one press.** Light is what is short in a dim, soft close-up. With three times the time one photo was
   enough on four of five holds. Three of these five were also tried at 1/120 s, and none was read there. The hand smears more at 1/40 s, and that matters less.
   **The app should measure the light first.** At 0.5x and 1/40 s a white of 500 nits fills three quarters of the sensor's range and one of about 660 nits all of it (computed). Phones and many tablets go brighter. That did no harm in the one hold tried at 1000 nits. Brighter still, or a longer time, was not tried.
2. **The way with the most to spare is the 1x camera from 15 cm in front of a desk monitor:** one raw photo was enough even with the careful lens, in about a minute. It wants to be in focus, though: 1 cm off with the careful lens, and it failed.
3. **A phone without a near 0.5x camera is not left out.** From 20 cm one raw photo of each kind of small screen was enough with the likely lens, although a cell is only 2.2 to 2.9 camera pixels wide there. The ordinary
   photo of such a moment is far from it (first look 0.24 to 0.33 where 0.67 is needed). With the careful lens it mostly fails, raw too.
4. **The Mac at its usual setting stays the hardest.** It squeezes the page before the camera sees it. Its exact setting is worth asking for.
5. **The bend of the lens is left in raw photos. It can stop the reader, and nobody knows yet which bend the phone has.** With our own guess of it the code was found in every close-up. With a second shape (`bendlike=15pro`) it was found on all four holds of the count, and three were read; the fourth hung
   (below), and once mended it fell just short. The checker found a hold where that shape hides the code. With a third shape, which makes the sides of the code bow inwards, it was found in none of eight tries. A trial mend then read three of four ([the checker's lists](#the-checkers-lists)). We had called the second shape "the one that a 15 Pro writes into its files". That was wrong.
   A `.dng` carries its own recipe for the bend, so an app could straighten the picture by it first. That has not been tried.

## How much better raw is

The first look is the share of its bits that the code carries before any slow step. p100 needs 0.668. The slow steps have got there from as little as 0.46 with one photo (0.39 in the first list) and 0.33 with three. Same holds, likely lens, 1/120 s:

| | usual Mac (8001) | exact Mac (8003) | tablet (8005) | phone (8007) | red | green | blue |
|---|---|---|---|---|---|---|---|
| raw | **0.70** | **0.74** | **0.76** | **0.80** | 0.68 to 0.74 | 0.81 to 0.95 | 0.63 to 0.69 |
| ordinary, `colour=2.2` | 0.53, not read | 0.60 | 0.64 | 0.64 | 0.48 to 0.57 | 0.72 to 0.92 | 0.41 to 0.47 |
| ordinary, `colour=2.5` | 0.49, not read | 0.56, not read | 0.60 | 0.61 | 0.42 to 0.51 | 0.70 to 0.93 | 0.35 to 0.41 |
| ordinary, `colour=3.2` | 0.40, not read | not tried | 0.50, not read | 0.52, not read | 0.30 to 0.38 | 0.67 to 0.90 | 0.24 to 0.28 |

`colour=` says how far the pretend phone smears colour. 2.5 is the middle of the published photos for this camera, 1.2 to 3.2 their range ([`../realcolour/`](../realcolour/README.md), measured on photos of others).
The gain is in red and blue. On this computer, shared with other work, one raw photo took one to nine minutes to read, three took three to sixteen, with up to 2.6 GB of memory. An app has to do much better.

## Three things went wrong, and are worth knowing

**1. We had put in a fault that real iPhones do not have.** The first list gave every raw photo one wrong photosite in 50,000, as a guess. That alone took the first look from 0.70 to 0.41 (seed 8001), and only 5 of
the 8 likely close-ups were read. A few wild numbers spoil the plain fits that learn how the photo makes a cell: red was typically off by a whole level, and by a third to a half without them ([`why.txt`](why.txt)).
Then we measured 220 real raw photos of iPhones that others published: **no photosite is wrong twice** ([`dead-spots.txt`](dead-spots.txt); of 100 wrong ones planted as a test 93 to 99 were found). The phone mends them
before it hands the photo over. So from the second list on they are left out; the reader stayed the same. The first list was still run to its end. If such spots ever turn up, [`read2.py`](read2.py) fills
them in first. With them left in it read 3 of 3 likely close-ups, two of which had failed, as if they were not there.

**2. The reader can hang for ever.** One raw close-up (8002, usual Mac, the second shape of bend) was stopped after 30 minutes. A sum had come out as no number, and a library's arithmetic then never returned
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

- **Kept:** one number a photosite, 12 bits, no cleaning, no sharpening, nothing filled in, the bend left in, stray light, uneven leftover bend, a hand that moves 2 to 8 mm a second, focus missed by up to 2 mm (5 at 1x), tips of up to 10 degrees. At 0.5x those 2 mm are hardly a flaw: they blur by a quarter of a photosite (computed). The checker tried 10 mm.
- **Its noise, measured beside real photos by the checker's own script** ([`check/real-numbers.txt`](check/real-numbers.txt), 36 real raw photos that others published): red and blue as noisy as real to within about a tenth. Green is up to an eighth less noisy than in the 13 Pro's photos, so a little too kind.
  Neighbouring greens are as alike as real ones.
- **Now as in real files:** the dark corners that a 15 Pro writes down for each camera (published); noise by the rule that fits five iPhones, 1.4 times what we had, with green spots alike as they really are (measured; [`check-camera.txt`](check-camera.txt)
  shows it comes out so); red and blue landing further out than green (measured, for 0.5x on a Huawei); how the red, green and blue filters mix (computed from a 13 Pro's own table); how far the light fills the range (computed: 0.15 at 0.5x and
  1/120 s, not 0.6 as before); a black that is a little off (guess); the file laid out as an iPhone lays it out.
- **Looked for in real files and left out:** wrong photosites, striped noise, spots for focusing.
- **The reader gets the photo and nothing else.** It is started in a folder that holds only the photos. `strace`, a program that writes down every file another program opens, saw it open the photo, its own code and system files
  (one raw photo, one ordinary; the ordinary one was also watched for the network, and there was none). The checker watched four more readers from their start: the photos, its own code, system files, no network, and never the right bytes, which lay one folder up ([`check/opened.txt`](check/opened.txt)). It also opens real iPhone raw files, of a 13 Pro, 13, 11 and XR (measured; opening only, there is no code in them).

## The checker's lists

Written before each was run, holds never used before (seeds 8501 to 8516), the reader `read4.py` unless it says otherwise, p100, no wrong photosites. Two dry runs went before and are not counted. Four lists, 37 lines, 18 read, no wrong bytes, one try a line, all simulated. Every line with its numbers is in [`check/results.txt`](check/results.txt).

The first list, 19 lines, 11 read. Its lens bends like the second shape (`bendlike=15pro`):

| | What was put in | Screen | First look | Read |
|---|---|---|---|---|
| A | What this page advises: careful, three raw at 1/40 s | tablet | 0.44 | **yes** |
| | | exact Mac | 0.46 | **yes** |
| | | usual Mac | 0.44 | no |
| B | The same, red and blue as soft, as far out and as tinted as in the outermost ring of the Huawei's lens | tablet | 0.40 | no |
| | The same as A, a lens a third softer than careful | tablet | 0.29 | no |
| | The same as A, 1 cm out of focus | exact Mac | 0.40 | **yes** |
| | The same as A, the smaller photosites of a 13 Pro's 0.5x camera | phone | 0.45 | **yes** |
| C | Likely, one raw at 1/120 s, 1 cm out of focus | usual Mac | 0.49 | no (in focus 0.63, read) |
| | Likely, one raw, red and blue as in B | exact Mac | 0.68 | **yes** |
| | Likely, one raw at 1/40 s, a phone's screen of 1000 nits | phone | code not found | no (it was the bend, not the light; see below) |
| D | **The second pretend camera**, mild lens, one raw | tablet, usual Mac | 0.83, 0.77 | **yes, yes** |
| | The second camera, careful lens, three raw at 1/40 s | tablet, usual Mac | 0.62, 0.58 | **yes, yes** |
| E | 1x from 15 cm, careful, one raw, 1 cm out of focus | 24-inch monitor | 0.50 | no |
| | The same, likely, with the blur of a typical edge in the 13 Pro's real photos, not of the sharpest tenth | 24-inch monitor | 0.70 | **yes** |
| F | 1x from 20 cm, the light of likely and the blur of careful, one raw | usual Mac | 0.31 | no |
| G | **Ordinary** photos, three at 1/40 s, `colour=2.5`, careful, the hold of A | tablet | 0.37 | no |
| | Ordinary, three at 1/40 s, `colour=2.5`, likely | usual Mac | 0.51 | **yes** |

- **Is it raw, or is it the longer time?** Both help. On the one careful hold tried both ways, three raw photos at 1/40 s were read and three ordinary ones at the same 1/40 s were not. With the likely lens three ordinary ones were enough, even on the usual Mac.
- **Where it stops, by one try each:** a lens a third softer than careful; careful together with the colours of the worst ring; one photo that is 1 cm out of focus; from 20 cm the blur of the careful lens. The usual Mac is a coin toss with the careful lens: 2 of 4 with ours and the checker's holds together.
- **The bend can stop the reader.** The other three lists (18 lines) are about this. If the lens pulls the picture's corners out, so that the sides of the code bow *inwards*, `read4.py` does not find the code: 0 of 4 with the bend drawn from the 15 Pro's five published numbers, the way round that the format says.
  It looks for a side up to 12 cells outside the straight line between two corners, but only 5 cells inside; these lay about 10 inside ([`check/bend.txt`](check/bend.txt), computed). That first drawing had a kink in it that no lens makes, so it was drawn again smoothly: 0 of 4 again. In two of these four the code was partly outside the photo or one of the photos.
- **A trial mend helps.** [`check/inwards.py`](check/inwards.py) also looks 16 cells inwards and allows a second kind of bend. On the smooth drawing it read 3 of the same 4: tablet and exact Mac (careful, three at 1/40 s, first look 0.46 and 0.47) and usual Mac (likely, one, 0.69). The fourth, a phone, was the one cut off by 17 cells.
  It was made on other photos, but few: it is a trial, not a finished mend.
- **A very bright screen did no harm in the one hold tried.** On a phone's screen of 1000 nits (the page's white drawn at 796) pure white would fill the range 1.19 times over at 1/40 s. With our own guess of the bend `read4.py` read it at once, at 1/40 s as at 1/120 s (first look 0.85 both times). Only 2 green photosites in 1000 in the middle were full, for the
  code is seldom white over a whole patch. With the second shape `read4.py` found the code at neither time, and the trial mend only at 1/120 s. So it was the bend that stopped this hold.

## What is not known

- **Whether an iPhone gives an app a raw photo at all when its 0.5x camera is focused at 5 cm.** Reports go both ways, and none is newer than 2024 ([`facts.md`](facts.md)).
- **No raw photo taken at 5 cm with an iPhone's 0.5x camera has been found.** Its sharpness here rests on ordinary close-ups and a Huawei's lens. This decides between "likely" and "careful", and so nearly everything. If the real lens is a third softer than "careful", or its red and blue as bad
  everywhere as the outermost ring of the Huawei's, three photos at 1/40 s are not enough.
- **How a real 0.5x lens bends the picture.** The published numbers can't be whole. If the sides of the code bow inwards by about 10 cells, the reader as it is finds nothing.
- Screens that flicker, moire between the screen's own dots and the camera beyond what the camera programs draw, a cover glass with scratches.
- Our ordinary photo is one photo, cleaned. A real phone may join several, and could do better than ours. In the first count raw at 1/40 s was held against ordinary photos at 1/120 s only; the checker's part G holds both at 1/40 s.
- All of it comes from two pretend cameras, told of the same few published numbers. Ordinary photos with the second camera are counted in [`../recount/`](../recount/README.md).

**The first thing to do on a real phone:** the free app Bayer Cam ([`facts.md`](facts.md)), 0.5x, 5 cm, lowest ISO, 1/40 s, three photos of the code on a tablet or a Mac at its exact setting. The first question is whether anything is saved at all. If not, the 1x camera from 12 to 20 cm.

## Files

- `count.jobs`, `count2.jobs`, `count3.jobs`, `count4.jobs` the four lists, each written before any line of it was run, the later ones after seeing the earlier results. `*.jsonl` every result. `results.txt` all of it
  as a table, made by `table.py`. `dev.jsonl` tries made to see that things run; not counted. Two lines were broken off when the lists were changed over, and run again
  from the start. One was started twice at once by mistake; one of the two was stopped.
- `camera.py` the pretend camera, `trial.py` runs a list, `read.py` the reader of `../trust/` unchanged but for saying its first look by colour, `read2.py`, `read3.py` and `read4.py` with the mends above, each on top of the one before.
- `dead-spots.py`, `.txt` wrong photosites in real files. `check-camera.py`, `.txt` the noise. `why.py`, `.txt` how the wrong spots spoiled the first look.
- `light.py`, `.txt` a sum of how much the code could carry for each time and number of photos. It came out far too hopeful (at least 0.74 for a careful close-up; the count found 0.37 to 0.55), but showed that light alone could not explain the bad first list.
- `check/` the checker's work: `check.jobs` to `check4.jobs` the lists, `*.jsonl` and `results.txt` the results; `frozen*.txt` fingerprints of lists, cameras and readers before the runs; `harsher.py` our camera made harsher (`asfile=` was added before the fourth list), `inwards.py` the trial mend, `second.py` raw photos from the second camera, `trial.py`;
  `recount.py`, `.txt` our tables counted again from the results; `opened.py`, `.txt` what the reader opens; `real-numbers.py`, `flat.py`, `real-numbers.txt` the noise; `bend.py`, `.txt` the bend. `dev.jsonl` two dry runs, not counted.
- `facts.md`, `sources.txt`, `falloff.py`, `files/` are the work of others in this folder: what is published, and what real files show.

## What was put right

By another person, 25 December 2026, who had no part in the count. Everything is in [`check/`](check/).

**What held.** All 113 lines written down were run, each once, and all are shown. The tables follow from the results, counted again with a script of the checker's own ([`check/recount.txt`](check/recount.txt)). Each list is older than the first run from it (file times), and the readers' fingerprints fit. The reader opens the photo and its own code and
nothing else. No wrong bytes. The noise is close to that of real raw photos, green a little too kind. The second pretend camera agrees.

**What was wrong or missing.**

1. **"Raw carries the 100 KB" was said without the condition that matters most.** That a phone gives an app a raw photo with the 0.5x camera at 5 cm is not shown; a developer, two owners and Adobe's staff report errors there. The page now says so at the top, and [`facts.md`](facts.md) has the reports.
2. **The bend was not "the one that a 15 Pro writes into its files".** `camera.py` (`bendlike=15pro`) uses the published numbers the wrong way round, and lets the bend stop growing at 0.7 of the way to the corner. The five numbers can hardly be all there are, either: by them alone the picture's corner would lie at
   2.2 times its distance ([`check/bend.txt`](check/bend.txt), computed). So seven lines of the count, and the checker's first list, have a made-up bend. "The bend did not stop the reader" was too much to say: used the right way round, it did. `camera.py` was left as it was, so that the runs can be repeated.
3. **"About 1/40 s" needs a look at the light.** `camera.py` never lets white pass 0.9 of the range, so it could not show what a bright screen does. No line of the count came near (0.58 at most), so no result changes. The one bright hold tried since was read.
4. **"The way with the most to spare", 1x in front of a monitor, has none to spare in focus.** 1 cm off with the careful lens was too much. "Focus missed by up to 2 mm" at 0.5x was next to no flaw.
5. **Raw at 1/40 s was compared with ordinary photos at 1/120 s only.** Now also at 1/40 s; part G above.
6. **Small ones.** One box of the careful table (three, longer, 1 of 1) has the other bend and the mended reader `read3.py`, which it did not say. Slow steps got there from 0.39 in the first list, not only from 0.46. Reading took up to nine minutes for one photo and sixteen for three, not seven and fifteen.
   `count.jobs` speaks of four trial photos before the lists; `dev.jsonl` has nine lines with six seeds (7901 to 7906), one of them an ordinary careful photo of a monitor that was read, one a careful raw k100 that was not.
7. **0.668 is not a promise.** It is what a perfect error-correcting code would need. The one in p100 needs about 0.725 when it has to do without the slow rounds (log, E75). The checker's usual Mac reached 0.705 and did not come out.

**What follows for the reader.** Before it meets a real raw photo it should straighten the picture by the recipe in the file itself, or look for sides that bow both ways. Neither is done, except as the trial above.
