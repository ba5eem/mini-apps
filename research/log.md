# Research log

Every experiment, in the order it was done. Each has a number so a page or a paper can point at it. Add new entries at the bottom; don't rewrite old ones. If an old entry turns out wrong, add a line under it saying so.

Kinds of result: **measured** (a real phone and a real screen), **simulated** (pretend photos), **computed** (arithmetic or a file test with no camera in it).

---

## 22 December 2026

The day started from a 20-page proposal, written by another AI agent, for putting 100 KB in one still code. The owner asked for a review, then set the size (375 pixels wide, one still picture) and asked for ideas well beyond QR codes.

### E1. How big are the codes this project has really made? (computed)

- **Why.** The proposal counted the gap to 100 KB from 8,578 bytes. Check what has really been made and read.
- **Method.** `sim/repo_facts.js` packs every app with the site's own tools and counts squares.
- **Result.** 1,147 apps. The biggest (`masyu.html`) is 1,960 bytes: 149 squares in black and white, 89 in colour, shown 372 pixels wide on `/color/`. The median app is 1,473 bytes. The ten Plus games are 2,311 to 3,043 bytes and 97 to 109 squares. Orbit is 970 bytes and 65 squares in colour. A full colour code is 177 squares: 93,987 marks for 68,624 bits of app.
- **What it means.** The biggest colour code a phone has read holds 2,556 bytes (Orbit Plus, `NEXT.md`), so the real gap to 100 KB is about 40 times. No "724 pixel code" is on the site.
- **Files.** `sim/results/repo_facts.txt`.

### E2. Ten layouts against blur (simulated)

- **Why.** An independent check of the proposal's capacity numbers.
- **Method.** `sim/sim.py` and `sim/sweep.py blur`: 3.75 camera pixels per screen pixel, blur from 0.6 to 3.5 camera pixels, noise 1.2% and 3%.
- **Result, bits per screen pixel carried at 1.2% noise.** Eight colours at one pixel per cell: 3.00 up to a blur of 2.6, then 2.82 and 2.10. Sixty-four colours: 6.00 up to a blur of 1.8, then 5.88, 4.71, 3.20, 2.00. Eight colours at two pixels per cell: 0.75 at every blur. The proposal's layout (12-bit block): 3.00 up to 2.2, then 2.72, 2.17, 1.73.
- **What it means.** Cells of 2 × 2 pixels throw away three quarters of the picture for safety that one-pixel cells didn't need in this model. More levels pay off until the blur passes about 2 camera pixels, and then every layout falls to about the same 2 bits.
- **A wrong turn, kept.** The first reader sampled a 5 × 5 patch and made the proposal's layout show 24 to 38% colour errors in sharp focus. That was the reader, not the layout. Every layout was rerun with a 9 × 9 patch; the first numbers were thrown out and are not in the results.
- **Files.** `sim/results/out_blur.json`, `tables.txt`.

### E3. Alignment error the reader doesn't know about (simulated)

- **Method.** `sim/sweep.py slip`: the reader looks for each cell in slightly the wrong place, by 0 to 0.3 of a screen pixel (rms).
- **Result at a blur of 1.0, bits per screen pixel at errors of 0, 0.1, 0.2, 0.3.** Eight colours: 3.00, 3.00, 2.99, 1.95. Sixty-four colours: 6.00, 5.96, 4.92, 2.59. Proposal's 12-bit block: 3.00, 2.98, 2.67, 1.97.
- **What it means.** Knowing where the cells are to within a tenth of a screen pixel is as important as the colours. At three tenths, every layout loses a third or more.
- **Files.** `sim/results/out_slip.json`, `tables.txt`.

### E4. How many cells across is best? (simulated)

- **Method.** `sim/sweep.py size`: the code always fills 2,700 camera pixels; the number of cells across goes from 500 to 1,200.
- **Result, payload in KB for eight colours.** At a blur of 1.8: 123 KB at 640 cells, 192 at 800, 292 at 1,000, 313 at 1,200. At a blur of 2.6: 123, 169, 146, 123. At a blur of 3.0: 121, 126, 98, 85.
- **What it means.** In a sharp photo more, smaller cells win. In a soft one the best count is 720 to 900.
- **Files.** `sim/results/out_size.json`, `tables.txt`.

