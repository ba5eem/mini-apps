# The reader, six times faster and with half the memory

26 December 2026. **The photos are pretend ones (simulated). The seconds and the memory are measured, on one core of a shared computer. No phone was used.** What this folder says about an iPhone is worked out, not measured.

**Checked by somebody else** (`check/`), who tried to refute it and could not. What he put right is marked (check).

`read.py` here does what [`../anylens/read.py`](../anylens/README.md) does, with its slow steps in C. It gets the photos and nothing else, and is called the same way:

```bash
python3 read.py photo [photo ...] [out.bin]
```

## The answer

| | Before | Now | The aim |
|---|---|---|---|
| An easy photo, one core, seconds of work | 165 | **19** (22 in a busier hour) | 15 or less. **Not reached** |
| The most memory for it | 1,265 MB | **609 MB** | under 700. Reached |
| A hard photo that is read (raw, six rounds) | 251 | **39** | a third. Reached |
| A hard photo that is not read | 442 | **74** | a third. Reached |
| Three photos | 452 to 480 | **72 to 84** | a third. Reached |

One thread, and seconds of the processor. With two, the easy photo takes 13 to 14 s by the clock and the hard raw one 24.5 s. The C was compiled before. **The first time, add 7 to 8 s for that (check),** and each time if you don't use `KEEP=folder`.

- **The answers are the same.** 17 old sets of photos of every kind were read again by both. The same 15 were read, every byte right, and the same 2 were not.
- **On 29 other sets it lost none and won two (check).** Most of them were chosen near the limit. The old reader read 22, this one the same 22 and two more. See below.
- **It is 4 to 9 times faster,** 6 in the middle. In the check, one reader straight after the other: 4.0 to 7.9 times, 5.5 in the middle.
- **On an iPhone the easy photo would take about 10 to 25 s on one core, my estimate.** With both big cores and the graphics chip "well under half a minute" looks within reach for one photo. For three photos it is not, unless most of the work goes to the graphics chip. Nobody has tried any of it. See the end.

## Before and after, photo by photo

Measured: seconds one core worked (`cpu`), and the most memory. The computer was shared, with one to three other heavy programs; the load was 2 to 3 for the old reader and 3 to 4 for the new one, so the new one is if anything a little faster than this. That is not quite so for the easy photo (check): both readers in the same half hour, with one other program running, took 137 and 139 s, and 18 and 21 s. That is 7 times, not 8.6. `python3 table.py` prints the table with the full names.

| Photo | Before | Now | Seconds before | Seconds now | Times faster | MB before | MB now |
|---|---|---|---|---|---|---|---|
| Mac, exact, close-up (the easy one, "e") | read, 2 rounds | read, 2 | 165 | 19 | 8.6 | 1265 | 609 |
| Mac, usual, close-up (hard, "u") | not read, 10 | not read, 9 | 442 | 74 | 6.0 | 1442 | 745 |
| Tablet, close-up (9009) | read, 3 | read, 3 | 152 | 20 | 7.6 | 1226 | 619 |
| Tablet, close-up, soft colour (9008) | read, 4 | read, 4 | 189 | 26 | 7.2 | 1242 | 617 |
| Monitor, 1x from 15 cm (9111) | read, 0 | read, 0 | 48 | 8 | 6.0 | 614 | 580 |
| Monitor, soft colour (9113) | read, 1 | read, 1 | 131 | 24 | 5.5 | 1411 | 676 |
| Monitor, soft colour (9114) | not read, 8 | not read, 7 | 202 | 30 | 6.7 | 1211 | 626 |
| Three photos of a phone (9101) | read, 4 | read, 3 | 452 | 84 | 5.4 | 2168 | 1074 |
| Three photos of a usual Mac (9121) | read, 1 | read, 1 | 480 | 72 | 6.7 | 1878 | 931 |
| Raw: Mac, usual, close-up (8001) | read, 1 | read, 1 | 196 | 33 | 6.0 | 1582 | 680 |
| Raw: the same, code k100 (8001) | read, 2 | read, 2 | 236 | 55 | 4.3 | 1570 | 862 |
| Raw: Mac, exact, close-up, 1/40 s (8003) | read, 8 | read, 6 | 241 | 39 | 6.2 | 1427 | 637 |
| Raw: the same (8015) | read, 7 | read, 6 | 251 | 39 | 6.4 | 1429 | 646 |
| Raw: Mac, exact, 1x from 20 cm (8011) | read, 0 | read, 0 | 45 | 6 | 7.5 | 630 | 498 |
| Raw: Mac, usual, 20 cm (8012) | read, 2 | read, 2 | 183 | 36 | 5.1 | 1237 | 690 |
| Raw: phone, 20 cm (8017) | read, 3 | read, 3 | 206 | 36 | 5.6 | 1095 | 566 |
| Raw: bent by the lens (8602) | read, 0 | read, 0 | 57 | 11 | 5.4 | 827 | 613 |

