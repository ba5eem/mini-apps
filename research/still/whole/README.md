# One whole reader

26 December 2026. **The photos are pretend ones (simulated). The seconds and the memory are measured, on one core of a shared computer.** No phone was used, and no real photo of a 100,000-byte code exists.

**Yes: there is one reader now for all of it, and it loses nothing.** It finds the code through a lens that bends it and always ends (`../anylens/`). It learns with the better weights (`../weights/`) and knows the stronger code z100 (`../stronger/`). It takes ordinary and raw photos, from near and far, one or several. And it is quick (`../quick/`).

```bash
python3 read.py photo [photo ...] [out.bin]        # .heic .jpg .png, or a raw .dng
KEEP=folder python3 read.py photo out.bin          # keeps the compiled C, which saves about 20 s from the second time on
```

It ends with exit 0 and "read 100128 bytes, SHA-256 matches", or with exit 1 and "not read".

## The answer

| | The older readers | This one | The aim |
|---|---|---|---|
| Old photos and sets, nine of them near the limit | 19 of 20 | **19 of 20, the same ones** (the first version 18, see below) | nothing lost. Reached |
| The easy photo, seconds of one core | 36 (`../joint/` with `../quick/` under it) | **16 to 21** | 20. Reached, but for a busy hour |
| A hard photo: seven rounds, code z100 (9209) | 614, or 354 with `../quick/` | **88 to 101** | 90. **Reached only at the best** |
| The most memory, one photo of p100 or z100 | 2,175 MB | **793 MB**, 604 at the least | under 800. Reached |
| One photo of k100 | 1,580 MB | 841 and 888 MB | under 800. **Missed** |
| Three photos | 2,952 MB | 1,257 MB | none set |

- **3 to 8 times faster than the reader that did best before,** 6 in the middle, with less than half the memory in most cases.
- **The guesses are as good.** What they are worth by the true bytes after the last look at the pixels differs from `../joint/` by -0.004 to +0.002 of a bit, -0.0004 in the middle. On raw photos they are worth 0.002 to 0.035 more than those of `../anylens/`, which does not have the better weights.
- **No wrong bytes** in any of it, and it always ended.

## Before and after, photo by photo

