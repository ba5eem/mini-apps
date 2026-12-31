# A check of the reader with trust by place, by others

**Everything here is simulated.** The photos are pretend ones. No real phone has photographed one of these codes.

`../read.py` ("trust" below) was checked by four who did not make it. The first wrote the programs here and two lists of fresh photos, and was cut off. The second went on, wrote two more lists, and was cut off too. A plain script then ran every line that was left and added none of its own. The third read it all again, ran four more reads, wrote `sums.py` and drafted most of this, and was cut off. The fourth ran the two reads that had been stopped for time once more, checked the draft against the result files and the code, and wrote this note and `results.txt` afresh from all the lines. No list was changed after it was written. No result line was changed or left out. Nothing outside this folder was changed.

## What it comes to

**Use `../read.py` beside `../../reader/`, not yet in place of it.** It should be the one reader named in the instructions only after two faults are mended, and after the mended program has read the pairs below again. Both mends are small. Neither was made or tried here.

- **Better than `reader/` and `crooked/`: one photo, or several from the same distance.** 29 photos or sets went to both. Trust read 24 and `reader/` 22. `reader/` read none that trust did not. Trust carried at least as much on every one. Where both read, trust asked the error-correcting code 101 times and `reader/` 300 times. Against `crooked/`, on 22 p100 close-ups: 18 read for 14, and `crooked/` read none that trust did not. The gain is from near: p100 and k100, one photo or three, on every screen tried, most of all a tablet or a Mac with everything put in at once. It held with a bend, a coarse JPEG, the other pretend camera, a photo soft or dark on one side, and a raw photo.
- **The same as `reader/`: ordinary photos from 15 or 20 cm**, which it judges the old way, and easy photos, which take 3 to 10 seconds longer.
- **Worse than `reader/` (fault 1): a photo from near and one from 20 cm, given together.** Five pairs, all k100. `reader/` read all five. Trust read two and said "not read" to three that `reader/` read (4053 and 4081 on a tablet, 4091 on a usual Mac). With its step "band" left out trust read all three, in 4, 3 and 6 rounds, where `reader/` needed 89, 37 and 149. Why: the step "band" counts the near photo's pixels as noisier and leaves the far photo's as they were, and that runs away.
- **Fault 2: it deletes a file.** `python3 read.py 1.jpg 2.tif` deletes `2.tif`, and `python3 read.py 3.jpg notes.txt` deletes `notes.txt`. Measured on this computer, three times. The last word is taken for the file to write if its ending is not one of `.heic .heif .jpg .jpeg .png .dng`, and that file is deleted before anything is read. `reader/` leaves it alone.
- **No reader gave wrong bytes**, in 108 reads (two of them stopped for time).

Every line is one try of one photo or one set, so none of this is a rate.

## How it was counted

Six lists, each written down before its reads were started: `count.jobs` to `count6.jobs`, with the results in `results.jsonl` to `results6.jsonl`. `python3 sums.py` checks them: every line of every list has exactly one result. Two reads of the fifth list were stopped by the checker's own limit of 800 seconds before the reader had said "read" or "not read". That is no result. The sixth list is those two reads again, on copies of the same photo files, with 2,400 seconds. Every other read ended by the reader's own word. None ended by a signal before its limit.

Each reader ran shut in (`trial.py`): a program of its own, with an empty disk over the repository and over the true bytes, an empty environment, and `strace` listing every file it opened. It was given the photo files only. In 108 reads each reader opened its own notes, the copy of the code and the photos, and nothing else. Nothing was connected to.

The numbers in the tables: read or not, then the share of all the code's bits that the guesses carried when the error-correcting code was first asked after the step on single pixels (worked out afterwards with the true bytes), then how often the code was asked, then the seconds. "At once" means read before that step. p100 needs 0.668 and k100 0.751; the rounds can make up for a little less. The seconds are rough: others used the computer.

"Everything" is `all`: noise taken out by the phone, softer red and blue, brightness evened out in places, glare and a small bend. Darker edges is `fall=4 lcdscale=1.2`.

