# A reader that still finds the code when the lens bends it, and always ends

25 December 2026. Checked on the 26th by somebody who had no part in it (`check/results.txt`): it holds. What was put right here is marked (check).

**Everything here is SIMULATED unless it says otherwise: pretend photos made by programs. No phone took a picture of the code.** How the programs end and what numpy does is MEASURED on one computer.

```bash
python3 read.py photo.dng out.bin               # .dng, .heic, .jpg, .png
python3 read.py 1.heic 2.heic 3.heic out.bin    # several photos of the same code
python3 find.py photo.dng                       # the finding alone: size, fit and corners, in seconds
```

It takes the same words as `../trust/read.py`, stands on it and changes nothing in it. It is given the photo files and nothing else.

## The answer

| | The reader of `../trust/` | This one |
|---|---|---|
| Eight tries with sides that bow inwards (`../raw/check/`), old seeds | 0 of 8 (with the mends of `../raw/read4.py` in it) | **8 of 8** |
| Two tries with a bright phone that was not found there, old seeds | 0 of 2 (the same) | **2 of 2** |
| A fresh list, written down first (seeds 8601 to 8611) | 6 of 11 | **11 of 11** |
| Seven old photos or sets that the old one finds | 6 of 7 | the same 6, with the same numbers all the way |
| Corners found within a cell, 200 fresh quick photos, bends by lot | 112 of 200 | **194 of 200** |
| The check's fresh list (seeds 8651 to 8658), five of the eight with bends that `find.py` was not made for | 6 of 8 | **8 of 8** |
| The check's 96 quick photos with such bends: corners within a cell; nothing found | 5; 15 | **52; 0** |

No read gave wrong bytes. Each line is one try. The bends are our own shapes: how a real 0.5x lens bends a close-up is still not known.

## What was wrong

1. **It could hang for ever.** Two of numpy's sums, `lstsq` and `svd`, never come back from some matrices that hold an infinite number (measured, `hang.txt`). In `lstsq` Python stands still meanwhile, so no Python clock can stop it. A sum that is "not a number" does no such harm. This is not rare: a fresh photo of the count hung the old reader too (8605, stopped after 30 minutes).
2. **It did not find the code on a phone's screen from 20 cm.** It took the brightest 3 in 100 of the photo for white. On a small screen in a dark photo that is not the white.
3. **It drew straight lines between four corners and looked 12 cells outwards and 5 inwards of them.** And its bend had one number, r^2. With r^2 and r^4 together it was more than a cell off on most close-ups, small bends too, or found nothing.
4. **It cut the photo out by the four corners.** If the sides bow outwards by more than about 3.5 cells, the outermost cells in the middle of each side lie outside that box and are lost (found by reading the program). On 8606 (15 cells outwards) that is 5 in 100 of the pixels. Without this mend the photo is still read, after two rounds instead of one (`lab/corners-only.txt`).

## What was done

**One new way of finding (`find.py`, `lens.py`), not a pile of special cases.** It says nothing beforehand about how far a side may bow, how bright the room is or where the middle of the bend lies.

1. *Levels.* A small copy of the photo is cut at 24 brightnesses one after another. At some of them the black ring, or all of the code, is one dark patch with white round it. No level is singled out.
2. *Outline.* The rim of such a patch, all the way round, split at its four corners. However the sides bow, this is them.
3. *Bent.* A flat picture seen at an angle, through a lens that bends by r^2 and r^4 round a middle of its own, is laid through that rim. A patch that is something else doesn't fit.
4. *Walk.* Along the four sides at full size, three times, and the whole fitted again.

It takes 2 to 5 seconds.

**When it is used.** The usual way goes first. If the known cells agree better than 0.5 on what it found, nothing else is asked, and the reader does what `../trust/` does. If not, `find.py` looks too, and its answer is taken if the known cells agree on it by 0.05 more. In eight trial photos they always agreed better on it, and it was 0.06 to 0.21 cells off where the usual way was 0.4 to 1.5 off or found nothing (`lab/which-way.txt`). So it could go first for everything. It doesn't, because then old photos would no longer give the same numbers.

**Always an answer.** `lstsq` and `svd` never see an infinite number now. A cell whose sums are no numbers counts as not known. (Check: that sounds kinder than it is. One infinite number in one cell spoils all cells of that look. The reader gets over it once, at the first look. At every look, or once in the slow rounds, it costs the photo.) If the sums break down for good, it says "not read" and in which line. Last, a clock outside Python: half an hour without a word, and it prints where it stood and exits with 1 (no "not read" there). The longest silence in all our logs was under 6 minutes. **For whoever loads `read.py` into a program of their own (check):** the clock starts when it is loaded and goes on after the reading. After half an hour without a word from the reader it ends that program, in the middle of whatever it is doing. Call `faulthandler.cancel_dump_traceback_later()` after each read.

**The photo is cut out round the bowed sides,** if any cell with something in it would be left out otherwise.

**The recipe in a `.dng` is not used.** The finding does as well without it. The numbers published for one 15 Pro (`../raw/facts.md`) were tried as the lens itself (`asfile=1`): 4 of 4 read without the reader looking at them. A recipe that is wrong, or that is read the wrong way round, as we did once, can then do no harm.

