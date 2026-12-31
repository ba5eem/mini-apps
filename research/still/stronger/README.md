# A stronger error-correcting code for the 100 KB: z100

25 December 2026. **Everything here is simulated or computed.** The photos are pretend ones. No real photo of a 100,000-byte code exists.

**z100 is a new size of the still code.** It holds as many bytes as p100 (100,128), in the same 375 x 375 cells, with the same 8 levels of each colour. Only the sums that mend the errors are laid out better. It is made in one pass over the data, in about 2 seconds, and it is read by the same reader.

**What it gains.** A photo may carry 0.01 to 0.02 of its bits less at the start, and still be read. On single photos that is half to two thirds of all that a better code could ever give. It is not much, but many photos fail by just that. Of nine single photos of old seeds that p100 was not read from, three are read with z100. Of five photos or pairs that p100 was read from, none is lost. (Old seeds, picked because they were hard, one try each: no count.)

**What it does not do.** A Mac at its usual setting is still not read from one ordinary photo every time (one of three), and another phone's screen not from one at all. Two or three photos stay the advice there with this reader. (26 December 2026: with better learnt weights as well, z100 does better. That was counted on fresh holds in [`../joint/`](../joint/README.md).)

## How much a photo must carry

"Carry 0.61" means: at the start, the reader's guesses hold 0.61 of what the bits of the picture would hold if they were sure. While the code sorts out the errors, the reader looks at the photo again and guesses better. So the start need not reach 0.668, the share of the picture's bits that is data. A perfect code has a limit too. It is in the last column.

| Guesses | p100 | x100, tried first | **z100** | A perfect code |
|---|---|---|---|---|
| Made up, and they never get better | 0.725 | 0.715 | 0.725 | 0.668 |
| Made up, and they get better half as much as in a photo | 0.660 | 0.6475 | 0.655 | 0.624 |
| Made up, and they get better as much as in a photo | 0.605 | 0.5925 | **0.5875** | 0.578 |
| The reader's own, one photo of a Mac at its usual setting (seed 9001) | 0.6275 | 0.6075 | **0.610** | 0.601 |
| The reader's own, one photo of a desk monitor (seed 9015) | 0.640 | 0.6175 | **0.620** | 0.600 |
| The reader's own, two photos of a phone (seed 9012) | 0.605 | 0.6075 | **0.595** | 0.554 |

The first three columns are simulated, with the real decoder at full length, in steps of 0.0025 (`trials.py`, [`results/trials.txt`](results/trials.txt)). The last column is computed (`mix.py`, [`results/mix-z100.txt`](results/mix-z100.txt)).

The last three lines count most. There the guesses are as uneven as in a photo: good in the middle, poor in the corners, better for green than for blue.

## With the real reader, on kept photos

