# Where 100 KB in one still picture stands

Written 31 December 2026, when the work was paused. To take it up again, read [`../RESUME.md`](../RESUME.md). Numbers with an E are entries in [`../log.md`](../log.md).

## The answer

**Not yet.** The goal is 100 KB in one still picture 375 pixels wide, read by an iPhone from a screen.

- **On pretend photos it works.** 100,128 bytes came back whole from one ordinary photo in 62 of 84 tries, and from up to three photos in 74 of 84 (simulated, E81).
- **On photos made from measurements of real iPhones it does not.** The 100 KB code was read 0 times of 13 there. A 58 KB code was read 3 times of 4 (half real, E83).
- **Nobody has photographed the code with a real phone.** The biggest still code a real iPhone has read holds about 6,000 bytes (E84; this line said 2,899, from E20, before that result reached the main branch).

So the picture can hold the data. What is missing is a reader that understands what a real iPhone does to a photo.

## What was built

| Part | What it does | Where |
|---|---|---|
| The code | 375 x 375 coloured cells, 8 strengths each of red, green and blue. A third of it is spare, for mending errors. Two versions of the same size: p100 (on the test page) and z100 (a little stronger) | `still/final/`, `still/stronger/` |
| The test page | Shows the codes on a screen and says how to photograph them. 14 sizes, from 24 KB to 197 KB | `still/show.html` |
| The reader | A Python script with C. It gets photo files and nothing else, finds the code, learns from the photo how the camera changed each cell, and mends the errors. 8 to 100 seconds a photo | `still/whole/read.py` |
| Pretend cameras | Make photos to test with | `still/zoom/check/near.py`, `still/nearer/`, `still/halfreal/halfreal.py` |

## How it got here

1. **The proposal** that started this (ChromaWave-100K) counted on more room than a phone photo has (`2026-12-22-proposal-review.md`).
2. **Arithmetic.** 100 KB in 375 x 375 needs one cell a pixel and 5.7 bits a cell (E18). That is near the edge of what a photo holds.
3. **Other ideas** were looked at: waves in place of cells, pictures that hide data, other shapes, neural networks, moving codes. Plain coloured cells with a clever reader did best (`2026-12-22-100kb-in-375-pixels.md`, E23 to E36).
4. **Going near.** From 5 cm with the 0.5x camera a cell gets six camera pixels in place of two or three. That made 100 KB possible in simulation (E44 to E46).
5. **A desk monitor** does as well with the ordinary 1x camera from 15 cm, because its pixels are bigger (E64, E65).
6. **Colour in real photos is softer than we had pretended** (measured, E73). One photo was no longer enough on many screens (E74). Three were (E75).
7. **A better reader and a stronger code** made up for that (E79). One whole, fast reader joined it all (E80), and a big count followed (E81).
8. **The check against real iPhone photos** then showed that our pretend camera is wrong in one way that matters (E82).

## The finding that changes the plan

An iPhone softens colour to hide noise. We had pretended that it does so on the light itself. Real photos say it does so later, on the numbers it saves. The reader relies on the first. The same noiseless photo is read one way and not the other (E82).

Phones also sharpen brightness, and leave more behind that the picture does not explain. A first mend that takes the phone's work back gained a good part of what is missing on a monitor, though no 100 KB photo was read with it yet (E83):

| Share of the bits that a photo carries; about 0.60 is needed | Before | With the first mend |
|---|---|---|
| Monitor, real leftover in full | 0.50 | 0.58 |
| Monitor, half of it | 0.54 | 0.63 |
| Monitor, two photos, in full | 0.52 | 0.62 |
| Close-ups with the 0.5x camera, in full | 0.26 to 0.34 | not tried |

## What does not work, so nobody need try it again

- Cells 2 pixels wide: they would need more bits a cell than a screen pixel has (E18).
- Reading with more patience, and allowing for noise that neighbours share (E75).
- Four ideas for soft colour and shapes that were worked out and put away (E69, E75).
- An older 1080p TV, a laptop set to 125 %, a strongly flickering backlight (E64, E65).
- Hoping for one lucky photo: photos of one hold mostly succeed or fail together (E81).

## Still open

- **What does a real iPhone photo of the code look like to the reader?** This decides everything else.
- Can the reader learn the phone's own order of work?
- Raw photos skip the colour smoothing and did well in simulation (E76). Nobody has shown that an iPhone gives one from its 0.5x camera at 5 cm.
- On an iPhone the reader would take 10 to 25 seconds for an easy photo. That was computed from the version before the newest one (E78). It was never run on a phone.

## How far to trust this

E1, E17 and E20 are from a real iPhone. Everything else about still codes is simulated, computed, or half real. E37 to E79 were mostly attacked by a second worker who tried to prove them wrong. **E80 to E83 were not:** the work was cut off first.