| Seed | Code, taken from | Screen | Put in | `reader/` | trust | `crooked/` |
|---|---|---|---|---|---|---|
| 4001 | p100, 5 cm | phone | nothing | yes, at once, 46 s | yes, at once, 50 s | yes, at once, 55 s |
| 4002 | p100, 5 cm | usual Mac | nothing | yes, 0.810, 1 round, 221 s | yes, 0.869, 1 round, 236 s | yes, 0.761, 1 round, 155 s |
| 4011 | p100, 5 cm | tablet | everything, short exposure, darker edges | **no**, 0.550, 9 rounds, 163 s | yes, 0.645, 8 rounds, 187 s | **no**, 0.604, 14 rounds, 257 s |
| 4012 | p100, 5 cm | usual Mac | everything, short exposure | yes, 0.608, 28 rounds, 425 s | yes, 0.674, 3 rounds, 240 s | **no**, 0.580, 13 rounds, 293 s |
| 4021 | p100, 5 cm, JPEG | exact Mac | turned, coarse JPEG, a bend, short exposure | yes, 0.675, 3 rounds, 104 s | yes, 0.736, 2 rounds, 101 s | yes, 0.733, 2 rounds, 100 s |
| 4022 | p100, 5 cm | usual Mac | a strong ripple, short exposure | yes, 0.679, 4 rounds, 211 s | yes, 0.744, 1 round, 188 s | **no**, 0.528, 6 rounds, 228 s |
| 4023 | p100, 5 cm, the other camera | tablet | nothing | yes, 0.771, 1 round, 97 s | yes, 0.849, 1 round, 108 s | yes, 0.866, 1 round, 90 s |
| 4024 | p100, 5 cm, the other camera | laptop | softer | yes, 0.658, 4 rounds, 262 s | yes, 0.700, 2 rounds, 197 s | yes, 0.658, 4 rounds, 161 s |
| 4025 | p100, 5 cm | tablet | one side soft, short exposure | yes, 0.625, 13 rounds, 156 s | yes, 0.710, 2 rounds, 94 s | yes, 0.705, 2 rounds, 103 s |
| 4026 | p100, 5 cm | exact Mac | one side dark, short exposure | yes, 0.675, 5 rounds, 111 s | yes, 0.769, 1 round, 95 s | yes, 0.759, 1 round, 91 s |
| 4027 | p100, 5 cm | usual Mac | a lamp mirrored, short exposure | yes, 0.664, 23 rounds, 361 s | yes, 0.708, 3 rounds, 324 s | **no**, 0.626, 14 rounds, 475 s |
| 4028 | p100, 5 cm, 3 photos | usual Mac | everything, short exposure | yes, 0.669, 3 rounds, 404 s | yes, 0.707, 2 rounds, 380 s | yes, 0.627, 7 rounds, 411 s |
| 4029 | p100, 5 cm, raw | tablet | short exposure | yes, at once, 46 s | yes, at once, 50 s | yes, at once, 45 s |
| 4030 | p100, 5 cm | exact Mac | held a little further away, everything, short exposure | **no**, 0.538, 6 rounds, 220 s | **no**, 0.541, 6 rounds, 224 s | **no**, 0.585, 14 rounds, 258 s |
| 4041 | k100, 5 cm | tablet | everything, short exposure | yes, 0.712, 121 rounds, 520 s | yes, 0.785, 4 rounds, 273 s | – |
| 4042 | k100, 20 cm | exact Mac | nothing | yes, 0.706, 47 rounds, 449 s | yes, 0.706, 47 rounds, 494 s | – |
| 4043 | k100, 20 cm, raw | exact Mac | nothing | yes, 0.831, 2 rounds, 136 s | yes, 0.839, 2 rounds, 157 s | – |
| 4044 | k100, 20 cm, 3 photos | tablet | nothing | yes, 0.739, 28 rounds, 635 s | yes, 0.743, 21 rounds, 557 s | – |
| 4046 | k100, 15 cm | usual Mac | nothing | yes, 0.782, 4 rounds, 347 s | yes, 0.782, 4 rounds, 354 s | – |
| 4051 | p100, 5 cm | tablet | something dark lies on a part, short exposure | **no**, 0.305, 6 rounds, 246 s | **no**, 0.325, 6 rounds, 263 s | **no**, 0.345, 6 rounds, 246 s |
| 4052 | p100, 5 cm | exact Mac | a lamp that washes out a part, short exposure | **no**, 0.485, 6 rounds, 226 s | **no**, 0.533, 6 rounds, 263 s | **no**, 0.550, 6 rounds, 211 s |
| 4061 | p100, 5 cm | tablet | held a little further away, everything, short exposure | – | **no**, 0.540, 6 rounds, 266 s | **no**, 0.586, 14 rounds, 342 s |
| 4062 | p100, 5 cm | phone | held a little further away, short exposure | – | yes, 0.714, 2 rounds, 162 s | yes, 0.754, 1 round, 122 s |
| 4071 | k100, 20 cm, raw | usual Mac | nothing | **no**, 0.506, 13 rounds, 417 s | **no**, 0.530, 12 rounds, 500 s | – |
| 4072 | p100, 20 cm, raw | exact Mac | nothing | yes, at once, 51 s | yes, at once, 61 s | – |
| 4073 | p100, 5 cm, raw | tablet | everything, short exposure, darker edges | **no**, 0.550, 7 rounds, 255 s | yes, 0.674, 3 rounds, 222 s | yes, 0.637, 9 rounds, 236 s |
| 4074 | p100, 5 cm, the other camera | tablet | dimmer, softer | yes, 0.647, 6 rounds, 209 s | yes, 0.705, 2 rounds, 153 s | yes, 0.699, 2 rounds, 158 s |
| 4075 | p100, 5 cm | phone | dim (90 nits), short exposure | yes, 0.665, 6 rounds, 181 s | yes, 0.724, 2 rounds, 144 s | yes, 0.712, 2 rounds, 153 s |
| 4076 | k100, 5 cm | phone | short exposure | yes, at once, 83 s | yes, at once, 86 s | – |
| 4077 | p100, 5 cm | tablet | wider colours, short exposure | yes, 0.773, 1 round, 118 s | yes, 0.851, 1 round, 126 s | yes, 0.843, 1 round, 123 s |
| 4078 | k100, 20 cm | tablet | nothing | **no**, 0.454, 10 rounds, 313 s | **no**, 0.456, 12 rounds, 333 s | – |

