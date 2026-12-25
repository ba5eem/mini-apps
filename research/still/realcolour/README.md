# Is colour in the pretend photos as sharp as in real iPhone photos of a screen?

25 December 2026. Two measurers worked apart: [`waves/`](waves/notes.md) and [`edges/`](edges/notes.md). This page checks both, then puts pretend photos of the same pictures through the same measures.
MEASURED: from real photos others have published. SIMULATED: from pretend photos. COMPUTED: a sum. "Pixels" are pixels of the photo. "Sigma" is the width of the bell-shaped blur that smears as much.

## What came out

- **Real colour is about three times as blurred as real brightness** (MEASURED, both measurers, 1x photos of 12 megapixels).
- **The camera of the big counts has colour that is far too sharp.** That is `../nearer/verify/harsh.py` with "all" (E61, E64 and others). Of the twelve real photos compared only one was as sharp, in one of its two colours and by one of the two measures.
- **The second pretend camera with `colour=1.5` is about right** (`../zoom/check/near.py`). One figure a photo: middle 1.5, from 0.8 to 2.2 for eleven of the twelve photos, 0 for the twelfth.
  So 1.5 is the middle of real photos. The check that chose it called it the soft end. That is not so.
- **To make the first camera fit, give it `colour=2.5`** (1.2 to 3.2, from fewer pretend photos). Its `colour=` works in another way, so the two numbers differ.
- **Real brightness is sharper than in both cameras.** There the pretend photos are on the safe side.
- **Real photos hold more that the shown picture does not explain**: in brightness 2 to 3 times as much, in colour 1.3 to 2.5 times as much as in `near.py`, and about as much as in the first camera.
  Part of it is moire, which these photos were chosen for, and part is the fault of laying one picture on the other. It cannot be parted here.
- **No bits a cell can be promised from these photos.** On the same photos the two measurers' sums differ by 3 to 4 bits: for the 14 Pro `edges/` has more, for the XR or 13 `waves/` has.

## The same pictures, real and pretend

Sigma of colour as each measure finds it, nothing put right. Middle of the pictures both could use (up to 12, six from an iPhone 14 Pro, six from an iPhone XR or 13).

| | Real (MEASURED) | `near.py` 0 | **1.5** | 2.2 (4 pictures) | 3.0 | First camera | First camera, `colour=1.5` (4) | 3.0 (4) |
|---|---|---|---|---|---|---|---|---|
| `waves/`, red minus brightness | **3.28** | 2.11 | **2.63** | 3.05 | 3.64 | 1.86 | 2.31 | 3.45 |
| `waves/`, blue minus brightness | **3.08** | 2.33 | **2.98** | 3.56 | 4.07 | 2.10 | 2.46 | 3.47 |
| `edges/`, red minus brightness | **2.97** | 2.38 | **3.01** | 3.69 | 4.47 | 1.76 | 2.44 | 3.82 |
| `edges/`, blue minus brightness | **3.21** | 2.41 | **3.20** | 3.94 | 4.61 | 1.57 | 2.30 | 3.76 |
| Brightness, `waves/` | **1.00** | 1.14 | 1.18 | 1.14 | 1.20 | 1.38 | 1.38 | 1.37 |
| Brightness, `edges/` | **0.84** | 1.22 | 1.22 | 1.20 | 1.22 | 1.33 | 1.30 | 1.27 |

The `colour=` of `near.py` that fits, by picture, middle (a tenth below, a tenth above; figures):

| | `waves/` | `edges/` |
|---|---|---|
| iPhone 14 Pro | 2.2 (1.6 to 3.2; 6) | 1.1 (0 to 2.4; 12) |
| iPhone XR or 13 | 2.0 (1.0 to 2.3; 10) | 1.7 (0.8 to 2.2; 12) |
| All 28 and 40 real photos of the measurers, by the middle of the pretend ones | 1.0 to 2.4 | 1.2 to 1.4 |

How well this can be read off (SIMULATED): pretend photos of `colour=1.5`, taken for real ones, came out at 1.50 (1.2 to 1.9 by `waves/`, 0.1 to 2.1 by `edges/`). So part of the spread over the real photos is the measure's.

Bits a cell at 4.4 pixels, real less pretend, the same picture each time (COMPUTED; 5.69 are needed): against `near.py` 1.5, `waves/` -3.3 (-5.1 to -0.4; 6 pictures), `edges/` -0.8 (-3.2 to +0.9; 8).
Exchanging the parts in the sum of `waves/` shows that softness of colour and brightness together makes up under 1 bit. The rest is what is not explained.

## What was checked, and what is struck

What holds: both measurers' made-up tests, three of each run again, came out to the last digit. So did one real photo of each. Their tables of bits come out again from their files. Their two sums agree within 0.1 bit if given the same blur and noise. All 24 files read here have their colour at half size and no camera data, as both say.