**Under 700 MB:** 13 of the 14 single photos of p100. Not the hard "u" (745), not k100 (862), not three photos at once (931 and 1,074).

**Not under 700 MB for every other photo (check).** 9 of 24 other single photos of p100 took more, 762 MB at the most: all five of a Mac at its usual setting, and four of the six of a monitor. Three photos took up to 1,083 MB, and an ordinary QR code, which is no code of ours, 1,049 (the old reader the same).

## The check: 29 other sets, one reader straight after the other

The list was written before any was read (`check/count.jobs`). Simulated photos; seconds of the processor and memory measured; the load was 2 to 4. `python3 check/table.py` prints every line.

| Kind | Sets | Read by the old | by this one | Times faster | MB old | MB now |
|---|---|---|---|---|---|---|
| Easy, ordinary photo | 2 | 2 | 2 | 6.9, 7.9 | 616, 1278 | 564, 626 |
| Ordinary close-ups and photos of a monitor, near the limit | 9 | 5 | 5 | 4.0 to 7.2 | 1205 to 1436 | 617 to 762 |
| Raw close-ups, near the limit | 6 | 5 | 6 | 4.8 to 7.9 | 1390 to 1604 | 659 to 736 |
| Raw, from 20 cm | 4 | 4 | 4 | 4.4 to 5.9 | 1038 to 1078 | 557 to 582 |
| Raw, sides bent by the lens | 3 | 3 | 3 | 5.0 to 5.5 | 1320 to 1804 | 638 to 757 |
| Three photos | 5 | 3 | 4 | 4.8 to 5.9 | 1399 to 2571 | 739 to 1083 |
| **All** | **29** | **22** | **24** | **4.0 to 7.9** | | |

- **No wrong bytes, and none lost.** The two that only this one read: three raw photos of an exact Mac (8003), and one raw photo at 1/50 s (9304). It read each again with two other draws of pixels, 3 of 3. The old one read 8003 in 0 of 2 draws and 9304 in 1 of 2 (then after 38 rounds and 646 s).
- **Its guesses are worth a little more:** 0.0045 of a coded bit in the mean after the last look at the pixels, better on 26 of 28, at worst 0.0011 less. The gain is with raw close-ups and with several photos (0.002 to 0.027). With single ordinary ones and with raw ones from 20 cm both are the same to 0.002.
- So near the limit it wins a photo now and then. Two in 29 is no rate.

**Does it always end?** Yes, in all that was tried. The 31 odd files of `../anylens/check/` (black, an ordinary QR code, cut off, out of focus, raw files that are all dark or all full, several photos with a bad one among them) had the same end as with the old reader, in 13 to 91 s with about 8 s of compiling in it. Sums spoilt on purpose in 11 ways: always an answer, never wrong bytes. Nine of the ways were tried with the old reader too: both gave up on all nine.

