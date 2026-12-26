# The better reader and the stronger code together, counted against today's

26 December 2026. **Everything here is simulated.** The photos and the screens are pretend ones. No real photo of a 100,000-byte code exists.

**Yes: many more photos are read. 16 of 17, where today's way read 5.** The holds were the same for both and nobody had used them before. No photo that today's way read was lost. No wrong bytes.

What it means for one ordinary photo: a Mac at its usual setting was read 4 times out of 4, and another phone's screen 3 times out of 3. Today's way read none of those seven. That is with the pretend camera of this count. With the project's other pretend camera one photo of a usual Mac was **not** enough: 0 of 2 (see [the check](#what-the-check-found)). So take three photos of a usual Mac.

**Most of it is the reader, not the code.** The better reader alone, with the old code p100, read 14 of the 17. The new code z100 added the other two, both near the limit. A second list of six harder holds says the same: p100 none, z100 two. So the code helps where a photo is near the limit, and only there.

Two things were made side by side and are put together here:

- [`../stronger/`](../stronger/README.md): **z100**, a stronger error-correcting code for the same 100,128 bytes in the same 375 x 375 cells.
- [`../weights/`](../weights/README.md): a reader that learns better how the photo makes a cell of the picture.

## The count

The list, [`count.jobs`](count.jobs), was written before any line of it was run, with what I expected. Every line was run once and all are in [`results.txt`](results.txt). "Today" is p100 with [`../recount/`](../recount/README.md)'s reader. "New" is z100 with `read.py` of this folder. "Reader alone" is the very same photo file as in "today", read with the new reader ([`same.jobs`](same.jobs), written at the same time).

`colour=1.5` is the middle of the real iPhone photos that were measured, 2.2 about where the softest tenth of them begins, 3.0 softer than that.

| Screen and camera | Photos | Colour | Today | **New** | Reader alone |
|---|---|---|---|---|---|
| A Mac at its usual setting, 0.5x from 5 cm | 1 | 1.5 | 0 of 4 | **4 of 4** | 4 of 4 |
| Another phone, the same | 1 | 1.5 | 0 of 3 | **3 of 3** | 3 of 3 |
| A Mac at its usual setting | 1 | 2.2 | 0 of 2 | **1 of 2** | 0 of 2 |
| A 24 inch monitor, 1x from 15 cm | 1 | 2.2 | 1 of 2 | **2 of 2** | 2 of 2 |
| The same | 1 | 3.0 | 1 of 1 | 1 of 1 | 1 of 1 |
| A Mac at its exact setting | 1 | 2.2 | 1 of 1 | 1 of 1 | 1 of 1 |
| A tablet | 1 | 2.2 | 1 of 1 | 1 of 1 | 1 of 1 |
| A Mac at its exact setting, a quarter of the light | 1 | 1.5 | 0 of 1 | **1 of 1** | 0 of 1 |
| A Mac at its usual setting | 3 | 2.2 | 1 of 1 | 1 of 1 | 1 of 1 |
| Another phone | 3 | 2.2 | 0 of 1 | **1 of 1** | 1 of 1 |
| **All** | | | **5 of 17** | **16 of 17** | **14 of 17** |

(Simulated.) Eleven holds were read by the new way only, and none by today's way only. If both were equally good, eleven to none for the new way would come up about once in two thousand times (computed).

**What I had expected** was 3 to 5 of the 15 single photos for today's way (it was 4) and 11 to 13 for the new one (it was 14). I had thought today's way would read both sets of three photos. It read one. On one photo of the monitor (9210) it went through all of its 60 rounds and stood at 0.738; the new reader read that very file after 1 round.

**The one that is not read:** 9208, a Mac at its usual setting with colour 2.2. When the code was first asked, the known cells carried 0.585 of their bits. The other hold of that kind had 0.602 and climbed. This one went up to 0.606 in 27 rounds and stood still. Neither code reads it. With z100 it came less far than with p100 (0.633): well below its limit z100 tells the reader less in the first round, 0.034 of the bits for 0.111. That is the known weak side of z100.

**How near the limit?** At colour 1.5 the photos of a usual Mac carried 0.634 to 0.660 when the code was first asked, those of a phone 0.617 to 0.653. For a usual Mac z100 needs about 0.60 to 0.61 (`../stronger/`, and the holds read here). So those photos have a little room, not much. At 2.2 a usual Mac is right at the limit. Of the five such photos of z100 here (two in this list, three in the next) the three that carried 0.600 to 0.602 were read, and the two with 0.585 were not.

## Is the new code worth it? A second list

The better reader costs nothing: it reads p100 too. The new code is a new size, so every picture drawn so far would have to be drawn again. In the count it made the difference on two holds, one try each. So a second list was written after the count and before any line of it was run ([`second.jobs`](second.jobs)): six fresh holds of the hardest kinds, both codes with the new reader.