Read: trust 24 of 29, `reader/` 22 of 29, `crooked/` 14 of the 22 it can try (with 4061 and 4062, where `reader/` was not run).

- Trust read 4011 and 4073, and `reader/` did not: a tablet with everything at once and darker edges, the kind trust was made for. In the maker's own count that kind went from 0 of 4 to 3 of 4.
- Trust read 4011, 4012, 4022 and 4027, and `crooked/` did not: one tablet and three photos of a Mac that re-scales the page.
- From 15 and 20 cm trust is `reader/` again, as its maker says: 4042 and 4046 carried the same to three places and took as many rounds.
- An easy photo takes 3 to 10 seconds longer (50 s for 46, 86 for 83, 61 for 51). Where both read, trust took 4,468 seconds in all and `reader/` 5,173. The most memory was 1,784 MB for 1,539 MB (three photos).
- `crooked/` carried more than trust on 6 of 20 photos, by 0.017 to 0.045: the three under the limit below, two that nobody read (4051, 4052) and one of the other camera (4023). It read none of them where trust did not.
- Still read by nobody: something dark on the code (4051), a lamp that washes out a part (4052), k100 from 20 cm as a raw photo of a usual Mac (4071) and as one photo of a tablet (4078), and the two hard photos held a little further away (4030, 4061).

## Fault 1: a photo from near and one from 20 cm together

| Seed | Code, taken from | Screen | Put in | `reader/` | trust | trust, "band" left out |
|---|---|---|---|---|---|---|
| 4045 | k100, one from 5 cm and one from 20 cm | exact Mac | nothing | yes, at once, 92 s | yes, at once, 97 s | – |
| 4053 | k100, one from 5 cm and one from 20 cm | tablet | everything, short exposure, darker edges | yes, 0.698, 89 rounds, 607 s | **no**, 0.753, 30 rounds, 668 s | yes, 0.777, 4 rounds, 434 s |
| 4081 | k100, one from 5 cm and one from 20 cm | tablet | everything, short exposure, darker edges | yes, 0.707, 37 rounds, 519 s | **no**, 0.757, 56 rounds, 748 s | yes, 0.783, 3 rounds, 335 s |
| 4082 | k100, one from 5 cm and one from 20 cm | exact Mac | everything, short exposure, darker edges | yes, 0.795, 3 rounds, 313 s | yes, 0.835, 2 rounds, 318 s | – |
| 4091 | k100, one from 5 cm and one from 20 cm | usual Mac | everything, short exposure | yes, 0.701, 149 rounds, 1235 s | **no**, 0.694, 17 rounds, 992 s | yes, 0.754, 6 rounds, 636 s |

On 4053 and 4081 trust had carried more than `reader/` when the code was first asked (0.753 for 0.698, 0.757 for 0.707), and enough on paper. Then it went backwards. On 4091 it looked twice with the step in before the code was first asked, and carried a little less than `reader/` at that asking (0.694 for 0.701), the only time in all the lists. Against trust with "band" left out, the step had cost 0.024, 0.026 and 0.060 by the first asking.