**Do the C functions stay inside their arrays?** Yes, in all that was tried. The C was built with `-fsanitize=address,undefined`, for this processor and once more without its instructions of 512 bits, and read six kinds of photos, and `test.py` ran with it on two: not one complaint. That tool does not see the masked loads and stores of 512 bits. So `check/fence.c` puts a page that may not be touched behind every array, and then in front: six photos each way, all read, no step outside. Places that are no numbers are another matter, see "Not solved".

## Before and after, step by step

Seconds by the clock (measured) and the most memory up to the end of the step. The two photos: the easy one and the raw one of 8015. This was another run than the one above, so the sums differ a little.

| Step | Easy: before | now | MB before | now | Raw: before | now | MB before | now |
|---|---|---|---|---|---|---|---|---|
| Open the photo | 1.1 | 0.8 | 241 | 206 | 0.6 | 0.5 | 562 | 412 |
| Find the code, level its light | 2.5 | 0.6 | 391 | 383 | 2.2 | 0.6 | 562 | 493 |
| Place the cells | **62.1** | **4.8** | 714 | 568 | **61.8** | **4.2** | 788 | 582 |
| Ask the error-correcting code for the first time | 3.6 | 0.2 | 714 | 568 | 3.4 | 0.3 | 788 | 582 |
| Take out the pixels, look for a repeat | 7.6 | 0.8 | 903 | 568 | 9.2 | 0.9 | 1144 | 582 |
| Learn and judge in the middle | 7.8 | 1.5 | 975 | 568 | 10.6 | 2.0 | 1144 | 582 |
| Learn and judge the whole picture | **47.4** | **6.4** | 1264 | 605 | **72.4** | **14.8** | 1397 | 612 |
| The error-correcting code | 3.6 | 1.1 | 1264 | 612 | 15.8 | 3.8 | 1408 | 643 |
| Judge again with what the code says | 2.3 | 0.4 | 1264 | 612 | 42.7 | 9.1 | 1408 | 643 |
| All | 138 | 16.6 | 1264 | 612 | 219 | 36.2 | 1408 | 643 |

**Where the memory is highest now:** in the look at the whole picture and in the code after it. But 568 of the 612 MB are already there when the cells are placed.

It was 155 s with the profiler, in the first look that this work began with.

## What was replaced

63 functions, by name, in the place of the old ones while the program runs. No other file was changed. Whatever calls these names, or builds on these classes, gets the quick ones.

