# Better learnt weights: the reader now carries what only the true bytes gave before

26 December 2026. **Everything here is simulated.** The photos are pretend ones. No real photo of a 100,000-byte code exists.

The reader learns from the photo itself how a cell of the picture shows in the pixels round it. Those numbers are called the **weights**. It learns them from its own guesses, so mistakes in the guesses get into the weights. An experiment had shown what is lost by that: with weights learnt from the true bytes (cheating, only to find out) the guesses carried 0.02 to 0.05 of all bits more.

This folder gets that much back **without the truth**: three quarters of it on a usual Mac, more than all of it on a phone and a monitor. Most of it did not come from where we looked. The weights were not only learnt from wrong guesses, they could not say what the lens does. Now they can.

```bash
python3 read.py photo.heic out.bin              # .heic .jpg .png, or a raw .dng
python3 read.py 1.heic 2.heic 3.heic out.bin    # several photos of the same code, read together
```

It takes the same words as [`../trust/read.py`](../trust/README.md), gets the photos and nothing else, and changes none of its files. The error-correcting code is the old one, p100.

## What it gains

Seven photos were kept as the reader sees them just before it looks at single pixels. Then today's reader (`../trust/`) and the new one went on from the very same photo. "Carries" is the share of all the code's bits that the guesses really hold, worked out with the true bytes. The code needs 0.668 at least, and the rounds between reader and code can make up for a part of it.

| Photo | Carries before the code, today | now | Best in the rounds, today | now | Read, today | now |
|---|---|---|---|---|---|---|
| 9001, a Mac at its usual setting | 0.602 | **0.620** | 0.639 | **0.746** | no, 10 rounds | **yes, 7 rounds** |
| 9002, the same | 0.602 | **0.630** | 0.624 | **0.761** | no, 7 | **yes, 7** |
| 9003, the same | 0.628 | **0.644** | 0.695 | **0.765** | no, 13 | **yes, 4** |
| 9005, a Mac at its exact setting | 0.713 | **0.736** | 0.763 | 0.736 | yes, 2 | **yes, 1** |
| 9010, a phone | 0.539 | **0.601** | 0.539 | **0.768** | no, 6 | **yes, 17** |
| 9012, a phone | 0.539 | **0.601** | 0.552 | 0.642 | no, 9 | no, 10 |
| 9015, a desk monitor | 0.635 | **0.762** | 0.648 | 0.762 | no, 10 | **yes, 1** |

Where a look made it worse, the best look is given, for both readers. On 9005 and 9015 the code was content before more rounds could add anything.

(Simulated. `lab/play.py`, logs in `results/rounds/`. 9001, 9010 and 9015 were used all the time to work this out, 9012 at the end. 9002, 9003 and 9005 were only looked at to see whether it holds.)

**Whole trials, photo to bytes.** Sixteen lines from older lists, most picked because they were hard ([`old.jobs`](old.jobs), all lines in [`results.txt`](results.txt)). That is for finding out and is **no count**.

- Nine single photos that today's reader does not read: **five are read now.** A Mac at its usual setting (9001), a phone (9010), and three of a monitor with softer or much softer colour (9015, 9114, 9013).
- The other four are still not read, but came closer: a phone 9011 (0.679, before 0.542), a Mac at its exact setting with a quarter of the light 9004 (0.681, before 0.606), and two of a usual Mac with softer colour, 9002 (0.635, before 0.586) and 9001 (0.609, before 0.555).
- Five easy ones are still read, in as many rounds or fewer. Two sets of three photos are read. No wrong bytes.
- These lines were run before the vote (below) was put in. Five of them were run again with it, those where it might have changed something: 9004 with little light, 9006, 9009, 9005, and three photos of 9104. All came out as before, 9004 not read (0.680), the others read (`old-vote.jsonl`). On the seven kept photos the vote said no, or was not asked because they carried plenty, and then nothing changes.

**The very same photo files** that `../trust/` was tried on, 16 of them (`lab/again.py`, all in [`results.txt`](results.txt)). They have sharper colour than real photos show, but were kept. "Asked" is what the guesses carry when the code is first asked.

| Photos | Asked, before | now | Best, before | now | Read, before | now |
|---|---|---|---|---|---|---|
| 3504 p100, a tablet with every flaw at once | 0.621 | 0.637 | 0.659 | 0.738 | no | **yes, 16 rounds** |
| 3505, 4011 p100, the same with other seeds | 0.646, 0.645 | 0.662, 0.662 | 0.751, 0.740 | 0.760, 0.750 | yes, 7 and 8 | yes, 4 and 4 |
| 3515 p100, a usual Mac | 0.655 | 0.673 | 0.784 | 0.789 | yes, 4 | yes, 3 |
| 3522 p100, an exact Mac with every flaw | 0.662 | 0.677 | 0.738 | 0.753 | yes, 4 | yes, 3 |
| 3521 p100, a phone with a quarter of the light | 0.631 | 0.640 | 0.668 | 0.689 | no | no |
| 3531 k100, a usual Mac | 0.811 | 0.809 | 0.863 | 0.870 | yes, 3 | yes, 3 |
| 3541 k100, an exact Mac from 20 cm | 0.691 | 0.719 | 0.849 | 0.870 | yes, 111 | yes, 25 |
| 3562 k100, a usual Mac from 20 cm | 0.599 | 0.616 | 0.607 | 0.626 | no | no |
| 3542 p100, one raw photo of a usual Mac from 20 cm | 0.490 | 0.496 | 0.502 | 0.511 | no | no |
| six more: five sets of two photos and one raw photo | 0.709 to 0.839 | 0.715 to 0.839 | 0.745 to 0.926 | 0.756 to 0.927 | yes | yes |