## The numbers

### Finding alone (`find-count.sh`, `find-count.txt`)

Quick pretend photos, brightness only (`quick.py`): tablets, phones, Mac windows and monitors with reflections, from 5, 15 and 20 cm, with blur, noise, uneven light and a small ripple. Written down first, seeds never used before. "Within a cell" means all four corners.

| Photos | Usual way | With the two trial mends of `../raw/` | `find.py` |
|---|---|---|---|
| 200, everything by lot: from near, sides bowed by up to 15 cells either way (100) | 31 | 46 | **98** |
| the same 200: from 15 cm (25) | 12 | 12 | **23** |
| the same 200: from 20 cm (75) | 69 | 72 | **73** |
| from near, 15 cells inwards (40) | – | – | **40** |
| from near, 15 cells outwards (40) | – | – | **40** |
| tipped by 15 degrees (40) | – | – | **37** |
| turned by 25 degrees, the bend's middle 150 camera pixels off (40) | – | – | **40** |
| a phone's screen from 20 cm (40) | – | – | **34** |

- Off by more than a cell doesn't mean lost. The next step looks for the known cells up to 4 cells away. Of the 200, `find.py` was never more than 1.4 cells off at a corner and 3.0 inside. The usual way found nothing at all on 33 and was 2 cells off or more on 22.
- **Three photos were within a cell the usual way and not with `find.py`** (20064, 20108, 20164; 1.0 to 1.4 cells off).
- The phone's screen came out worse than I had written down (34 of 40, I expected 36 or more). The six are 1.0 to 1.4 cells off. A cell is 2.2 to 2.9 camera pixels there and the pretend ripple up to 2.
- **One photo of the 360 was not found:** 20289, a phone from near, tipped by 15 degrees. On its far side the 7 cells of white next to the code are so thin that they drown in the blur.

### Whole reads: the tries that had failed (`failed.jobs`, `failed.jsonl`)

| Seed | Screen | Photos | Bend | Known cells carry at the first look | Rounds | Seconds |
|---|---|---|---|---|---|---|
| 8501 | tablet | 3, careful, 1/40 s | inwards 10 | 0.45 | 3 | 596 |
| 8502 | exact Mac | 3, careful, 1/40 s | inwards 10 | 0.47 | 2 | 398 |
| 8515 | usual Mac | 1, likely | inwards 10 | 0.69 | 1 | 217 |
| 8516 | phone | 1, likely | inwards 10 | 0.78 | 0 | 59 |
| 8501 | tablet | 3, careful, 1/40 s | the 15 Pro's numbers | 0.45 | 3 | 381 |
| 8502 | exact Mac | 3, careful, 1/40 s | the 15 Pro's numbers | 0.47 | 2 | 408 |
| 8515 | usual Mac | 1, likely | the 15 Pro's numbers | 0.69 | 1 | 217 |
| 8516 | phone | 1, likely | the 15 Pro's numbers | 0.79 | 0 | 77 |
| 8507 | phone, 1000 nits | 1, likely | the same numbers the wrong way round | 0.84 | 0 | 69 |
| 8507 | the same, 1/40 s, white burned out | 1, likely | the same | 0.84 | 0 | 68 |

All ten read. p100 needs 0.668 of the bits; the rounds make up for some of it. The first line was started before the last change that matters to `find.py`; the others after it. Later only guards against broken numbers and files were added.
E76 says of 8516 that the code was cut off by 17 cells. It was not (check): a place file was read without the 37 and 30 cells by which the code is set in on the phone's page. The code was wholly in the photo (`check/lost-photo.txt`).
The second line of 8501 was read from two of its three photos (check). In the third the code runs 2 cells out of the photo at the bottom, and it was not found (`check/lost-photo.txt`).

### Whole reads: is anything different on old photos? (`same.jobs`, `same.jsonl`)

Both readers got the same files. 9014 (monitor), 9004 (exact Mac), 9101 (three photos of a phone), 8001 (raw, usual Mac, p100 and k100), 8003 (three raw, careful) and 8011 (raw, 20 cm): the same share carried at every step, the same rounds, the same end. Six are read by both and 8003 by neither.

Three more that the old one can't: 8017 and 8023, a phone's screen from 20 cm, raw: read in 3 and 5 rounds, as `../raw/read4.py` did. 8002, the photo on which the old one hung: **read** in 6 rounds (`../raw/read3.py` had fallen just short; here `find.py` gave it a better start, known cells 0.85 in place of 0.48).

### Whole reads: the fresh list (`fresh.jobs`, `fresh.jsonl`)

Written down before any line was run, and the programs frozen (`frozen.txt`). Every line, both readers, the same files.

