# Review of the "ChromaWave-100K" proposal

Written 22 December 2026. The proposal is a 20-page technical document, "100 KB in One Static Optical Code", written for this project by another AI agent. It was read in full, its facts were checked against this repository and outside sources, and its capacity claims were checked with an independent simulation (`research/sim/`). The proposal itself is not in the repository; the owner has it.

Everything numerical on this page that says "simulation" comes from pretend photos, not real ones.

## What the proposal says

- **Goal.** 100,000 bytes of arbitrary data in one still picture on a 1920 × 1080 screen, read from one handheld iPhone photo, offline, exact (checked by SHA-256).
- **Starting point.** 2,854 bytes in black and white and 8,578 bytes in a colour code, which it counts as a gap of 11.7 times.
- **Diagnosis.** The ceiling today is three stacked QR codes read by Apple's own QR reader, not the screen or the camera.
- **Verdict.** Not possible at 241 to 307 pixels across (a 75 to 85 mm code on a 24 to 27 inch 1080p monitor). Possible at 576 to 720 pixels across.
- **Its numbers.** A theoretical limit of about 8.45 bits per screen pixel, and a practical 2.5 to 3.2 bits per screen pixel after overheads: 82 to 104 KB at 512 pixels, 103 to 132 KB at 576, 128 to 207 KB at 640 to 720. These come from assumed blur (0.55 of a screen pixel for brightness, 1.05 for colour) and assumed noise (2.5%).
- **Design ("ChromaWave").** Blocks of 2 × 2 screen pixels. Brightness changes every pixel; colour is shared by the block. Each block shows one of 4,096 or 16,384 combinations (12 or 14 bits). Soft error correction (LDPC at a rate of 0.70 to 0.80, plus Reed-Solomon), bullseye corner marks, small alignment marks, 64 colour patches, and RAW capture on the iPhone.
- **Four other designs considered.** A plain grid with more levels ("Bitzy-Matrix"), a frequency design (2D-COFDM), one based on sub-pixel geometry, and a neural-network code.
- **Plan.** A simulator first, then decoders, with milestones at 8.5, 20, 40, 70 and 100 KB. The first real iPhone photo comes at the 20 KB milestone.
- **Success test.** 100,000 random bytes, at least 18 of 20 shots, 2 seconds or less.

## What is proven today

| Code | Bytes | Evidence |
|---|---|---|
| Black and white | 2,854 | Phones read it |
| Colour, biggest a phone has read (Orbit Plus) | 2,556 | Real iPhone, from a screen |
| Colour at one screen pixel per square (Orbit) | 970 | Real iPhone, held close |
| Colour, full size | 8,578 | Pretend photos only (`tools/color-sim.py`) |
| Best published colour QR (HiQ, printed, 42 mm) | 8,900 | Phone, in the paper's own tests |

The sizes come from `research/sim/repo_facts.js` (output in `research/sim/results/repo_facts.txt`) and the phone results from `NEXT.md`, `reader/TESTING.md` and the `/color/` page.

## Where the proposal is wrong about this project

- **The real gap is about 40 times, not 11.7.** No phone has read the 8,578-byte code, as far as the repository records. The biggest colour code a phone has read holds 2,556 bytes.
- **The "724 px code currently displayed" isn't on the site.** The big code on `/color/` is 89 squares at 4 pixels with a 2-square margin: 372 pixels wide.
- **The existing simulator has already been too hopeful.** It passed codes the phone then read one time in four, and it didn't predict that tagging the picture as Display P3 or drawing squares at one and a half pixels would stop the phone reading.

## What to keep from it

- The diagnosis: stacked QR codes and Apple's reader are the ceiling.
- One purpose-built grid, error correction that uses how sure each reading was, calibration from the photo itself, and RAW capture.
- Capacity depends on how many screen pixels the code covers.

## What to change

- **Nothing in it was measured.** Every capacity number rests on assumed blur and noise.
- **It picks the most intricate layout first.** In the simulation that layout has the thinnest margin (below).
- **Real photos come late.** They should come first: a test picture and a script that reads photos of it, before any decoder is built.
- **It is screen-only.** Many brightness levels per pixel can't be printed at this fineness.
- **It treats a 7 to 8 cm code as fixed and so rules out desktop monitors.** On 22 December the owner set the size instead: 375 pixels wide, one still picture. The proposal's own practical figure gives only 44 to 56 KB at 375 pixels, so its design can't reach 100 KB there. See `2026-12-22-100kb-in-375-pixels.md`.

## The independent check

Method: `research/sim/sim.py` draws each screen pixel as three stripes (red, green, blue), blurs it, samples it onto a rotated 12-megapixel Bayer sensor with colour mixing and noise, then trains a simple reader on known cells and measures how many bits per pixel the other cells really carry. Payload in KB assumes 6% of the code is spent on marks and known cells and that error correction gets 85% of what the photo carries.

The proposal's layout is an approximation of it (`run_dual` in `sim.py`), judged on the proposal's own blur, noise and camera distance (`own_terms.py`). Noise 2.5%:

| Layout | Cells across | Aligned exactly | Off by 0.1 screen px | Off by 0.2 screen px |
|---|---|---|---|---|
| Proposal's, 12-bit block | 640 | 121 KB | 112 | 89 |
| Proposal's, 14-bit block | 640 | 129 | 113 | 89 |
| Plain 8 colours | 640 | 123 | 123 | 117 |
| Plain 8 colours | 720 | 155 | 151 | 124 |
| 8 colours with four greens | 720 | 189 | 173 | 129 |

What it showed:

- **There is room on paper** at 640 to 720 cells across: about 1.2 to 1.5 times what 100 KB needs with the plain layout.
- **The proposal's layout has the thinnest margin.** It drops under 100 KB once the reader's idea of where the cells are is off by a fifth of a screen pixel, which is less than one camera pixel.
- **The best number of cells is 720 to 900** when the code fills a 12-megapixel photo (the "size" sweep).
- **A weak reader can make a layout look bad.** The first version of the reader sampled too few points and the proposal's layout showed 24 to 38% colour errors in sharp focus. That was the reader, not the physics; every layout was rerun with a stronger reader and the earlier numbers were thrown out. The lesson is kept here because the same trap waits in any comparison of layouts.

Full tables: `research/sim/results/tables.txt`.

Not modelled: focus changing across a tilted code, glare, flicker bands, Apple's photo processing, lens distortion and a moving hand. Real photos will come out lower.

## What was recommended on the day

1. Measure with real photos first.
2. Build to the measurement, on the desktop, against real photos: one grid, about half the bits spent on error correction, known cells throughout, a hash so the result is exact or nothing, a small ordinary QR code in a corner.
3. The iPhone last: RAW capture and a Swift port.

A statement in that first answer was wrong and was corrected the same day: "at ordinary QR size the ceiling is roughly 15 to 35 KB". That assumed eight colours. With more colours per pixel the ceiling at 375 pixels is higher, in simulation.

## Sources

See `research/prior-art.md`.