### E5. The proposal judged on its own assumptions (simulated)

- **Method.** `sim/own_terms.py`: the proposal's blur (0.55 of a screen pixel at 640 across), its noise (2.5% and 3.5%) and its camera distance (the code spans 2,355 camera pixels).
- **Result, KB at alignment errors of 0, 0.1 and 0.2 of a screen pixel, noise 2.5%.** Proposal's 12-bit block at 640: 121, 112, 89. Its 14-bit block: 129, 113, 89. Plain eight colours at 640: 123, 123, 117. Plain eight colours at 720: 155, 151, 124. Eight colours with four greens at 720: 189, 173, 129.
- **What it means.** On paper there is room at 640 to 720 cells. The proposal's own layout has the thinnest margin of the ones tried.
- **Files.** `sim/results/out_own.json`, `tables.txt`. Write-up: `notes/2026-12-22-proposal-review.md`.

### E6. A code 375 pixels wide with many levels per pixel (simulated)

- **Why.** The owner fixed the width at 375 pixels. At that size eight colours top out at 41 KB, so the only way is more levels per coloured light.
- **Method.** `sim/sim375.py main`: 2 to 16 levels per light; 7.2 camera pixels per screen pixel (a desk monitor) and 4.5 (a laptop); blur 1.2 and 2.0; each light's brightness off by 0, 2 or 4%; alignment error 0, 0.05 or 0.1 of a screen pixel.
- **Result.** 100 KB needs 7.27 bits per pixel. Desk monitor: 8 levels carry 8.51 to 9.00 (117 to 124 KB) and 16 levels 9.39 to 11.91 (129 to 164 KB). Laptop: 8 levels carry 6.91 to 9.00 (95 to 124 KB), and the best choice of levels 6.91 to 11.51 (95 to 158 KB). The worst laptop case (blur 2.0, alignment error 0.1) lands at 95 to 101 KB.
- **What it means.** Not ruled out, with no margin in a soft photo. Four levels (64 colours) can't reach 100 KB in a square whatever the photo: 6.00 bits is 82 KB.
- **Files.** `sim/results/out375_main.json`, `tables.txt`.

### E7. Protecting the coarse and fine bits of a level separately (simulated)

- **Method.** `sim/ideas.py`: for 4, 8 and 16 levels, how much each binary digit of the level carries, coarsest first, in a good, a fair and a poor photo.
- **Result.** Fair photo, 16 levels: 0.89, 0.73, 0.48, 0.24 of a bit. Good photo, 16 levels: 1.00, 0.97, 0.91, 0.80. One photo, 16 levels against 8: 11.03 against 8.88 bits per pixel in a good photo (24% more), 6.99 against 6.88 in a fair one, 1.07 against 1.10 in a poor one.
- **What it means.** Sixteen levels with a separate amount of error correction for each digit is about as good as eight in a fair or poor photo and clearly better in a good one. It lets one format serve good and middling photos.
- **Files.** `sim/results/out_ideas.json`, `ideas.txt`.

### E8. Several photos of the same still code (simulated)

- **Method.** `sim/ideas.py`: 1, 4 or 8 photos, each from a slightly different position, averaged after reading. The screen's own unevenness is the same in every photo; noise and sparkle are not.
- **Result, KB for a 375 × 375 code.** Fair photo, 8 levels: 95, 117, 120 for 1, 4, 8 photos. Fair photo, 16 levels: 96, 135, 146. Good photo, 16 levels: 152, 162, 163. Poor photo, any number of levels: 15 to 23.
- **What it means.** Four photos are worth 20 to 40% in a fair photo and little in a good or a poor one. The code stays still; only the reader works harder.
- **Files.** `sim/results/out_ideas.json`, `ideas.txt`.

### E9. One cell per real screen pixel on a 2× screen (simulated)

