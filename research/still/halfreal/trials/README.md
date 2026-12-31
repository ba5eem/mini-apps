# Half-real photos of the 100 KB code

31 December 2026. **Unfinished and not attacked.** A usage limit cut this off on 27 December at 02:40 UTC. The half-real photos carry the blur, colour smoothing and leftover noise that were measured in real iPhone photos ([`../README.md`](../README.md)). One try a line. Every line that was run is below.

**The 100 KB code: 0 of 13 with the reader as it is, and 0 of 6 with a first mend. A 58 KB code: 3 of 4, one photo each.** No wrong bytes.

"Asked" is the share of the bits that the photo carries when the error-correcting code is first asked. z100 needs about 0.60 to 0.61. Leftover: *ours* is as weak as in our pretend camera, *half* is half way, *full* is as strong as in the real photos.

## The reader as it is (`first.jsonl`, reader `../../whole/read.py`)

| Screen, one photo | z100, ours | half | full | c (58,035 bytes), full |
|---|---|---|---|---|
| 24-inch monitor, 1x | no, 0.582 | no, 0.539 | no, 0.495; two photos no, 0.521 | **read** |
| Mac, usual, 0.5x | no, 0.303 | no, 0.289 | no, 0.263 | no |
| Mac, exact, 0.5x | no, 0.413 | no, 0.396 | no, 0.344 | **read** |
| Phone, 0.5x | no, 0.387 | no, 0.327 | no, 0.277 | **read** |

So the 0.5x close-up is much further off than the monitor, even with weak noise. It is not only noise that stops it.

## A first mend (`read-undo.py`, `undo.py`; `helped.jsonl`)

It takes back the phone's sharpening and colour smoothing on the numbers of the file, turns them into light, and puts the same smoothing on again in light. The reader then sees what it expects. The known cells choose between the measured phones; here it was not allowed the one that the photo was made with.

| Monitor, hold 9701 | Before | With the mend |
|---|---|---|
| ours | 0.582 | 0.650 at first, 0.700 at best, **still not read** |
| half | 0.539 | 0.635, 0.657 at best |
| full | 0.495 | 0.580 |
| full, two photos | 0.521 | 0.616, 0.634 at best |
| full, and it may use the right kernel | 0.495 | 0.581 |
| full, second mend on top (`read-back.py`) | 0.495 | 0.579: adds nothing |

**The mend is worth 0.07 to 0.10, which is a lot, and brings the monitor to the edge.** The notes in `helped.jobs` say that on the two holds it was tuned on, three photos of a monitor were read and two were not. That run was only kept outside the repository, so take it as a hint.

## Where to go on

1. The rest of `helped.jobs`: first three photos of the monitor (holds 9701 to 9704), then the close-ups.
2. `parts.jobs`: puts the measured things back one at a time, to see which costs most.
3. Find out why 9701 "ours" stops at 0.70 though it started above what z100 needs.
4. Better than undoing it: teach the reader the phone's own order of work (smooth on the numbers, sharpen, then save) in its model of a cell.

`rest.py` and `photo.py` need pieces of leftover from published photos, which were kept out of the repository because they are other people's. `sources.txt` and `../sources.txt` say where to get them; `rest.py` cuts them.