| In | Names |
|---|---|
| (folders beside this one) `final/read.py` | `around`, `solve`, `use` (in `lean.py`'s form); `Reader.settle`, `judge`, `bend`, `answers`, `finish`, `levels`; `Guess.__init__`, `chance`; `Correct.run` |
| `final/frame.py` | `terms`, `patches`, `sides` |
| `final/glass.py` | `repeat`, `Grid.both`, `Look.left` |
| `final/pixels.py` | `gather`, `times`, `exact`, `window`; `Shot.__init__`, `through`, `learn`, `gather`; `Screen.show`; `Joint.judge`, `together`, `errors`, `chances`, `tune`, `pass_on`, `out`, `look` |
| `final/rounds.py` | `carried`, `Bits.score` |
| `reader/lean.py` | `open_photo`; `Shot.__init__`, `noise` |
| `reader/places.py` | `Places.__call__`; `Known.looks`, `teach`, `guesses`, `see`, `slopes`, `surface`, `sums`, `search` |
| `reader/read.py` | `Reader.cut_out`, `light`, `brightness`, `level_out` |
| `trust/judge.py` | `spot`; `Shot.noise`, `add_up`; `Joint.mend` |
| `anylens/` | `find.py`'s `coarse`; and over the last `Joint`: `look`, `judge`, `tune`, `pass_on`, which give up sooner (see below) |
| `../../wave/ldpc.py` | `Code.__init__` (lists of 32 bits, not 64) |

**When somebody changes an old function,** the quick one no longer does the same. So `known.json` has a mark of the text of each. One that is not as it was is left as it is, and `read.py` says which. After a look at the change, `MARKS=write python3 read.py` takes in the new text.

**Under other readers.** `BASE=../weights/read.py python3 read.py photo` puts the quick functions under another reader. Tried, all read with the right bytes:

| Reader | Photo | Before | Now |
|---|---|---|---|
| `../weights/read.py` | the easy one | 151 s | 36 s |
| | raw, 20 cm (8012) | 188 s | 61 s |
| `../stronger/read.py` | the easy one, and 9113 | not timed | 20 and 24 s |
| `../joint/read.py` | 9111 | not timed | 8 s |
| `../joint/read.py` as it was on the evening of the 26th (check) | the easy one | not timed | 36 s, and 935 MB |

`weights/` learns in a way of its own, which stays slow. z100, the stronger code, was not tried here. Its decoder is C already.

**Without a compiler** the old functions run. Tried once (`NO_FAST=1`, 9111): read, 54 s. **On a computer that has no compiler at all it takes longer than before (check),** because the old reader's own C is missing too: the easy photo was read, right bytes, in 247 s and 1,613 MB, against 137 s and 1,267 MB for the old reader with a compiler. With clang, which is what a Mac has, it is as fast as with gcc, and the bytes are right (measured here on Linux, `results/compilers.txt`). That needed a last change to the C, after the counts above: the same sums, written so that clang takes them too. Three photos were read again with it, bytes right.

## What is not the same, and that nothing is lost

Most quick functions give the old numbers to five digits or more. These do less, on purpose:

| What | How | Saves |
|---|---|---|
| The photo, and the big table of what each cell has to do with its neighbours, are held in 16 bits | three digits and a bit | memory |
| `learn` puts pixels into one heap that lie alike in a cell and in the same of 12 x 12 squares of the picture | 8 x 8 heaps a cell; 20 x 20 where the weights do not change over the picture | time |
| | in return it learns from three times as many pixels | |
| `add_up` works the slowly changing weights out once for 4 x 4 cells | | time |
| `judge` stops at 1 % left over and not at 0.2 % | 8 steps in place of 14 | time |

And this is left out:

| Work not done | Why nothing is lost |
|---|---|
| The code is not asked for the first time if the guesses say they hold 0.03 less than it needs | In 718 old readings of p100 it never held there when the known cells carried less than 0.708. The rate is 0.668 |
| The whole picture is first tried with the weights from the middle. That is given up after a third of it if it goes far worse than the middle did | Those weights were thrown away afterwards in any case |
| The weights are not learnt again if the known cells already carry 0.10 more than the code needs | In 1,254 old readings that was enough for the code 221 times of 221 |
| Copies in 64 bits of photo, pixels and lists | The sums do not need them |
| The places of all camera pixels at once | Worked out row by row |
| What a screen shows outside the patch that is looked at | Nobody looks |

**The proof.** "Read or not" is a coarse measure. So [`lab/worth.py`](lab/worth.py) says what the reader's guesses for all 1.2 million coded bits are really worth, by the true bytes. The rate is 0.668 of a bit. The reader learns from a random choice of pixels, and another choice alone moves these numbers by up to 0.004. Shown: after the last look at the pixels, and after the first round with the code.

| Photo | Old | Old, other pixels | Quick |
|---|---|---|---|
| Raw, exact Mac (8015) | 0.630, 0.657 | 0.626, 0.653 | 0.634, 0.663 |
| Raw, exact Mac (8003) | 0.627, 0.653 | | 0.632, 0.662 |
| Raw, usual Mac, 20 cm (8012) | 0.711, 0.769 | | 0.712, 0.769 |
| Monitor, not read (9114) | 0.625, 0.647 | 0.624, 0.647 | 0.624, 0.647 |
| Tablet (9008) | 0.658, 0.696 | 0.657, 0.695 | 0.658, 0.696 |

**It was not so at first.** The first quick version read the same photos, but its guesses were worth 0.001 to 0.005 less, and it took nine rounds where the old one took seven. Three short cuts were to blame. The slopes of the photo were kept while the cells moved a little: taken back. The heaps in `learn` were too coarse, above all for a usual Mac: made finer. What was still missing came back with three times the pixels, which cost next to nothing now. The old counts are kept in `results/`.

**Each function against the old one** ([`test.py`](test.py)): the old reader reads a photo, and at some calls both do the same work on the same numbers. Usual difference, as a share of how much the numbers vary:

| Functions | Difference |
|---|---|
| Places, slopes, straight-line fits, finding the sides | 0.00001 or less; `see` 0.005 |
| Light of the photo, levelled | 0.0007 (16 bits) |
| Which level a cell has | 0.00001 |
| What a screen shows | 0.0004; its spread 0.006 |
| The noise map | 0.004 or less |
| The sums over all pixels | 0.011 or less; what each pixel is off by, 0.04 or less |
| The learnt weights | 0.05 to 0.19. Other heaps, and much of it in weights that hardly matter |
| Judging the cells | 0.006 (it stops sooner) |
| Handing on what the cells know | 0.001 |
| The code's decoder | 0.005 to 0.008 where many passes add up. The same number of passes |

The biggest single differences are in `results/tests.txt`, with the seconds of both, for two ordinary photos, two raw ones and a set of three. A small function that is only called by another one was compared as a part of that one.

## What still takes the time

The easy photo, 17 to 18 s. C takes 12.9 s of it, measured function by function. The sums and the traffic are counted (`sums.py`).

| C function | Seconds | Thousand million sums | GB from far memory |
|---|---|---|---|
| `add_up`: what every pixel says about its 25 cells | 2.3 | 102 | 12 |
| `around`: looking the photo up at places | 1.9 | 6 | 0.4 |
| `lesson`: learning how a cell looks | 1.6 | 13 | 1 |
| `middles`: solving for all cells together | 1.4 | 18 | 17 |
| `passes`: the error-correcting code | 1.1 | 8 | 18 |
| `gram`: straight-line fits | 0.8 | 26 | 2 |
| `nearby`: each cell among its neighbours | 0.7 | 6 | 1 |
| All others | 3.1 | 10 | 1 |
| Python and numpy round it | 5 | not counted | |

The last line has 0.8 s to decode the HEIC file. The hard raw photo has 433 thousand million sums and 142 GB, the hard "u" 973 and 237 (computed).

**Not built in, and it would save about half a second.** From the old logs: a surface of order 8 was never kept when order 7 had won less than 2 sigma (0 of 790). Order 7 was never kept when order 6 had lost more than 1 sigma (0 of 97). A net held as loosely as 0.001 was never kept (0 of 1,890).

## Threads

`THREADS=2` in the environment. Measured by the clock, with two or three other programs running (load 2 to 4), so about two cores were free:

| | 1 thread | 2 | 4 |
|---|---|---|---|
| The easy photo | 17.5 to 18.8 s | **12.9 to 14.3** | 13.6 to 16.5 |
| The hard raw one | 34.9 to 37.1 s | **24.5 to 24.8** | 24.3 to 26.4 |

Two threads give 1.3 to 1.5 times. What four give cannot be said from this: there were no four free cores. The 5 s of Python do not share out.

## On an iPhone

**Nothing here was run on a phone.** The phones that can take the close-up are the 13 Pro, 14 Pro, 15 Pro, the 16s but not the 16e, the 17s and the 18 Pro ([`../README.md`](../README.md)).

**This computer:** an Intel Xeon of the Sapphire or Emerald Rapids kind, sold as 2.1 GHz, running at 2.84 GHz (measured). It multiplies and adds 32 numbers of 32 bits a clock tick (computed), and 58 to 71 thousand million a second in big matrix products (measured).

**A phone's core,** by others' numbers:

| | Geekbench 6, one core | |
|---|---|---|
| This kind of Xeon at 2.1 to 2.3 GHz | 1,894 and 2,093 | [one run](https://browser.geekbench.com/v6/cpu/17207088), [another](https://browser.geekbench.com/v6/cpu/baseline/9937261), both read only in a search result. Other rented ones of its kind got 1,100 to 1,400 |
| iPhone 13 Pro, A15 | 2,341 | [everymac.com](https://everymac.com/apple-benchmarks/all-iphone-pro-benchmarks.html), averages, for this line and the next four |
| 14 Pro, A16 | 2,624 | |
| 15 Pro, A17 Pro | 2,878 | |
| 16 Pro, A18 Pro | 3,307 | |
| 17 Pro, A19 Pro | 3,765 | |

So a phone's big core is 1.1 to 2 times as fast as this one in everyday work. But the C here leans on numbers 512 bits wide, which a phone has not. Its core does four of 128 bits at a time ([Dougall Johnson's measurements of the M1's big core](https://dougallj.github.io/applecpu/firestorm-simd.html), the same as the A14's; that the later ones are no wider is taken for granted), so 16 sums a tick, half of what this one does. (The page of AnandTech that stood here is gone from the web, check.) To see what that costs, the same C was made for a processor with 256 bits, which also does 16 a tick. **Measured: the easy photo 34 s in place of 17 to 20, the hard raw one 73 in place of 36 to 50.**

That gives two estimates for one core of a 15 Pro (computed):

| | By Geekbench (too kind) | By the clock, 3.78 GHz, from the 256-bit run (rather harsh, but no upper limit: a hot phone slows down) |
|---|---|---|
| The easy photo | 12 to 14 s | 26 s |
| A hard raw one | 25 to 30 s | 55 s |
| Three photos | 50 to 60 s | 110 to 125 s |

An A15 would take about a quarter longer, an A19 Pro about a quarter less. A program written for the phone would lose most of the 5 s of Python, and the phone decodes HEIC in hardware. So I expect **10 to 25 s for an easy photo on one core, and 7 to 18 s on both big cores** (1.4 times, as here). I am fairly sure of the order of size, and not of the factor of two inside it. How long a phone keeps its full speed is not in these numbers.

**Memory traffic is not the limit.** The easy photo moves about 52 GB (computed). An A15's memory gives 34 GB/s and an A17 Pro's 51 at the most ([lowendmac.com](https://lowendmac.com/2026/apple-a15-bionic-tech-specs/), [A17 Pro](https://lowendmac.com/2026/apple-a17-pro-tech-specs/)), so 1 to 1.5 s at the least.

**The graphics chip** of an A17 Pro does about a million million sums a second at best (published as 1.8 to 2.1 TFLOPS by [cpu-monkey](https://www.cpu-monkey.com/en/cpu-apple_a17_pro) and on the lowendmac page above, two operations to a sum). All 189 thousand million counted sums would be 0.2 s of that; a tenth of its best would do. What suits it:

- `add_up`, `lesson`, `guess`: each pixel by itself, a million and more of them, then a sum. The greater part of the work.
- `around`, `see`, `light`, `level_out`: looking a photo up at places is what it was built for.
- `middles`: the same sum over neighbours for each cell, again and again.
- `nearby`: 140,000 small systems of equations, all alike.
- `likely` and the smooth noise: each cell by itself.

`gram` and the end of `lesson` are products of big matrices, which Apple's Accelerate library does on a unit of its own. I found no measured speed of it on a phone. The code's decoder goes from check to check, each using what the last one said, and would have to be written in another way for the graphics chip; at 1 s it can stay where it is.

With those steps there, I would guess 3 to 8 s for an easy photo and 5 to 20 s for a hard one or for three. **That is a guess. Nothing was tried.**

**Memory.** Of the 609 MB, 106 are Python and its libraries before a photo is opened (measured), so the reader itself needs about 500. Apple publishes no limit for an app. One developer reports 2.2 to 2.3 GB for an app on an iPhone 13 with 4 GB, under iOS 15, with a permission to ask for; nobody answered ([Apple's forum](https://developer.apple.com/forums/thread/702400)). The Pro phones have more. So one photo should fit, and perhaps three.

## Not solved

- **15 s on one core here was not reached.** It takes 17 to 19.
- k100, several photos, and about a third of the single photos in the check take more than 700 MB.
- **Places that are no numbers (found by the check, mended since).** If the map of the places held a number that is none, two of the C functions (`pixels_of`, `spots8` in `photo.c`) read outside their arrays, and Python ended by signal 11. The line that should stop it is there, but `-ffast-math` lets the compiler leave it out. It was shown by calling the functions alone; no whole read came to it. Now the places are looked at with `np.isfinite` before the call, and the old function takes that step if one is no number. With such a number put in right before each call the easy photo is read with the right bytes. Without the mend the same runs end by signal 11 (`check/mended.py`, `check/mended.txt`).
- **A file that is no picture** ends with "not read: ...", as with `../anylens/read.py` (it did not until the check found it).
- A phone was never used, nor Swift, nor a graphics chip. The C compiles for an Apple processor (clang, `apple-m1`) but has never run on one.
- On an old processor without instructions for numbers of 16 bits it reads right and takes 7 minutes, longer than the old reader. Nearly all x86 processors since about 2013 have them, and so have Apple's.
- The reader is hardly better at reading. What it did not read of the 17 old sets it does not read now. Of the 29 sets of the check it read two more.
- What 4 free cores give was not measured. With 4 threads and about three free cores the easy photo took 12.5 and 12.9 s by the clock, with 2 threads 13.3 and 13.6 (check).

## Files

| File | What |
|---|---|
| `read.py` | the reader. `BASE=` another reader, `THREADS=`, `KEEP=folder` keeps the compiled files (5 s), `NO_FAST=1` the old functions, `QUICK="-learn"` leaves some out |
| `quick.py`, `known.json` | puts the functions in place; the marks of the old ones |
| `photo.c`, `fits.c`, `cells.c`, `code.c`, `sixteen.h` | the photo and the places; fits; pixels, screens and cells; the code |
| `test.py` | each function against the old one |
| `count.py`, `table.py` | reads sets of photos made earlier; the table |
| `sums.py` | counts sums and memory traffic |
| `check/` | the check, by somebody else. `count.jobs` the list, `count.jsonl` both readers on it, `again.jsonl` other draws, `table.py` the tables, `run.py` and `keep.py` how it was done; `clock.txt` times on a quieter computer, without a compiler and with threads; `nonsense.txt` files without a code; `poison.py`, `poison.txt` sums spoilt on purpose; `bounds.txt`, `alone.py`, `fence.c`, `fence.txt` do the C functions stay inside their arrays; `frozen.txt` checksums |
| `lab/` | `worth.py` what the guesses are worth, `wide.py` the C for another processor, `stages.py` the table by step |
| `results/` | `before.jsonl`, `after.jsonl` the counts; `after-first-settings.jsonl` (with the loss), `after-second-settings.jsonl` (with a loss for a usual Mac at 20 cm); `worth.jsonl` every try of `worth.py`, also the failed ones; `tests.txt` every function against the old one; `stages.txt`, `sums.txt`, `threads.txt`, `wide.txt`, `compilers.txt`; `old-logs.txt` what the old logs said |

The photos are not kept here. `../recount/trial.py`, `../raw/trial.py` and `../anylens/trial.py` make them again from their seeds, which are the numbers above. "e" and "u" came from elsewhere, and "u" came without its true bytes.