- **Why.** On a "Retina" screen, 375 page pixels are 750 real ones.
- **Method.** `sim/sweep2.py`, case `hidpi`: 750 × 750 cells, 2 to 4 levels, only 2.3 to 3.6 camera pixels per cell because the phone can't focus closer.
- **Result.** 100 KB needs 1.82 bits per small pixel. Eight colours carry 1.55 to 3.00 (85 to 165 KB). The best choice reaches 330 KB at 3.6 camera pixels per cell and falls to 85 to 97 KB at 2.3 with a blur of 2.0.
- **What it means.** The biggest lever on paper and the fussiest: it needs the phone close and sharp and the screen drawing exact pixels. A MacBook at its default setting re-scales what it draws, which the model doesn't include.
- **Files.** `sim/results/out_sweep2.json`, `sweep2.txt`.

### E10. A code taller than it is wide (simulated)

- **Method.** `sim/sweep2.py`, case `tall`: 375 × 667, photographed from further back (5.4 and 3.4 camera pixels per screen pixel).
- **Result.** 100 KB needs only 4.09 bits per pixel. Desk monitor: 4 levels carry 6.00 (147 KB) and 8 levels 8.63 to 8.98 (211 to 220 KB). Laptop: 4 levels carry 4.39 to 5.99 (107 to 147 KB); the best choice gives 107 to 200 KB.
- **What it means.** If only the width is fixed, height is the cheapest help there is. At 375 × 667, 64 colours are enough, and the levels are more than twice as far apart as with 512 colours.
- **Files.** `sim/results/out_sweep2.json`, `sweep2.txt`.

### E11. The picture opened as a file instead of photographed (computed)

- **Method.** `sim/picture_as_file.py`: a 375 × 375 picture of random levels saved as PNG and as JPEG at several qualities, then read back one pixel at a time with no error correction.
- **Result.** PNG keeps everything: 52.7, 105.5, 158.2 and 210.9 KB for 2, 4, 8 and 16 levels. JPEG at quality 90 with full colour keeps 52.7, 105.5, 152.3 and 164.9. JPEG at quality 85 with the usual colour thinning keeps 25.5 to 27.6. Bigger cells under JPEG are worse, not better: 12 to 19 KB for 2 × 2 cells.
- **What it means.** If the reader can open a picture, 100 KB fits in 375 × 375 at 64 colours with nothing to prove about cameras. A chat app that re-saves the picture breaks it.
- **Files.** `sim/results/picture_as_file.txt`.

### E12. A shared dictionary inside the reader (computed)

- **Method.** `sim/dictionary.py`: 150 library apps kept aside, a dictionary learnt from the other 997, each app packed with and without it. Then the Plus games, and apps glued together as a stand-in for a big one.
- **Result.** Average packed size: 1,456 bytes with Brotli as today; 924, 840 and 752 bytes with a 32, 110 and 512 KB dictionary (1.58, 1.73 and 1.94 times smaller). Plus games: 1.25 times smaller. Glued apps: 1.61 times for one, 1.48 for four, 1.28 for sixteen (48 KB of source), 1.10 for sixty-four (207 KB of source). On those 207 KB: Brotli 54,764, with dictionary 49,786, PPMd 51,424, xz 57,232.
- **What it means.** A dictionary would nearly halve a small app and so lift what a 2,854-byte code can hold. It does almost nothing for a 100 KB app.
- **Caveat.** The glued apps share little with each other, so a real big app may compress better than they do.
- **Files.** `sim/results/dictionary.txt`.

### E13. What others have done (reading)

- **Method.** Web searches in three rounds: dense colour codes, the iPhone camera, and ideas outside QR codes.
- **Result.** The best still colour code found is HiQ at 8,900 bytes, printed. Animated codes reach 100 KB in a second but are ruled out. Codes hidden in pictures carry about 100 bits. Nothing that was found holds more than about 9 KB in one still code read by a phone.
- **Files.** `prior-art.md`. Write-up: `notes/2026-12-22-100kb-in-375-pixels.md`.