The two reads of 4091 in the fifth list were stopped at 800 seconds and are no result. In the sixth list, with 2,400 seconds, `reader/` read it after 149 rounds and 1,235 seconds, and trust said "not read" after 17 rounds. Both are what was written down as expected before they were started. The second reads did not repeat the stopped ones number for number (0.7009 for 0.6997, 0.6938 for 0.6942), so a read of the same files is not quite repeatable.

The two pairs that trust read say nothing about the fault. 4045 is easy and was read before the single pixels. 4082 was read after two looks, before the step first came in.

**Why, as far as it was found.** The held back known cells say that the answers are off by more than the single pixels' noise lets expect. The step "band" in `../judge.py` makes a smooth surface of that and counts every pixel as that many times noisier at the next look. Then it asks the cells again and adds what they still find. With one photo that settles. But an ordinary photo from 20 cm is judged the old way, and its pixels know nothing of the surface. So of two photos judged together, the near one counts less and the far one as before. The answers then lean on the far photo, the cells find them further off, the surface is raised again, and nothing pulls it back. This is from reading the code. The reader's own notes fit it: at the look where the surface first came in, its share by its own cells fell (0.7675 to 0.7578 on 4053, 0.7729 to 0.7613 on 4081) where it rose with the step left out (to 0.7818 and 0.7871), and its note on the coarse noise in the corners grew three- to sevenfold in that one look, to 25 to 74 times. On 4091 that note reached 130 to 631 times a look later. On a single close-up it falls from look to look.

**Where it came from, from the code and not run.** Judging a far photo the old way is the one change the maker made after its count (the limit of 5.2 camera pixels to a cell, below). In the version that was counted, every photo is judged the new way and the surface reaches all of them. The maker tried the change on single photos only, where the fault cannot show. Neither of its lists has a set from two distances. The count's version was never given a pair, here or there, so nobody knows whether it reads them.

From the code, and not run: the same should meet any set in which one photo is judged the new way (from near, or a raw one) and another the old way, if it is poor enough to need a third look at the pixels. Sets that are all from near (4028) or all from far (4044) do not meet it.

**A mend** would be to leave the surface out when both kinds of photo are judged together, or to put it into the old sums as well. What the first would do can be worked out from the lines there are: for such a set it is trust with "band" left out, and for every other set it is trust as it is. So it would have read all five pairs, the three lost ones in 4, 3 and 6 rounds. That is computed from result lines, not a run of a mended program. Leaving "band" out for every photo is not a mend: the maker measured that it helps single close-ups.

## Fault 2: the file that is deleted

`read.py` takes the last word for the file to write if its ending is not `.heic .heif .jpg .jpeg .png .dng`. One of its mends is to delete an older `out.bin` before it starts, so that a file found there is known to come from this read. That works: after a read that failed, the old `out.bin` was gone, and `reader/` had left it lying there (measured). But it deletes whatever is named last: a photo saved as `.tif`, `.webp` or `.bmp`, or any other file. Measured on this computer by three checkers, with files made for it. Nothing was read in those tries, so the file was lost for nothing.

No list sees this, because `watch.py` stands in for the last lines of `read.py` there. A mend would be to delete only a name that ends in `.bin`, or to refuse a last word that is not one.

## Smaller things

**The limit of 5.2 camera pixels to a cell is in the wrong place for close-ups.** After its count the maker switched the new steps off under that limit, because one photo from 20 cm (2.8 pixels to a cell) had got harder. A close-up taken from 54 mm of a phone, 60 mm of a tablet or 75 mm of an exact Mac has 4.7 to 4.9 and falls under it too. On 3 of 3 such photos the version of the maker's count, which has no limit, carried 0.048 to 0.055 more than trust, and trust was left 0.040 to 0.045 under `crooked/`. No read was won or lost by it in these three.

| Seed | Code, taken from | Screen | Put in | `reader/` | trust | the count's version | `crooked/` |
|---|---|---|---|---|---|---|---|
| 4030 | p100, 5 cm | exact Mac | held a little further away, everything, short exposure | **no**, 0.538, 6 rounds, 220 s | **no**, 0.541, 6 rounds, 224 s | **no**, 0.590, 7 rounds, 325 s | **no**, 0.585, 14 rounds, 258 s |
| 4061 | p100, 5 cm | tablet | held a little further away, everything, short exposure | – | **no**, 0.540, 6 rounds, 266 s | **no**, 0.596, 10 rounds, 408 s | **no**, 0.586, 14 rounds, 342 s |
| 4062 | p100, 5 cm | phone | held a little further away, short exposure | – | yes, 0.714, 2 rounds, 162 s | yes, 0.763, 1 round, 157 s | yes, 0.754, 1 round, 122 s |