Struck:

1. **"The 14 Pro smooths colour more than the XR or 13"** (`waves/`: 3.4 against 2.4 to 2.75). On photos drawn by chance `edges/` finds them alike (2.8 and 2.9). On the twelve photos here `waves/`' own measure finds them alike too. So the gap most likely comes from which pictures were taken.
2. **"The pretend camera fits the XR or 13 and is too kind for the 14 Pro"** (`waves/`). Same reason. And that was a third camera (`../../chart/pretend.py`), not one of the two that the counts named here were made with.
3. **"The 1x and close-up cameras are a little kind in colour, by 0.3 to 0.6"** (`edges/`). It compared edges on a chart, in light, with its own measure on the file's numbers. By the same measure on the same pictures `near.py` is right (3.01 and 3.20 for 2.97 and 3.21). The first camera is out by much more, about 1.2 to 1.6.
4. **"Real photos are narrow in light and wide on the file's numbers, so phones smear colour on those numbers"** (`edges/`). The habit is real, the reason is not shown: a pretend camera that smears in light does it too (`results/local-light.jsonl`, four pictures). So `coded=1` is not shown to be nearer to a phone.
5. **"The pretend cameras smear every colour alike, real phones do not"** (`edges/`). By the same measure the pretend ones smear strong colour less too, by 0.1 to 0.5, where the real ones do by 0.2 to 0.7. Most likely their noise reduction does it. On two pictures of the 14 Pro the real effect was at least twice the pretend one, on one of the other phone it was not larger.
6. **The bits of `edges/`** are 0.76 too high at every size. Red, green and blue with evenly spread strengths can carry that much less than its sum takes for granted. It says so and does not take it off. "10 to 11 at 6 pixels" is 10 to 10.5, "7 to 9 at 4" is 6.3 to 7.9.
7. **The bits of `waves/`, 6.1 for the 14 Pro and 10.1 for the XR or 13**, as a difference between phones. On the same photos the other measurer has it the other way round.

## What follows for the three ways to take the photo

- **Desk monitor, 1x from 15 to 20 cm.** The nearest to these photos: a 1x lens too, a similar size of screen pixel. The count of E64 (21 of 21) was made with colour that is too sharp, so it flatters. With `colour=1.5` a 24-inch monitor was read 2 of 2 (SIMULATED, E71), with something to spare. That is the fair setting, and two tries are no count. **The next step is a count with `near.py` at 1.5 and at 2.2,** or the first camera at 2.5.
- **Close-up from 5 cm, 0.5x.** Another lens, and nothing here measures it. If the phone smooths by as many pixels there, `colour=1.5` is the fair setting too, and the counts of E61 and after are too kind in colour. With 1.5 one photo was read on 3 of 4 small screens, the fourth from three photos (SIMULATED, E71).
- **2x button.** Nothing here measures it. But E71 left open whether 1x photos smooth colour at all. They do. So its fairer race is the one with colour smoothed in both, which speaks for 2x over 1x from the same place, if the 2x photo smooths by no more pixels.

What does not follow: that a real photo of the code will be read, or will not. These are 1x photos of ordinary pictures. The code's pattern is finer and its colours are stronger.

## Not known

- **How strong colour fares.** In the places of strongest colour of all 40 photos (4 to 8 a line) the blur is that of `colour=0` to 0.8. In the pictures compared here it is not sharper than elsewhere on the XR or 13. A code's colours are stronger than any of them. So 1.5 may be too soft for a code.
- **What strong steps in brightness do.** `edges/` found four photos where small coloured marks lost half their colour or more. No pretend camera does that. A code is full of such steps. So 1.5 may also be too kind.
- **In light the answer is another.** There real blue comes out sharper than in `near.py` (about 1.1 against 1.9, four pictures; red alike). A straight filter in light can hardly tell `colour=0` from 1.5. Both measurers show that light misleads for colour. It is still a doubt.
- Phones after the 14 Pro, photos of 24 or 48 megapixels, the 0.5x lens up close, the 2x button, and photos not saved twice.
- Which of XR and 13 took a photo, how many phones there were, and what the shown pictures looked like before the sets' makers saved them.
- Twelve pictures, chosen by a rule written first (`rule.txt`). `colour=2.2` was planned for all and run on four, to save time. The first camera's 1.5 and 3.0, `coded=1` and the comparison in light were added after the first results.

## Files

- `rule.txt` which pictures and what is compared, written before any photo was fetched. `cameras.py` pretend photos. `run.sh` both measures on every pair. `light.sh` the comparison in light. `compare.py` makes `results/compare.txt`.
- `results.txt` the numbers behind this page. `results/` everything as it came out. `sources.txt` where the photos and cameras come from.
- `waves/` and `edges/` are as their writers left them. No photo or piece of one is here. They were deleted after the work.