| Hold, one photo | p100 | z100 |
|---|---|---|
| 9218, a usual Mac, colour 2.2 | no, came to 0.636 | **read**, 18 rounds |
| 9219, the same | no, 0.692 | no, 0.663 |
| 9220, the same | no, 0.646 | **read**, 9 rounds |
| 9221, a phone, colour 2.2 | no, 0.549 | no, 0.547 |
| 9222, the same | no, 0.573 | no, 0.556 |
| 9223, an exact Mac, a quarter of the light | no, 0.658 | no, 0.686 |
| **All** | **0 of 6** | **2 of 6** |

(Simulated. "Came to": the most the known cells carried.) I had expected 1 or 2 for p100 and 3 for z100, so both did a little worse than I thought.

With both lists together, z100 was read four times where p100 with the same reader was not, on the same hold, and never the other way round, in 23 holds. That speaks for z100, but four is a small number: chance alone does four to none one time in sixteen (computed). And "the same reader" is not quite right. In `read.py` p100 gets up to 60 rounds of 25 older passes, and z100 up to 80 rounds of 50 quicker ones and more patience before it gives up. The check gave p100 on those four photos all that z100 has: still 0 of 4. One of the four, 9218, is no clean comparison: the p100 photo had the worse luck with its noise and carried 0.584 when the code was first asked, the z100 photo 0.601. By kind:

| One photo, both lists | p100, new reader | z100, new reader |
|---|---|---|
| A usual Mac, colour 2.2 | 0 of 5 | **3 of 5** |
| An exact Mac, a quarter of the light | 0 of 2 | 1 of 2 |
| A phone, colour 2.2 | 0 of 2 | 0 of 2 |

So **one ordinary photo of a phone's screen with soft colour is still not enough**, whatever the code. It is far off, not near.

## Raw photos: no

One raw close-up at 1/120 s with the careful lens (softer, a dimmer screen, more noise in the colours): 0 of 4 today, **0 of 4 with the new way** ([`raw.jobs`](raw.jobs), written before it was run). The new way carried 0.01 to 0.03 more at best, 0.52 and 0.49 of the bits on the exact Mac, 0.45 and 0.44 on the usual one. It would need about 0.6. That is what I had expected. Only the light helps there, or more photos ([`../raw/`](../raw/README.md)). (Simulated.)

## What it costs

The four single photos that both ways read took the new one 144 to 216 seconds and today's 124 to 189: about as long. The hard ones take longer. In all, a z100 read of one photo took 144 to 937 seconds, half of them more than 415. Three photos took 762 and 840 seconds, for 615 and 581. All on a computer that did other work. How much memory was only written down for the raw photos: up to 2.1 GB, for 1.7 with today's reader. (Measured on this computer, on pretend photos.)

## Were the two parts taken on trust?

No. One line of each was run again first, with its own reader (`rerun.jsonl`): z100 of a monitor (9015) was read in 7 rounds, p100 of a usual Mac with the better weights (9001) in 8. Both had been claimed. Then the two together on three old holds ([`check.jobs`](check.jobs)): z100 of 9001 in 5 rounds, p100 of 9005 in 1, and z100 of one photo of a phone (9012) in 9. Neither part alone had read that last one. Nothing was tuned after that, so the reader of the count is the one that was put together at first try.