### E14. A test picture for real screens, and a script that reads photos of it (built; tested on pretend photos, so simulated)

- **Why.** Every figure above for a picture code is simulated, and all of them turn on one thing no model can give: how many levels of each colour a real iPhone can tell apart in one cell of a real screen. The owner said yes to building the tool that measures it, and asked that nothing be thrown away.
- **Method.** `chart/chart.html` draws a picture 375 page pixels wide, pixel for pixel: 375 × 375 or 375 × 667 cells, or one cell for each real pixel of the screen. Seven kinds of random cells sit side by side in tiles of 32: 8, 64, 512 and 4,096 colours, the last three also with their levels closer together at the dark end. Four corner marks are small QR codes that say what was drawn, and a strip of plain patches runs along the bottom. `chart/check.py` finds the picture in a photo, finds where each cell landed to a fraction of a camera pixel, undoes the phone's tone curve if the photo is not RAW, and reads the cells as two readers: one told half the cells, one told 6%. Each is scored only on cells it was not told. `chart/pretend.py` makes pretend photos: the model of `sim/` with a slanted view, a lens that bends lines and splits colours, dark corners, flicker bands, and a simple version of a phone's sharpening, tone curve and lossy saving. `chart/selftest.py` runs the checker on sixteen of them and compares it with `sim/sim375.py` simulating the same screen and camera directly, with no photo to find.
- **Result (a test of the tool, not of any screen).** The page draws every screen pixel as `pattern.js` says, at eight numbers of screen pixels to a page pixel from 1 to 3, in Chromium (`chart/test-picture.js`). Safari is unchecked. For 4,096 dark-weighted colours at 8, 7, 5.5, 4.4, 3.4, 2.9 and 2.75 camera pixels to a cell the checker read 11.80, 11.50, 11.36, 10.46, 8.37, 6.32 and 5.53 bits a cell, and the direct simulation 11.71, 11.56, 11.39, 10.51, 8.42, 6.34 and 5.61. Across all six kinds of cell and the nine pretend photos that have a direct simulation, the two were never more than 0.12 bits a cell apart. The reader told 6% of the cells read 0.1 to 0.2 lower in a sharp photo and 0.4 to 0.8 lower in a soft one. A pretend ordinary photo (sharpened, extra contrast, saved as JPEG or HEIC) read 10.14 and 10.61 where the RAW file read 11.36. The checker found the size of the cells within 0.3% and the colour mixing within 0.005, and gave a range for the lens blur that held the true figure every time (at widest 1.21 to 1.62 camera pixels for a true 1.5). It took out flicker bands of 5% at a cost of 0.04 bits a cell. It said so when white was blown out and when a corner of the picture was outside the photo. It gave the same answer with three corner marks, and with corners given by hand. It refused two files that were not photos of the picture, and it noticed files that say where they were taken.
- **What it means.** On pretend photos the tool recovers what the model put in to about a tenth of a bit a cell. That says nothing yet about a real screen. The first real number needs six photos of the Mac as it normally is: `photos/README.md`.
- **Wrong turns, kept.** Seven, written up in `chart/README.md`: a way of matching that leaned 0.06 to 0.09 of a cell towards the neighbouring colour; half a camera pixel lost to an average over an even number of pixels; a brightness map that found half of the darkening at the corners; the RAW library lowering "white" by itself; flicker bands reported where there were none; a reader that looked too near (E15); and cells scored that were not in the photo (E16).
- **Files.** `chart/`, starting at `chart/README.md`. `chart/results/selftest.txt` and `selftest.json` are the whole report. `chart/results/selftest-raw.check.txt`, `.json` and `.png` are one example of what the checker writes for a photo.

### E15. How far the reader looks around a cell (simulated)