**The vote on the guesses' moves of the map is not cast "by cells that had no part in it".** The step that moves the map is given every cell, the known ones too. The first checker's `vote.py` shows on five of the maker's photos that the vote says yes by 4 to 17 sigma where the same rule put to both maps says nothing, and where the true places say the move did harm (2002). In the lists here the vote did the map no harm: of 39 moves it kept, 9 brought the map nearer the true places, 9 took it further away and 21 neither; of 7 it turned down, 3 would have taken it further away and none nearer. On one set (4028) the vote kept the maps nearer the true places, and trust still carried less after the single pixels than with the vote left out (0.707 for 0.727; both read in 2 rounds).

**"Cut off at the ..."** was said with the right side and no other on 37 of 48 cuts of four fresh photos (the maker had 58 of 64 on its own four). A white page beside something dark, with no code on it, was called "cut off at the right, top" 4 times of 4. `reader/` calls that page cut off too, with other sides.

**The reader's own word is still fair.** Trust fits its answers to the held back known cells, and the same cells say how much is carried. Its own word was 0.0067 higher than the true share on average (30 reads), `reader/`'s 0.0074 (28 reads). So the fit does not flatter itself.

## The maker's count and claims

- The count was run as written down. `../count.jobs` has 14 lines and `../results/count.jsonl` 28, each job once for each reader; the second list 4 and 8. All 144 cells of the two tables in `../README.md` are those of the result files. The counted version is kept (`../lab/judge-count.py`) and its checksum is the one in the lines.
- The list was last saved before its first photo was made (file times). One line was changed from a soft raw photo to a careful one beforehand, as the maker says. The second list was saved a minute before `judge.py` was saved for the last time, not after it, and four minutes before its first photo.
- The maker's reads were not shut in: the true bytes lay one folder up. Two of its photos were read again shut in (3501, 3504), and 2010, 2011 and 2012 too. All five came out as it says, to three places; 2011 carried 0.826, a little more than its 0.822.
- **"5 of 14 became 11 of 14" is true of that list and no more.** Ten of its 14 photos are hard p100 close-ups of the kinds the mends were made for, and all of the gain is there (2 of 10 became 8 of 10). On its other four photos both readers read the same three. On fresh photos of those kinds here trust read 4 of 4 and `reader/` 2 of 4, so that gain came again. On all other kinds the two read the very same photos, but for the pairs above.
- Its single steps (how much each mend is worth) were not run again.

## What a maker should do next

1. Mend the surface for sets from two distances. Try the count's version on 4053, 4081 and 4091 first: it may read them as it is.
2. Mend the deleting: only a name that ends in `.bin`.
3. Read the five pairs again with the mended program, and a p100 pair, a pair with a raw photo and three photos from mixed distances, written down first.
4. Move the limit of 5.2 camera pixels to a cell, or go by something else than pixels to a cell, so that a close-up held a centimetre further away keeps the new steps.
5. Then name it as the one reader, and give it an entry in `research/log.md`.

## Not known, not done

- **Anything about a real photo.** The pretend cameras and all three readers come from the same hands and may share mistakes.
- No mend for either fault was made or tried. `../` was not touched.
- Pairs: five were tried, all k100. No p100 pair, no pair with a raw photo, no three photos from mixed distances. The count's version was not given a pair.
- Where between 2.8 and 4.7 camera pixels to a cell the new steps stop helping.
- Each mend by itself on fresh photos. Only "band" and the vote on the moves were left out, on three pairs and one set.
- How often `reader/` names the right side of a cut photo.
- The fourth checker did not run `vote.py` and `cut.py` again; their output is as the earlier checkers kept it.
- No entry was made in `research/log.md`, because only this folder was the checkers' to write in. It needs one, for `../` and for this check.

## Files

| File | What it is |
|---|---|
| `count.jobs` to `count6.jobs` | The six lists, each written before its reads were started. Not changed since. |
| `results.jsonl` to `results6.jsonl` | Every read of those lists, one line each |
| `steps.jsonl` | Trust with one step left out: "band" on 4053, the vote on the moves on 4028 |
| `dev.jsonl` | The maker's own photos read again, shut in |
| `pure.jsonl` | One photo read by `read.py` itself, without `watch.py` round it |
| `trial.py`, `take.py` | Makes the photos and runs the readers shut in |
| `table.py`, `sums.py` | `python3 table.py FILE` shows a result file side by side; `python3 sums.py` checks that the lists are whole and gives every sum quoted here; `python3 sums.py md` makes the tables above |
| `cut.py`, `vote.py` | The cut photos, and the vote on the moves |
| `results.txt` | Every trial, and what each check found |