| Seed | Screen | Photo | Sides | `../trust/` | This one | Known cells carry at the first look | Rounds | Seconds |
|---|---|---|---|---|---|---|---|---|
| 8601 | tablet | raw, 0.5x from 5 cm | inwards 5 | yes | yes | 0.73 | 1 | 141 |
| 8602 | exact Mac | raw, 0.5x from 5 cm | inwards 10 | **not found** | yes | 0.78 | 0 | 61 |
| 8603 | usual Mac | raw, 0.5x from 5 cm | inwards 15 | **not found** | yes | 0.66 | 1 | 248 |
| 8604 | phone | raw, 0.5x from 5 cm | outwards 5 | yes | yes | 0.82 | 0 | 64 |
| 8605 | tablet | raw, 0.5x from 5 cm | outwards 10 | **hung**, stopped after 30 minutes | yes | 0.70 | 1 | 134 |
| 8606 | exact Mac | raw, 0.5x from 5 cm | outwards 15 | **not found** | yes | 0.62 | 1 | 136 |
| 8607 | phone | raw, 1x from 20 cm | as before | **not found** | yes | 0.48 | 5 | 232 |
| 8608 | 24-inch monitor | ordinary, 1x from 15 cm | as before | yes | yes | 0.73 | 1 | 148 |
| 8609 | exact Mac | ordinary, 0.5x from 5 cm | as before | yes | yes | 0.58 | 2 | 122 |
| 8610 | tablet | ordinary, 0.5x from 5 cm | as before | yes | yes | 0.57 | 2 | 147 |
| 8611 | phone | three ordinary, 0.5x from 5 cm | as before | yes | yes | 0.50 | 15 | 797 |

Where both read, they came out with the same numbers, but for 8601: there the known cells agreed only 0.33 on what the usual way found, 0.85 on `find.py`'s, and that was taken (first look 0.732 in place of 0.730).
8605 was found the usual way by both. There the hang is the whole difference.

### Does it always end?

- **Sums spoilt on purpose** (`poison.py`, `lab/poison.txt`; one raw photo). An infinite number in all cells once, and a find that is no view of anything: read all the same. Infinite numbers in one cell in 50 again and again, weights that are no numbers, answers that are no numbers, a map that is no map: "not read", with the line. The sum that never comes back, put in by hand: ended by the clock.
- **Files without a code, or no pictures** (`no-code.py`, `no-code.txt`): black, white, noise, soft blobs, twelve black frames, 48 dark tiles, a tiny picture, a text, an empty file, half a picture, noise named `.dng`. All end in "not read" after 1 to 90 seconds. For the last one a line at the end of `read.py` was changed after the fresh list (`frozen.txt`).

## What still fails, and what is not known

- **Which bend a real phone has.** The bends of the tables below "The numbers" are smooth and go round one middle: r^2 and r^4 of our own choosing, and the one published recipe. That is the shape that `find.py` fits, so the 194 of 200 says how well it does on its own kind.
- **Other bends (check).** On 96 quick photos with r^6, a crooked lens, a ripple, a shaking hand or a curved monitor it always found something. All corners were within a cell on 52, and the inside within the 4 cells that the next step can put right on 88 (the usual way: 5 and 62, and nothing found on 15). It is weakest if the bend waves and has its middle 200 to 450 camera pixels off: 0 and 8 of 12. Of the four worst bends of thirty, picked on purpose, three were read and one was not (8664: the known cells agree only 0.13 on what it found, and below 0.25 the reader gives up).
- Another phone's screen from near, tipped by 15 degrees or more, can stay unfound: one of the five such photos in the count.
- Finding is not reading. A careful raw photo at 1/120 s (8003) is found by both readers and read by neither.
- About 2 cells of white have to be in the photo all round the code. 2.3 cells were enough. With one cell left, or with 2 cells or more of the code outside, nothing is found, as before (check). A thumb is another matter: over a corner (25 cells) or over the middle of a side (40 cells) the code was found and read, one try each. `../trust/` read the second and not the first.
- If one of several files is no picture, the answer is "not read", even if the others would do. As before (check).
- A wall of 48 dark tiles kept the finding busy for a minute and a half. There is no limit to that but the clock.
- The sums can still break down for good. Then the photo is lost, with an answer.
- The two pretend cameras of the whole reads have one ripple and one kind of screen edge each. No case or thumb lay in the photo.

## Files

| | |
|---|---|
| `read.py`, `find.py`, `lens.py` | the reader, the finding, the bend |
| `find-test.py`, `quick.py`, `find-count.sh`, `find-count.txt` | the finding alone, its quick photos, the count. `find-dev.txt`, `lab/find-tries.txt`: tries on old seeds while it was made |
| `trial.py`, `bends.py` | whole reads; the raw camera with a bend of any size |
| `failed.jobs`, `same.jobs`, `fresh.jobs` and their `.jsonl` | the lists and every result |
| `hang.py`, `hang.txt`, `poison.py`, `no-code.py`, `no-code.txt` | does it end? |
| `lab/` | `which-way.py`: the two ways side by side on eight photos; `corners-only.py`: without the fourth mend |
| `frozen.txt` | checksums of the programs before the fresh list |
| `check/` | the check. `results.txt` says it all in short; `wild.py` makes the other bends, `find-wild.txt` and `find-waves.txt` are the finding on them, `fresh.jobs` and `harder.jobs` whole reads, `which-way.txt` old photos; `nonsense.txt`, `poison2.txt`, `clock.txt`: does it end? |
