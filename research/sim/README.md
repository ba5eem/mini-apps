# Pretend-photo simulations

Everything here is a simulation. None of it is a measurement, and this kind of model has been too hopeful in this project before: the first colour-code simulator (`tools/color-sim.py`) passed codes a real iPhone then read one time in four. Use these numbers to decide what to measure, not what to claim.

## What the model does

1. **The screen.** Each screen pixel is drawn as three vertical stripes: red, green, blue. From `sim375.py` on, each stripe is also a little too bright or too dim, the same in every photo (the screen's own unevenness).
2. **The lens.** A Gaussian blur, given in camera pixels.
3. **The sensor.** The picture is sampled onto a slightly rotated grid, the colours are mixed the way a camera's filters mix them, each photosite keeps one colour (a Bayer mosaic), and noise is added that grows with brightness.
4. **The reader.** Fills in the mosaic, looks up each cell at its known place plus an alignment error it doesn't know about, and passes the samples around that place through a small linear filter trained on 40 to 45% of the cells, whose contents it is told.
5. **The score.** Mutual information between what was shown and what was read, measured on the rest of the cells: how many bits per pixel the photo really carries.
6. **Payload.** Pixels × (1 − overhead) × bits per pixel × 0.85 ÷ 8,000 gives KB. Overhead is the share spent on the frame and known pixels: 6% in the first sweeps, 8% from `sim375.py` on. The 0.85 is what a good error-correcting code keeps of what the photo carries.

Words used in the scripts and tables:

- `m`: camera pixels per screen pixel.
- `blur`: lens blur (sigma) in camera pixels.
- `noise`: sensor noise as a share of full brightness.
- `slip` or `align`: the alignment error the reader doesn't know about (rms), in screen pixels in the early sweeps and in camera pixels in `sweep2.py`.
- `uneven`: how much each stripe's brightness is off (rms).
- `M`: levels per colour light. M = 2 is 8 colours, 4 is 64, 8 is 512, 16 is 4,096.
- `dual Y4 C4`: the proposal's layout, approximated: brightness changes every pixel, colour every 2 × 2 block.

## Not modelled

Crosstalk between neighbouring pixels inside the screen, the sparkle of a matte coating, brightness changing with viewing angle, the computer re-scaling the picture, glare, flicker bands, lens distortion and colour fringes, focus changing across a tilted code, a moving hand, and Apple's photo processing.

`../chart/pretend.py` is this model with some of that added, to test the photo checker: the picture seen at an angle, lens distortion, colour fringes, darker corners, flicker bands, a simple version of a phone's processing, and a guess at a Mac's re-scaling.

## The scripts

| Script | What it asks | Results |
|---|---|---|
| `repo_facts.js` | How big are the codes this project has really made? | `results/repo_facts.txt` (E1), `results/repo_facts-at-6ca1683.txt` (E20, after main added apps and shrank a Plus game) |
| `sim.py` | The model itself. Imported by the others. | |
| `sweep.py blur` / `slip` / `size` | Ten layouts against blur, against alignment error, and at different numbers of cells | `out_blur.json`, `out_slip.json`, `out_size.json` |
| `own_terms.py` | The proposal's layout on the proposal's own assumptions | `out_own.json` |
| `sim375.py main` | A 375 × 375 code with 2 to 16 levels per light | `out375_main.json` |
| `ideas.py` | Protecting coarse and fine bits separately; several photos of one still code | `out_ideas.json`, `ideas.txt` |
| `sweep2.py` | A cell per real screen pixel on a 2× screen; a code taller than wide | `out_sweep2.json`, `sweep2.txt` |
| `picture_as_file.py` | What survives when the picture is passed as a file and re-saved as JPEG | `picture_as_file.txt` |
| `dictionary.py` | Would a shared dictionary in the reader make apps smaller? | `dictionary.txt` |
| `reach.py` | How far should the reader look around a cell? | `reach.txt` |
| `dense-in-375.js` | What does a dense code (`tools/dense.js`) hold in a picture 375 page pixels wide, and how far from 100 KB are the dense codes a real iPhone was shown? Arithmetic, in Node. | `dense-in-375.txt` |
| `tables.py` | Prints the tables for the first five from the JSON | `tables.txt` |

The files in `results/` are the runs of 22 December 2026, kept as they came out. The random seeds are fixed, so a rerun on the same versions (Python 3.13, NumPy 2.5, SciPy 1.18) gives the same numbers.

## Running them

```bash
pip install numpy scipy pillow
pip install zstandard brotli pyppmd   # only for dictionary.py
```

```bash
cd research/sim
python3 sweep.py blur && python3 sweep.py slip && python3 sweep.py size
python3 own_terms.py
python3 sim375.py main
python3 tables.py > results/tables.txt
python3 ideas.py > results/ideas.txt
python3 sweep2.py > results/sweep2.txt
python3 picture_as_file.py > results/picture_as_file.txt
python3 dictionary.py > results/dictionary.txt
python3 reach.py > results/reach.txt
node repo_facts.js > results/repo_facts-at-COMMIT.txt   # a new name each time: results/repo_facts.txt is the run for E1
```

Each sweep takes a few minutes on four cores; `sim375.py main` takes about ten.

## A trap to remember

The first reader sampled a 5 × 5 patch around each cell. With that, the proposal's layout showed 24 to 38% colour errors in sharp focus, which looked like a flaw in the layout. It was the reader. With a 9 × 9 patch the errors went away, every layout was rerun, and the earlier numbers were thrown out. Any comparison of layouts is also a comparison of readers, so check the reader on an easy case first.

The same trap came back smaller. In `sim375.py` and `ideas.py` the 9 × 9 patch reaches 1.5 cells each way, and in a soft photo a cell's light has spread further. `reach.py` shows a 13 × 13 patch reaching 2 cells reads 0.17 to 0.31 bits a cell more at 16 levels in soft photos, and 0.07 more in a sharp one. So the figures from those two scripts for soft photos (E6 to E8 in `../log.md`) are a little low. The first sweeps already reached 2 cells, and `sweep2.py` widened its patch with the blur. Nothing has been rerun: the photo checker in `../chart/` looks 2 cells each way, and real photos are the next step.