## Use it

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 ../stronger/cellcode.py z100 out.png [file]       # draws one code
python3 read.py photo.heic [photo ...] out.bin            # reads z100, p100 and all the older sizes, and finds out itself which it is
```

It takes the same words as `../trust/read.py` and gets the photos and nothing else. It needs what the others need, and a C compiler (`cc`) to be quick.

`read.py` works out nothing new. It loads `../stronger/read.py` first and `../weights/finer.py` after it, and looks whether each change sits where it should.

## What the check found

Somebody who had no part in the work tried to break it. All of it is in [`check/`](check/), every line in [`check/results.txt`](check/results.txt).

**The count stands.** Both lists were written before their photos were made. Every line on them was run once and is there. The reader is still the one that was counted.

**No cheating.** 26 reads of the joint reader were run in an empty folder that held the photo and nothing else, with a tracer that writes down every file a program opens. The true bytes had been wiped from the disk before. It opened the photo, its own programs and its own working files, and made no connection. No wrong bytes. (Measured, on pretend photos.)

**z100 is a real code of the same size.** The check wrote its own few lines for it. Random bytes were put into a picture and read back from it: all 398,780 sums come out even, and one wrong bit breaks three of them. Both codes hold 100,128 bytes in the same cells (computed). With the check's own decoder, a plain one, and made-up guesses that get better on the way, z100 came out from 0.585 on and p100 from 0.605 on. `../stronger/` says 0.5875 and 0.605. With guesses that never get better it was 0.725 for both, as said there (simulated).

**Sixteen fresh holds: today's way 3, the new way 10.** Twelve from one list, and four from a second one that was written while the first was running. One photo each. None that today's way read was lost. (Simulated.)

| Pretend camera | Screen, and what was put in | Today | New |
|---|---|---|---|
| That of the count | A usual Mac; once with the phone tipped by 10 degrees | 0 of 2 | **2 of 2** |
| | Another phone; once with the phone tipped by 10 degrees | 1 of 2 | **2 of 2** |
| | An exact Mac, a quarter of the light | 0 of 1 | **1 of 1** |
| | An exact Mac, colour 3.0 | 0 of 1 | **1 of 1** |
| | A usual Mac, half the light | 0 of 1 | 0 of 1 |
| | A usual Mac, a lens a fifth to a quarter softer | 0 of 1 | 0 of 1 |
| | A 24 inch monitor, colour 3.0, tipped by 10 degrees | 0 of 1 | 0 of 1 |
| The first one | A usual Mac, colour 2.5 | 0 of 2 | **0 of 2** |
| | A usual Mac, colour 1.5 | 1 of 1 | 1 of 1 |
| | Another phone, colour 2.5 | 1 of 2 | **2 of 2** |
| | An exact Mac, colour 2.5 | 0 of 1 | **1 of 1** |
| | A usual Mac, colour 2.5, half its light | 0 of 1 | 0 of 1 |
| **All** | | **3 of 16** | **10 of 16** |

The first camera is [`../nearer/close.py`](../nearer/) with every flaw. Others wrote it. Its `colour=` works in another way: there 2.5 is the middle of the real photos, and 1.5 is near their sharp end. In one thing it is the closer one to real photos: what a real photo holds beyond the shown picture is about as much as in this camera, and in brightness 2 to 3 times as much as in that of the count ([`../realcolour/`](../realcolour/README.md)). So its "no" for a usual Mac counts.

**Most of the gain is the reader: true.** Of the six holds of the first list that only the new way read, the joint reader read five from the p100 photo files too. The sixth is the exact Mac with little light.

**A part of the gain on phones and monitors is an old switch.** Today's reader leaves its newest steps out when a cell has fewer than 5.2 camera pixels, and all these phones and most of the monitors have fewer. `LIMIT=4` turns them on, and that was known before ([`../recount/`](../recount/README.md)). With it today's reader read the monitor 9210 as well, but none of four photos of a phone, all of which the joint reader reads. There the switch gave 0.026 to 0.042 of the bits, and the better weights another 0.047 to 0.055. (Simulated.)

## Caution

- **One try a line.** Four of four is not a rate. A way that reads two of three photos would still give four of four one time in five (computed).
- **The camera is the project's own**, and so is the reader. The better weights live from following how the pretend lens softens a cell, and how much real lenses do that was not measured. Only the softness of colour was set from real photos of screens. On the other pretend camera the new way carried 0.005 to 0.033 more than today's when the code was first asked, on this one 0.005 to 0.097 (the check, simulated).
- **The three columns are not always the same photos.** "Today" and "reader alone" are the same file. "New" is the same hold, light, hand and screen, but the picture is another one (another code, other bytes), so the noise falls otherwise. Of a set of three photos only the first is held the same; the other two are held anew.
- **The reader can hang** on a sum that is no number, as today's can. The mends of [`../anylens/`](../anylens/README.md) are not in it: that reader always ends, and finds the code when the lens bends its sides. It did not hang in any line here. The two should be joined before a real photo is given to this one.

## What is left

- Join it with `../anylens/`.
- One photo of a usual Mac as the first pretend camera takes it: 0 of 2. It carried 0.55 and 0.56, far from enough.
- One photo of a usual Mac or a phone with soft colour. Take three photos there: both sets of the count were read.
- Low light. An exact Mac at a quarter of the light: 1 of 2 here, 1 of 1 in the check. A usual Mac at half the light: 0 of 1 in the check.
- Raw photos at 1/120 s with a softer lens.

## Files

`read.py` the joint reader. `trial.py` runs the lines of a list, old and new. `count.jobs`, `same.jobs`, `count.jsonl` the count. `second.jobs`, `second.jsonl` the second list. `raw-read.py`, `raw-camera.py`, `raw-trial.py`, `raw.jobs`, `raw.jsonl` the raw photos: thin wrappers round `../raw/`. `rerun.jsonl`, `check.jobs`, `check.jsonl` the look at the parts beforehand. `table.py` makes `results.txt`.

`check/`: `trial.py` runs the check's lines, `table.py` makes `check/results.txt`. `check.jobs`, `extra.jobs` the fresh holds. `same.jobs`, `patient.jobs`, `limit.jobs` older photo files read in another way (`patient.py` is the reader that treats both codes alike). What came out is in the `.jsonl` of the same name. `own-code.py`, `own-code.c`, `own-code.txt` the check's own look at the code. `books.py`, `books.txt` lists against results.

(The older folder [`../joined/`](../joined/) is something else.)