(Simulated. Single near photos with the reader as it is now. Raw photos and sets with one from afar are never asked for the vote, so those lines are from before it. 3531 was asked with 0.002 less, all others carry as much or more, none was lost. It costs time: one near photo that was read before took 0.8 to 1.4 times as long. Sets with a photo from afar were about as quick or quicker, because they need fewer rounds.)

**A raw photo** (`results/raw-8001.txt`): seed 8001, one raw close-up of a Mac at its usual setting. `../raw/` had read it only with three photos (one came to 0.723 after 13 rounds). It is read after 1 round, 343 seconds, 1.8 GB, and just so once more with the reader as it is now (231 seconds, the machine was less busy).

## Where the difference came from

On 9015, starting from the reader's own state, one more look at all pixels (`lab/where.py`, `results/where-9015.txt`):

| Weights learnt from | Noise measured from | Carries |
|---|---|---|
| its own guesses | its own guesses | 0.656 |
| its own guesses | the truth | 0.661 |
| **the truth** | its own guesses | **0.692** |
| the truth | the truth | 0.700 |

So it is the weights, not how far each pixel is trusted. And four looks with its own guesses take it down step by step, 0.656, 0.650, 0.646, 0.642: it teaches itself its mistakes. Taking the weights apart gave these reasons, biggest first:

1. **The weights could not follow the lens.** They might change over the picture only in bumps one cell wide, and only as a bowl does. A lens that is softer at one side changes the picture of a cell in finer ways, and what the weights could not say looked like noise. This held back the weights from the truth too: on 9015 they now carry 0.80, not 0.70.
2. **Taking the three colours of a pixel apart did harm.** The step was drawn from sharper pretend photos. With colour as soft as in real photos it costs 0.03 on the phone photo: how the colours of one pixel go together says little about noise as coarse as a cell. (0.555 with it, 0.582 without, same weights.) On a dim photo with sharper colour it is worth 0.01, so the photo is asked now.
3. **The levels were not where the reader thought.** The screen's own curve moves the eight levels by up to 0.045 of the whole range. 0.03 on the monitor.
4. **Guesses lean on their neighbours.** What a guess is off by goes with the cells round it, a little. Learning from such guesses hands the mistake on. This is the part that the truth mends, and the only part of the list that is about learning. The usual correction for unsure guesses was in the reader already and is about right: with made-up errors half as big or half as big again, the weights are hardly better or worse.
5. **Where each pixel lies** is known to about a fiftieth of a cell. On the phone photo 9012 that costs 0.005.

By place and colour: the corners gain most. On 9015 the outermost ring went from 0.28 to 0.54, the middle from 0.79 to 0.88. All three colours gain.

## What was changed

All of it is in `finer.py`. It puts its steps in the places of `../trust/`'s when it is loaded.

| Name | What it does |
|---|---|
| `finer` | The weights may change in the shapes that a lens should make: moved a little, softened a little one way or the other, and so on, 27 shapes made from the weights themselves. (Thought out, and tried on pretend lenses. No real lens was measured.) Each may change over the picture as a surface of the fourth order. They are learnt from twice as many pixels. `finer.c` makes the sums quick. Without a C compiler numpy does them, slower. |
| `mix` by vote | Taking the three colours of a pixel apart is left out. After the first looks it is tried once with the same weights, and stays if the known cells say that it carries at least 0.002 more. `ON=mix` does it always. |
| `levels` | The levels are taken to be where the known cells show them. The known cells are one in 32. |
| `lean` | The guesses are put right before the weights are learnt from them. The levels that were sent have nothing to do with each other. So if the guesses of neighbouring cells go together, over many cells and by place, their errors must be what makes them. That much is taken off. No true byte is asked for: only that data looks like chance. |
| `places` | What is left over in the pixels says how far they lie from where the reader thought, on a net of 17 x 17 points. |
| `best` | The first looks end when one brings hardly anything. If the known cells say that the last look made it worse, it is taken back. |
| limit 4 | An ordinary photo is judged place by place from 4 camera pixels to a cell on, not from 5.2. `LIMIT=5.2` sets it back. |

What each step is worth before the code is asked, one put on top of the other:

| | 9001, usual Mac | 9010, phone | 9015, monitor | 3521, dim phone, sharper colour |
|---|---|---|---|---|
| today's reader | 0.602 | 0.539 | 0.635 | 0.632 |
| and limit 4 | the same | 0.556 | 0.672 | the same |
| and no `mix` | 0.596 | 0.571 | 0.666 | 0.622 |
| and `finer` | 0.619 | 0.590 | 0.735 | 0.624 |
| and `levels` | 0.619 | 0.598 | 0.761 | 0.631 |
| and `lean` | 0.619 | 0.596 | 0.767 | 0.630 |
| and `places` and `best` | 0.620 | 0.601 | 0.762 | 0.629 |
| and the vote | 0.620 | 0.601 | 0.762 | **0.640** |

(Simulated, `lab/play.py` with `OFF=`, logs in `results/parts/`. The best look is given. The vote was put in last, because 3521 had got worse than with today's reader.)

So nearly all of the gain is in `finer` and `levels`. `lean`, the only step that is about learning from wrong guesses, brings next to nothing before the code is asked once the others are in. In whole runs it was no more: with it 9010 was read after 17 rounds and without it after 19, 9001 after 7 and 7 (`results/rounds/9010-without-lean.txt`). It does slow down the harm of looking again and again: six looks at 9010 took the older weights from 0.586 to 0.567 without it, and from 0.591 to 0.583 with it. `places` was worth more there: before it was in, 9010 was not read.

With the new steps the weights learnt from the truth would still give more: about 0.01 on the two phone photos, 0.015 on 9001 and 0.035 on 9015. That part, the learning itself, is mostly still open.

## What did not help

Every single trial, with the little script it was made with and what came out, is in `results/steps.txt`. Most ideas failed:

- **Another size for the made-up errors** that the reader already uses against its own mistakes: with the true errors in their place the weights carry 0.0025 more on 9015, no size does better.
- **Mending the guesses by what the known cells show**: 0.672 for 0.680. By all cells together, everywhere alike: 0.680 for 0.680. The known cells are too few and all cells say too little unless their neighbours and the place are taken in, and that became `lean`.
- **Learning from what the known cells leave over in the pixels near them**: no use, what it says has nothing to do with what the weights lack.
- **Learning from every pixel**, or in blocks of cells: 0.681 for 0.680. Three times as many pixels: 0.004 more for twice the time. Twice as many was kept.
- **Pulling small weights towards nothing**, three strengths: 0.000 to 0.004 worse.
- **Changes over the picture shared by the four classes of pixels** (`lab/dead/finer-alike.py`): 0.5930 for 0.5934.
- **Every second cell a little brighter** (`lab/dead/finer-twins.py`), which the phone photo 9012 seemed to show: no gain.
- **Taking out noise that neighbouring pixels share**: 0.546 to 0.576 for 0.577 on 9010.
- **Mending the answers afterwards**, though the reader is told truly what they share with their neighbours: worse.
- **How a cell lies on the screen's real pixels**, as part of `lean`: nothing.
- **More looks**: each look after the best one is worse. That is why the best is kept.

## What is left

- **9012, a phone, is still not read from one photo.** It climbs from 0.60 to 0.642 and stops. The stronger code of [`../stronger/`](../stronger/README.md) needs 0.01 to 0.02 less at the start. Those two belong together. Together they read one z100 photo of this hold later that day ([`../joint/`](../joint/README.md)).
- **Soft colour on a usual Mac** (2.2) is far off: 0.61 and 0.64.
- **The pretend camera decides.** Reasons 1 and 3 depend on how the pretend lens changes over the picture and on the pretend screen's curve. Real lenses do such things too, but how much was not measured. The reader and the camera come from the same hands.
- **From 20 cm** a k100 of a usual Mac (3562) is still not read.
- **Old seeds only.** Nothing here says how often it reads. That needs fresh seeds from a list written down first.

## How to join it with the stronger code

Load `../stronger/read.py` first and `finer.py` after it, in one program, with `LIMIT=4` in the environment. They change different places: `finer.py` replaces `pixels.Shot`, `pixels.Joint`, both `show` and `rounds.begin`, and the stronger reader replaces `rounds.plain`, the choice of the code and its list of sizes. It was tried that both load together and that each change sits where it should. When this was written no photo had been read with the two together. That was done since, and counted: [`../joint/`](../joint/README.md).

## Files

`read.py` the reader, `finer.py` and `finer.c` its new steps. `trial.py` runs whole trials (`old.jobs`, `old.jsonl`; `old-vote.jobs`, `old-vote.jsonl`). `table.py` makes `results.txt`.

`lab/`: `lab.py` opens a kept photo (they are too big to be in the repository; `../shared/snap.py` makes one from a photo file, and `WEIGHTS_SCRATCH` says where they lie), `play.py` a whole reading from it, `where.py` the first question, `bench.py` for quick trials, `again.py` old photo files once more. They use the true bytes to say what is carried; the reader does not. `lab/dead/` two ideas that were built and dropped.

`results/`: `steps.txt` every trial of one step, `rounds/` and `parts/` the logs behind the tables, `again.jsonl` and `again-vote.jsonl` the same photo files as before, `raw-8001.txt`, `where-9015.txt`.