The list, [`lab/compare.jobs`](lab/compare.jobs), was written before any line of it was run, with what I expected. "Before" is the reader that did best with that kind of photo: `../joint/read.py` as it is, or `../anylens/read.py` for raw photos and bent ones. Both got the very same photo file. "Limit" marks photos near the limit. Those were read with three draws of the pixels that are learnt from (3 is the reader's own, then 4 and 5), and all three came out alike each time.

| Photo | Limit | Before | Now | Seconds before | Now | Times faster | MB before | Now |
|---|---|---|---|---|---|---|---|---|
| Mac, usual, close-up, z100 (9201) |  | read, 2 | read, 2 | 422 | 55 | 7.6 | 1984 | 691 |
| The same, soft colour 2.2 (9209) | yes | read, 7 | read, 7 | 614 | 93 | 6.6 | 2058 | 718 |
| Mac, exact, a quarter of the light, z100 (9215) | yes | read, 6 | read, 6 | 332 | 43 | 7.7 | 1685 | 635 |
| Mac, usual, colour 2.2, z100 (9218) | yes | read, 18 | read, 67 | 749 | 238 | 3.1 | 2148 | 728 |
| The same (9220) | yes | read, 9 | read, 9 | 682 | 111 | 6.2 | 2175 | 722 |
| The same (9208) | yes | not read, 27 | not read, 69 | 727 | 147 | 4.9 | 2102 | 718 |
| Monitor, 1x from 15 cm, colour 2.2, z100 (9210) |  | read, 1 | read, 1 | 167 | 26 | 6.5 | 1466 | 651 |
| Three photos of a phone, colour 2.2, z100 (9217) |  | read, 2 | read, 2 | 774 | 152 | 5.1 | 2952 | 1257 |
| Phone, tipped by 10 degrees, p100 (9324) | yes | read, 11 | read, 11 | 524 | 84 | 6.2 | 1735 | 789 |
| The harsher camera, phone, z100 (9331) |  | read, 4 | read, 4 | 298 | 45 | 6.6 | 1868 | 650 |
| The harsher camera, exact Mac, z100 (9344) | yes | read, 5 | read, 5 | 356 | 54 | 6.6 | 1876 | 663 |
| Tablet with every flaw, p100 (3504) | yes | read, 16 | read, 16 | 400 | 67 | 6.0 | 1752 | 689 |
| Mac, exact, from 20 cm, k100 (3541) |  | read, 25 | read, 27 | 643 | 87 | 7.4 | 1471 | 888 |
| Mac, usual, one photo from near and one from 20 cm, k100 (4091) |  | read, 4 | read, 4 | 805 | 142 | 5.7 | 2036 | 1044 |
| Phone, 2x button, p100 (6031) | yes | read, 3 | read, 3 | 244 | 45 | 5.5 | 1844 | 780 |
| Raw: Mac, exact, 1/40 s, p100 (8015) | yes | read, 3 | read, 3 | 261 | 36 | 7.2 | 1644 | 750 |
| Raw: phone from 20 cm, p100 (8017) |  | read, 3 | read, 3 | 183 | 36 | 5.0 | 1112 | 624 |
| Raw: Mac, usual, close-up, k100 (8001) |  | read, 2 | read, 2 | 214 | 65 | 3.3 | 1580 | 841 |
| Raw: sides bent inwards, p100 (8602) |  | read, 0 | read, 0 | 54 | 13 | 4.3 | 823 | 604 |
| Raw: sides bent in waves, p100 (8653) |  | read, 2 | read, 1 | 212 | 54 | 3.9 | 1595 | 691 |

(Photos simulated, seconds and memory measured. The load of the computer was 2 to 5, with four cores.) `python3 lab/table.py lab/compare.jsonl` and `lab/final.jsonl` print every line, with what the guesses were worth.

**What I had expected** and what came: the same photos read (yes), but for one or two limit lines where the draw decides (there was one, 9218, but no draw helped; see below, it is mended). A quarter to a fifth of the time (it was a sixth). Less than half the memory (a little more than that for raw photos and k100).

## One thing about reading is new: a narrow vote is tried both ways

Everything else here only joins what was there, or makes it quicker. This I had to add, because the first version lost a photo.

- **What happened.** `../joint/` reads 9218 after 18 rounds. The first version of this reader did not, in three draws of three, though its guesses were worth a little *more* after the first looks.
- **Why.** `../weights/finer.py` asks the known cells once whether the three colours of a pixel should be taken apart. The rule is yes if they then carry .0020 of a bit more. In `../joint/` they carried .0014 and .0019 more with two draws, so no. Here it was .0023 to .0036, so yes. And with yes this photo gets stuck at 0.68.
- **It is the vote and not the C.** With the vote always no, this reader reads 9218 in all three draws, after 12 rounds. With the vote always yes, `../joint/` does not read it either ([`lab/vote.jobs`](lab/vote.jobs), all lines in `vote.jsonl`).
- **No is not always right.** On a tablet (3504) yes is read, in two draws of two, and no is not. On 9208, which nobody reads, yes comes further. Of five more photos no was better on one and yes on four ([`lab/vote2.jobs`](lab/vote2.jobs)). So the first look cannot tell.
- **So both ways are tried.** If the vote was won or lost by less than .01, the other state is held on to. If the rounds end with nothing, they are made once more from there. 9218 is now read in three draws of three, after 49 to 67 rounds in all and 215 to 238 s. It costs a photo that is not read about 10 to 40 s more, and one that is read nothing.

`QUICK="-vote"` leaves this out. [`lab/compare.jsonl`](lab/compare.jsonl) has the version before it, [`lab/final.jsonl`](lab/final.jsonl) the one that is here now ("mark" says which).

## Which part does what

`read.py` loads them in this order. Each replaces steps of the ones above it. At the start it checks that every change sits where it should, and stops if not.

| Part | What it brings |
|---|---|
| `../anylens/read.py` (E77) | finds the code whatever the lens did, never waits for ever, gives a reason when it gives up. Stands on `../trust/`, `../reader/`, `../final/` |
| `LIMIT = 4` | the rule of `../trust/other/read.py` for photos with few camera pixels to a cell |
| `../stronger/read.py` | z100, the stronger code of the same 100,128 bytes, and more patient rounds for it. p100 and k100 as before |
| `../weights/finer.py` | better weights, for every size |
| `../quick/quick.py` (E78) | 63 slow functions in C |
| `swift.py`, `fine.c`, `light.c` | here: what was new and slow in `../weights/` and `../stronger/`, in C |
| `vote()` in `read.py` | here: a narrow vote both ways |
| the mend in `read.py` | from `../raw/read2.py`: photosites of a raw photo that show a wrong number are filled in. 0.4 s, no more memory |

## What is quicker, and how it was tried

`test.py` gives every new function the same true calls as the old one while a photo is read. Seconds on the same calls, on three photos (9209, 9215, and the raw 8003; `tests/*.json`).

| Function | Seconds before | Now | How far apart |
|---|---|---|---|
| learn the weights (12 lessons, with the places) | 217.9 | **22.5** | what is left over of a pixel is the same to 0.2 % |
| where the pixels lie | 54.8 | **7.4** | 0.003 cells on the root of the mean square at the worst |
| add up all pixels | 68.4 | **16.7** | 1 %, by chance to both sides |
| how far off the pixels are | 9.3 | **3.9** | 1 % |
| what the guesses go wrong by | 6.6 | **1.9** | 5 digits the same |
| what a screen shows of that | 0.24 | 0.09 | 5 digits the same |
| the messages of z100 (15 runs) | 36.8 | **8.2** | what the code tells is the same to 4 digits, and the sums hold in the same runs |
| the table of z100 (drawn each time before) | 1.3 | 0.0 | the same table. It is kept in `z100.json` with a mark of what drew it |

What was done, in short:

- **The lesson** has 1656 unknowns, and each pixel that it learns from touched all of them. Now pixels in one square of the picture that lie alike in a cell are put into one heap, and the sums follow from the heaps. **A heap must stand for the mean of its pixels, not for its middle.** With middles the guesses of the hard photo were worth .004 to .005 less in the rounds. Near the limit that can cost a photo.
- **z100 has a regular build.** Its sums fall into sorts of 314 that look alike, so a whole sort is worked out at once with no list of what is where.
- **Memory.** `finer.py` held on to a table of 114 MB for each look that might be taken back. Now what the table is made of is held, and it is made again when asked for: to the last digit the same (`tests/taken-back.json`). And the system gets back what is freed.

If one of the files that stand here once more in C is changed, nothing of this folder is put in, and the reader says so and is slow. `known.json` has a mark of each. After a look at the change, `MARKS=write python3 read.py` takes in the new ones.

**By the clock** ([`tests/clock.txt`](tests/clock.txt), measured on the shared computer):

| | Seconds |
|---|---|
| The easy photo, C compiled before, one thread | 16 to 22 |
| The same, and the C compiled first | 41 |
| The same, two threads | 18, against 22 with one in the same minutes |
| The hard photo (9209), two threads | 84 |
| The easy photo on a computer without a compiler | 214, right |

## Nonsense

It always ended with an answer, and never with wrong bytes. (Photos simulated or made up, how it ends is measured.)

- **31 odd files** of `../anylens/check/`: black, one pixel, an ordinary QR code, cut off, out of focus, mirrored, raw files that are all dark or all full, 48 megapixels, a good photo with a bad one. All 31 end as with `../quick/`. 17 to 111 s, with the compiling. Seven of them once more with a photo of z100. [`tests/nonsense.txt`](tests/nonsense.txt)
- **Sums spoilt on purpose** in 16 ways, five of them in what is new here: infinite numbers in the pixels, the weights, the shifts, the guesses, what goes to the code. 21 runs on three photos. Three were read all the same, with the right bytes, and the one with nothing spoilt too. The rest ended with "not read", nearly all with a reason. [`tests/poison.txt`](tests/poison.txt)
- **Do the C functions stay inside their arrays?** Yes, in all that was tried. Built with checks for that (`-fsanitize=address,undefined`), for this processor on three photos and without its instructions of 512 bits on two: no complaint. (The first try ended at once. That was the tool and not the C, as far as I can tell; the file says why.) And with a page behind or in front of every array that nobody may touch: four photos each way, all read. [`tests/bounds.txt`](tests/bounds.txt), [`tests/fence.txt`](tests/fence.txt)

## Not solved

- **The hard photo takes 88 to 101 s, not 90.** The computer is shared, and the same reading of the same photo takes that much more or less. About 40 % of it is learning from the whole picture and adding it up nine times, about a quarter is finding out which screen it is and the first looks at the middle.
- **k100 takes more than 800 MB,** and three photos 1.3 GB. A photo with no code of ours, or with one cut off, takes 820 to 1,065 MB before the reader gives up, as with `../quick/`.
- **It reads no more than the readers it is made of,** but for the vote. 9208, a Mac at its usual setting with soft colour, is not read in any draw, by nobody. What `../joint/check/` found stands: with the project's other pretend camera one photo of a usual Mac is not enough. Take three.
- **The vote both ways was made for 9218.** That it helps there says little about how often it will. The next count will say.
- **The compiler takes about 20 s** each time if `KEEP` is not used. Without a compiler the old functions run, and an easy photo takes minutes.
- **A file that is no picture among good ones** ends with "not read", as before. The good photos are not tried without it.
- A phone was never used, nor Swift, nor a graphics chip.

## Files

| File | What |
|---|---|
| `read.py` | the reader. `KEEP=folder` keeps the compiled C, `THREADS=2` shares the work, `NO_FAST=1` the old functions, `QUICK="-finer.learn"` leaves some out |
| `swift.py`, `fine.c`, `light.c` | the new quick functions and where they go |
| `z100.json`, `known.json` | the table of z100; marks of the files that the C stands for |
| `test.py`, `tests/` | each function against the old one; nonsense, spoilt sums, bounds |
| `lab/compare.py`, `.jobs`, `.jsonl` | the count of the older readers and the first version. `final.*` the version that is here. `vote.*`, `vote2.*` the vote. `table.py` prints them. `compare-failed-starts.jsonl` two lines that my own script spoilt. In the `.jsonl` files the paths of other programs were cut out afterwards, nothing else |
| `lab/worth.py`, `keep.py`, `poison.py`, `bounds.py` | what the guesses are worth; keeps the guesses of any reader; spoils sums; the C with checks built in |

The photos are not kept here. The trial scripts of `../joint/`, `../weights/`, `../raw/`, `../zoom/` and `../anylens/` make them again from their seeds, which are the numbers above.