Four photos and one pair were kept as the reader sees them just before its rounds with the code. Then the rounds were run with each code on the very same photo. So the only thing that differs is the code. (`loop.py`; simulated. It needs the true bytes to put another code in the place of p100's, and only for that.)

| Photo | p100 | z100 |
|---|---|---|
| 9001, a Mac at its usual setting | not read. 0.089 of the bits stay wrong | **read**, 20 rounds |
| 9015, a desk monitor | not read. 0.078 stay wrong | **read**, 14 rounds |
| 9003, a Mac at its usual setting | not read. 0.053 stay wrong | **read**, 5 rounds |
| 9012, a phone, two photos | read, 8 rounds | read, 5 rounds |
| 9002, a Mac at its usual setting | not read. 0.097 stay wrong | not read. 0.086 stay wrong |

9003, 9012 and p100 on 9015 were run before the last change to the rounds (below). 9001, 9015 and the pair were at hand when the code was designed. 9003 and 9002 were not.

The logs are `results/loop-*.txt`. In them z100 is called g1, which is its name in `designs.json`.

## Whole trials, picture to bytes

Made and read as any other size: a pretend photo, and a reader that gets the photo and nothing else. The seeds are old and were picked for being hard, so this is for finding out and is no count. Every line is in [`results.txt`](results.txt).

| Hold | p100, one photo | z100, one photo |
|---|---|---|
| 9005, a Mac at its exact setting | read | read, 2 rounds, 191 s. The bytes are right |
| 9003, a Mac at its usual setting | not read | **read**, 5 rounds |
| 9001, the same | not read, came to 0.636 | not read, came to 0.649 |
| 9002, the same | not read, came to 0.613 | not read, came to 0.670 |
| 9015, a desk monitor | not read | **read**, 8 rounds |
| 9114, a desk monitor, softer colour (2.2) | not read | **read**, 15 rounds |
| 9015, a desk monitor, softer colour (2.2) | not read | not read |
| 9013, a desk monitor, much softer colour (3.0) | not read | not read |
| 9004, a Mac at its exact setting, a quarter of the light | not read | not read |
| 9012, a phone | not read | not read |
| 9013, a desk monitor, softer colour (2.2) | read | read, 2 rounds |
| 9005, a Mac at its exact setting, softer colour (2.2) | read | read, 2 rounds |
| 9008, a tablet, softer colour (2.2) | read | read, 3 rounds |

"Came to 0.649": the most the known cells carried in the later rounds. No wrong bytes. `new.jobs` is the list, `new.jsonl` the results. The p100 column is from [`../recount/results.txt`](../recount/results.txt), but for the first line, which was run here. The older reader gives up a little sooner; the kept photos above say what the code alone does. The picture holds other bytes each time, so two photos of the same seed are not quite the same photo. That matters near the limit: 9001 was read on the kept photo and not here.

**Two photos in place of one** (`two.jobs`, `new.jobs`): a phone (9012) was read with p100 after 22 rounds, with z100 after 5, and not with x100. A Mac at its usual setting (9001) was read with p100 and with x100 after 2 rounds each. So for that Mac two photos were enough with the old code too. That is one try.

## How it is made

In p100 every data bit sits in three sums. In z100 a bit sits in 2, 3, 6, 8, 22 or 80. The few heavy bits are mended first and help the others; the many light ones cost little. This is an old idea (irregular codes; the television standard DVB-S2 uses it). What had to be found was the mix for guesses that get better on the way.

| Sums a bit sits in | 2 | 3 | 6 | 8 | 22 | 80 |
|---|---|---|---|---|---|---|
| Share of the data bits | 0.316 | 0.530 | 0.040 | 0.059 | 0.034 | 0.021 |

- **The mix** comes from `mix.py`. It works out how far the decoder gets at every point of the way, for all six kinds of guesses, and moves the mix in small steps towards needing less.
- **What I got wrong first.** The first design, x100, was made for single photos. It needs even less there, but it is all or nothing: a little below its limit it tells the reader next to nothing (0.03 to 0.04 of the bits, where p100 tells 0.13), so the reader learns nothing from it and gets worse. A pair of photos of a phone that p100 was read from was then not read with x100. z100 was designed with such a pair among the photos. It gives up 0.0025 where x100 was best, and tells the reader something early.
- **No short rings.** A handful of light bits can form a ring that may be wrong as a whole while every sum still holds. An early design had such rings, and came out but for a few wrong bits. `lightcode.py` leaves out every ring of fewer than 15 bits. After that, 80 of 80 easy tries came out whole; of the design with rings, 71 of 80 (`floor.py`, [`results/floor-z100.txt`](results/floor-z100.txt), [`results/floor.txt`](results/floor.txt)). The reader checks the SHA-256 of the bytes in any case, so a wrong bit can never pass as right.
- **The decoder** is new too (`sums.c`, `decoder.py`). It goes through the sums one after another and uses what it has just learnt at once. p100 took 34 passes of 0.150 s with the old decoder and 20 of 0.057 s with this one; x100 took 91 of 0.267 s and 50 of 0.083 s ([`results/speed.txt`](results/speed.txt), on a busy computer). So a round now has 50 of the new passes where it had 25 of the old, and is no slower. Without a C compiler the old decoder does the work, slower and with less patience.
- **The rounds** changed in two ways, for the new sizes only. The reader gets 80 rounds in place of 60, and stops when five brought less than 0.003. And it learns from all the pixels anew only when the code tells 0.05 more than last time, not every third round. Learning again from the same made 9001 worse each time; with the old rule it stuck with 0.022 of the bits wrong ([`results/loop-9001-g1.txt`](results/loop-9001-g1.txt)). For p100 the new rule changed nothing (9001 and 9002, not read either way).

## Use it

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 cellcode.py z100 out.png [file]           # draws one code; every other size too
python3 read.py photo [photo ...] [out.bin]       # reads z100 and all the older sizes, and finds out itself which it is
python3 trial.py OUT.jsonl 9005 z100 exact close 1 near-close       # one whole trial
python3 trial.py list LIST.jobs OUT.jsonl         # a list
```

They need what `../final/` and `../trust/` need, and a C compiler (`cc`). `cellcode.py` and `read.py` are wrappers: they load `../final/cellcode.py` and `../trust/other/read.py` and put the new sizes in. Pictures of p100, k100, c100 and f come out the same to the last pixel. A p100 photo read by both readers gave the same bytes and the same notes, line for line ([`results/same.txt`](results/same.txt)).

`READER=file` in front of `trial.py` tries another reader. To give z100 to another reader, do what `read.py` does: `x100.add(vars(cellcode))`, `base.Correct = which` and its `plain()`.

## What did not work

- **More sums in the poor places.** The number of sums a bit sits in can go by where it lands in the picture. Computed, that looked a little better. With the reader it was not: the design a9 with nine kinds of place got no further than a1 with one ([`results/loop-9001-a1-a9-c1.txt`](results/loop-9001-a1-a9-c1.txt)).
- **Fewer known cells, more error correction (y100).** One cell in 32 is known to the reader beforehand. With one in 72 the code would need 0.010 less (computed, [`results/mix-fewer-known.txt`](results/mix-fewer-known.txt)). But the reader learns so much less that it loses more than that. Even on the easy photo the code told 0.78 after the first round where x100 told 0.99. Stopped after two of six lines (`known.jobs`).
- **Sums of two sizes** in place of nearly one: worse by 0.0005 to 0.0015 on average (computed, `lab/two-sizes.py`).
- **Designs for one kind of photo.** The best for one is poor for the others ([`results/mix.txt`](results/mix.txt)). Two more, h1 and h2, were made to follow how the reader had really climbed on 9001 (`lab/loopcurve.py`). h1 stuck early. h2 read 9001 too, but told less than z100 on 9002.
- **Dealing the light bits out evenly over the sums** seemed tidy and cost 0.0125 ([`results/trials.txt`](results/trials.txt)).
- **The chained code c100**, tried before this: 0 of 5 (`first.jobs`, `first.jsonl`; the other five lines were not run), because it needs more than 0.70 itself (`threshold.txt`).

## What is left

- **The code is near its end.** On single photos z100 needs 0.01 to 0.02 more than a perfect code. The rest has to come from the reader's guesses at the start.
- **Under 5.2 camera pixels to a cell the reader is too sure in the corners.** On the kept photo 9015 (5.0 pixels) its guesses in the outer rings are too sure by a factor of about 2, and not sure enough in the middle. Setting that right with the true bits at hand gave 0.013 more; on 9001 (5.7 pixels) 0.001 (`lab/sure.py`, [`results/sure.txt`](results/sure.txt), simulated, uses the truth). The newer reader puts that right by itself, but not under 5.2 pixels, unless `LIMIT=4` is set. With that, an early design (c1) needed 3 rounds for the kept photo 9015 in place of 18. z100 was tried with it later, together with better learnt weights: see [`../joint/`](../joint/README.md).

## Files

`x100.py` the new sizes (z100; x100 and y100, which were given up). `lightcode.py` their code. `sums.c`, `decoder.py` the decoder. `cellcode.py` the maker, `read.py` the reader, `trial.py` whole trials. `same.py` compares this reader with the older one. `table.py` makes `results.txt`.

Lists and results: `new.jobs` z100. `old.jobs`, `more.jobs`, `limit.jobs` x100. `two.jobs` pairs. `known.jobs` y100. What came out is in the `.jsonl` of the same name.

For designing: `guesses.py` keeps the reader's guesses at a kept photo (needs the true bytes and a kept state, see `../shared/snap.py`). `design.py`, `mix.py` work out mixes, from `results/curves.json`. `designs.py`, `designs.json` their results. `mixcode.py` codes drawn by lot. `trials.py` the real decoder with growing hints. `loop.py` the real reader and any code on a kept photo. `floor.py` looks for wrong bits that are left. `lab/` is what I tried on the way, as it was; the paths in it are those of that day.

From before: `threshold.py`, `threshold.txt`, `search.py`, `search.txt`, `first.jobs`, `first.jsonl`.