- **Why.** The checker of E14 at first read soft pretend photos 0.15 to 0.3 bits a cell lower than `sim/sim375.py`. It looked 1⅓ cells each way from the middle of a cell, and the simulation 1½.
- **Method.** `sim/reach.py`: the reader of `sim375.py` with patches of 9, 11, 13 and 15 samples across, reaching 1.5, 1.67, 2 and 2.33 cells each way, on one sharp pretend photo and three soft ones, with 8 and 16 dark-weighted levels.
- **Result, bits a cell at 16 levels for the four patches.** Sharp (5.5 camera pixels to a cell, blur 1.5): 11.31, 11.40, 11.39, 11.37. At 3.4 camera pixels to a cell: 8.25, 8.38, 8.42, 8.45. At 2.9: 6.16, 6.27, 6.34, 6.38. Out of focus (5.5, blur 3): 7.57, 7.77, 7.88, 7.98.
- **What it means.** In a soft photo, looking 2 cells each way reads 0.17 to 0.31 bits a cell more than looking 1.5, and the out-of-focus photo is still gaining at 2.33. So the figures for soft photos in E6 to E8, whose readers looked 1.5 cells, are a little low. E2 to E5 looked 2 cells, and E9 and E10 widened the patch with the blur. Nothing was rerun. The checker now looks 2 cells each way. It is the trap of E2 again, smaller: every figure from a reader is a floor on what the photo holds.
- **Files.** `sim/reach.py`, `sim/results/reach.txt`.

### E16. A Mac that re-scales what the page draws (simulated, with a guess in it)

- **Why.** E9 noted that a MacBook at its usual display setting re-scales the picture and that no model here included it. The screen most likely to be photographed first is such a Mac. A 13-inch MacBook Air has 2,560 real pixels across. At its usual setting a page sees 1,470; the Mac draws 2,940 and shrinks that to fit (`prior-art.md`, "Screens"). So a cell the page drew as 2 × 2 pixels lands on 1.74 real ones, blended with its neighbours, and the picture is 74 mm wide. At the setting that looks like 1,280 a cell is exactly 2 × 2 real pixels and the picture is 85 mm wide.
- **Method.** `chart/rescale.py` makes pretend RAW photos of the 375 × 375 picture at both settings from the same place and reads them with `chart/check.py`. The first pair has 4 camera pixels to a cell at the usual setting, which is about what a 12-megapixel photo gets from as close as an iPhone focuses. The second pair is the same as if the camera had twice the pixels each way, with the same blur and noise in each pixel, which no real camera quite has. The blend is a guess: each real pixel takes a straight-line mix of the drawn pixels around its middle. Two web searches found nothing that says how a Mac really does it.
- **Result, best bits a cell (and KB for a 375 × 375 picture).** A 12-megapixel photo: usual setting 6.95 (96 KB), exact setting 10.48 (144 KB). The reader told 6% of the cells: 6.51 (89 KB) and 9.97 (137 KB). Twice the camera pixels each way: usual 9.71 (133 KB), exact 11.94 (164 KB). At the usual setting 512 and 4,096 colours carried the same, 6.95.
- **What it means.** In the model the usual setting carries a third less than the exact one in a 12-megapixel photo and lands just under the 7.27 bits a cell that 100 KB needs in a square. A picture 375 × 500 at 6.95 bits would hold 127 KB. Two cautions. The blend is a guess, so the real loss may be smaller or bigger. And the readers treat the blend as noise, when it is a pattern that repeats every few cells and could be learnt. Photos of the same Mac at both settings (rows 1 and 2 of `photos/README.md`) settle the first. If the loss is real, a reader that learns the pattern is the next thing to try, because a code can't ask people to change their display settings.
- **A wrong turn, kept.** In the first run the second pair used the 12-megapixel sensor. At the exact setting the picture no longer fitted, a corner was outside the photo, and the checker scored the missing cells as if they were there: 7.77 bits a cell, less than the same picture read from further away. The checker now leaves out cells that are not well inside the photo and says how much of the picture it used (that photo then read 11.92 from 96% of the picture), and the second pair got a bigger sensor.
- **Files.** `chart/rescale.py`, `chart/results/rescale.txt` and `rescale.json`, and `chart/results/rescale-first-run.txt` for the wrong turn.
