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
- **Added later the same day.** These result files are now in `chart/results/v1/`. The picture described here was version 1, and no real photo of it was ever taken. E18 replaces it with version 2 and keeps these results beside the new ones.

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
- **Added later the same day.** These result files are now in `chart/results/v1/`. E18 has the same run with version 2 of the picture.

### E17. What other sessions measured the same day: dense codes on a real iPhone (measured by them and read here; the comparison is computed)

- **Why.** While E1 to E16 were being done, other sessions on this repository built a new kind of still code, tried it on a real iPhone and wrote down what happened. It is the same family as the picture code of E6, reached separately, and it has what this folder lacks: a reader in the iPhone app and a real phone. Nothing in this entry was measured by this folder. It is copied here so that the record of the 100 KB question is in one place.
- **Sources, all in this repository as merged into this branch (main at `8b2facc`).** `reader/TESTING.md` ("Dense codes"), `NEXT.md`, `tools/site/color.html` ("Not known yet"), `tools/dense.js` and `tools/dense-tests.json`. The sizes on the page come from the pages as built at commits `aea72de`, `12dc9ac` and `148afe5`.
- **What a dense code is.** A square of colour cells in a black frame, not made of QR codes (`tools/dense.js`). Each cell shows red, green and blue at 2, 4 or 8 strengths, so 3, 6 or 9 bits a cell, spaced evenly in the number a page writes (0 to 255). One cell in 16 is a colour the reader already knows. The error correction is LDPC with soft decisions, and the maker chooses how much of the code is spare for mending. `Dense.swift` in the iPhone app reads it.
- **Measured by them on a real iPhone, 22 December 2026,** from a MacBook's own screen at about a hand's length. First try: Orbit Plus (2,556 bytes) at 3 bits a cell opened, not every time, and never from an external display. Plus Arcade (16,751 bytes) at 6 bits a cell and at 9 did not read. All three had cells 3 page pixels wide, and were 375, 711 and 579 page pixels wide. Second try, with a button that takes a still: Orbit Plus opened at 3 and at 6 bits a cell at the first press, and at 9 bits a cell at the third press (78 cells across, 258 page pixels wide, half of it spare). Plus Arcade at 9 bits a cell with cells 2 page pixels wide (374 wide) did not open. Later a 5 KB game at 6 bits a cell, 105 cells across, did not read; the colour page as built then drew it with cells 4 page pixels wide, and where it was tried from was not noted. Not recorded for any of these: what the MacBook's display was set to (E16), how many camera pixels each cell got, the phone, and the error codes of the misses. No picture of a miss has been kept (`reader/misses/` holds only its README).
- **Also measured by them.** A moving code (colour codes shown one after another) carried Plus Arcade, 16,751 bytes, to a real iPhone at the first attempt. It is not a still picture, and the owner has said no to moving codes for games. A colour code 177 squares across, 8.5 KB: the phone read one of its three layers and not the other two.
- **Simulated by them (`tools/dense-tests.json`),** on pretend photos with 3 photo pixels to a cell. A dense code 250 cells across at 9 bits a cell with an eighth of it spare held 57,612 bytes and read in 300 of 300 sharp pretend stills. It read in none of 5 with colour at half sharpness (how a phone keeps video and most photos), none of 5 through a pretend sensor that sees one colour at each pixel, and none of 5 rough ones. With colour at half sharpness, the most that read every time was 6 bits a cell with three eighths spare: 27,432 bytes.
- **Computed here (`sim/dense-in-375.js`, which asks `tools/dense.js` what a code of a given size holds).** A dense code 375 page pixels wide at 9 bits a cell holds 5,848 bytes with cells 3 page pixels wide and half of it spare, 15,021 with cells 2 wide, and 67,552 with cells 1 wide. With an eighth spare those are 10,237, 26,290 and 118,220. The densest dense code a real iPhone has read carried 0.31 bits of app for each page pixel of the picture. 100 KB in 375 × 375 needs 5.69. A code of that same kind (cells 3 page pixels wide, 9 bits a cell, half spare, no marker) made 375 page pixels wide holds 6,238 bytes, and 100 KB is 16 times that.
- **What it means.** Three things. First, the question in the last row of the table in `README.md` has its first real answer, for big cells: with cells 3 page pixels wide a real iPhone told 8 strengths of each colour apart, only just (the third press, with half the code spare). With cells 2 wide the one try failed. With cells 1 wide, which is what 100 KB needs, nothing has been tried. Second, the step from what a phone has read to 100 KB is a factor of 16, and the design leaves only two places for it to come from: cells a third as wide (9 times) and less of the code spare (1.75 times). Third, this is a long way from E6 and E14, where a pretend RAW photo held over 11 bits in a cell one page pixel wide. The two don't contradict each other, because one is what a photo could hold and the other is what one first reader got out of the photos a phone's camera gave it. But nothing here says how much of the gap is the screen, how much the camera's own processing, and how much the reader. That is what the test picture is for: it gives bits a cell where a code gives only "read" or "did not read", from a RAW file and an ordinary photo of the same screen. E18 changes the picture so that it can be compared with these results directly.
- **A caution about E14.** Their pretend photos say colour at half sharpness is what stops 9 bits a cell at 3 photo pixels to a cell. The pretend ordinary photos of E14 also keep colour at half sharpness, but were only made at 5.5 camera pixels to a cell. There the whole of the pretend phone's processing (sharpening, a tone curve, colour at half sharpness and lossy saving) cost 0.75 to 1.2 bits a cell of 11.4, and how much of that was the colour was not separated. E18 makes ordinary photos at 3 to 4.5 camera pixels to a cell.
- **Files.** `sim/dense-in-375.js`, `sim/results/dense-in-375.txt`.

### E18. Version 2 of the test picture: the dense codes' own levels, and cells 2 and 3 page pixels wide (built; tested on pretend photos, so simulated)

- **Why.** After E17 the only real answers are for dense codes with cells 3 and 2 page pixels wide, whose strengths are spaced evenly in the number a page writes. Version 1 of the test picture had neither. Its cells were one page pixel or one real screen pixel wide, and its levels were spaced in light. So a photo of it could not be held against the one thing a real phone has done. Version 1 had never been photographed, so changing it cost nothing.
- **What changed.**
  - Three more kinds of cell: 64, 512 and 4,096 colours "as dense codes", with the levels `tools/dense.js` uses, `round(255 i / (M − 1))`. That makes ten kinds. A tile of "512 colours, as dense codes" is the data of a dense code at 9 bits a cell.
  - Two more sizes of cell on the page: 2 page pixels (375 cells across) and 3 page pixels (250 cells across). Both pictures are 750 page pixels wide. A 13-inch laptop can show them as squares, not tall.
  - The checker gives KB for a picture 375 page pixels wide whatever size of cell was photographed, because that is the goal. The corner marks say the size. With corners given by hand, `--page` does.
  - Tiles of 16 cells, not 32 (the wrong turn below). The checker's one rule is now learnt from every cell it is told, of every kind. Its own blocks, for brightness and for the map of errors, are 32 cells and no longer follow the picture's tiles. A new line in the report says how evenly the photo was read across the picture.
  - `VERSION` is 2 in `pattern.js` and `check.py`. Results are kept by version from now on: `chart/results/v1/` and `chart/results/v2/`.
- **A wrong turn, kept (`chart/results/v2-tiles-of-32/`).** The first version 2 kept tiles of 32 cells. Its self-test failed on one thing: 4,096 dark-weighted colours in the out-of-focus pretend photo read 7.65 bits a cell against 7.88 in the direct simulation, further apart than the 0.2 allowed. Version 1 had read the same pretend photo at 7.77, and the other kinds had hardly moved. Three guesses were tested on that photo. The three new kinds spoiling the shared rule: no, 7.64 without them. Fewer cells of each kind to learn its levels from: no, 7.64 from two fifths of them. Where the kind's tiles sit in a photo that is not equally good everywhere: yes, 7.76 with the dark corners and the tilt taken out of the pretend photo. With ten kinds a kind had 13 tiles in the whole picture. With tiles of 16 it has 45 to 48, and the same photo reads 7.77. A real photo is far less even than a pretend one, so this would have misled more with real photos than it did here.
- **Tests (simulated).** `chart/selftest.py`, eighteen pretend photos: 0 things not as expected. It ran twice on the final picture, before and after `pretend.py` was changed for E19, and gave the same report both times but for the time it took (651 and 760 seconds). The furthest the checker was from the direct simulation is 0.17 bits a cell (4,096 colours in the out-of-focus photo, 7.60 against 7.77). `chart/test-picture.js`: 52 pictures drawn by the page in Chromium, every pixel as `pattern.js` says, and 400 corner-mark texts the same as the `qrcode` package makes them. Safari has not been checked.
- **Result 1: three ways of spacing the levels (simulated).** Bits a cell for the reader told half the cells. In each group: evenly spaced in light, dark-weighted, as dense codes.

  | Pretend photo | 64 colours (most 6) | 512 colours (most 9) | 4,096 colours (most 12) |
  |---|---|---|---|
  | RAW, 5.5 camera pixels to a cell | 6.00 / 6.00 / 6.00 | 8.99 / 8.96 / 8.60 | 11.24 / 11.39 / 10.81 |
  | RAW, 3.4 | 5.99 / 5.92 / 5.54 | 8.11 / 7.82 / 7.28 | 8.15 / 8.30 / 8.05 |
  | RAW, 2.9 | 5.71 / 5.46 / 4.93 | 6.18 / 6.36 / 5.99 | 6.07 / 6.30 / 6.09 |
  | Ordinary photo (HEIC), 5.5 | 6.00 / 6.00 / 5.98 | 8.88 / 8.77 / 8.26 | 10.53 / 10.69 / 10.10 |
  | RAW, cells 2 page pixels wide, 7 | 6.00 / 6.00 / 6.00 | 9.00 / 8.98 / 8.60 | 11.84 / 11.56 / 10.94 |
  | RAW, cells 3 page pixels wide, 10 | 6.00 / 6.00 / 6.00 | 9.00 / 8.99 / 8.88 | 11.99 / 11.87 / 11.43 |

  At 64 and at 512 colours the dense codes' spacing carried the least of the three in all eighteen pretend photos, at 512 by 0.11 to 0.82 bits a cell. The reason in the model: spaced evenly in the number a page writes, 8 strengths have their two darkest only 1.8% of the way from black to white apart in light (16 strengths: 0.6%), and the model's camera has a floor of noise that does not shrink in the dark. A real camera may be better or worse in the dark than the model's. This is a question the photos answer, which is why the picture carries all three spacings.
- **Result 2: the re-scaling run of E16 again (simulated, with the same guess).** `chart/rescale.py` with version 2: at the Mac's usual setting 6.99 bits a cell (96 KB in 375 × 375) for the reader told half the cells and 6.54 (90 KB) for the one told 6%; at the exact setting 10.41 (143 KB) and 9.94 (137 KB); with twice the camera pixels each way 9.66 and 9.34 at the usual setting, 11.93 and 11.91 at the exact one. Version 1 gave 6.95 and 6.51, 10.48 and 9.97, 9.71 and 9.23, 11.94 and 11.92.
- **Result 3: what the model expects of the first photos (simulated, written before any photo: `chart/expect.py`).** Pretend photos of a 13-inch MacBook Air, as an ordinary photo (HEIC: sharpened, extra contrast, colour at half sharpness, lossy) and as RAW. The camera pixels to a cell are what a 12-megapixel photo gets from 15 to 20 cm at 1×, and at 2× if the phone's 2× is as sharp as its 1×. KB is for 375 × 375 page pixels.

  | Row of `photos/README.md` | Screen and cells | Camera pixels to a cell | Ordinary photo: best bits a cell | KB | Reader told 6% of cells | KB | RAW: best bits a cell | KB | The dense codes' 9-bit cell, ordinary photo |
  |---|---|---|---|---|---|---|---|---|---|
  | 1 | Usual setting, cells 1 page pixel wide | 3.0 | 4.87 | 67 | 4.56 | 63 | 5.01 | 69 | 4.79 |
  | | | 3.5 | 6.10 | 84 | 5.63 | 77 | 6.24 | 86 | 5.96 |
  | | | 4.0 | 6.75 | 93 | 6.33 | 87 | 6.99 | 96 | 6.50 |
  | 1, at 2× | | 6.0 | 8.20 | 113 | 7.91 | 109 | 8.48 | 117 | 7.49 |
  | | | 7.0 | 8.82 | 121 | 8.56 | 118 | 9.15 | 126 | 7.79 |
  | 2 | Usual setting, cells 3 page pixels wide | 10 | 11.88 | 18 | 11.81 | 18 | 11.94 | 18 | 8.71 |
  | 2 | Usual setting, cells 2 page pixels wide | 6.75 | 10.78 | 37 | 10.53 | 36 | 11.14 | 38 | 8.29 |
  | 3 | Exact setting, cells 1 page pixel wide | 3.5 | 7.70 | 106 | 7.10 | 98 | 7.91 | 109 | 6.85 |
  | | | 4.0 | 8.87 | 122 | 8.28 | 114 | 9.27 | 127 | 7.49 |
  | | | 4.5 | 9.52 | 131 | 9.02 | 124 | 10.26 | 141 | 7.72 |
  | 3, at 2× | | 7.0 | 11.53 | 159 | 11.38 | 156 | 11.82 | 162 | 8.48 |
  | Not a photo to take | Cells 3 wide, the ordinary photo of row 2 shrunk to 2,400 pixels on its longer side, as the app's reader shrank its picture | 5.9 | 11.88 | 18 | 11.82 | 18 | | | 8.71 |
  | | Cells 2 wide, the same | 4.0 | 10.89 | 37 | 10.62 | 36 | | | 8.29 |

- **What it means.** Four things.
  1. **Arithmetic, not a model: 100 KB in 375 × 375 page pixels needs cells about one page pixel wide.** With cells 2 page pixels wide it needs 29.1 bits a cell, and a screen pixel has 24. Perfectly read, 4,096 colours in cells 2 wide hold 41 KB and in cells 3 wide 18 KB. At 9 bits a cell, which is the most colours a real phone has read in a cell of any size, the cells must be 1.11 page pixels wide or less; at 12 bits, 1.28. So the way to 100 KB is smaller cells, not more colours in the cells that work today.
  2. **In the model, small cells with fewer colours beat big cells with more, by a wide margin**: 63 to 93 KB for cells one page pixel wide in an ordinary photo of a Mac at its usual setting, against 36 to 37 KB for cells 2 wide and 18 KB for cells 3 wide. A real cell one page pixel wide has to carry more than 1.33 bits to beat a perfectly read cell of 4,096 colours 3 wide, and more than 3 to beat one 2 wide.
  3. **The model and the phone disagree where they can be compared, and the model is the one to doubt.** The model says the dense codes' 9-bit cell carries 8.71 bits at 3 page pixels wide and 8.29 at 2 wide in an ordinary photo. For the reader told 6% of the cells, which is about the share of known cells a dense code has, it says 8.61 and 8.22. The dense code a real iPhone opened at the third press asked each cell for 4.5 bits of app (half of it spare), and the one it did not open, with cells 2 wide, asked for 5.0 (44% spare). By this folder's own assumption that a code keeps 0.85 of what the picture carries, they needed 5.3 and 5.9 bits a cell from the picture. So in the model both would open with room to spare, and on the phone one barely did and one did not.

     One thing that might have explained it does not, in the model. On that day the app's dense reader did not read the photo at full size. It shrank the whole photo to 2,400 pixels on its longer side (`DensePicture.swift` at `aea72de` and `12dc9ac`), which leaves about 6 pixels to a cell 3 page pixels wide and 4 to one 2 wide, if the still was a 12-megapixel photo from about 17 cm. The pretend photos shrunk the same way read as well as before: 8.71 and 8.29 (the last two rows of the table). Since then the reader cuts the code out of the picture before shrinking it (`50f93c7`), which no phone has tried.

     That leaves three explanations, and nothing here tells them apart. The real picture carries far less than the pretend one. Or the still the app is given is smaller or softer than a photo from the Camera: it comes from `capturePhoto()` in `ScannerView.swift`, and its size is not written down anywhere. Or the app's reader gets far less out of its picture than the checker's readers do. A press that failed is also not a number: it can be focus or a moving hand. This model has been too kind before (`sim/README.md`). E19 tests the last of the three.
  4. **Row 2 of `photos/README.md` settles point 3 in an afternoon.** It photographs the dense codes' own cells, at their own two sizes, on the same screen with the same phone, and the checker says how many bits were in each. Near 8.7 and 8.3 bits in the 9-bit kind: the picture is fine, and the app's reader or its still is what holds dense codes back. Near 5: the model of the screen and camera is too kind by three bits a cell or more, and every simulated KB figure in this folder for small cells should be read with that in mind. Row 1 then says what a cell one page pixel wide really carries, which is the number the whole question turns on.
- **Not done.** No real photo. Safari. The 2× figures assume 2× is as sharp as 1×. The pretend ordinary photo is a plain sharpen, tone curve and HEIC save, not what an iPhone does. `expect.py` was not run for the tall picture or for one cell to a real screen pixel.
- **Files.** `chart/pattern.js`, `chart/chart.src.html` and `chart.html`, `chart/check.py`, `chart/pretend.py`, `chart/selftest.py`, `chart/rescale.py`, `chart/test-picture.js`, `chart/expect.py`. Results: `chart/results/v2/selftest.txt` and `.json`, `selftest-raw.check.txt`, `.json` and `.png`, `rescale.txt` and `.json`, `expect.txt` and `.json`. The wrong turn: `chart/results/v2-tiles-of-32/`, with its own `README.md` and the three tests in `why/`. Version 1's results: `chart/results/v1/`.

### E19. The project's own dense reader on this folder's pretend photos (simulated)

- **Why.** E18 left three explanations for a real iPhone only just reading dense codes that the model says are easy: the real picture is worse than the pretend one, the still the app gets is worse than a Camera photo, or the app's reader loses what its picture holds. The third can be tested without a phone. `tools/dense.js` has the decoder that `Dense.swift` follows step for step.
- **Method.** `chart/dense-photo.py`. It makes the four dense codes the phone was shown at the second try (E17), in the same sizes as the colour page built them at `12dc9ac`, from made-up bytes. `chart/pretend.py` photographs each as an ordinary photo of a 13-inch MacBook Air (12 megapixels, HEIC, sharpened, extra contrast, colour at half sharpness), and the decoder in `tools/dense.js` reads it. Part 1: both display settings, the phone held three ways (17 cm twice, 21 cm), each photo read shrunk to 2,400 pixels as the app shrank it that day and again at full size. Part 2: the two codes with 9-bit cells with more and more blur in the pretend lens, and beside each the test picture with cells of the same size, from the same distance, with the same blur, read by `chart/check.py`. `pretend.py` was changed so that it can photograph any grid of cells; two photos of the test picture made before and after the change are the same byte for byte.
- **Result, part 1.** With the lens blur every pretend photo in this folder has (1.5 camera pixels), the decoder read all four codes in all 24 photos, shrunk and at full size, and never gave wrong bytes. Before mending it had 0.0% of the bits wrong at 3 bits a cell, under 1.2% at 6, and 3.1% to 7.2% at 9.
- **Result, part 2.** The usual display setting, 17 cm, codes read as the app read them that day. "In the cell" is what the checker says the dense codes' 9-bit cell carried in the test picture (reader told half the cells / reader told 6%). The last three columns are the KB a 375 × 375 picture would hold with the best kind of cell at each size (reader told half / told 6%).

  | Lens blur, camera pixels | Orbit Plus, 9 bits, cells 3 wide (asks 4.5 bits a cell) | Bits wrong before mending | In the cell | Plus Arcade, 9 bits, cells 2 wide (asks 5.06) | Bits wrong before mending | In the cell | KB, cells 1 wide | KB, cells 2 wide | KB, cells 3 wide |
  |---|---|---|---|---|---|---|---|---|---|
  | 1.5 | read | 3.2% | 8.71 / 8.61 | read | 3.7% | 8.29 / 8.22 | 84 / 77 | 37 / 36 | 18 / 18 |
  | 2.5 | read | 8.1% | 8.56 / 8.46 | read | 9.5% | 7.98 / 7.73 | 39 / 34 | 34 / 32 | 18 / 18 |
  | 3.5 | read, at the reader's second pass | 14.7% | 8.34 / 7.99 | not read | 16.8% | 6.96 / 6.22 | 17 / 13 | 26 / 23 | 17 / 16 |
  | 4.5 | not read | 21.0% | 7.93 / 7.18 | not read | 24.5% | 4.41 / 3.69 | marks not found | 16 / 13 | 15 / 13 |
  | 6.0 | not read | 28.6% | 6.26 / 5.10 | no code found | | 1.98 / 1.53 | marks not found | 8 / 6 | 10 / 8 |
  | 8.0 | no code found | | 2.98 / 1.93 | no code found | | marks not found | marks not found | marks not found | 5 / 4 |

- **What it means.** Four things, all inside the model.
  1. **At the sharpness this folder has assumed, the reader is not the problem.** Every code the phone struggled with opens every time. So the stills the real phone's reader worked from were worse than this folder's pretend photos, and every simulated figure in this folder that rests on that sharpness is too high for whatever the app was given that day.
  2. **What the phone did looks like a photo two to three times as soft.** One code at its edge and the other not opening is what the model gives at a blur of about 3.5 camera pixels, where it has assumed 1.5. A still with fewer pixels than 12 megapixels would look the same from here, and so would a phone held further away. One real picture of a miss would tell them apart at a glance, and none has been kept yet (`reader/misses/`).
  3. **How sharp the real photo is decides everything, including which size of cell is best.** At 1.5 the smallest cells win by far: 84 KB against 37 and 18. At 2.5 cells 1 and 2 page pixels wide are level. At 3.5 cells 2 wide win, and the picture holds 26 KB, not 84. `check.py` measures this blur from any photo of the test picture (its "Sharpness" line), so the first real photo says which row of this table is the real one.
  4. **The reader keeps less of what a photo holds than this folder's sums assume.** It opened codes that asked for up to 0.65 of what the checker's reader told 6% of the cells measured in them, and failed on ones that asked for 0.63 and 0.81. So it keeps roughly 0.6 to 0.8, where every KB figure here assumes a code keeps 0.85. The small code is at the low end, perhaps because it has few known cells to learn from: 324 against a few thousand in the test picture. Most of the loss comes before error correction: where the reader has 21% of the bits wrong, the checker's readers still find 7.2 to 7.9 bits of 9 in the same kind of cell. They pass the camera pixels round each cell through a trained filter, and the dense reader could do the same.
- **Cautions.** One code and one blur do not make a measurement of the real camera: the distance, the display setting and the size of the still are all guessed. The checker's figure is for the test picture, not for the code itself, and its reader told half the cells learns from more than any code could spare. Nothing here says the dense reader is badly made: it reads everything the model's ordinary photo gives it.
- **Files.** `chart/dense-photo.py`, `chart/dense-photo.js`, `chart/results/dense-photo/dense-photo.txt` and `.json`.

### E20. What main measured next: colour codes about 100 squares wide that would not open (measured by other sessions and read here)

- **Why.** Main moved on while E17 to E19 were being done, with more results from a real iPhone. They are not about dense codes, but they are about how big a still code a phone reads in practice, so they belong in this record. Nothing in this entry was measured by this folder.
- **Sources, all on main at `6ca1683`, merged into this branch.** `NEXT.md`, `CLAUDE.md`, `reader/TESTING.md`, `tools/site/color.html` ("Not known yet"), and commits `16fd7f1`, `cddac18` and `06ca07e`.
- **Measured by them on a real iPhone, 22 December 2026.** Ten new games came out as colour codes 101 and 105 squares wide, and the owner could open one of the ten. They were rebuilt under 2 KB with ordinary black-and-white codes, and then all ten opened. Of the ten Plus games that stay as colour codes, seven opened. Snake Plus, Doubles Plus and Mines Plus did not, until the same data was split between the three layers in different places (`move` in `apps/plus.json`). Size does not explain it: two of those three were 97 squares wide, and several that open are 105. Size, mask, packing and the joining of the layers were checked, and ZXing on a computer reads every layer of every one, so Apple's reader is the suspect. The cause is not known.
- **Computed here.** `sim/repo_facts.js` on the merged tree: 1,207 apps, the biggest 1,995 bytes in a black-and-white code 149 squares wide. The ten Plus games are 2,311 to 2,899 bytes, in colour codes 97 to 105 squares wide.
- **What it means.** Three things.
  1. The biggest still code a real phone has read from this project is now 2,899 bytes (Drop Blocks Plus, a colour code 105 squares wide). 100 KB is 34 times that. E1 had it at 2,556 bytes and 40 times.
  2. A colour code is read one layer at a time by Apple's own QR reader, which nobody here can look inside. At about 100 squares it fails on some codes and not on others, and nobody knows why. A code with its own reader does not pass through it: a dense code, or the picture codes this folder is about. When one of those fails, the reason can be found, from a picture of the miss (`reader/misses/`) or a photo of the test picture (`chart/check.py`). So this is a reason beside capacity to put the work into a code with its own reader.
  3. It is one more case of a real phone doing worse than a computer reading the same picture. E19 is another. Nothing a computer reads here should be counted until a phone has read it.
- **Files.** `sim/results/repo_facts-at-6ca1683.txt`. The first run, for E1, is still `sim/results/repo_facts.txt`.

### E21. Where the photos are kept, and a check that none says where it was taken (decided by the owner; the check is computed: file tests with no camera in them)

- **Why.** The photos this folder is waiting for (E14, E18) need somewhere to live. The owner was asked whether the originals should be kept here or in a separate private repository, and answered on 22 December 2026: here. This repository is public, so a photo pushed to it is public for good, and an iPhone writes where a photo was taken into the file unless Location Services is off for the Camera. Until now the check for that was inside `chart/check.py`, which needs six packages installed before it runs, and the instructions let photos be pushed before anyone had run it.
- **Decided.** The original photos are committed under `photos/`, beside what was measured from them. RAW files (`.dng`) are left out by `.gitignore` and stay on the owner's computer; their results are committed, each with the file's size and SHA-256 fingerprint. That second sentence is this folder's reading and not the owner's words: the question recommended keeping RAW files out, and the answer was "photos in this repo". It is one line to change.
  - Added later the same day. The owner was then asked directly whether RAW files should be committed too, and answered "Don't commit". So leaving them out is the owner's decision now, and no longer only this folder's reading. `.gitignore` already did it, so nothing changed but the words in `photos/README.md`, `CLAUDE.md` and `.gitignore` that say whose decision it is.
- **Sizes (read and estimated, none measured).** GitHub counts the repository at 72,036 KB, and it was 62 MiB to fetch (both read on 22 December 2026). GitHub's own documentation gives the limits: a warning for a file over 50 MiB, a refusal over 100 MiB, and a recommendation that a repository stays under 1 GB (`prior-art.md`). Photo sizes are estimates until there are photos: about 2 to 5 MB each, so 24 to 60 MB for rows 1 and 2 and 60 to 150 MB for every row but the RAW one. Twelve RAW files would be 150 to 900 MB, which is why they are left out.
- **Built.** `chart/place.py`. It needs only Python 3.9, so it runs before anything else is set up. In every file, whatever its name, it looks for a position in the photo's details (EXIF GPS), a position or a place name in notes (XMP and IPTC, also where a PNG squeezes them), and a position in a video's details, by reading the bytes and not by trusting what kind of file it says it is. It passes a HEIC, JPEG, PNG or TIFF picture, or a file of words, in which it found none. It passes nothing else: no video, no kind of file it does not know, no file whose details it cannot follow. It never prints or keeps the place. `check.py` now uses it for its own warning.
- **Method.** `chart/place-test.py`, written before the script and seen to fail against an empty one (43 things not as expected). Four kinds of test. Small files made byte by byte, with a made-up place in open sea. The same kinds of file with a place written in by exiftool 13.69, which was also asked about every file as a second opinion. Other people's files: the 1,153 pictures that Pillow 13.0.0, pillow-heif 1.9.0 and piexif 1.1.3 keep for their own tests, where no right answer is written down and `place.py` is held against exiftool. And the command run as a person would run it, with Python 3.9.25. The borrowed files are not copied here; `chart/results/place/README.md` has their sources and fingerprints.
- **Result (computed).** Last full run: 0 things not as expected.
  - 73 made files and 28 written by exiftool: `place.py` says what it should of all 101. exiftool has an opinion on 97, and wherever `place.py` should say that a file does or does not say where, the two agree. Of the 16 files `place.py` must refuse to pass, exiftool has an opinion on 13 and would pass 12.
  - The command fails on the folder, names all 66 files that should stop it, never prints the place, and passes once they are taken away.
  - Other people's files: exiftool can read 991 and finds a place in 11, among them photos from an iPhone XS, an iPhone 13 Pro, an Apple Vision Pro, a Samsung Galaxy S25 Ultra, a Xiaomi and a Google Pixel 6. `place.py` finds all 11, and none that exiftool does not. It passes 716 files and does not pass 426, nearly all of them kinds of file it does not know.
  - A wider net: exiftool was asked for everything it can name in each file. In the 716 files `place.py` passes, four names sound like a place. Two are the city a camera's clock is set to, in the maker's private notes of five Casio photos and one Canon. Two are not places. In the five files from Apple's cameras, every such name is in the GPS list.
  - Each of the 9 photos with a position that exiftool can write was cut short at every byte for 6,000 bytes from where the details holding the position begin: 44,098 files. None was passed once the start of those details was in the file.
  - `chart/selftest.py` was run again after `check.py` changed: 0 things not as expected, and its report is the same as before the change. The example result (`results/v2/selftest-raw.check.json`) gained one line, the photo's fingerprint; every number in it is the same.
  - By hand, once each, and not part of the kept test: a 5 MB file takes a tenth of a second and a 79 MB file under three seconds. A pretend photo of the test picture with the made-up place in its details went through `check.py`: the three files it wrote pass `place.py`, and the place's digits are nowhere in them.
- **Found on the way.**
  1. **A position cannot always be taken out of a file afterwards.** `exiftool '-gps*='` took it out of 7 of the 9 photos, leaving the picture the same pixel for pixel in each of the 8 that could be compared. The iPhone XS photo holds its details twice, both with the position, and exiftool reaches only the first. Five recipes were tried on it by hand (`-gps:all=`, `-gps*=`, `-all:gps*=`, `-exif:all=`, `-all=`), and the second copy outlived all five. `place.py` refuses the file afterwards, and exiftool still finds the position when asked. So the instructions now say to turn Location Services off first, and to leave out a file that cannot be cleaned.
  2. **Real phones say "no place" in more than one way.** A Xiaomi Redmi Note 9S writes a GPS list with nothing in it. A Samsung Galaxy S24 Ultra writes a whole position left blank: letters empty, numbers zero over zero. A check that refuses any GPS list would refuse both for nothing. What an iPhone writes with Location Services off was not checked: there is no such photo here.
  3. **`place.py` is the stricter of the two.** One Xiaomi photo has a second set of details that is cut off. After exiftool took the position out of the first, exiftool found nothing more and `place.py` still would not pass the file.
- **Wrong turns, kept.**
  1. The first script looked only at EXIF and XMP. The borrowed files showed it missing a city and a country in two Nokia N70 photos, in the older kind of notes (IPTC). Added.
  2. It called the Xiaomi's empty GPS list "cannot tell" and the Samsung's blank position "says where". Both are now "nothing found", and 0 north 0 east written as real numbers still counts as a place.
  3. With all 90 of its first cases passing, the script was read again line by line for ways a file could slip past. Eleven new cases were written from that reading, and the rule that no video is passed. Run against the script as it was, 13 things were not as expected (`chart/results/place/before-the-second-read.txt`). It skipped folders whose names start with a dot, which git commits. It stopped following after 64 lists of details and passed the file. It passed details it could not follow unless the letters "Exif" came before them. It missed notes in four-byte letters, and a position where music players keep their notes. It passed a file made like a Canon RAW file, which keeps its GPS list where the script does not look. And it passed any video in which it found no position, though it had never met a real one. That version was never committed.
  4. The first pattern for names that "sound like a place" took Opacity and Capacity for cities.
- **What it means.** Three things.
  1. Photos can be kept here. The check takes a second, needs nothing installed, and comes before the commit in `photos/README.md`, not after the push.
  2. It is a command and not a lock. Nothing in git or in the tests on GitHub runs it, so it protects only when someone runs it. A hook or a step in the tests could do that; neither was added, because nobody asked for one.
  3. It has met other people's iPhone photos and never the owner's. The instructions ask for one deliberate try with an old photo that does have a place, kept outside the repository, before the first real session.
- **Not done.** A photo from the owner's phone. A real RAW file from an iPhone. A real Live Photo video (videos are not passed in any case). A run on a Mac. A camera maker's private notes are not read. Nothing looks at what a picture shows.
- **Files.** `chart/place.py`, `chart/place-test.py`, `chart/results/place/` (`README.md`, `place-test.txt`, `place-test.json`, `before-the-second-read.txt`). Changed: `chart/check.py`, `chart/README.md`, `chart/requirements.txt`, `chart/results/v2/selftest-raw.check.json`, `photos/README.md`, `prior-art.md`, and outside this folder `.gitignore`, `CLAUDE.md` and `NEXT.md`.

### E22. The most the modelled screen and camera could carry, whatever the reader (computed)

- **Added 23 December 2026: parts of this entry are corrected in E26.**
- **Why.** Every figure in E2 to E19 came from one kind of reader: it weighs the samples round a cell and decides each cell by itself. Blur spills each cell into its neighbours, and that reader counts the spill as noise. But the spill is the neighbours' own data and the blur can be learnt. Information theory has a formula for what a blurred, noisy channel holds when the blur is treated as known (`prior-art.md`, "Blur as part of the channel").
- **Method.** `sim/ceiling.py` works the formula out for the model of `sim/sim.py`: stripes, blur, colour mixing, one colour at each photosite, noise 2%, screen unevenness. Three ceilings. "Even": cells that use their levels evenly, as today's do. "Shaped": the same power spent on the waves that pay. "Hard": nothing held between black and white can beat it. Beside them, the cell-by-cell reader of `sim375.py` on the same screen and camera, with the best of 2 to 16 levels, looking 2 cells each way.
- **Result (`sim/results/ceiling.txt`; the ceilings are computed, the reader column simulated).** KB for 375 × 375 cells, with 8% for marks and a code that keeps 85%, at 2% unevenness.

  | Camera pixels a cell | Blur | Cell-by-cell reader | Ceiling, even | Shaped | Hard | Reader gets |
  |---|---|---|---|---|---|---|
  | 3.5 | 1.5 | 119 | 133 | 133 | 163 | 89% |
  | 3.5 | 2.5 | 47 | 80 | 83 | 108 | 59% |
  | 3.5 | 3.5 | 19 | 44 | 52 | 67 | 43% |
  | 3.5 | 4.5 | 9 | 27 | 36 | 46 | 33% |
  | 4.0 | 1.5 | 135 | 148 | 148 | 176 | 92% |
  | 4.0 | 2.5 | 69 | 104 | 104 | 133 | 66% |
  | 4.0 | 3.5 | 29 | 61 | 67 | 86 | 47% |
  | 4.5 | 3.5 | 43 | 80 | 83 | 107 | 54% |
  | 5.5 | 3.5 | 78 | 116 | 116 | 145 | 67% |

- **What it means.** Three things, all inside the model.
  1. **In a sharp photo the cell-by-cell reader is already near the ceiling** (about nine tenths). Nothing cleverer will find much more there.
  2. **In a soft photo it gets a third to a half.** At a blur of 3.5 with 3.5 camera pixels a cell the photo holds 44 to 52 KB by this count and the reader gets 19. So better mathematics is worth about a factor of two in soft photos, not more.
  3. **No reader gets 100 KB from a photo that soft.** At 3.5 camera pixels a cell even the hard ceiling is 67 KB at a blur of 3.5. The model says 100 KB needs a blur under about 2.2 at 3.5 camera pixels a cell, or under about 2.6 at 4. More camera pixels to a cell do as much as a sharper lens: at 5.5 the ceiling is 116 KB even at a blur of 3.5.
- **Left out, all of which lowers a real ceiling.** The camera's sample grid folding fine detail back, the reader not knowing exactly where the cells are, an ordinary photo's processing, and everything `sim.py` leaves out.
- **A wrong turn.** The first run gave double these ceilings. See E23.
- **Files.** `sim/ceiling.py`, `sim/results/ceiling.txt` and `ceiling.json`.

### E23. Data written as waves instead of cells: an estimate (simulated)

- **Added 23 December 2026: parts of this entry are corrected in E26.**
- **Why.** The owner asked on 22 December 2026 for the research to go on without photos: build the code for blurry photos, and study the mathematics for a way to 100 KB. Every reader in this folder so far decides each cell by itself and counts what blur spills in from the neighbours as noise. The mathematics of blurred channels (E22, and `prior-art.md`, "Blur as part of the channel") says that throws information away, and that the standard cure is to write the data on separate frequencies. E13 and the note of 22 December dropped "waves instead of pixels" because they "add nothing once every pixel is resolved". That is true of a sharp photo and wrong for a soft one.
- **Method.** `sim/waves.py`. A picture is made as a sum of waves up to a chosen fineness, with a bell-curve spread of brightness about mid grey, clipped at black and white, and a margin of 6 cells that repeats the far side. `sim.photo` photographs it (raw Bayer, noise 2%). The reader averages the photo over each cell, takes it apart into waves, fits how each camera colour saw each screen colour (a pattern 9 cells across for each pair), and counts everything left over as noise. Bits follow from each wave's strength over that noise. "As steps" takes 2 dB off first, for a real code that writes steps.
- **Result (simulated; `sim/results/waves.txt`).** KB for a picture 375 cells wide, with the folder's usual 8% for marks and a code that keeps 85%. Screen unevenness 2%.

  | Camera pixels a cell | Blur 1.5 | 2.5 | 3.5 | 4.5 | 6.0 |
  |---|---|---|---|---|---|
  | 3.0 | 80 (68 as steps) | 45 (39) | 29 (25) | 20 (18) | 13 (12) |
  | 3.5 | 95 (83) | 60 (51) | 39 (34) | 27 (24) | 18 (16) |
  | 4.0 | 104 (92) | 72 (62) | 48 (42) | 34 (29) | 22 (20) |
  | 4.5 | 111 (99) | 85 (74) | 58 (50) | 42 (36) | 28 (25) |

- **A wrong turn, kept.** The first run counted every wave twice and gave double these figures: 78 KB at a blur of 3.5, which looked like five times the cell-by-cell reader. A picture is made of real numbers, so a wave and its mirror image are one thing. It was caught an hour later, when the real code of E24 carried half of what this estimate promised. `sim/ceiling.py` had the same mistake. Neither wrong table was kept or reported.
- **What it means.** At a blur of 3.5 and 3.5 camera pixels a cell, waves are estimated at 34 to 39 KB where E19 had cells one page pixel wide at 13 to 17 KB and cells 2 wide at 23 to 26 KB. Those cell figures were for an ordinary photo at the Mac's usual setting and these are for a raw photo of exact pixels, so the two are not yet like for like.
- **Files.** `sim/waves.py`, `sim/results/waves.txt` and `waves.json`.

### E24. A wave code that really decodes (simulated)

- **Added 23 December 2026: parts of this entry are corrected in E26.**
- **Why.** E23 is an estimate, and estimates in this folder have been wrong before, E23's own first run included. A code that returns the bytes is not an estimate.
- **Built.** `wave/`. `wave.py`: bytes and their SHA-256 go through an error-correcting code (`ldpc.py`, written for this, untuned) and are written as steps on each wave, from 2 steps each way on fine waves to as many as 128 on coarse ones. How many each ring of fineness gets ("the loading") is fixed when the code is designed, for a photo of a stated quality, with some safety taken off. One wave in thirteen is known to the reader. The reader averages the photo over each cell, learns from the known waves how the camera saw each wave and how noisy it was, makes a soft guess at every bit, and decodes. It accepts the result only if the SHA-256 matches.
- **Method.** `wave/trial.py run`. For each photo quality a code is designed, then made and read twice with different bytes and noise, at smaller and smaller sizes until both come back whole. The photo is `sim.photo`: raw Bayer, noise 2%, unevenness 2%, cells drawn exactly, and the reader is told where the cells are. Picture 375 cells wide with a margin of 6.
- **Result (simulated; `wave/results/trial.txt`).** The most bytes that came back whole, both times.

  | Camera pixels a cell | Blur 1.5 | 2.5 | 3.5 | 4.5 |
  |---|---|---|---|---|
  | 3.0 | 73,448 | 42,253 | 27,339 | 18,049 |
  | 3.5 | 89,072 | 56,189 | 36,203 | 25,512 |
  | 4.0 | **101,887** | 69,317 | 45,644 | 32,481 |

  The next size up failed both times in every case (sizes were about 5% apart). In every case the code with 3 dB of safety and four fifths data did as well as the one with 1 dB and less data, to within 4%.
- **Found on the way.**
  1. The error-correcting code by itself, against plain noise, decodes four-fifths data when the noise leaves 0.86 of a bit and not at 0.83. That is a code that keeps about 93% of what it is given, better than the 85% this folder has always assumed.
  2. The first trials failed on some bytes and not others at every size. Twelve bits out of 720,000 were guessed wrong with great confidence, on waves the reader thought far cleaner than they were. The reader is now never surer of a bit than a fixed limit. With that, all of them decoded.
  3. Where the code loses (`wave/diag.py`): the best waves come out only about 20 to 22 dB above the noise, however sharp the photo. That floor is at the screen: clipping at black and white, and the screen's own unevenness. Cells that use their levels evenly do not pay for clipping, so in a sharp photo cells should still be the better choice. This has not been tested with a cell code that really decodes.
- **What it means.**
  1. **In simulation a real code has now returned 101,887 bytes from one still picture 375 cells wide.** It needed 4 camera pixels to a cell and a blur of 1.5, a raw photo, exact pixels and a reader told where the cells are. No phone is in this.
  2. **At the softness the phone's dense-code results suggested (3.5), a real code returned 27 to 46 KB**, depending on how many camera pixels a cell gets. The dense code a phone only just read held 2.6 KB, and the one it missed 16.8 KB.
  3. The size a wave code can carry falls smoothly with blur, about a third for each step from 1.5 to 2.5 to 3.5. A cell code falls off a cliff (E19: 84, 39, 17 KB).
- **Not done.** Everything in `wave/README.md` under "Not done": finding the picture, an ordinary photo, a Mac that re-scales, and a page to show one. E25 tests one code against photos it was not designed for.
- **Files.** `wave/wave.py`, `ldpc.py`, `trial.py`, `diag.py`, `README.md`, `results/trial.txt` and `trial.json`.

### E25. One wave code, photographed many ways (simulated)

- **Added 23 December 2026: parts of this entry are corrected in E26.**
- **Why.** In E24 every code was designed for the photo it was tried on. A printed or shown code is designed once, and the photo is whatever the person takes.
- **Method.** `wave/trial.py ladder`. Five codes, each designed for one photo quality with 3 dB of safety, then each read from 28 kinds of pretend photo (3 to 4.5 camera pixels a cell, blur 1 to 4.5), twice each.
- **Result (simulated; `wave/results/ladder.txt`).**

  | Code | Bytes | Designed for (camera pixels a cell / blur) | Read from |
  |---|---|---|---|
  | A | 23,916 | 3.5 / 4.5 | Everything tried but one: 3.0 / 4.5. One of two at 4.0 / 1.0. |
  | B | 33,910 | 3.5 / 3.5 | Blur up to 3.5 at 3.5 camera pixels or more; up to 2.5 at 3.0 |
  | C | 51,120 | 3.5 / 2.5 | Blur up to 2.5 at 3.5; up to 3.0 at 4.0; up to 3.5 at 4.5; up to 2.0 at 3.0 |
  | D | 83,212 | 3.5 / 1.5 | Blur 1.5 at 3.5; up to 2.0 at 4.0 and 4.5 |
  | E | 97,034 | 4.0 / 1.5 | Blur up to 1.5 at 4.0; up to 2.0 at 4.5; and 3.5 / 1.0 |

- **What it means.** A code reads from any photo at least as good as the one it was designed for, with one exception below. So a ladder of sizes is a real thing to offer: a small code for a casual photo and a big one for a careful one.
- **Not as expected.** A very sharp photo (blur 1.0) sometimes failed where a slightly softer one read: code D at 3.5 / 1.0 and at 3.0 / 1.0, code A once at 4.0 / 1.0. The likely cause is the reader, which averages the photo over each cell crudely and lets detail finer than a cell fold back as noise when nothing has blurred it away. Not looked into yet.
- **Files.** `wave/trial.py`, `wave/results/ladder.txt` and `ladder.json`.

### E26. A hard look at E22 to E25: what was wrong, and how fragile the big wave codes are (computed and simulated)

- **Why.** E22 to E25 came out in one evening, with a factor-of-two mistake in the middle. Before building on them, four separate checks were made (the mathematics, the code, the wording against the files, and the pretend camera), and a second reader tried to refute every finding by running things again. All findings below survived that.
- **What held.**
  - The formula and table of E22 were worked out again independently and match to every printed digit, the half included. At a blur of 1.5 or more they also match an exact count over the camera's separate photosites.
  - The wave code's reader gets no help it should not. It sees the photo, the plan and the number of bytes, and the bytes that come out are the bytes that went in.
  - On fresh noise and bytes (simulated): 101,887 bytes read 12 times in 12, 88,761 read 8 in 8, 36,203 read 4 in 4.
- **Corrections to E22.** (1) The figures in the table and in `README.md` were for codes that use their levels evenly, not for any code. (2) "Hard" is not a proven limit. It took the noise at mid grey, and a darker picture has less; doing that properly raises it 5 to 8% (computed). All three ceilings are estimates. (3) "About a factor of two in soft photos, not more" was wrong: by its own table it is two to three times at blurs of 3.5 to 4.5, and up to about five against the loosest estimate. (4) The blurs under which 100 KB is possible are about 2.1 at 3.5 camera pixels a cell and 2.6 at 4 for evenly used levels, and about 2.65 and 3.2 by the loosest estimate (computed). The entry gave only the first pair and worded it as a limit on any reader.
- **Corrections to E23.** The doubled tables were not kept, which breaks this folder's own rule. Only the account of them is.
- **Corrections to E24.** (1) 89,072 bytes was picked and counted on the same two photos; on twelve fresh ones it read 11 times. The figure to quote is 88,761. (2) No code used more than 32 steps each way, not 128, and the biggest used 16. (3) Sizes were 5 to 17% apart, not "about 5%". (4) "A cell code falls off a cliff" compared different kinds of photo. On the same pretend photo the cell-by-cell estimate is 119, 47 and 19 KB at blurs of 1.5, 2.5 and 3.5, which is above the wave code in the sharp photo. (5) The reader is handed the number of bytes and the loading. A real code must carry both; a few bytes would do.
- **Corrections to E25.** Six kinds of very sharp photo (blur 1.0) did not read both times, not three: code A at 4.0, C at 3.5, 4.0 and 4.5, D at 3.5 and 4.5. Code E holds 97,034 bytes; the 101,887-byte code was never in the ladder.
- **The new result: the big codes only read ideal photos (simulated, one to six photos each; `wave/review/`).** "Ladder" letters are E25's.

  | One flaw at a time | E (97,034 bytes), sharp photo | B (33,910 bytes), soft photo |
  |---|---|---|
  | None | read | read |
  | Cells placed wrong by 0.05 of a cell (smoothly varying) | not read; read at 0.025 | read; not at 0.1 |
  | Size of the picture misjudged by 0.05% | not read | read; not at 0.1% |
  | Corners 6% darker | not read; read once the brightness is evened out | read |
  | Blur 0.5 of a camera pixel worse at the corners | not read | not tried at 0.5; not read at 1.0 |
  | A Mac at its usual display setting (the guess of E16) | not read | read, with nothing to spare |
  | HEIC at quality 80 | read | read |
  | HEIC at quality 50 | not read | not read |
  | A phone's contrast curve that is not undone | not read | not read |

  With the Mac's re-scaling, cells 0.1 of a cell out, 6% darker corners and 0.5 more blur at the corners all at once, in an otherwise sharp photo: B (33,910 bytes) read, C (51,120) read only once the brightness was evened out, D (83,212) did not.
- **What it means.**
  1. **101,887 bytes is what an ideal photo gives, with about 3% to spare. It is not near what a real photo would give.** With a handful of ordinary flaws together the codes that still read hold 34 to 51 KB (one simulated photo).
  2. **Finding the cells exactly matters most.** The big codes need every cell placed to about a thirtieth of its width across the whole picture. The bend in a phone lens alone moves cells by about 0.15 if it is not measured and undone (computed from the pretend lens of `chart/pretend.py`).
  3. Evening out the brightness is cheap and has to be in the reader.
  4. An ordinary HEIC file by itself is less of a problem than feared, if the phone's contrast curve can be undone. What a real iPhone does to a photo beyond that is not in any of this.
  5. A handful of bits that are wrong and sure of themselves decide whether a code reads, not the average quality of the bits. So only decoded bytes count from here on.
- **Files.** `wave/review/`: `h.py` and `run.py`, the scripts of the check of the camera model, and their output. The other checks were short scripts that were not kept; the numbers they gave are the ones above.

## 23 December 2026, later: a code read from the photo file alone

### E27. Why the wave code sometimes failed in a very sharp photo (simulated)

- **Why.** E25 found a wave code of 83,212 bytes that read in a soft photo and not in a sharper one, and guessed that the reader averages each cell too crudely.
- **Method.** `wave/x-cells/sharp_where.py` looks at every wave of a photo that failed and asks which came out worse than expected. `moire_check.py` photographs a flat grey with no data and no noise and looks for ripples that should not be there.
- **Result.** The guess was wrong. Nearly all the damage sat on a handful of waves, one of them 14,000 times worse than expected. The flat grey shows why: the red, green and blue stripes of the screen beat against the red, green and blue squares of the camera's sensor and leave one ripple across the photo (moiré), 2 to 5% of the grey high at a blur of 1.0 and a tenth of that at 1.5. Without the stripes, or without the sensor's colour pattern, it is gone. Leaving out the few waves it lands on made the code read 2 times in 2 where it had read 0 in 2 (`try_fix2.txt`).
- **What it means.** Any code written as waves has to look for such ripples and drop those waves. A code made of plain cells shares the ripple over all its cells and hardly notices.

### E28. Plain cells against waves, both really decoded (simulated)

- **Why.** E24 compared bytes that came back from a wave code with an estimate for cells, which is not fair to either (E26).
- **Method.** `wave/x-cells/`: a cell code with the same error-correcting code, through the same ideal raw photo, the reader told where the cells are. A size counts when two different sets of bytes came back whole. Twelve kinds of photo.
- **Result, bytes.**

  | Camera pixels a cell | Blur | Cells | Waves (E24) |
  |---|---|---|---|
  | 3.0 | 1.0 / 1.5 / 2.5 / 3.5 | 120,492 / 91,220 / 30,111 / none | not tried / 73,448 / 42,253 / 27,339 |
  | 3.5 | 1.0 / 1.5 / 2.5 / 3.5 | 139,030 / 114,435 / 44,366 / none | not tried / 89,072 / 56,189 / 36,203 |
  | 4.0 | 1.0 / 1.5 / 2.5 / 3.5 | 147,872 / 137,397 / 68,131 / 28,978 | not tried / 101,887 / 69,317 / 45,644 |

- **What it means.** In a sharp photo plain cells beat waves by a quarter to a third. In a soft one waves beat cells by about the same or more. 100 KB needs a sharp photo either way (E22), so from here on the work is on cells.
- **Files.** `wave/x-cells/results/cells.txt`, which prints the blank wave figures as 0.

### E29. Loose ends on waves, kept as they are (simulated, some unfinished)

Several of these were cut off part way. They are here because the ideas and the numbers are worth keeping.

- **Finding the places from the code itself (`wave/x-register/`).** Extra marker waves got the reader no closer than 0.1 to 0.2 of a cell, which is not enough (E26). A second way needs no markers: if the reader looks slightly to one side, what is left over goes with how steeply the picture changes there, so the slip can be solved for. First with the known waves, then with the reader's own guesses. It got to 0.005 of a cell on average and 0.029 at worst, in one sharp photo (`results/own.txt`). E31 uses the same idea for cells. How much a slip costs is in `results/slip-4.0-1.5.log`: 0.02 of a cell nothing, 0.05 a fourteenth of the bytes, 0.10 more than a quarter, 0.20 everything.
- **Ordinary photos (`wave/x-photo/`).** Told where the cells are and the phone's contrast curve, the reader got 84,322 bytes from a pretend HEIC at a blur of 1.5 (88,761 from raw), 54,530 at 2.5 (the same as raw) and 34,363 at 3.5 (36,173). JPG lost 10 to 15%.
- **What limits a wave code (`wave/x-peaks/`).** Mostly the sensor's noise. After that, clipping (waves add up to peaks that a screen can't show) and the screen's own unevenness, about equally. Using empty waves to cancel the peaks helps only in soft codes, which have empty waves.

### E30. Every route left, on one scale (computed)

- **Method.** `wave/x-routes/`: the ceiling of E22 for each way of taking or drawing the picture, times 0.533, the share of that ceiling the wave code of E24 really got. A cell code gets more in sharp photos (E28), so read this for the order of the routes and not for their sizes.
- **Result.** At a blur of 1.0, against one raw photo at a Mac's exact setting: half the noise 1.24 times as much, four photos averaged 1.23 times, cells one real screen pixel wide (750 across, still 375 page pixels) 1.8 times. At a blur of 3.5 the finer cells give 1.04 times, so nearly nothing. A camera's 48-megapixel or 2× mode gives nothing. A Mac's usual setting costs a tenth. Between a blur of 0.7 and 3.5 the same code loses two thirds.
- **What it means.** The sharpness of the real photo matters more than any trick on the list.

### E31. A still code read from the photo file and nothing else (simulated)

- **Why.** Every reader so far was told where the cells are. E26 showed that is where the big codes break.
- **Method.** `still/`. `cellcode.py` turns bytes into 375 × 375 coloured cells in eleven fixed sizes. `shoot.py` takes a pretend photo with `chart/pretend.py`: held at a tilt, a lens that bends and fringes, dark corners, noise, and for an ordinary photo the phone's contrast curve, sharpening and HEIC or JPG. `read.py` opens the file. It finds the dark frame, tries the four ways up, works out which size of code it is, solves for where each camera colour sees each cell (the idea in E29), finds the contrast curve, learns how the photo shows each level, and runs the error-correcting code. The bytes count only if their SHA-256, carried in the code, matches, and only if they are the bytes that went in.
- **Result.** 101,586 bytes came back from a pretend HEIC photo at a blur of 1.0, also from a JPG with a laptop's black edge and a desk in the picture, and from a HEIC taken with the phone sideways (one photo each; `results/first.jsonl` has the first eight).
- **Not as expected.** The reader first took the biggest dark shape for the code, which on a laptop is the edge of the screen. It now tries several and keeps the one whose known cells fit.
- **What did not work at this stage.** At a blur of 1.5 the biggest that read from HEIC was 92,876 bytes. At a Mac's usual display setting it was 77,391. A blur of 2.5 or more read nothing.

### E32. Judging each cell with its neighbours in view (simulated)

- **Why.** Blur mixes each cell with those around it. The reader of E31 undoes that with one straight-line fit, which is close to the best such a fit can do.
- **Method.** `still/talk.py`. Once there is a guess at every cell, a second fit is given the guesses at the 24 cells round about beside the photo. The error-correcting code improves the guesses, the fit runs again, and so on.
- **Three things had to be right.**
  1. **Who teaches.** Taught by its own guesses, the second fit learns to repeat them. It has to learn from the cells whose level is known beforehand (one in sixteen).
  2. **Fair stand-ins.** The first version got worse from round to round. The known cells were not like the others: their neighbours had been judged with the truth beside them, and the code gave them no help. Now they are guessed at like the rest and given made-up help, as strong and as often right as the help the others got. After that the rounds help instead of hurt.
  3. **The Mac's shrinking.** At its usual setting a Mac draws the page big and shrinks it, so what a cell looks like depends on where it falls on the screen's pixels. That repeats across the picture. The reader finds the repeat by itself (0.2585 cycles a cell, which is what the setting should give) and lets the fit follow it.
- **A mistake, found by an independent check while the trials were running.** A name used twice in `read.py` stopped the rounds at 3 instead of 14. Photos already read were not affected. Those trials were stopped, kept as `results/v3-only-three-rounds.jsonl`, and done again.
- **Tried and left out.** Learning how the cells make the photo and undoing that (`tries/gen.py`) carried about 1% more for a few rounds and then ran away. Teaching the first fit again with better guesses (`tries/talk_try4.py`) did not help.

### E33. A separate check of E31 and E32 (simulated)

- **Why.** The reader and the pretend photos were written side by side, which is how one fools oneself.
- **Method.** A second agent was given the code and the claim, not the notes, and told to break it. It made codes from fresh random bytes, renamed the photos, hid the repository from the reader, logged every file the reader opened, and compared the bytes in a third program. Then it made harsher photos (`still/check/harsh.py`).
- **Result.** No leak. The bytes came back exactly in all three settings it was asked to check. The sizes are counted honestly: 129,039 of the 140,625 cells carry data, and the 32-byte SHA-256 is taken off. 101,586 bytes is more than 100,000 and less than 102,400, which is what some people mean by 100 KB. A wrong byte with the right checks held did not get past the SHA-256.
- **What broke it.** (1) The rounds stopping at 3 (E32). (2) Focus that goes from a blur of 1.0 in the middle to 2.0 at the corners: 101,586 and 92,876 bytes were not read, 77,391 was. (3) Nine mild flaws together (a desk, uneven light, a reflection, softer corners, a little shake, noise reduction, a contrast curve worked out from brightness, local contrast, HEIC at quality 80): 101,586 not read, 92,876 read. (4) A blur of 3.5: nothing read. (5) Real raw files would not have opened: only the plain kind that `pretend.py` writes did.
- **What didn't.** Light falling off by a quarter, a window's reflection, 3 pixels of shake, a photo a third too bright, HEIC at quality 70, a different guess at how a Mac shrinks a page. One photo each.
- **Files.** `still/check/results.txt` has every run.

### E34. Following focus and light across the picture, and reading several photos together (simulated)

- **Why.** Points 2, 3 and 5 of E33.
- **What was changed in `still/talk.py` and `read.py`.** The first fit is made again for sixteen places when the known cells say that is better, and once more from better guesses. Each cell is trusted as much as the known cells near it deserve. After two rounds, each round starts from the mean of the last two, because the guesses had been swinging to and fro. Raw files are opened with `rawpy`, which handles the kinds a phone writes (`check/raw_open.txt`, made-up files).
- **Result.** With the nine flaws together 101,586 bytes now read, in 9 rounds. With focus from 1.0 to 2.0, 92,876 now read and 101,586 still didn't (one photo each).
- **Several photos of the same code.** The code is still one still picture. The reader looks at each photo by itself and then judges every cell from all of them. At a Mac's usual setting, 101,586 bytes did not read from one ordinary HEIC photo or from two, and did from three.
- **Tried and left out.** Making the second fit by place too, and working out how far to trust the error-correcting code while it is unsettled (`tries/talk_honest.py`). Neither gained enough to keep.

### E35. The biggest code that comes back from each kind of photo (simulated)

- **Why.** One number for each kind of photo, from a reader that is no longer changing.
- **Method.** `still/final.jobs` and `still/extra.jobs`, run from a frozen copy of the reader. For each kind of pretend photo the sizes are tried from a big one down until one is read in all three of three photos, each with its own bytes, noise and screen. A photo is a file, and the reader is given nothing else.
- **Result.** The table in `still/README.md`; every line in `still/results/v5-table.txt` and `v5.jsonl`. In short, for one ordinary HEIC photo at 1×:
  - A Mac at its exact display setting: 131,265 bytes at a blur of 1.0, 110,296 at 1.5, 77,391 at 2.0, 38,679 at 2.5, 24,162 at 3.0, nothing at 3.5.
  - A Mac at its usual setting: 85,133 at 1.0 and 77,391 at 1.5. A raw photo gives 101,586 at 1.0.
  - A tablet, which draws a page exactly: 110,296 at 1.0 and 92,876 at 1.5.
  - Another phone's screen: 101,586 at 1.0 and 67,713 at 1.5.
- **The same size over and over.** 101,586 bytes: 6 of 6 fresh HEIC photos at the exact setting, 6 of 6 fresh raw ones at the usual setting, 6 of 6 with the laptop on a desk and the phone tipped, or the phone turned on its side. All at a blur of 1.0.
- **Three photos read together.** 101,586 at the usual setting from three HEIC photos: 3 of 3. In softer photos three do better than one too: 24,162 at a blur of 3.5 (2 of 2), 38,679 at 3.0 (1 of 1), 58,035 at 2.5 (2 of 2).
- **What it means.** Inside the model the goal is met: more than 100,000 bytes in one still picture 375 page pixels wide, from the photo file alone. It needs a sharp photo, and then either a screen that draws the page exactly, a raw photo, or three photos.

### E36. Twice the camera pixels to a cell: the 2× button (simulated)

- **Why.** The one real result suggests photos of a blur of 3.5 (E19), and at 1× nothing comes back from those. At the camera's 2× button each cell is seen by twice as many camera pixels each way. If the softness comes from how the phone makes or shrinks its picture, and not from the lens, that halves it as the cells see it.
- **Method.** The same trials with 6.6 camera pixels to a cell at the exact setting, 6.0 at the usual one and 5.0 for a phone's screen, and twice the noise in each, since each gets a quarter of the light. `still/close.jobs`.
- **First try.** 101,586 bytes at a blur of 3.5 was not read, and the photo carried less than it should have. The reader looks at 9 places in 3 cells. At 6.6 pixels to a cell those are 2.5 pixels apart, and the pixels between them went unused. Averaging over about 1.7 pixels first raised what the cells carried from 0.59 to 0.74 of their bits, in the same photo. The reader now does that whenever a cell is more than 3.5 pixels wide. Nothing changes for photos at 1×.
- **Result.** One HEIC photo, three of three read:

  | Blur in camera pixels | 1.5 | 2.0 | 2.5 | 3.5 | 5.0 |
  |---|---|---|---|---|---|
  | Exact setting | | 131,265 | 117,070 | 92,876 | 38,679 |
  | Usual setting | 101,586 | 92,876 | 77,391 | 58,035 | |
  | Another phone's screen | | 110,296 | | 38,679 | |

  Three photos together (one try each): 110,296 at a blur of 3.5, 58,035 at 5.0 and 24,162 at 7.0 at the exact setting; 101,586 at 2.0 and 67,713 at 3.5 at the usual one.
- **With the flaws of E33 added** (`still/check/results-2x.txt`, one photo each). All nine at the exact setting, with the blur going from 3.5 in the middle to 4.0 at the corners: 85,133 bytes came back exactly. All nine at the usual setting, blur 1.5 to 3.0: 92,876 did not. Only the blur, from 2.5 to 4.0: 101,586 did not.
- **What it means.** At a blur of 3.5, 1× gives nothing and 2× gives 92,876 bytes from one photo and 110,296 from three. It also takes an ordinary photo of a Mac at its usual setting past 100,000 for the first time.
- **Caution.** This only helps if a photo at 2× is less than twice as soft, counted in camera pixels, as one at 1×. If the lens is the limit it will be twice as soft, and then the two do about the same: 38,679 at 1× and a blur of 2.5, and 38,679 at 2× and 5.0. A pair of real photos from the same place, one at each, would tell. `photos/README.md` already asks for both.

### E37. A separate check of E35 and E36, with a lens out of focus and files as small as a real phone's (simulated; the file sizes are measured)

- **Why.** The reader and the pretend camera come from the same hands. E35 and E36 rest on a Gaussian blur and on photos saved at quality 92. A real lens out of focus makes a disc, which wipes some detail out for good, and a real phone saves smaller files.
- **Method.** `still/check2/`. Fresh random bytes from the operating system. One program makes the photo, one reads a renamed copy, one compares. The repository, the truth and the network are out of the reader's reach, and `strace` lists every file it opens. First the claims as they stand, once each. Then harsher photos from `make.py`: a defocus disc with the same spread as the Gaussian (radius twice the blur), blur that differs by colour, photosites in blocks of 2 × 2 as behind a 2× button, noise reduction, an OLED phone's pixel layout, and saving as coarse as a real iPhone's.
- **How coarse a real iPhone saves (measured).** Eight HEIC files from an iPhone X, 12 mini, 15 Pro and 17 Pro Max, put on the web by others as samples and not kept here. Every tile starts at quantiser 15 or 16, colour 2 higher, 4:2:0, 8 bits, and the files are 0.8 to 4.2 MB. `pretend.py` at quality 92 starts at quantiser 1 and gives 9 to 11.5 MB. Its quality 60 makes tiles as big as the phones do (52 to 65, from three tiles in each of seven photos).
- **Result 1: the claims.** Nine of nine came back exactly, one trial each, the three photos read together among them. No leak. The sizes are counted honestly. The three photos differ in noise and position.
- **Result 2: harsher photos.** One photo each, all at quality 60 with a disc in place of the Gaussian:

  | Setting | Claimed | Read | Not read |
  |---|---|---|---|
  | Exact, 1×, blur 1.0 | 131,265 | 110,296 | 131,265 |
  | Exact, 1×, blur 1.5 | 110,296 | 85,133 | 92,876 |
  | Exact, 2×, blur 3.5 | 92,876 | 77,391 | 92,876 |
  | Exact, 2×, blur 2.0, blocks of 2 × 2 | 131,265 | | 131,265 |
  | Usual, 1×, blur 1.0 | 85,133 | | 85,133 |
  | Usual, 2×, blur 1.5, blocks of 2 × 2 | 101,586 | | 101,586 and 92,876 |

  An empty box was not tried. With colour blur and noise reduction added as well, 101,586 bytes were read at the exact setting at 1× and blur 1.0, and at 2× and blur 2.0 with the blocks of 2 × 2. On a phone's screen with an OLED layout and quality 60, but with the Gaussian blur, 101,586 at blur 1.0 was not read.
- **Not as expected.** Saving as coarsely as a real phone did no harm at 2× and blur 3.5: 92,876 still read. The disc is what hurt there.
- **What is right in `pretend.py`.** Noise twice as big at 2×, 8-bit rounding, 4:2:0 colour, and the red, green and blue stripes of a Mac's screen. Sharpening is a linear step after the noise, so it brings nothing back.
- **About the reader.** It judges itself by the known cells. In one photo they carried 0.769 of their bits and the data cells 0.754. The corners of the picture carried 0.68 to 0.70 and the middle about 0.77 (`where.txt`).
- **What it means.** More than 100,000 bytes stands for a sharp photo of a screen that draws the page exactly. For a Mac at its usual setting in one ordinary photo, and for another phone's screen, it does not stand in these harsher photos. The biggest sizes in the table of `still/README.md` are for a kinder camera than a real one.
- **Caution.** One photo a line, so nothing here is a rate. The sizes of the flaws are guesses, except the saving quality. The disc and the quality were not tried apart at 1×. What does survive at the usual setting and on a phone's screen was not found. The disc was not tried at 2.0 or 2.5 at 1×, nor at 5.0 at 2×, where it should hurt most.
- **Files.** `still/check2/claims.txt`, `harsher.txt`, `heic.txt`, `where.txt`, and what the reader said each time in `logs/`. `./jobs.sh trials.jobs` runs it all again.

### E38. How soft and how noisy real iPhone photos of screens are (measured on photos others have published)

- **Why.** The size of a still code hangs on how soft the photo is: 131,265 bytes at a blur of 1.0, nothing at 3.5. Every blur so far was a guess.
- **Method.** Two published sets pair a phone's photo of a screen with the picture that was shown: one with an iPhone 14 Pro (24 photos), one with an iPhone XR and an iPhone 13 (52 photos, the files don't say which phone). Photo and picture are lined up tile by tile and the loss of detail is fitted with a Gaussian in camera pixels (`softness.py`). Raw files that are not of screens gave edges and noise (`edges.py`, `noise.py`). Every script was tried first on pretend photos of known blur, where it was right to about 0.1. A second agent then measured again on photos drawn at random and with methods of its own (`still/real/verify/`). What follows is what was left standing.
- **Result, 1× in good focus.** A blur of about 0.7 to 1.3 in the middle of the picture, 1.0 the best single guess, and 1.0 to 1.6 in the corners. The 14 Pro is nearer 1.1 to 1.25. About one photo in six is softer than 1.5. The spread between readings comes from the phone's own sharpening, which can't be told apart from the blur: 1.2 in `pretend.py`'s terms fits best, and anything from 0.6 to 2 is possible.
- **Result, raw files.** The sharpest spot has a blur of 0.5 to 0.9, a typical edge 1.0 to 1.2, the corners 1.1 to 1.6. Noise at white is at most 1.5 to 1.9% at ISO 20 to 25 (four older phones, one file each).
- **Result, roughness.** Even bright parts of real screen photos vary by 5.3% a pixel (middle of 14 photos), against 3.5% in pretend ones. Most of that is finer than a code uses. At a code's own sizes of detail, even patches of sky in two of the photos were smoother than the pretend camera at noise 0.02: 4.6 to 6.5% against 6.7 to 8.7% (`still/realnoise/even.py`, green).
- **What was taken back.** The first report said 0.8 with a range of 0.6 to 1.2, and called one reading the most cautious. The check found that its photos had been picked for fine detail, that the reading left out the sharpening that fits best, and that the screen's own pixels can't be used to cap the blur, because a disc out of focus still shows them.
- **Seen on the way.** In several photos the phone filled in colours wrongly on fine patterns: pixels in pairs across the picture and not down. The pretend camera does nothing like it. A code of small coloured cells is the sort of pattern that sets it off, so it may matter.
- **What it means.** A focused iPhone photo is nowhere near a blur of 3.5. The table in `still/README.md` should be read between its columns 1.0 and 1.5, and not at 1.0.
- **Caution.** Nobody has photographed a still code. Both sets were made to study moire, which favours sharp photos, and one was shot on a gimbal. All were saved again as JPG and carry no camera notes. Hand-held photos at the closest focus will be worse, by an amount nobody has measured.
- **Files.** `still/real/`, its `results/` and `verify/`, and `still/realnoise/`. The photos belong to others and are not kept; `fetch.py` says which were used. `realnoise/leftover-not-used.py` is a first try that failed.

### E39. The 2× button, and how near each iPhone can focus (measured on photos others have published, and computed)

- **Why.** E36 found that the 2× button helps only if a 2× photo is less than twice as soft as a 1× photo from the same place, counted in camera pixels.
- **Method.** `still/real2x/`. Pairs of photos of the same thing at both zooms, with the phone's notes still in them, laid over each other and compared at the finest detail a code uses (`pair.py`), and a sum from the lens, the light and the pixel size (`optics.py`). Checked again by a second agent (`still/real/verify/`).
- **Result, same place.** Not settled. In the one usable scene (iPhone 17 Pro Max, grass) the 2× photo showed about as much contrast as the 1× one at a code's finest detail. The first report made a ratio of 1.6 to 2.0 from that. The check showed that each photo is sharpened in its own pixels, which the method leaves out, and that the ratio could be anything from 1.0 to 2.5. Computed: for everything in front of the sensor it is exactly 2.0. So E36's hope is neither proved nor ruled out, and the sum speaks against it.
- **Result, twice as far.** iPhone 14 Pro, 13 pairs: a 2× photo from about 48 cm shows a code's finest detail about as well as a 1× photo from about 24 cm (0.9 to 1.1 times the contrast). So 2× lets the phone stand farther back.
- **Result, 48 megapixels.** Seven ProRAW photos, whose pixels are as fine as at 2×: the sharpest edges have a blur of 1.0 to 1.9.
- **How near the main camera focuses.** 12 cm on the 12 Pro and 15 cm on the 12 Pro Max (Apple), 15 cm on the 13 Pro and 20 cm on the 14 Pro (read from the phones by the makers of a camera app), about 20 cm on the 15 Pro (one user). That is what limits the camera pixels to a cell: at 20 cm at most 3.3 on a MacBook at its exact setting, 2.9 at its usual one, 2.8 on an iPad and 2.4 on another iPhone; at 15 cm 4.8, 4.1, 4.0 and 3.5 (computed). At 24 cm a 14 Pro has only 2.7 on the first of these.
- **What it means.** Distance decides more than the zoom button. A phone that focuses nearer gives each cell more pixels, and the 2× button does not stand in for that.
- **What an app can ask for.** The wide camera itself, the photo preset, and a single 48-megapixel frame from the iPhone 14 Pro on, which is a request the phone may not grant (Apple, 2026). Raw from the sensor is said to stop at 12 megapixels (one developer, not checked).
- **Caution.** None of these photos shows a screen or a code.
- **Files.** `still/real2x/`: `summary.txt` first. `photos.txt` says where the photos came from. None is kept here.

### E40. A reader that follows softness across the picture (simulated)

- **Why.** The reader of E31 to E36 failed on three kinds of photo: blur that grows from the middle to the corners, nine mild flaws together at a Mac's usual setting at 2×, and soft photos in general.
- **Where the loss was.** `still/focus/bound.py` and `results/tries.txt`. The old second fit goes from the photo to a cell with one set of weights for the whole picture. A model that goes the other way, from the 25 cells round a place to the photo, was taught the true levels to see what is possible. On a photo with blur from 1.0 to 2.0 the guesses then carry 0.58 of the bits with one model for the whole picture and 0.69 with one that changes smoothly over it. The old reader starts from 0.65. So the loss was in learning the model.
- **Method.** `still/focus/field.py`, used by the `talk.py` and `read.py` in the same folder. In each round:
  1. The model is learnt from the guesses at all the cells. Unsure guesses count as unsure, and so do errors that neighbours share.
  2. Each cell is judged together with its 24 neighbours. A cell tells its neighbours only what follows from having one of a few levels and from the error-correcting code, never what the photo said.
  3. A fit taught by the known cells alone corrects the answers. Each known cell is answered by a fit that left it out.
- **The old trap, met again.** Without step 3 the model comes out about 7% too weak and the rounds get worse, even when started from the truth (0.722 falling to 0.709 in four rounds). With step 3 the corner-blur photo starts from 0.731 where the old reader started from 0.650. The held-out known cells gave nearly the same number as the true bytes did (0.724 against 0.726).
- **Result, fresh photos.** Read whole from the file alone, HEIC, one of each kind (`results/whole.txt`):

  | Photo | Bytes | Old reader | New reader |
  |---|---|---|---|
  | 1×, exact, blur 1.0 to 2.0 at the corners | 101,586 | not read | read, round 2 |
  | 2×, exact, blur 2.5 to 4.0 | 101,586 | not read | read, round 2 |
  | 2×, exact, blur 3.5 | 101,586 | not read | read, round 7 |
  | 2×, usual, nine flaws, blur 1.5 to 3.0 | 85,133 | not read | read, round 4 |
  | 1×, exact, blur 1.0 | 131,265 | read, round 3 | read, round 2 |
  | 1×, usual, blur 1.0 | 101,586 | not read | not read |
  | 1×, exact, blur 2.0 | 85,133 | not read | not read |

- **Result, kept photos.** Eight others, from the last fit on (`results/before-after.txt`). The old reader read 2 and the new one 6. At the usual setting 92,876 bytes read at 1× and blur 1.0 (the old reader read that photo too, in round 9 and not 3) and at 2× and blur 2.5 (the old one did not). Still not read: the nine flaws at 92,876, and 58,035 at 1× and blur 2.5.
- **What it means.** Uneven focus is no longer what stops the reader in these photos. What still fails seems to be short of information, not of a better reader of this kind. With the nine flaws the guesses would carry 0.758 even if the model were learnt from the truth and every neighbour were known, and a code of rate 0.72 needs about that much. At 1× and a blur of 2.5, learning from the truth gives 0.478 against 0.442, and the code there needs about 0.64.
- **Tried and left out.** Finding the contrast curve again from better guesses (worse: 0.667 against 0.682). The old first fit's answers as another input. More directions of the photo. Squares of the neighbours.
- **Caution.** One or two photos of each kind are not a rate; the table in `still/README.md` asks for three of three. The blur in the pretend photos grows with the square of the distance from the middle, and the model has a term of just that shape, so a real lens may be harder. Several photos read together and raw files were not tried with the new reader here. A photo that cannot be read takes longer (up to 521 seconds against about 150, on a busy computer), because the old way is tried as well. After the first six fresh photos `field.py` was tidied, with the same numbers before and after on two kept photos, and `talk.py` was made a little readier to use it.
- **Files.** `still/focus/`: `read.py`, `talk.py`, `field.py`, `fast.c` (the slow step, compiled if there is a compiler), `state.py`, `states.sh`, `rate.py`, `bound.py`, `whole.py`, `whole.sh`, `results/`.

### E41. A code that is read from one end to the other (simulated)

- **Why.** The reader judges a cell better once its neighbours are known, and only the error-correcting code can make them known. Today's code is scattered over the whole picture, so it gains everywhere at once or nowhere. This asked how much is lost that way, and whether another code, other levels or other cells would get it back.
- **Method.** Three kinds of pretend photo, all HEIC: the exact setting at the 2x button with a blur of 3.5, a Mac's usual setting at 1x with a blur of 1.0, and the exact setting at 1x with a blur of 2.5. First the losses: the code's hints were made up at a known strength, and the bits the reader's guesses then carried were counted (`exit.py`). The area under that curve is the most a perfectly fitted code could hold with this reader. Each idea was estimated cheaply (`design.py`, `levels.py`, `shapes.py`). One was built: a chained code. The picture is cut in 60 groups of cells, and each group's bits are tied only to its own group and the ones beside it. The first groups are strengthened so they come out first. Finished groups then teach the reader, so one known cell in 32 is enough in place of one in 16. Whole reads were made from fresh photos, from the file alone, and the bytes compared (`prove.py`).
- **Result.** Fresh photos read, of those tried:

  | Kind of photo | Today's code | The new code |
  |---|---|---|
  | 2x, blur 3.5 | 92,876 (3 of 3); 101,586 (0 of 1) | 103,473 (3 of 3); 104,973 (0 of 1) |
  | Usual setting, blur 1.0 | 85,133 (3 of 3); 92,876 (2 of 3) | 95,306 (3 of 3) |
  | 1x, blur 2.5 | 38,679 (3 of 3); 58,035 (0 of 1) | 56,970 (3 of 3) |

  103,473 was chosen after 104,973 had failed. A perfectly fitted code could hold about 105,400, 97,500 and 61,400 bytes with this reader and one known cell in 16.
- **A flaw found on the way.** Each round of today's reader starts from the last round's guesses at the neighbours. Those already hold what the code said about the cell itself, so it comes back as if it were news. Starting every round from the first guesses let today's code hold 51,261 bytes instead of 48,357 on one photo at 1x and a blur of 2.5. The first version of these measurements made the same mistake and is kept (`exit-counted-twice.jsonl`).
- **What gained little or nothing.** Computed: a rate for each colour or bit, about 0; levels not evenly spaced, 0 to 1.6%; judging a level as a whole, 0 to 1.4%; levels not equally often, at most 4% before its cost; a smoother picture, at best 6% and only at 1x and 2.5; cells of 1.5 page pixels, a loss at all three. Simulated: other numbers of levels, from 11% worse to 1% better. A scattered code with light and heavy bits promised 3 to 5% (computed) and was not built. The whole list is in `results/ideas.txt`.
- **What it means.** Against the most today's code held on one kept photo of each kind, the gain is about 5%, 3% and 11%. The bigger steps in the table are partly gaps between today's sizes. At the first two kinds of photo the code is now near the most this reader allows, so more has to come from a sharper photo or a better reader.
- **Caution.** Simulated: no real photo has been tried. The new code is more fragile near its limit. With the blur going from 2.5 in the middle to 4.0 at the corners, 103,473 bytes did not come back, while 95,306 and today's 92,876 did. With all nine flaws of E33 at the 2x button, 95,306 did not; today's 85,133 had, in an earlier trial with other noise. Those are one photo each. A read takes 2 to 3 minutes against 1 to 1.5. How much softer a photo the same bytes would survive was not measured.
- **Files.** `still/coding/`: `chaincode.py` (the code), `chaintalk.py` (the rounds), copies of `cellcode.py`, `read.py`, `talk.py` and `shoot.py` with the new sizes c95, c103, c105 and c57, `prove.py`, the scripts named above, and `results/`.

### E42. What a sceptic made of E40 and E41 (simulated)

- **Why.** Both were tried by whoever wrote them.
- **Method.** `still/check3/`. Fresh bytes from the operating system, the phone held another way each time, the reader shut in with nothing but a renamed photo. Thirteen reads.
- **Holds.** 101,586 bytes at 2× and a blur of 3.5 with the reader of E40: read again, so 3 of 3, where the old reader read none of the same three. No leak. The byte counts are honest. Nothing sharp got worse.
- **Holds with a fault mended.** The chained code of E41 failed on the first fresh photo with 103,473 bytes. Every data byte was right, and the reader gave up over one wrong check bit. With that mended the photo read, and the count is 5 of 5.
- **Taken back.** "Starting every round from the first guesses lets today's code hold 51,261 bytes instead of 48,357." Today's rounds had never been tried at 51,261. They read it, and 52,228 too. So the double counting has not been shown to do harm in today's reader, and the chained code's gain at 1× and a blur of 2.5 is about 9%, not 11%.
- **Joined.** Started from the answers of E40, the chained code read a photo with softer corners that it could not read alone. It gains about 2% in size over the better reader with today's code.
- **Still fails.** A photo sharp on one side (1.0) and soft on the other (2.0): 101,586 bytes not read by either reader. 85,133 at a Mac's usual setting at 1× with a disc blur of 1.0 and quality 60: not read by either.
- **Files.** `still/check3/fresh.txt` first, then `rounds-compared.txt`, `join-replays.txt`, `again.txt`, `swing.txt`.

### E43. 101,586 bytes from cameras set by real photos, with the readers of E35 and E40 (simulated; the noise partly measured)

- **Why.** E37 and E38 showed that the size table of E35 was made with a kinder camera than a real one. So the goal had to be tried again with the settings that were measured.
- **Method.** `still/realcam/`. Four cameras. "Likely": out of focus by 0.8 camera pixels. "Typical": 1.0 in the middle and 1.35 in the corners, the best guess after E38. "Careful": 1.2, with red and blue softer and the phone's own noise reduction. All saved as HEIC at quality 60, or raw. "Soft" (1.5) is there and was not run. The distances are the nearest a phone's main camera can focus: 20 cm, and 15 cm on a 13 Pro. One code of fresh random bytes for each line, one try each. Before that, `still/realnoise/even.py` measured how rough even parts of two real photos of screens are. In the middle bands of detail they match a pretend noise of 0.02 or a little less. In the finest band they are rougher, where the screen's own pixels show.
- **Result.** For 101,586 bytes, one photo unless it says three:

  | Screen | Likely | Typical | Careful |
  |---|---|---|---|
  | Exact | read | read | HEIC not read, raw read |
  | Tablet | read | not read | raw not read |
  | A Mac's usual setting | HEIC not read, raw read, three HEIC read | raw not read | not read, raw or not, one photo or three; 77,391 bytes not read either |
  | The same from 15 cm | read | not tried | not read |
  | A phone's screen | raw read, three HEIC read | raw not read | three raw not read; HEIC from 15 cm not read |

- **What it means.** With an ordinary focused photo from the main camera, 100,000 bytes is on the edge: the exact screen has some room, the other three do not. Two things had to change, the reader or the number of camera pixels to a cell.
- **Caution.** One try each. No photo of a code has been taken.
- **Files.** `still/realcam/results/first.jsonl` and `second.jsonl`, `trial.py`, `make.py`; `still/realnoise/even.txt`.

### E44. The close-up camera (simulated; its sharpness partly measured, its reach computed)

- **Why.** The main camera can't focus nearer than 15 to 20 cm, so a cell gets only 2.3 to 3.3 camera pixels. Since the 13 Pro, many iPhones have a second, wider camera that focuses down to 2 cm.
- **Method.** `still/nearer/`. The geometry worked out from Apple's published figures. The sharpness of about 140 published close-up photos measured, from the middle to the sides. Then a pretend close-up camera: softer and darker towards the corners, the screen seen slanted, a strong bend in raw photos, little depth of focus.
- **Result.**
  - From 5 to 9 cm a cell is 6.6 to 7.3 camera pixels wide, two to three times as many as before (computed).
  - Real close-ups look as sharp in the middle as main-camera photos, and like a blur of about 0.75 to 1.1 where the code's corners would be (measured, on photos the phone had sharpened; none is of a screen, and none is raw).
  - 101,586 bytes came back from one ordinary photo in 7 of 7 tries with the "careful" blur or better: a Mac's usual setting (3), an exact one (2), a tablet, a phone's screen (simulated). The main camera at the same blur carried 0.36 of the bits on the usual Mac, the close-up one 0.77 to 0.79. The code needs 0.70.
  - The old reader found the frame in only 1 of 4 close-ups, because the page is several times darker at the sides. `nearer/read.py` evens out the light first.
- **What fails.** With the phone tipped by 10 and 6 degrees the frame was not found (2 of 2). With noise of 0.035 where the screen is white, a usual Mac was not read (0.63 carried). On phones with a 48-megapixel wide camera, the middle of its picture can be too sharp: the screen's colour stripes and the sensor's colour pattern make false colours. The whole frame did not suffer from it.
- **Which phones.** 13 Pro, 14 Pro, 15 Pro, 16, 16 Pro, 17, 17 Pro and 18 Pro. The plain 11 to 15 and the 12 Pro have a wide camera that can't focus near. The Air, 16e and 17e have none.
- **Caution.** How sharp that camera is beyond 42 degrees off its axis is hardly covered by the real photos, and the code's corners lie at 48 to 52 with the whole frame. No raw file from it was found.
- **Files.** `still/nearer/`: `reach.txt`, `edges.txt`, `sources.txt`, `results.txt`, `results-more.jsonl`, `close.py` (the pretend camera), `read.py`.

### E45. Four times as many cells on the same 375 page pixels (computed, then simulated)

- **Why.** 100,000 bytes in 375 × 375 cells means 8 or more levels of each colour, and steps that small are easily lost. A MacBook or a tablet has four real pixels behind every page pixel. With 750 × 750 cells, each cell needs a quarter of the bits, and every colour can be just off or on.
- **Method.** `still/finer/`. First `room.py` worked out how much more noise 100,000 bytes could stand with each number of cells and levels, if everything else were perfect. Then the code was built: 100,192 bytes in two levels with half of the bits spare, and 197,396 bytes in four levels. Fresh bytes, the pretend close-up camera of E44 with its "careful" blur, one ordinary photo (HEIC), and a reader that is given nothing but the photo. `quilt.py` judges the picture in 16 patches, because one model of 562,500 cells ran out of memory.
- **Computed.** Up close, 750 cells with two levels could stand 28 dB more noise, and 375 cells with eight levels 20 dB. From 20 cm the figures are 17.5 and 12.
- **Result.** One try each:

  | Screen | Bytes | Photo | Read |
  |---|---|---|---|
  | Exact Mac | 100,192 | careful | yes, twice; once tipped by 5 and 4 degrees with noise at 0.035 |
  | Exact Mac | 100,192 | careful, the middle of a 48-megapixel photo, noise 0.035 | yes |
  | Tablet | 100,192 | careful | yes |
  | Another phone's screen | 100,192 | careful; and the middle of a 48-megapixel photo | yes, both |
  | Exact Mac | 197,396 | careful | yes, after 8 rounds |
  | A Mac's usual setting | 100,192 | careful | no (2 of 2; one of them was stopped by the memory limit) |
  | Exact Mac, main camera at 20 cm | 100,192 | careful | no |

- **What it means.** On a screen that draws the cells one to one, 100,000 bytes come back with a lot to spare, and nearly 200,000 can come back. On a Mac at its usual setting, 750 drawn pixels are squeezed into 653 real ones, and the cells run into each other. 653 cells in place of 750 didn't mend that (`results/usual.txt`). The code with 375 cells stays the one that works on every screen tried (E46).
- **Caution.** Simulated. One try each. The picture file is 750 pixels wide, shown 375 page pixels wide. The trials on the usual Mac and with the main camera show that this code needs the close-up camera and the right screen.
- **Files.** `still/finer/README.md`, `results/room.txt`, `results/first.jsonl`, `results/usual.txt`.

### E46. 100,128 bytes from hand-held close-ups, counted (simulated; the light and the tilt computed)

- **Why.** E44 read seven close-ups, all held the same way, and failed when the phone was tipped or the photo was noisy.
- **Method.** `still/nearer/`. First, what those failures were. Then how much light there really is: noise worked out from the screen's brightness, the time the photo is open and the size of a photosite, and the smear from a hand that moves 2 to 8 mm a second (published figures for tremor). Then a count with settings fixed beforehand. The code has 375 × 375 cells and 100,128 bytes. One ordinary photo each, the "careful" lens, 4 to 6 cm away, tipped by up to 10 degrees, turned by up to 5, up to 5 cells off the middle, a screen of 300 to 500 nits, 1/40 of a second. All of it drawn at random for every photo.
- **Result.**

  | Screen | Read |
  |---|---|
  | A Mac at its usual setting | 5 of 5 |
  | A Mac at its exact setting | 3 of 3 |
  | Tablet | 3 of 3 |
  | Another phone's screen | 3 of 3 |

  Also read, one try each: 117,070 bytes on the exact Mac, and 100,128 on the usual Mac tipped by 15 degrees.
- **The tilt failure was not the reader's.** A corner of the code was outside the photo, because the phone was too near. From 47 mm, only 46% of the ways to hold a phone tipped by 10 degrees keep the whole code in view; from 52 mm, all of them (computed, `tips.txt`). The reader now says which side is cut off.
- **Light is what is short.** At 1/120 of a second a usual Mac gave back 100,128 bytes in 1 of 2 tries and 101,586 in 0 of 1. At 1/40 it was 5 of 5. The smear costs less than the light brings. So an app should hold the photo open for longer at a low ISO, and the screen should be bright.
- **Caution.** Simulated. The lens, the noise and the phone's own processing are models. How an iPhone's ultra-wide camera behaves 5 cm from a screen has not been measured by anyone found.
- **Files.** `still/nearer/`: `count.txt`, `count.jsonl`, `extra.txt`, `try-sturdy.txt`, `notes-count.txt`, `tips.txt`, `light.txt`, `budget.txt`, `stripes.txt`, `front.py` (the first part of the reader), `sources2.txt`.

### E47. The same close-ups with troubles the pretend camera left out (simulated)

- **Why.** E46 was read by a camera model that its own reader had grown up with. A real photo of a real screen has more wrong with it.
- **Method.** `still/rough/`. The camera of E46 with these added: a screen that goes dark for a moment many times a second, so that the photo has bands; 300 specks of dust; finger marks that spread a tenth or more of the light; a phone that evens out bright and dark parts by itself; a panel with 64 steps of each colour; a softer lens; and a time open of 1/120 of a second, which a phone may choose by itself. The reader is the one of E46, unchanged. Fresh bytes each time, 100,128 of them, the phone tipped by up to 8 degrees, one ordinary photo unless it says three.
- **Result.** One try each, 15 of 16 read:

  | Trouble | Screen | Read |
  |---|---|---|
  | Bands of 2.8% | A Mac at its usual setting | yes |
  | Bands of 2.0% and of 4.5% | Phone | yes, both |
  | A flicker that fits the time open exactly, so no bands | Phone | yes |
  | Dust and finger marks | Usual Mac | yes |
  | The phone evens out the light | Usual Mac | yes |
  | A panel with 64 steps | Tablet | yes |
  | Dust, finger marks, evened light and 64 steps at once | Usual Mac | yes |
  | Blur 1.6 in the middle, 2.6 at 35 degrees out | Usual Mac | yes |
  | Blur 2.0 and 3.0 | Exact Mac | yes |
  | Blur 2.5 and 3.5 | Exact Mac | **no** |
  | 1/120 of a second | Tablet, phone, exact Mac | yes, all three |
  | 1/120 of a second, three photos | Usual Mac | yes, 2 of 2 |

  The finer cells of E45 (100,192 bytes) also came back at a blur of 2.0 and 3.0 on the exact Mac.
- **What it means.** From up close there is room for things to be worse than the model says. The lens may be about twice as soft as in the real close-ups that were measured (E44) before the exact Mac fails. The usual Mac needs either a longer time open or three photos.
- **Caution.** One try each, simulated. The flicker is a guess at how screens behave. Something nobody thought of is still the likeliest thing to go wrong.
- **Files.** `still/rough/README.md`, `rough.py`, `results/one.jsonl`.

### E48. The test page itself, drawn by a browser and photographed (simulated)

- **Why.** All trials so far drew the code themselves. The owner will photograph a page in a browser, with its white, its caption and the edge of the screen round it.
- **Method.** `still/rough/shots.js` opens `still/show.html` in Chromium as a tablet, a laptop and a phone, presses the blue button and keeps what the screen shows. `page.py` takes a close-up of that with the camera of E46, by hand, at 1/50 of a second. The reader gets the photo and nothing else.
- **Result.** 100,128 bytes, 4 of 4: a tablet, a phone, a laptop at its exact setting and one at its usual setting. All that were made are listed.
- **Caution.** Simulated. Chromium, not Safari. The camera is the same pretend one.
- **Files.** `still/rough/results/page.txt`.

### E49. One reader for near and far photos, and what the main camera gives from 20 cm (simulated; the count goes on)

- **Why.** E43 left 100,000 bytes on the edge for the main camera at 20 cm. There were by now several readers, each good at something else.
- **Method.** First `still/joined/`: it goes back to every single camera pixel, says how that pixel mixes the cells round it, and judges each cell from all pixels at once, with the chained code of E41. Its code is k100, 100,146 bytes with 4, 16 and 4 levels. Then `still/final/`: the same, with a model of the Mac that shrinks its picture (`still/mac/`) and with the part of E46 that finds the picture and evens out the light. So one reader takes near and far photos, raw or not, one or several.
- **Result, close-ups.** 100,146 bytes, held at random as in E46, one ordinary photo: 4 of 4, one on each kind of screen.
- **Result, main camera at 20 cm.** Every trial so far, read of tried:

  | Screen | Camera | One photo | Three photos |
  |---|---|---|---|
  | Exact Mac | likely, typical, careful | 1 of 1, 1 of 2, 2 of 2 | |
  | Tablet | likely, typical, careful raw | 1 of 1, 0 of 2, 0 of 1 | typical 1 of 2, careful raw 1 of 1 |
  | A Mac's usual setting | typical; careful raw | | 0 of 1; 2 of 2 |
  | The same from 15 cm | typical | 2 of 2 | |
  | Phone | likely raw; typical | 1 of 1 | 0 of 1 |

- **What it means.** The better reader does not rescue the main camera. From 20 cm, 100,000 bytes stays on the edge. Getting closer does it. One typical photo of a Mac at its usual setting from 20 cm can hold 87,000 to 89,000 bytes at most with this reader (worked out from what its guesses carried).
- **Also learnt.** Looking through the Mac's real screen pixels in place of cells raised what one look carries from 0.64 to 0.78 of the bits on the same photo. Which rule the Mac blends by can be told from the known cells, and not from what is left over of the photo.
- **Caution.** Few trials in each box. The settings of the pretend cameras are those of E43 and E46. The trials of `joined/` and `final/` are added up in the table; the two readers are not the same.
- **Files.** `still/final/README.md`, `results/table.md` (goes on growing), `results/fresh.jsonl`, `results/tries.txt`; `still/joined/results/counts.jsonl`; `still/mac/results/`.

### E50. How long an iPhone holds a close-up open when it chooses by itself (measured on photos others have published)

- **Why.** E46 counted at 1/40 of a second. A test with the phone's own Camera app gets whatever time the phone picks.
- **Method.** `still/rough/exposure.py`. The time and the ISO that 160 published close-ups carry in their files (ultra-wide camera; iPhone 13, 15, 16 and 17 Pro models), sorted by how bright the scene was. A bright screen with a still code on it is at about 9 to 10 on that scale (computed).
- **Result.** At 8 to 10 the phones chose 1/120 of a second in the middle, from 1/60 to 1/246, at ISO 64 to 200. None of the photos at that brightness was open longer than 1/60.
- **What it means.** The Camera app will take these photos at about 1/120, with roughly three times less light than E46 had. At that time a tablet, a phone and an exact Mac read from one photo and a Mac at its usual setting from three (E47). So the page asks for three photos. An app of our own could set 1/40 itself.
- **Files.** `still/rough/results/exposure.txt`. The count at 1/120 is E53.

### E51. The close-up again, with a second pretend camera written from scratch (simulated)

- **Why.** E46 to E48 all used one pretend camera, made by the same hands as the reader. The two could share a mistake.
- **Method.** Another agent wrote a camera from physics and public facts, without opening the first camera or the reader (`still/other-camera/camera.py`). It differs in the screen's own colours, the shape of the blur, the bend of the lens, the shutter that runs down the photo, the way colours are filled in, the noise reduction, the lifting of dark parts and the sharpening. Then `nearer/read.py`, unchanged, on fresh random bytes (p100, 100,128 bytes).
- **Result.** 8 of 8 photos within the range of E46 came back byte for byte: 3 of 3 of a tablet and 5 of 5 of a laptop at its usual setting. All 16 trials are kept, 13 were read. One thing changed at a time, one photo each:

  | Changed | Read? |
  |---|---|
  | Open 1/120 of a second; a hand moving 11 mm a second; strong noise reduction; a quarter turn | yes, all four, on the laptop |
  | Lens blur 1.35 in the middle and 3.3 at 45 degrees, laptop | yes, just (0.696 of the bits carried, 0.67 needed) |
  | Lens blur 1.55 and 3.8, laptop | **no** |
  | Lens blur 1.8 and 4.4, tablet | **no** |
  | Exposed so high that 0.1% of the sensor's pixels were full, laptop | yes |
  | Exposed so high that 2.2% were full, all in the bright middle, laptop | **no** |

- **No leak.** `strace` on one trial: the reader opened the photo, its own code and system files, and no network.
- **What it means.** The result does not hang on one pretend camera. It has three conditions: a lens about as sharp as in the measured close-ups (E44), a middle that is not blown out, and care with a laptop at its usual setting, where only 0.74 to 0.79 of the bits were carried against 0.80 to 0.83 on a tablet.
- **Caution.** The quarter turn is one of the 8. The agent looked into the reader's code before the last few trials, and chose three of the harder settings after that. No phone's (OLED) screen and no exact laptop. One photo a line is not a rate.
- **Files.** `still/other-camera/README.md`, `results.jsonl`.

### E52. The one reader, mended and counted once through part of the list (simulated)

- **Why.** E49 was written while the count ran. Holding the phone at random then showed two faults.
- **The faults.** The tone curve could run away under even light, which spoilt 2 of 3 fresh photos of an exact Mac. The frame of a phone's screen was missed from 20 cm in 3 of 5 ways of holding it. Both are mended (`still/final/results/one-front.txt`). The eight ordinary-photo trials from before the mend are set aside in `counts-before-mend.jsonl` (four close-ups read, four from 20 cm not); the raw ones, which the mend does not touch, stay in the count.
- **Result.** k100, 100,146 bytes, one trial in each of 12 boxes; 24 boxes are still empty.

  | Photos | Read |
  |---|---|
  | Close-up, one ordinary photo, four kinds of screen | 4 of 4 |
  | 20 cm, exact Mac, one ordinary photo (typical, careful) | 2 of 2 |
  | 20 cm, tablet, three photos (typical; careful raw) | 2 of 2 |
  | 20 cm, a Mac's usual setting, three raw photos (typical, careful) | 2 of 2 |
  | 20 cm, a phone's screen, three photos (typical; careful raw) | **0 of 2** |

- **What it means.** From 20 cm it works more often than E49 said, with little to spare: the careful photo of an exact Mac took 60 rounds. A phone's screen is out of reach from there, because its cells are too small in the photo.
- **Files.** `still/final/results/table.md`, `counts.jsonl`.

### E53. The close-up at the time an iPhone picks by itself, counted (simulated)

- **Why.** E50: the Camera app will hold these photos open for about 1/120 of a second, not the 1/40 of E46.
- **Method.** The camera and reader of E46, p100, at 1/120, held at random.
- **Result.** One photo: tablet 3 of 3, phone 3 of 3, exact Mac 3 of 3, a Mac's usual setting 1 of 2. Three photos of a Mac at its usual setting: 3 of 3.
- **What it means.** With the ordinary Camera app one photo is enough for a tablet, a phone or an exact Mac. A Mac at its usual setting needs three.
- **Files.** `still/rough/quick2.jobs`, `results/short.jsonl`.

### E54. Too bright, too dark, and three photos of unlike brightness (simulated)

- **Why.** E51 found that a blown-out middle can lose the code. From 5 cm that is a likely mistake for a phone, because the corners of the code are about ten times darker than its middle.
- **Method.** The second pretend camera of E51, a laptop at its usual setting, all else at the middle of the careful range. "Brightness" is where white straight ahead lands: 1 is the top of the scale, and 0.86 is what E51 used. One trial each, all listed.

  | What | Carried | Read? |
  |---|---|---|
  | One photo at 0.3 | 0.745 | yes |
  | One photo at 0.5 | 0.753 | yes |
  | One photo at 0.86 (E51) | 0.754 | yes |
  | One photo at 1.35 (E51) and at 1.8 | 0.751, 0.725 | yes, both |
  | One photo at 2.5, 14 rounds (E51) and 38 rounds | | **no**, neither |
  | Three photos at 2.5, 1.2 and 0.5, each at 1/120 of a second | 0.793 | yes |
  | Three photos at 2.5, each at 1/120 of a second | 0.732 | yes |

- **What it means.** Too dark costs next to nothing, down to a third of the usual brightness. Too bright costs a lot. Three photos make up for it, and best if they are not alike. The test page now asks for one photo as the phone sets it and two darker ones.
- **More rounds do not help.** The reader was allowed 60 rounds in place of 14. It stopped by itself after 38 on the blown-out photo with 1% of the bits unsure, and after 45 on the soft one of E51 (1.55 and 3.8) with 4%.
- **Two ideas that failed.** (1) Trusting a cell by how bright the file is there, learnt from the photo: the known cells carried 0.654 where they carried 0.653 before (one photo). The bits are not wrong and sure of themselves, they are gone: in the middle of the blown-out photo green carried 0.19 of its bits, red and blue about 0.55. (2) More levels in the middle, where the photo is clean, and fewer at the corners: 0.8% more in total for a soft photo (102,662 bytes against 101,799; computed). It is not worth a new code.
- **Caution.** One trial a line. In this camera a darker photo has as much light as a bright one and only a lower gain. A phone does that by lowering its ISO, as long as the ISO is above its lowest.
- **Files.** `still/other-camera/results.jsonl` (from line 17), `longer.py`, `several.py`, `rings.py`.

### E55. Two checks of E44, E46, E49 and E52 by others (simulated, computed, and sources looked up again)

- **Why.** Those who made the close-up camera and the readers also counted their successes. Two agents who had made neither tried to refute them.
- **The close-up camera** (`still/nearer/verify/`). Most of its facts hold: the focus, the size of a cell, the noise worked out again from scratch, how screens darken aslant. It is kinder than a real phone in what the phone does to a photo and in how well it is held:
  - "Careful" in `nearer/` is only the blur. The main camera's "careful" (E43) also has noise reduction and softer red and blue. With those, the first guesses for a Mac at its usual setting fell from 0.74 and 0.73 to 0.61 and 0.59. Both photos were still read, in 8 and 11 rounds in place of 3 and 4.
  - Everything at once (noise reduction, softer red and blue, scattered light, a second tone curve, a leftover bend of 4 pixels): an exact Mac, a phone and a tablet were read, 3 of 3. **A Mac at its usual setting was not, 0 of 2** (one from 54 mm, one from 65 mm).
  - A leftover bend of 12 pixels, in and out again from the middle to the corner, was not read. The same photo without it was. The cause is not known.
  - The 14 photos of E46 were held within 2 mm of the best distance and 1 mm of the middle. A phone aimed loosely, up to 5 mm off and tipped up to 15 degrees, keeps the whole code in view in 82% of cases from 53 mm and in all of them from 60 mm (computed).
  - An upright phone 5 cm from a laptop's screen gets in the way of the keyboard (computed). Hold it sideways, or show the code high up.
  - It is harder than a real phone in two ways: red and blue are shifted apart by 0.7 pixels, where real close-ups show 0.05 to 0.3 (measured), and black is lighter than on a real screen.
- **The one reader** (`still/final/verify/`). 5 of 5 fresh close-ups were read, among them a file of 0.97 MB, a JPEG, one side softer, Macs that shrink by another amount or blend in a way the reader does not know, and a photo by the camera of E51. From 20 cm an exact Mac was read 2 of 2 and a tablet with three photos 1 of 1. **Three raw photos of a Mac at its usual setting from 20 cm were not read, 0 of 2**, when the Mac had wider colours than the page and shrank it by another amount than in E52. So that result of E52 does not carry over.
- **Refuted.** That the known cells always tell which way a Mac shrinks the page. They did for the ways on the reader's list. For others they chose the mirror image, 3 of 3. Close up that did no harm.
- **Overlooked by all until now.** Every recent Mac, iPhone and iPad has wider colours (Display P3) than an ordinary page, and mixes the page's red, green and blue a little before showing them. A page can draw in the screen's own colours instead. That is tried next.
- **No leak.** The reader saw nothing but the photos, in nine traced runs.
- **Files.** `still/nearer/verify/harsh.txt`, `geometry.txt`, `sources-checked.txt`; `still/final/verify/results.txt`.

### E56. A tool that says what went wrong with a photo, first version (simulated)

- **Why.** The first real photos will be few. If one can't be read, it has to say why. The page's bytes are known, so the true colour of every cell is known, and with that a photo can be measured even when it can't be read.
- **What it does.** `still/explain/explain.py` finds the code, then works out in 25 places which blur, mix of colours and grain turn the true cells into the photo. It takes about a minute. It says in words how soft, smeared, grainy and blown out the photo is, how many bits it carried, and what to change. It never claims that a photo can be read, unless the reader itself read it.
- **It measures well.** On its maker's 16 pretend photos and a checker's 11, distance, tilt, turn and place came out within a quarter of the true values. The lens's softness was mostly within 16%; it was up to 51% off in the middle on the camera of E51.
- **Its verdict misleads.** The checker wrote down the fault of 13 photos before running it: 6 right, 3 half right, 4 wrong. With a lamp mirrored in the screen, or a finger over a corner, it said that nothing was wrong, and the reader could read neither. A photo that a chat app had made smaller was told to go nearer. A code with other bytes than the page's was "not found".
- **Why it misleads.** It never asks whether the reader itself can find the code, and it does not say when something is left unexplained. Its limits were set on the photos it was then tried on.
- **Position.** An invented position in the details of a .jpg, .heic, .png and .dng file, and in the notes of a .jpg and .heic, was noticed each time and never printed. A file that can't be opened stops the tool before it can warn.
- **Next.** The verdict is being mended and will be tried again on new photos. This version's results stay as they are.
- **Files.** `still/explain/results.txt`, `still/explain/check/results.txt`.

### E57. Why a leftover lens bend stops the close-up reader, and the mend (simulated and computed)

- **Why.** A phone straightens its wide-angle photos, perhaps not perfectly. With a bend of 12 camera pixels left in, in and out again from the middle to the corner, `still/nearer/read.py` failed (E55).
- **The cause is the reader's map of where the cells are.** After the known cells had done their part the map was still 0.25 cells off, and 1.96 at worst. A surface of order 4, the highest used at that point, can't bend further: the best one misses by 0.24, and one of order 6 by only 0.016 (computed). The first guesses are then made in the wrong places. The later steps learn from those guesses, and a guess made in the wrong place agrees with the wrong place. So the map stays 0.14 off, against 0.03 without a bend.
- **The mend.** `still/crooked/read.py` finishes the map with the known cells alone, before anything is guessed: it searches for them patch by patch, follows them with surfaces up to order 8, and lays what is left over on a net. Most of the gain comes from one line: orders up to 6 instead of 4 before the first guess. That alone read bends of 12 and 20 pixels, but not a dent.
- **By its maker:** 16 of 16 pretend photos, with bends up to 40 pixels (1.6%), a dent, and the camera of E51. The old reader read 5 of the 14 it was given.
- **By a checker, with ten new photos and bends of other shapes:** 7 read, against 4 by the old reader. None was read by the old one alone. Three were read only by the new one: a photo with one half bent, rows that slid, and a weak ripple. Neither read a strong ripple of two waves, nor two photos that were very dark, one of them soft as well.
- **Photos without a bend** did the same as before: 6 photos, the bits carried within 0.008.
- **Corrected.** The mend's own guard against following noise was said to ask known cells that had no part in the fit. They had helped to move the map, and the guard never once said no. Asked fairly, the cells vote against the highest orders on photos without a bend. The harm is 0.002 and 0.007 cells.
- **Caution.** One photo a line, no rate. What bend an iPhone leaves is not known, in size or in shape.
- **What it changes.** `still/crooked/read.py` is now the one to use for a close-up.
- **Files.** `still/crooked/results.txt`, `still/crooked/check/results.txt`.

### E58. The tool that says what went wrong with a photo, second version (simulated)

- **Why.** The first version measured well and advised badly (E56).
- **What changed.** `still/explain/explain.py` now runs the reader's own finder first, names what lies in front of the code and where (a lamp, a finger, grease), tells a file made smaller by an app from a photo taken too far away, and says "something I can't name" when it can't. It never says that nothing needs changing once the reader has failed.
- **By its maker,** on 15 new photos: the true fault was named in all, two of them with something else amiss.
- **By a second checker,** on 17 photos with faults written down first. Of the ten that the reader could not read, seven got the right cause. One was called fine: a bend of 15 pixels, which the tool had measured and not used. Two would have wasted the next photo: a window mirrored over half the code, and a file saved again at low quality. There was no false alarm on six good or slightly spoilt photos.
- **Afterwards** those three causes were added, and the same photos now get the right answer. The limits were set after seeing them, so this proves little about the next kind of fault.
- **Caution.** Pretend light is smoother than real light. On a real screen the tool may see things that aren't there.
- **Files.** `still/explain/results-2.txt`, `still/explain/check-2/results.txt`.

### E59. Everything at once: more photos, raw photos, wider colours (simulated)

- **Why.** With every flaw in one photo, a Mac at its usual setting was not read, 0 of 2 (E55). Could that be mended by how the photo is taken?
- **Method.** `still/worst/trial.py`, 100,128 bytes (p100) from 5 cm. "Everything" is noise reduction, softer red and blue, a second tone curve, scattered light and a leftover bend of 4 pixels, all on top of a careful lens, a phone held at random and a moving hand. The same number means the same code, hold, light and noise. "First" is `still/nearer/read.py`, "mended" is `still/crooked/read.py` (E57).

  | Screen | Photo open for | Photos read together | First | Mended |
  |---|---|---|---|---|
  | A Mac at its usual setting | 1/40 s | one | 0 of 2 (E55) | 0 of 1 |
  | | | three | 3 of 3 | |
  | | | one, raw | | 1 of 1 |
  | | 1/120 s, what an iPhone picks (E50) | three | 0 of 2 | 4 of 5 |
  | | | six | | 2 of 2 |
  | | | one, raw | | 0 of 1 |
  | | | three, raw | | 1 of 1 |
  | A phone | 1/120 s | three | 1 of 1 | 2 of 2 |
  | A tablet | 1/120 s | three | 1 of 1 | 1 of 1 |
  | A Mac at its exact setting | 1/120 s | three | | 1 of 1 |

- **What it means.** More photos make up for the flaws. The one hold that three photos did not get through (number 111) came through with six, and with three raw ones. An app could take six at a press, and can ask an iPhone for raw photos.
- **The other code.** k100 (100,146 bytes, `still/final/read.py`) did no better there: not read from one photo, read from three after 34 rounds, where p100 took 3.
- **Wider colours do no harm.** E55 wondered whether the page should draw in the screen's own colours, because a screen with wider ones mixes the page's red, green and blue. One photo with that mixing carried 0.754 of its bits and one without 0.742, and with everything at once and three photos both were read. The page stays as it is.
- **Caution.** Few trials a line, each with one hold. The trials with six and with raw photos were made for the holds that had failed. Raw here means no processing at all, and the numbers straight from the sensor. One run was stopped because the computer had run out of memory. It is in `three.jsonl` as not read (number 113), and is not counted; it was run again.
- **Files.** `still/worst/results/`: `one`, `two`, `three`, `four`, `five` and `six.jsonl`, in the order they were run.

### E60. One reader for both codes, near and far (simulated)

- **Why.** The mended reader for close-ups (E57) could not read the other code, k100. The reader for both codes (E52) could not read a photo with a bend. A person with a photo should not have to choose.
- **What changed.** `still/reader/read.py` is the reader of E52 with the map of cell places from E57, made again in four ways:
  - The known cells that judge a new map no longer help to make it. In E57 they did, and never said no. Now they turned down every step finer than was needed on the photos without a bend.
  - What the patches find may go straight on to a net of 15 × 15 points, which can have any shape. With a strong ripple the map was then off by 0.07 cells, where it was off by 0.58 at the end of E57.
  - k100 has as many known cells as p100, one in 32. "One in sixteen", written in two places after E57, was wrong and is put right.
  - A read of one photo takes about 1.25 GB of memory in place of 2 to 3.
- **Result, by its maker.** 12 of 12 codes were read, one try each. Four of them could not be read before: k100 with a bend, the strong ripple of E57 and a fresh one, and number 111 of E59 (a Mac at its usual setting, everything at once, three photos).
- **What it costs.** One photo of p100 takes 45 to 70 seconds longer, about three to four minutes in all on one core.
- **Still weak.** k100 from 20 cm on a tablet only just comes through: 0.750 of the bits carried, 25 rounds.
- **Caution.** One try a line is no rate. Three of the photos were used to work out the map and two were picked for being hard. An agent who did not make it is trying to break it; that will be an entry of its own.
- **Files.** `still/reader/README.md`, `still/reader/results.txt`.

### E61. A count that was written down first: 18 close-ups at the time an iPhone picks (simulated)

- **Why.** Each kind of photo had been tried once or a few times, and hard ones were often tried again because they had failed. That gives no rate.
- **Method.** The reader of E60, p100 (100,128 bytes), 5 cm, 1/120 of a second. The list was written before anything was run (`still/worst/count-a.jobs`, `count-b.jobs`), with holds never used before. Nothing was left out and nothing run again.

  | Screen | Flaws in the photo | Photos read together | Read |
  |---|---|---|---|
  | A Mac at its usual setting | everything at once (E59) | three | 6 of 6 |
  | A Mac at its usual setting | a careful lens and a hand, nothing else | one | 4 of 4 |
  | A phone | everything at once | one | 4 of 4 |
  | A tablet | everything at once, and a lens and a screen that get darker towards the edge | one | **0 of 4** |

- **What it means.** Three photos of a Mac at its usual setting are now enough with every flaw in them. The first reader got none of two (E59), the mended one four of five.
- **The tablet.** It had one flaw more than the others, the darker edge that a checker had measured out for most iPads (E55). It carried 0.59 to 0.65 of the bits and needs 0.668. Whether that flaw is the cause, and whether three photos mend it, is being tried with lists written down beforehand (`count-c.jobs`, `count-d.jobs`, `count-e.jobs`).
- **Caution.** Four and six tries say little about a rate: with 6 of 6, the true one may be as low as 61% (at 95% confidence, computed).
- **Files.** `still/worst/results/count-a.jsonl`, `count-b.jsonl`.

### E62. An attack on the one reader of E60 (simulated)

- **Why.** Its maker had counted its successes. An agent who had no part in it tried to break it.
- **Method.** Eleven fresh photos, one try each, read by the new reader and by the older one for that kind of photo. Every read ran where the folder with the true bytes and the whole repository were covered up. Five trick pictures besides: a code cut off at a side and at a corner, one in a mirror, one enlarged, and a page with no code.
- **Result.** The new reader read 9 of 11, the older ones 7 of the same 11. Nothing that an older one read was lost. Two came through that had not: a picture with a tear in it, and k100 with rows that slid. No wrong bytes, and no way was found in which it could see the truth.
- **Where it is worse.** On close-ups of screens that show the page pixel for pixel (a tablet, a phone, a Mac at its exact setting) it carried fewer bits than the reader of E57, 3 photos of 3: 0.764 for 0.827, 0.577 for 0.632, 0.573 for 0.617. The first was read by both, the others by neither.
- **Part of the cause.** It works out from the known cells how far to trust its own guesses, with one number for the whole picture. In the corners the guesses are worse, and it does not know that. With one number for each of eight rings, one of the two unread photos was read. That change was made after looking at that photo. About half of the gap or more is not explained.
- **Refuted.** Two sentences of `still/reader/README.md`. The judging cells do have a say in the map underneath when the net is judged, so it nearly always hears no; the harm measured was 0.003 cells. And the net after the first guess was kept once here, and helped.
- **What it means.** It replaces the reader of E52. For a p100 close-up that is not read, ask the reader of E57 (`still/crooked/`) as well. The trust by place is being built in and counted next.
- **Files.** `still/reader/check/results.txt`.

### E63. Why the tablet of E61 failed, and what mends it (simulated)

- **Why.** In E61 a tablet with everything at once and a darker edge was not read from one photo, 0 of 4.
- **Method.** Three more lists, each written down before it was run (`still/worst/count-c.jobs`, `count-d.jobs`, `count-e.jobs`). The reader of E60, p100, 5 cm, 1/120 of a second. "Darker edge" is `fall=4 lcdscale=1.2`: a lens that loses light as a plain one does, and a screen that darkens aslant as most iPads do.

  | Screen | Flaws in the photo | Photos read together | Read |
  |---|---|---|---|
  | Tablet, the four holds of E61 | everything at once and the darker edge | one (E61) | 0 of 4 |
  | | everything at once, no darker edge | one | 4 of 4 |
  | | everything at once and the darker edge | three | 4 of 4 |
  | Tablet, new holds | only the darker edge | one | 4 of 4 |
  | | everything at once and the darker edge | two | 2 of 2 |
  | A Mac at its usual setting, new holds | everything at once | two | 2 of 2 |
  | A Mac at its usual setting, four holds of E61 | everything at once and the darker edge | three | 4 of 4 |

- **What it means.** Neither the darker edge nor the other flaws stop the reader alone. Together they do, from one photo. Two or three photos were enough every time, on every screen that was tried. The page asks for six.
- **Added up.** In the lists of E61 and E63, two or three photos read together came back 18 of 18, with every flaw in them. One photo came back 16 of 20.
- **Caution.** Twelve of these 20 reads used holds of E61 again, on purpose. The 18 of 18 are 14 holds, four of them read twice, with and without the darker edge. All photos are by one pretend camera.
- **Files.** `still/worst/results/count-c.jsonl`, `count-d.jsonl`, `count-e.jsonl`.

### E64. An ordinary desk monitor and the ordinary 1× camera (simulated; the screens' and phones' facts published by others)

- **Why.** The close-up of E46 needs a phone whose 0.5× camera can focus, held 5 cm from the screen. It has to be that near because a laptop's pixels are small, 0.2 mm. A desk monitor's are bigger: 0.275 mm at 24 inches and 1080p, 0.311 mm at 27 (computed). The ordinary 1× camera, which every iPhone has, then sees each cell with 3.6 to 6 of its own pixels from the nearest it can focus, 15 to 20 cm. The corners of the code are 20 to 26 degrees off its axis and not 45.
- **Method.** `still/desk/`. First the facts, from the web (`sources.txt`, each with its source and how far to trust it): how near each iPhone's 1× camera focuses, which screens people have, and sixteen things that monitors and TVs do wrong, each with a likely and a bad size. Many of those sizes are guesses and say so. Then those flaws were put into the pretend screen (`flaws.py`). The camera is that of E44 with another lens and sensor. The code is p100, 100,128 bytes, one photo, read by the reader of E60 unchanged. The list of 60 photos was written before any was taken (`count.jobs`).
- **Result.** "All" is every flaw of the camera together (E59). "Cheap" is every likely flaw of a cheap monitor together.

  | Screen | Flaws | Read |
  |---|---|---|
  | 24 and 27 inches, 1080p | a careful lens only | 8 of 8 |
  | | all and cheap, four kinds of phone | 21 of 21 |
  | | all, and every monitor flaw at its bad size | **0 of 6** (a light that flickers) |
  | 27 inches, 1440p | all and cheap | 2 of 2 from 15 cm, **0 of 2** from 20 cm |
  | 27 inches, 4K at 200% | all and cheap | 2 of 2 |
  | A laptop at 125%, a 4K monitor at 150%, drawn 375 page pixels wide | all and cheap | **0 of 6** |
  | 43-inch TV, 4K | all, as out of the shop or set up for a computer | 5 of 5 |
  | 43-inch TV, 1080p | the same | **0 of 5** |
  | 43-inch 4K TV that enlarges a 1080p picture itself | all | 1 of 1 if it repeats pixels, **0 of 2** if it blends them |

- **How much is to spare.** The known cells say how much of the code a photo carries at the first look; 0.668 is needed. From 15 cm (an iPhone 13): 0.83 to 0.87 with all the flaws, read at once in about a minute. From 20 cm (14 Pro, 15 Pro) at 27 inches: 0.72 to 0.78. From 20 cm at 24 inches: 0.58 to 0.64, read after three to six slow rounds. The close-up from 5 cm, made again for comparison: 0.51 to 0.62 at first.
- **What breaks it first** (one hold, one try each, 20 cm at 24 inches): a lens softer than 1.35 camera pixels (1.2 is "careful"), a backlight that flickers 200 times a second and is dark for 70% of the time, sparkle of the matt surface from 7%, a TV that draws edges too strong or sends colour at half, and fewer than about 3.5 camera pixels to a cell. Colours that change aslant, uneven light, a panel with 64 steps that flips, a dim screen and blue stripes first did not.
- **Two mends, made afterwards** with failed photos at hand, so they prove less (`still/desk/mended/read.py`): a rule of its own for each kind of pixel where a TV makes every second one brighter, and bands of a flickering light measured on the white page and evened out. A 1080p TV set up for a computer went from 0 of 3 to 5 of 5 with two fresh photos. Flicker alone was read 4 of 4. Every bad flaw together 2 of 6.
- **One catch.** The 13 Pro, 14 Pro, 15 Pro, 16 and 17 change to the 0.5× camera by themselves at 14 to 18 cm (published by others). That is just the distance wanted. Macro Control has to be switched off, or the phone held a little farther away.
- **Caution.** One to four tries a line, so no rates. The nearest focus of the 15, 16, 17 and Air is a guess (15 cm). The pretend screen and its flaws were made by the same hands as the count.
- **Files.** `still/desk/README.md`, `results.txt`, `sources.txt`, `sizes.txt`.

### E65. An attack on E64 (simulated; the page measured in a browser)

- **Why.** E64 was made and counted by the same hands.
- **Method.** `still/desk/check/`. The second pretend camera of E51, whose writer had seen none of the first, was given a 1× lens and a monitor of its own with flaws E64 did not have. Lists written down first. The geometry and the light were worked out again. The reader was watched for anything it opens.
- **Result.** Not refuted. 40 of 40 photos of the first list were read: the other camera on monitors 15 of 15 and on a 4K TV 1 of 1, the first camera with fresh holds 6 of 6, one thing worse than usual at a time 15 of 15, mild flicker with the mended reader 3 of 3. The geometry agrees within 1% and the light within 7%. The reader opened the photo and its own code and nothing else.
- **What it found wrong or missing in E64.**
  - Windows at 125% or 150%: the page of this project does not draw the code 375 page pixels wide there. It keeps every cell on whole real pixels (measured in Chromium: 99.3 to 100% of the pixels right at every scale). As the page draws it, a 27-inch 4K monitor at 150% was read 2 of 2, and a 15.6-inch laptop at 125% not, 0 of 3: its cells are 0.18 mm.
  - A soft lens. From 20 cm at 24 inches a blur of 1.5 camera pixels was read 3 of 3 by the other camera and not by the first; 1.7 by neither. E38 measured that about one real photo of a screen in six is softer than 1.5. So some photos will fail there for the lens alone. Three photos together were read at 1.7 (one try).
  - The 15, 16, 17 and Air save photos of 24 megapixels, and E64 made 12 for all. In a rough try 24 helped: a hold not read at 12 was read at 24.
  - The pretend lens focused exactly and on a flat plane. With the focus 1 cm off, and on a bowl, the code was still read, 6 of 6.
  - "4.3 camera pixels to a cell or more is read at the first look" holds for the first pretend camera only.
- **What it means.** 100,000 bytes from one photo of an ordinary monitor with an ordinary iPhone camera works in simulation, with two pretend cameras, as long as a cell is whole real pixels and at least about 0.27 mm. A 27-inch 1080p monitor is the surest; a phone that focuses from 15 cm does with 24 inches. Take three photos.
- **Not known.** What a real iPhone does to such a pattern, as before. Nothing real was photographed.
- **Files.** `still/desk/check/README.md`, `results.txt`, `page.txt`, `geometry.txt`.

### E66. The one reader learns how far to trust its guesses place by place (simulated)

- **Why.** E62 found that the one reader of E60 carries fewer bits than the older reader on screens that show the page pixel for pixel, and that it judged one of its own steps unfairly. E61 and E63 found one kind of photo it does not read alone: a tablet with every flaw and darker edges.
- **Method.** `still/trust/`. First the reasons were looked for, one change at a time on kept photos (`lab/`). Then a list of 14 hard photos was written down before any was made (`count.jobs`), and both readers got the same files.
- **The reasons.** Three, and none was the map of where the cells lie. Seen from 5 cm the corners are darker, the phone brightens them and their noise with them, and the reader had one noise curve and one trust number for the whole picture. Its weights were learnt from too few pixels. And weights learnt from guesses come out a little wrong, which the older reader put right with the known cells and this one did not.
- **Result.** The share of the code's bits carried when the error-correcting code is first asked rose on every kept close-up: 0.573 to 0.632, 0.764 to 0.822, 0.577 to 0.670, 0.560 to 0.664. On the list of 14: the reader as it was read 5, the new one 11. No wrong bytes. Where both read a close-up, the new one took 2 to 4 slow rounds and the old one 10 to 75.

  | Kind of photo (all hard on purpose) | Before | Now |
  |---|---|---|
  | Tablet, every flaw, darker edges, 5 cm | 0 of 4 | 3 of 4 |
  | A Mac at its usual setting, every flaw, 5 cm | 2 of 4 | 4 of 4 |
  | A Mac at its exact setting, every flaw, darker edges, 5 cm | 0 of 1 | 1 of 1 |
  | A dim phone (60 nits), 5 cm | 0 of 1 | 0 of 1 |
  | k100 from 5 cm, one photo and three | 2 of 2 | 2 of 2 |
  | k100 from 20 cm | 1 of 1 | 1 of 1, but 111 rounds in place of 45 |
  | p100 from 20 cm, raw | 0 of 1 | 0 of 1 |

- **One change after the count.** From 20 cm the new steps did a little harm, so an ordinary photo with fewer than 5.2 camera pixels to a cell is judged as before. A second list of four fresh photos, written after that: 2 of 4 before, 3 of 4 now, and the photo from 20 cm back to its 45 rounds. That rule was drawn from one photo.
- **Also mended.** The step with the net is judged by cells that had no say in the map underneath. The reader says "cut off at the top" when a corner is missing (58 of 64 cuts named exactly, 43 before). It deletes an older `out.bin` before it starts, so a failed read can't leave an old answer lying there.
- **Tried and not kept.** Trust by eight rings or by 5 × 5 windows (a smooth surface of seven terms carried more), twelve times the pixels for the weights, more turns of judging. Each is in `results.txt`.
- **Caution.** The list was the maker's own, and hard on purpose, so 11 of 14 is no rate. Another's check is E67.
- **Files.** `still/trust/README.md`, `results.txt`, `results/count.jsonl`, `count2.jsonl`.

### E67. A check of the reader of E66 by others (simulated; the deleted file measured)

- **Method.** `still/trust/check/`. Four checkers, one after the other, none of whom made the reader. Six lists of fresh photos, each written down before its reads were started: 36 photos or sets, also of kinds its maker had not favoured (raw, JPEG, a bend, one side soft or dark, a lamp, the other pretend camera, 15 and 20 cm, three photos together, pairs from two distances). The reader of E60 got the same files, and the older close-up reader (`still/crooked/`, E57) the close-ups of p100. Each reader ran shut in, with a list kept of every file it opened: only the photos. 108 reads, no wrong bytes.
- **Result, one photo or several from the same distance.** 29 went to both readers. The new one read 24 and the one of E60 read 22, and nothing that the older one read was lost. Where both read, the new one asked the error-correcting code 101 times and the older one 300 times. Against the older close-up reader, on 22 close-ups of p100: 18 read for 14, nothing lost.
- **Result, one photo from near and one from 20 cm together.** Worse. Five pairs of k100: the older reader read all five, the new one two. One step counted the near photo's pixels as noisier at every look and left the far photo's alone, so the answers leaned more and more on the poorer photo. With that step left out it read all three lost pairs, in 4, 3 and 6 rounds where the older reader needed 89, 37 and 149.
- **A second fault.** `python3 read.py 1.jpg 2.tif` deleted `2.tif`: the last word was taken for the file to write if its ending was not known, and deleted first. Measured three times.
- **About E66.** Its count was run as written and its numbers are right. "5 of 14 became 11 of 14" is true of that list only: all of the gain is in its ten hard close-ups of p100. On the fresh photos the gain came again on that kind (4 of 4 for 2 of 4), and on all other kinds the two readers read the very same photos.
- **Verdict of the check.** Use it beside the reader of E60, not in place of it, until both faults are mended and the pairs are read again. That is E68.
- **Still read by nobody.** Something dark lying on the code, a lamp that washes out a part of it, k100 from 20 cm on a tablet or as a raw photo of a Mac at its usual setting, and a hard close-up held a centimetre or two further away.
- **Files.** `still/trust/check/README.md`, `results.txt`, `count.jobs` to `count6.jobs`, `results.jsonl` to `results6.jsonl`.

### E68. The two faults of the reader of E66 mended, and counted again (simulated)

- **What was changed.** `still/trust/judge.py`: when a photo from near and one from 20 cm are read together, each photo gets a noise map of its own, found from its own pixels, in place of one that reached the near photo alone. `still/trust/read.py`: it writes or deletes one file only, the last word if it ends in `.bin`.
- **Method.** Five ways to treat such pairs were tried on kept states of the pairs that were lost. Then a third list was written down (18 photos or sets) and run with no file changed until the last read was done: the three lost pairs, six fresh sets from two distances (also three photos together, and a raw one with an ordinary one), and nine that the check had read. Each reader ran shut in, as in E67.
- **Result.** 18 of 18 read, no wrong bytes. The three lost pairs were read after 4, 3 and 5 rounds with the error-correcting code; the reader of E60 had needed 89, 37 and 149. The six fresh sets were read by both readers, with 16 rounds in all for 160. The nine others came out as before, to the digit.
- **Not better than the simple mend.** Leaving that step out for such pairs does as well (0.777, 0.783 and 0.754 of the bits at the first asking, for 0.773, 0.781 and 0.751). Kept is the way under which the photos' own notes come to rest.
- **Verdict.** Nothing is known that the older readers read and this one does not, so it can take their place for close-ups and photos from 20 cm. It has not been tried on photos of a desk monitor or with the 2× button.
- **Caution.** The list and the mend come from the same hands, with the check's findings in view. One try a line.
- **Files.** `still/trust/README.md`, `results.txt` (parts 9 and 10), `count3.jobs`, `results/count3.jsonl`.

### E69. Two ideas for photos with soft colour, worked out and put away (computed)

- **Why.** The attack on the 2× button (E71) found that soft colour stops a code before anything else does. Could the reader or the code be better at it?
- **Method.** `still/shape/`. One cell by itself with noise that is small along brightness and large along the two colour differences. First: does judging red, green and blue together, all 512 mixtures at once, know more than judging each by itself and passing on what was learnt? Second: what mixture of colours would be the best possible (worked out on a grid of the whole colour cube), and how far from it are p100 and k100?
- **Result.** No to the first: 0.021 of the bits between the two at most in 16 cases, mostly under 0.005. The second: the best possible choice of colours is 0.1 to 0.5 bits a cell better than p100 and 0 to 0.3 better than k100, where 6.0 are needed. k100 is 0.1 to 0.2 better than p100 when colour is soft.
- **What it means.** Neither the code nor the way the reader judges a cell leaves much behind. What is left to gain is in the photo: nearer, raw, or more than one.
- **Caution.** No neighbours, no photo: a sum about one cell. The sums are rough to about 0.01.
- **Files.** `still/shape/README.md`, `area.txt`, `shape.txt`.

### E70. The 2× button from 20 cm, counted (simulated; the phones' facts published by others; the sharpness of chart photos measured on photos others published)

- **Why.** The close-up of E46 needs a phone whose 0.5× camera can focus near. The 15, 15 Plus, 16e, 17e and Air have none. E36 and E39 left open whether the 2× button helps. It is on the 14 Pro and on every iPhone from the 15 on, and saves the middle of the main sensor, one photosite to a pixel (published by Apple). From 20 cm a cell is then 4.3 to 5.8 camera pixels wide on small screens, twice as many as at 1× (computed).
- **Method.** `still/zoom/`. First the facts from the web (`sources.txt`), and the sharpness of ten published photos of a printed chart, measured here (`chart.txt`). Then a pretend 2× camera, that of E44 with the sensor's patches of 2 × 2 photosites of one colour, in front of the screens of E46 and E64. The code is p100, 100,128 bytes, one photo held by hand from 20 to 23 cm, read by the reader of E60 unchanged. The list of 55 lines was written before anything was run (`count.jobs`). Four more lists were each written before they were run: three photos for what one did not manage, one thing changed at a time, 24 and 48 megapixels, and softer colour.
- **Result.** "Careful" is a lens with a blur of 1.0 pixels of a 2× photo and edges between colours of 2.1 to 2.3. Every flaw of the camera is in each photo. No wrong bytes in any list.

  | Screen, all flaws, one photo | Careful lens | Soft lens (1.5) | Careful lens, colour edges of 2.7 |
  |---|---|---|---|
  | A Mac at its exact setting | 2 of 2 | 1 of 1 | not tried |
  | A Mac at its usual setting | 3 of 3, after 5 to 7 slow rounds | **0 of 1** | **0 of 1** |
  | A tablet | 3 of 3 | 1 of 1 | 1 of 1 |
  | Another phone | 2 of 3 | **0 of 1** | **0 of 1** |
  | A 15.6-inch laptop at 125% | **0 of 2** | **0 of 1** | not tried |
  | A 24-inch monitor | 2 of 2 | 1 of 1 | not tried |

  The camera of a 15, 16, 17 or Air at 2×, careful lens, from 20 cm: 3 of 4, the laptop not. With the worst lens 0 of 6, and 0 of 3 from three photos together.
- **Three photos** mended all five photos with the careful lens that had failed, and none of the three with the worst one.
- **What stops it first** (one hold, one try each): a lens blur of 2.0 on a tablet and of 2.4 on all four small screens tried; colour smoothed twice as much on a tablet; 26 cm or more on a tablet; a screen of 25 nits. A hand four times as fast, a phone tipped by up to 20 degrees and a focus missed by 1 cm did not. Red and blue carry least: on a tablet 0.57 to 0.66 and 0.48 to 0.58 of their bits, green 0.91 to 0.99.
- **24 megapixels,** which the 15, 16 and 17 series and the Air save at 1× by themselves (published), did nearly as well in two rough stand-ins: 10 of 11.
- **The real photos.** Eight published chart photos of 24 megapixels have a blur in brightness of 0.8 to 1.3 photosites (middle 0.95) and edges between colours of 1.5 to 3.3 (middle 2.6). So the careful lens is on the safe side in brightness and by this reading not in colour. The colour edges are few, 5 to 35 a photo.
- **Taken back since.** The first write-up said that the 1× camera read nothing from the same place, 0 of 5, and that no measurement of a real 2× photo exists. The first was no fair race and the second is wrong for brightness. See E71.
- **Caution.** One to three tries a line, so no rates. None of the photos measured here is a 2× photo or shows a screen. How near the 15, 16, 17 and Air focus is a guess.
- **Files.** `still/zoom/README.md`, `results.txt`, `sources.txt`, `chart.txt`, `colours.txt`.

### E71. An attack on the 2× button, and a fair race against 1× (simulated; one 2× photo of a chart measured by others)

- **Why.** E70 was made and counted by the same hands. Its claim was: one 2× photo from 20 cm gives 100,128 bytes back from most small screens, where 1× from the same place gives nothing.
- **Method.** Three pieces of work, by others who had made none of it. All lists were written down before they were run.
  - The numbers (`still/zoom/check/numbers.txt`): every table worked out again from the result files, the geometry, light, noise and focus from published sizes, the sources opened again, and the reader watched for every file it opens.
  - A second pretend 2× camera (`check/camera.py`). It fills in the colours along edges, as phones do, and so makes false colours. Before any read it was set to the middle of what published photos show ("likely": brightness 0.96, edges between colours 2.6 pixels of a 2× photo) or to their soft end ("harsh": 1.90 and 3.3). Four lists, 42 reads.
  - A fair race against 1× (`glass.jobs`, seven lines), run when the write-up was corrected.
- **Result of the second camera.** One photo of p100 with every flaw. No wrong bytes.

  | Screen | Likely | Harsh |
  |---|---|---|
  | A Mac at its exact setting | 3 of 3 | **0 of 1** |
  | A 24-inch monitor | 1 of 1 | 1 of 1 |
  | A tablet | 1 of 3 | **0 of 1** |
  | A Mac at its usual setting | **0 of 2** | **0 of 1** |
  | Another phone | **0 of 2** | **0 of 1** |

  One of the tablet's three was tried before the list and is not part of its count. Three photos together: 0 of 2. The code k100: 0 of 2. The first camera on fresh holds: 2 of 2, so its count can be repeated and the difference lies in the camera. The first camera with colour edges of 2.7 agrees: a tablet read, a Mac at its usual setting and a phone not.
- **Colour decides.** With the second camera a tablet was read up to colour edges of 2.05 and not at 2.25, a Mac at its usual setting and a phone at 1.7 and not at 2.05, a Mac at its exact setting at 2.6, the monitor even at 3.3. With a plain way of filling in the colours, which makes no false ones, the same tablet was read at 2.6. One try each.
- **The race against 1× had not been fair.** A phone has one lens for both, but the 1× camera had been given glass 2.4 times as soft. Through the same glass, on the same holds:

  | | 1×, softer glass (the count) | 1×, the same glass as 2× | The same, colour smoothed by as many pixels as at 2× | 2× (the count) |
  |---|---|---|---|---|
  | A Mac at its exact setting | 0.33, not read | 0.75, read | 0.46, not read | 0.82, read |
  | A Mac at its usual setting | 0.21, not read | 0.51, read | not tried | 0.56, read |
  | A tablet | 0.25, not read | 0.65, read | 0.35, not read | 0.74, read |
  | Another phone | not found | not found | not tried | 0.58, read |
  | A 24-inch monitor | 0.54, not read | 0.66, not read | not tried | 0.86, read |

  The numbers are the share of the bits at the first look; 0.668 is needed, and slow rounds can make up for some. So "1× reads nothing" is taken back. 2× is far ahead if the phone smooths colour by as many pixels in both photos, which is closest to the two published 12-megapixel chart photos. It is little ahead on these three screens if the phone does not.
- **Wrong in the first write-up besides.** A real 2× photo has been measured, in brightness: a 14 Pro, a sharpened raw file of a chart, by its author. It has a blur of about 0.55 in the middle and 1.1 in the softest corner (computed from his map, read off by eye), sharper than the careful lens in the middle. That speaks for the button. In colour nothing was found. The advice to turn Macro Control off in the phone's settings was wrong too.
- **What stands.** The main count, the geometry, light, noise and focus. The reader opened the photo and its own code and nothing else.
- **What it means.** 2× is worth trying with a Mac at its exact setting or a 24-inch monitor. It is not a way to be counted on for a tablet, a phone or a Mac at its usual setting. There the close-up did better, also when its colour was made as soft (one photo 3 of 4 screens, the phone's from three). The first look of one real photo at 2×, and one at 1× from the same place, would settle most of it.
- **Caution.** One to three tries a line. Two pretend cameras that rest on the same few published photos. The width of colour edges in a real 2× photo is not known, and it could be worse than "likely". The fair race was run with the first camera only, one try a line, and its seven lines were chosen after everything else was known.
- **Files.** `still/zoom/check/README.md`, `results.txt`, `numbers.txt`, `sources.txt`; `still/zoom/glass.jobs`, `glass.jsonl`, `colour-1x.txt`; `still/zoom/README.md`, "What was put right".

### E72. The mended reader on desk monitors and TVs (simulated)

- **Why.** The reader of E68 had been counted on close-ups. The desk monitor of E64 had been counted with the reader of E60. One reader for everything would be simpler, if nothing is lost.
- **Method.** `still/trust/other/`. A list of 22 photos or sets, written before it was run: seventeen of E64, among them the eight that took the reader of E60 the most work from 20 cm and four that it could not read, and five fresh ones for both readers. The same files for both.
- **Result.** Each read 18 of 22, and the same 18. No wrong bytes. First looks and slow rounds are the same but for two TV photos that neither reads. Most of these photos have 3.5 to 4.6 camera pixels to a cell, and under 5.2 the newer reader judges an ordinary photo the old way, so this was to be expected.
- **The limit of 5.2.** The check in E67 thought it too strict. Moved to 3.4 on five of these photos (trials, no count) it changed nothing that matters: the same four read, with 14 slow rounds in all for 13. On four photos with the 2× button it had raised the first look by about 0.05. It stays until a count says otherwise.
- **What it means.** `still/trust/read.py` is now the one reader, for close-ups, monitors and 20 cm. The mends for a flickering backlight and older TVs (`still/desk/mended/`) are not in it.
- **Caution.** The colour in these photos is sharper than in published iPhone photos (E71).
- **Files.** `still/trust/other/README.md`, `results.txt`, `desk.jobs`, `desk.jsonl`, `limit.jsonl`.

### E73. Is colour in the pretend photos as sharp as in real ones? (measured on photos others have published; simulated where said)

- **Why.** Colour decides whether the 100 KB code is read (E71). How far a phone smears it was known from a few chart edges only. The big counts were made with a pretend camera that does not smooth colour beyond its noise reduction.
- **Method.** `still/realcolour/`. Two measurers worked apart on published 1× photos of screens by an iPhone 14 Pro and an iPhone XR or 13: `waves/` (28 photos, fineness by fineness) and `edges/` (40 photos, place by place). A third checked both, ran both measures on the same twelve real photos, and then on pretend photos of the same twelve pictures, saved in the same way. The rule for the pictures was written down first. A fault of a measure falls out, since real and pretend go through the same one.
- **Result.** The blur of colour in pixels of the photo (sigma, as found), middle of the pictures:

  | | Real (measured) | `near.py`, `colour=0` | `colour=1.5` | `colour=3` | The camera of the counts |
  |---|---|---|---|---|---|
  | `waves/`, red and blue minus brightness | 3.28, 3.08 | 2.11, 2.33 | 2.63, 2.98 | 3.64, 4.07 | 1.86, 2.10 |
  | `edges/`, the same | 2.97, 3.21 | 2.38, 2.41 | 3.01, 3.20 | 4.47, 4.61 | 1.76, 1.57 |
  | Brightness, by each | 1.00, 0.84 | 1.14, 1.22 | 1.18, 1.22 | 1.20, 1.22 | 1.38, 1.33 |

- **The setting that fits.** `colour=1.5` in `still/zoom/check/near.py`: one figure a photo, middle 1.5, eleven of twelve photos from 0.8 to 2.2, the twelfth 0. E71 took it for the soft end; it is the middle. The camera of E61 and E64 needs about 2.5 of its own (1.2 to 3.2, fewer pretend photos). Brightness is sharper in real photos than in both cameras.
- **Noise.** Real photos hold 2 to 3 times as much in brightness that the shown picture does not explain, and 1.3 to 2.5 times as much in colour as `near.py`, about as much as the other camera. Moire and faults of the measure are in that.
- **Bits a cell** (computed). At 4.4 camera pixels a cell the real photos carry less than `near.py` at 1.5: by 3.3 in one sum and 0.8 in the other. The two sums differ by 3 to 4 bits on the same photos, so neither is a promise.
- **Struck.** That the 14 Pro smooths colour more than the XR or 13; most likely the choice of pictures made it look so. That the 1× and close-up cameras of E71 are a little kind in colour. That phones are shown to smear colour on the coded numbers. That pretend cameras smear strong and weak colours alike. The bits of `edges/` were 0.76 too high.
- **What it means.** The counts of close-ups (E61 and after) and of desk monitors (E64) flatter in colour. The fair tries are those of E71 with `colour=1.5`: a 24-inch monitor 2 of 2, small screens from one close-up 3 of 4 (simulated). They are too few. Next is a count of both ways with `near.py` at 1.5 and 2.2 (`still/recount/`). 1× photos do smooth colour, so E71's fairer race between 1× and 2× is the one with colour smoothed in both.
- **Caution.** Ordinary pictures at 1×, saved twice, from sets made for their moire, phones up to the 14 Pro. No close-up lens, no 2× button, no code. The strongest colours of the 40 photos came out sharper (like `colour=0` to 0.8), and small coloured marks beside strong steps in brightness lost half their colour or more in four photos, so 1.5 may be too soft or too kind for a code. Measured in light, real blue looks sharper than in the pretend photos. `colour=2.2` was run on four pictures and not on all twelve as planned.
- **Files.** `still/realcolour/README.md`, `results.txt`, `sources.txt`, `rule.txt`, `cameras.py`, `run.sh`, `light.sh`, `compare.py`, `results/`; the two measurers' `waves/notes.md` and `edges/notes.md`.

### E74. The close-up and the desk monitor counted again, with colour as soft as in real photos (simulated)

- **Why.** E73 found that the camera of the big counts (E61, E64) keeps colour far too sharp.
- **Method.** `still/recount/`. A list of 38 photos or sets, written before any of it was run, with holds never used before. The camera of E71 with `colour=1.5` (the middle of real photos) and 2.2 (about where the softest tenth begins). The one reader, `still/trust/read.py`.
- **Result.** 21 of 38 read, no wrong bytes. p100, one photo unless it says three:

  | Taken from | Screen | `colour=1.5` | `colour=2.2` | Three photos, 2.2 |
  |---|---|---|---|---|
  | 0.5× from 5 cm | A Mac at its exact setting | 3 of 3 | 2 of 2 | 1 of 1 |
  | | A tablet | 3 of 3 | 2 of 2 | 1 of 1 |
  | | A Mac at its usual setting | **0 of 3** | **0 of 2** | 1 of 1 |
  | | Another phone | **0 of 3** | **0 of 2** | **0 of 1** |
  | 1× from 15 cm | A 24-inch monitor | 3 of 4 | 3 of 4 | not tried |

  The monitor at 3.0: 1 of 2. With a quarter of the light: the monitor read, a Mac at its exact setting not. The code k100: 0 of 2.
- **What it means.** One ordinary photo is enough for a tablet, a Mac at its exact setting and a desk monitor, from most holds. A Mac at its usual setting needs three. A phone's screen was not read at all, where E61 had 4 of 4: that count was wrong for a real phone's colour. It goes by the screen, not by chance.
- **Caution.** One to four tries a line. Only the colour of this camera is set by real photos of screens. Real photos hold more in brightness that is not explained (E73), and only two lines tried more noise.
- **Files.** `still/recount/README.md`, `results.txt`, `count.jobs`, `count.jsonl`, `trial.py`.

### E75. Three ordinary photos are enough, and four things that did not help (simulated)

- **Why.** In E74 one photo of a Mac at its usual setting or of a phone's screen was never enough. This asked how often three are, and whether the reader can get more out of one.
- **Three photos.** `still/recount/fresh.jobs` and `fresh-usual.jobs`, written before they were run, holds never used before, the camera of E74:

  | Three photos together of | `colour=1.5` | `colour=2.2` |
  |---|---|---|
  | A Mac at its usual setting | 3 of 3 | 2 of 2 |
  | A phone's screen | 3 of 3 | 2 of 2 |
  | A 24-inch monitor, 1× from 15 cm | not tried | 1 of 1 |

  With E74 that is 6 of 6 for the usual Mac and 5 of 6 for the phone. The one failure was the only set of its kind in E74, and so E74 sounded worse than it was. One photo of the monitor: 2 of 2 at 1.5 and 1 of 2 at 2.2. No wrong bytes.
- **What did not help.**
  1. *Using the newer steps on photos with fewer camera pixels* (from 4 to a cell, not only from 5.2). On six photos that had failed it carried 0.01 to 0.16 more, and one set was read. On ten fresh sets it read 8 and the reader as it was 9. The six had been chosen because they had failed. The limit stays.
  2. *More patience.* 300 rounds instead of 60, and waiting for 10 rounds without progress instead of 3. A Mac at its usual setting and the monitor photo that E74 had stopped at 60 rounds both levelled out and then fell.
  3. *Noise that neighbouring pixels share.* A phone's cleaning smears the noise, and colour noise is strongly shared: 10 to 47 times as dense in coarse patterns as on average. Making it alike and independent before judging, with everything learnt from the true bytes, gained 0.003 to 0.014 of the bits on three photos and lost 0.01 to 0.03 on the phone's. With the newer steps on, the monitor's lost 0.02 too. Not worth building.
  4. *The chained code of E41 at this size* (c100). Five photos that p100 had not carried: none read.
- **Two things found on the way that may help.**
  1. The error-correcting code in p100 is weaker than it was taken for. Alone it comes out when its hints carry 0.725 of the bits, with made-up hints (0.720 does not). A perfect one would need 0.668, the number that this log has given as "needed". The slow rounds have been making up for that (`still/stronger/`).
  2. With weights learnt from the true bytes the first guesses carry 0.01 to 0.06 more. So the reader does not yet learn its weights as well as the photo allows.
  Both are being worked on.
- **Caution.** Five sets of a kind are not a rate. The same pretend camera as E74, with its caution.
- **Files.** `still/recount/` (`fresh.jobs`, `fresh-usual.jobs`, `fresh.jsonl`, `limit.jobs`, `limit.jsonl`), `still/shared/` (`look.py`, `patient.py`, `snap.py`, `results/`), `still/stronger/` (`threshold.py`, `threshold.txt`, `first.jobs`, `first.jsonl`).

### E76. Raw photos taken by the app itself: do they carry the 100 KB code? (simulated; what phones hand out published by others; noise and wrong photosites measured on raw files others published)

- **Why.** Colour decides whether the 100 KB code is read, and the phone's own cleaning smears it (E71, E73). A raw photo is the bare numbers of the sensor, before any of that. An app can ask for one. Does it carry the code where the ordinary photo doesn't?
- **Method.** `still/raw/`. One worker collected what is published about raw photos on iPhones and measured the raw files others have put out. Another made a pretend raw camera from that (`camera.py`) and counted: four lists, 113 lines, each list written before it was run. A third, who had no part in it, tried to refute both, and ran 37 more lines on fresh holds (`check/`). "Likely" is the lens as sharp and the light as strong as real files speak for; "careful" is softer, dimmer and noisier at once.
- **Result.** The count: 62 of 113 read, no wrong bytes. The check: 18 of 37, no wrong bytes. p100:

  | Taken from | Screen | One raw, likely, 1/120 s | One ordinary photo of such moments, `colour=2.5` | Raw, careful, 1/120 s: one; three | Three raw, careful, longer |
  |---|---|---|---|---|---|
  | 0.5× from 5 cm | exact Mac, tablet, phone | 6 of 6 | 2 of 3 | 0 of 4; 2 of 3 | 1 of 1, and 2 of 2 in the check (1/40 s) |
  | | Mac at its usual setting | 2 of 2 | 0 of 1 | 0 of 2; 0 of 1 | 2 of 3, and 0 of 1 in the check (1/40 s) |
  | 1× from 15 cm | 24-inch monitor | 2 of 2 | 0 of 1 | 2 of 2; not tried | not tried |
  | 1× from 20 cm | both Macs, tablet, phone | 6 of 6 (the phone after a mend) | 0 of 2 | 0 of 1; 1 of 2 | 0 of 2 (1/60 s) |

  The code's known cells carry 0.70 to 0.80 of their bits in one likely raw close-up, and 0.49 to 0.61 in the ordinary photo of the same moment at `colour=2.5`. The gain is in red and blue. A second pretend camera, written by somebody else, was read in 4 of 4.
- **Raw, or the longer time?** Both help. On one careful hold three raw photos at 1/40 s were read and three ordinary ones at 1/40 s were not. With the likely lens three ordinary ones at 1/40 s were enough for a usual Mac (one hold each).
- **Where it stops,** by one try each: a lens a third softer than "careful"; careful together with colours as bad as in the outermost ring of the one real close-up lens we have files of; one photo that is 1 cm out of focus; from 20 cm the blur of the careful lens. The usual Mac with the careful lens is a coin toss, 2 of 4.
- **Found on the way.**
  1. Real iPhone raw files have no wrong photosites (220 files, measured). One in 50,000, put in as a guess, had spoilt the first list: 5 of 8 likely close-ups read instead of 8 of 8.
  2. The reader could hang for ever on a sum that is no number, and could not find the code on a phone's screen from 20 cm. Both are mended in `still/raw/read3.py` and `read4.py`, **not yet in `still/trust/`**.
  3. The reader looks for the sides of the code up to 12 cells outside the straight line between two corners, but only 5 cells inside. If the lens makes them bow inwards by 10 cells, it finds nothing: 0 of 8 tries. A trial mend (`check/inwards.py`) read 3 of 4 of these; in the fourth the code was partly outside the photo.
- **Wrong in the first write-up.**
  1. It said that an app gets raw photos from the 0.5× camera. From afar, yes. **From 5 cm nobody has shown it.** The makers of Halide wrote so of the 13 Pro in 2021, without a sample. A developer (14 Pro), two owners (13 Pro) and Adobe's staff report errors, the latest in 2024.
  2. It called one shape of bend "the one that a 15 Pro writes into its files". The published numbers had been used the wrong way round, and they can hardly be all there are. Used the right way round they are what hides the code in point 3 above. So how a real 0.5× lens bends the picture is not known.
  3. It set raw at 1/40 s beside ordinary photos at 1/120 s only, and its camera could not show white burning out. At 1/40 s a screen of about 660 nits fills the sensor's range (computed). One bright hold, 1000 nits, was tried since and was read.
- **What it means.** If a phone gives a raw photo from near, and if its lens is about as good as we think, raw is worth building: one photo where E74 and E75 needed three. Until then it is a "perhaps". The first thing to do is to ask a phone: one raw photo with the 0.5× camera at 5 cm, taken with a free app (steps in `still/raw/facts.md`). Is anything saved, how sharp is it, and which bend does the file write down? If near raw fails, the 1× camera from 12 to 20 cm has no such reports. The reader should straighten a raw photo by the recipe in its own file, or look for sides that bow both ways.
- **Caution.** No phone took a picture of the code. Two pretend cameras, told of the same few published numbers. One to eight tries a box, and most of the check's lines are single tries. The sharpness of the 0.5× camera near rests on ordinary close-ups and a Huawei's lens, and it decides between "likely" and "careful". The pretend noise is close to real files in red and blue and up to an eighth too low in green. The mends were tried on one to four photos. 0.668, the share of bits given as needed, is what a perfect error-correcting code would need (E75).
- **Files.** `still/raw/README.md` (with "What was put right"), `facts.md`, `sources.txt`, `results.txt`, `count.jobs` to `count4.jobs` and their `.jsonl`, `camera.py`, `trial.py`, `table.py`, `read.py` to `read4.py`, `dead-spots.py`, `files/`; the check in `still/raw/check/`: `check.jobs` to `check4.jobs`, `results.txt`, `recount.py`, `harsher.py`, `second.py`, `inwards.py`, `bend.py`, `real-numbers.py`, `opened.py`; `inwards-first-try.py` is the first version of the trial mend, which read nothing.

### E77. A reader that finds the code when the lens bends it, and always ends (simulated; how programs end and what numpy does is measured)

- **Why.** E76 left three faults in the reader of `still/trust/`. It could hang for ever on a sum that is no number. It did not find the code on a phone's screen from 20 cm. If the lens makes the sides of the code bow inwards by 10 cells, it found nothing, 0 of 8.
- **Method.** `still/anylens/read.py` wraps the old reader and changes nothing in it. The usual way of finding goes first. If the known cells agree 0.5 or less on its answer, `find.py` looks too: it cuts the photo at 24 brightnesses, takes the whole rim of each dark patch, and fits a tipped flat picture seen through a lens that bends by r^2 and r^4 round a middle of its own. Its answer is taken only if the known cells agree better on it by 0.05. Matrices with an infinite number never reach the two sums of numpy that hang on them (`lstsq`, `svd`), and a clock ends the reader after half an hour without a word. One worker built it and counted on a list written first. A second, who had no part in it, tried to refute it with bends that it was not made for, nonsense files, spoilt sums and a fresh list of his own (`check/`).
- **Result.** No wrong bytes anywhere.

  | | `still/trust/` | `still/anylens/` |
  |---|---|---|
  | The eight tries with sides bowed inwards, old seeds | 0 of 8 (with the mends of `still/raw/read4.py`) | 8 of 8 |
  | The builder's fresh list: sides bowed by 5 to 15 cells in and out, a phone from 20 cm, ordinary photos (8601 to 8611) | 6 of 11 | 11 of 11 |
  | The check's fresh list, five of eight with other bends (8651 to 8658) | 6 of 8 | 8 of 8 |
  | Finding alone, 200 quick photos, bends of the shape it fits: all corners within a cell | 112 | 194 |
  | Finding alone, 96 quick photos, other bends: all corners within a cell; nothing found | 5; 15 | 52; 0 |

  The other bends: r^6, a crooked lens, a ripple, a hand that shakes while the rows are read, a curved monitor, and r^2 against r^4 off-centre with a ripple. Where `find.py` is off by more than a cell it is because its shape cannot do the bend. The next step looks up to 4 cells away, and the inside was within that on 88 of the 96 (62 the usual way).
- **Is any photo lost?** None was found. In 824 old lines of results that were read and noted how well the known cells agreed, the lowest is 0.506, so `find.py` would not have been asked. On 29 old raw photos looked at again it was asked on none. On two bent photos (8601, 8658) it was asked, and both readers read both.
- **Does it always end?** Yes, in all that was tried: 31 odd files or sets and 13 ways of spoiling a sum, over both workers' tests. A file with no code ends in 1 to 31 s. A code that cannot be read takes up to 5 minutes. A photo of an ordinary QR code is "not read". In one builder's test the clock had to end it, as meant. The old reader hung on a fresh photo too (8605, stopped after 30 minutes), so the hang is not rare.
- **Where it stops.** Of four waving bends picked because they are worst for it, three were read and one was not (8664). About 2 cells of white must be in the photo all round the code: 2.3 were enough, 1 was not. Three careful raw photos at 1/120 s (8003) are found by both readers and read by neither.
- **Put right by the check.**
  1. The clock goes on after the reading. A program that loads `read.py` and does something else for half an hour is ended in the middle. Call `faulthandler.cancel_dump_traceback_later()` after each read.
  2. One infinite number in one cell spoils all cells of that look. If it comes again and again, or once in the slow rounds, the photo is lost, with an answer.
  3. **E76 is wrong in one point.** It says that in one of the four tries of the trial mend (8516, a phone) the code was partly outside the photo. It was wholly inside. The place file had been read without the cells by which the code is set in on the phone's page. So that mend missed a whole code there; `find.py` found it and it was read.
- **What it means.** The three faults of E76 are mended, and this reader can take the place of `still/trust/read.py`. It should be the one that the next real photo is given to. How a real 0.5× lens bends a close-up matters less now: five smooth or wavy kinds were read in whole reads without the reader being told anything. The recipe inside a `.dng` is not needed.
- **Caution.** No phone took a picture of the code. Each line is one try, so these are not rates. The other bends are our own guesses. The quick photos have brightness only, no colour. Finding is not reading.
- **Files.** `still/anylens/README.md`, `read.py`, `find.py`, `lens.py`, `failed.jobs`, `same.jobs`, `fresh.jobs` and their `.jsonl`, `find-count.txt`, `hang.txt`, `poison.py`, `no-code.txt`, `frozen.txt`, `lab/`; the check in `still/anylens/check/`: `results.txt` (all in short), `wild.py`, `find-wild.txt`, `find-waves.txt`, `fresh.jobs`, `harder.jobs` and their `.jsonl`, `which-way.txt`, `nonsense.txt`, `poison2.txt`, `clock.txt`, `lost-photo.txt`, `frozen.txt`.

### E78. The reader, four to eight times faster and with about half the memory (photos simulated; seconds and memory measured on a shared computer; everything about an iPhone computed)

- **Why.** The reader of E77 takes 140 to 165 s and 1.3 GB for an easy photo, and 6 to 13 minutes for a hard one or for three. Nobody would wait that long, and nobody knew whether a phone could do it at all. How fast can the same work be done, and what does that say about an iPhone?
- **Method.** `still/quick/read.py` runs `still/anylens/read.py` and puts 63 of its functions, by name, into C or shorter numpy. No other file is changed. The aims were 15 s and 700 MB for the easy photo, a third of the time for hard ones, and no photo lost. One worker built it and read 17 old sets of photos with both readers. A second, who had no part in it, tried to refute it: 29 other sets from a list written first, most of them near the limit, both readers straight after each other on the same photo; 31 odd files; sums spoilt in 11 ways; the C with checks of all bounds; a computer without a compiler (`check/`). Two or three programs of others ran all the time.
- **Result.** No wrong bytes anywhere.

  | | Old | Quick |
  |---|---|---|
  | The builder's 17 old sets: read | 15 | the same 15 |
  | The check's 29 sets: read | 22 | the same 22, and 2 more |
  | Easy photo, seconds of one core (check, one other program running) | 137 and 139 | 18 and 21, and 7 to 8 more if the C must be compiled first |
  | Easy photo, most memory | 1,245 to 1,267 MB | 606 to 631 MB |
  | Hard photo that is read (builder; raw, 8015) | 251 s | 39 s |
  | Three photos (both lists) | 452 to 768 s, 1.4 to 2.6 GB | 72 to 161 s, 0.7 to 1.1 GB |

  Times faster: 4.3 to 8.6 in the builder's count, 6 in the middle; 4.0 to 7.9 in the check, 5.5 in the middle. With two threads the easy photo takes 13 to 14 s by the clock. **15 s on one core was not reached.**
- **Is any photo lost?** None in 46 sets. The two won in the check are three raw photos of an exact Mac (8003) and one raw photo at 1/50 s (9304). With other random draws of pixels the quick reader read both every time, 3 of 3. The old one read 8003 in 0 of 2 draws and 9304 in 1 of 2. The guesses of the quick reader are worth 0.0045 of a coded bit more in the mean (28 sets), and at worst 0.0011 less. The gain is with raw close-ups and several photos, because it learns from three times as many pixels. Two in 29 is no rate.
- **Does it always end?** Yes, in all that was tried. Each of the 31 odd files ended as with the old reader, in 13 to 91 s. Spoilt sums always gave an answer. The C stayed inside its arrays in whole reads of six kinds of photos, with `-fsanitize=address,undefined`, and with a page that may not be touched behind and in front of every array of 4 KB and more.
- **Put right by the check.**
  1. "Under 700 MB" is true for the easy photo, not for every single one: 9 of 24 took more, 762 MB at the most, all five of a Mac at its usual setting among them.
  2. Without a compiler it still reads, but it takes longer than before, not as long: 247 s and 1.6 GB for the easy photo, because the old reader's own C is missing too.
  3. The easy photo is 7 times faster when both are timed in the same half hour, not 8.6.
  4. If a place in the photo is no number, two C functions read outside their arrays and Python ends by signal 11. The line that should stop it is dropped under `-ffast-math`. It was shown by calling them alone and was never reached in a whole read, also not with such numbers put in on purpose. **Mended after the check:** the places are looked at before the call, and the old function takes over if one is no number. With such a number put in right before each of the two calls the photo is read with the right bytes; without the mend the same two runs end by signal 11 (`check/mended.py`, `check/mended.txt`, measured).
  5. A file that is no picture ended with Python's list of errors in place of "not read". **Mended after the check** as well.
  6. One source on the phone's core is gone from the web and was replaced. The 2.2 GB that an app may use on an iPhone 13 is the word of one developer, not of "people".
- **On an iPhone (computed, nothing was run on one).** From the clock, the Geekbench numbers of others, and the same C made for numbers of 256 bits: 10 to 25 s for an easy photo on one big core, 7 to 18 s on two. Memory traffic is not the limit. The graphics chip suits most of the work; 3 to 8 s with it is a guess.
- **What it means.** Speed and memory no longer speak against reading one photo on a phone. The quick reader can take the place of `still/anylens/read.py` for every count from now on, and four to five counts fit in the time of one. Three photos on a phone still need the graphics chip. Next would be a trial of one step, `add_up`, on a real phone.
- **Caution.** No phone was used and no phone took a picture of the code. Each set is one try. The computer was shared, so seconds are good to about a tenth. The phone estimate may be off by a factor of two, and it leaves out that a hot phone slows down. Under `still/weights/` and `still/joint/` the easy photo takes 36 s and 935 MB, because what is new there is not in C. When an old function is changed, the quick one steps aside until somebody has looked (`known.json`).
- **Files.** `still/quick/README.md`, `read.py`, `quick.py`, `known.json`, `photo.c`, `fits.c`, `cells.c`, `code.c`, `sixteen.h`, `test.py`, `count.py`, `table.py`, `sums.py`, `lab/`, `results/` (also the first settings, which lost a little); the check in `still/quick/check/`: `count.jobs`, `count.jsonl`, `again.jsonl`, `table.py`, `run.py`, `keep.py`, `clock.py`, `clock.txt`, `nonsense.txt`, `poison.py`, `poison.txt`, `bounds.txt`, `alone.py`, `fence.c`, `fence.txt`, `frozen.txt`, `mended.py`, `mended.txt`.

### E79. A stronger code and a reader that learns better, joined, counted and attacked: 16 of 17 where today's way reads 5, and 10 of 16 for 3 in the check (simulated; what a perfect code would need is computed)

- **Why.** E75 left two things open. The error-correcting code of p100 needs more than it should: 0.725 of the bits with made-up hints, where a perfect one would need 0.668. And the reader does not learn its weights (how the photo makes a cell) as well as the photo allows. One ordinary photo was not enough for a Mac at its usual setting or for a phone's screen, and many of those failed by little.
- **Method.** Four workers. One made a new code of the same size (`still/stronger/`), one a better learning step (`still/weights/`), both on old seeds. A third ran one line of each again, put the two into one reader (`still/joint/read.py`) and counted. The list was written before any line of it was run: 17 fresh holds (9201 to 9217), each once the old way (p100, today's reader) and once the new way (z100, joint reader). The very photo files of the old lines were then read with the joint reader too, to tell the reader's part from the code's. Nothing was tuned after the two were joined. A fourth, who had no part in it, tried to refute it (`still/joint/check/`).
- **The code: z100.** 100,128 bytes in the same 375 × 375 cells with the same 8 levels. In p100 every data bit sits in 3 sums; in z100 it sits in 2, 3, 6, 8, 22 or 80. On the guesses of kept photos it comes out with 0.01 to 0.02 less at the start (simulated): 0.610 for 0.6275 on a usual Mac (9001), 0.620 for 0.640 on a monitor (9015), 0.595 for 0.605 on two photos of a phone (9012). A perfect code would need 0.601, 0.600 and 0.554 there (computed). A first design, x100, needed even less on single photos, but told the reader next to nothing below its limit and lost a pair that p100 carried. It was given up.
- **The weights.** Most of the loss was not from learning from wrong guesses, as we had thought. The weights could not say how a lens changes a cell over the picture. Now they can change in 27 shapes that a lens should make (no real lens was measured). The eight levels are taken from the known cells, and the step that takes the three colours of a pixel apart is used only if the known cells vote for it. On seven kept photos the guesses carried more before the code was asked: 0.620 for 0.602 (9001), 0.601 for 0.539 (two of a phone), 0.762 for 0.635 (a monitor). Weights learnt from the true bytes would still give 0.01 to 0.035 more.
- **Result.** The count. No wrong bytes. No photo that the old way read was lost.

  | Taken from | Screen | Photos, `colour=` | Old way | New way | Better reader alone, p100 |
  |---|---|---|---|---|---|
  | 0.5× from 5 cm | Mac at its usual setting | 1, 1.5 | 0 of 4 | **4 of 4** | 4 of 4 |
  | | Another phone | 1, 1.5 | 0 of 3 | **3 of 3** | 3 of 3 |
  | | Mac at its usual setting | 1, 2.2 | 0 of 2 | 1 of 2 | 0 of 2 |
  | | Exact Mac; tablet | 1, 2.2 | 1 of 1; 1 of 1 | 1 of 1; 1 of 1 | 1 of 1; 1 of 1 |
  | | Exact Mac, a quarter of the light | 1, 1.5 | 0 of 1 | 1 of 1 | 0 of 1 |
  | | Mac at its usual setting; another phone | 3, 2.2 | 1 of 1; 0 of 1 | 1 of 1; 1 of 1 | 1 of 1; 1 of 1 |
  | 1× from 15 cm | 24-inch monitor | 1, 2.2; 1, 3.0 | 1 of 2; 1 of 1 | 2 of 2; 1 of 1 | 2 of 2; 1 of 1 |
  | **All** | | | **5 of 17** | **16 of 17** | **14 of 17** |

- **The check: sixteen more fresh holds, one photo each.** Twelve from a list written down first (9321 to 9332), four from a second one written while the first was running (9341 to 9344). No wrong bytes, none lost that the old way read.

  | Pretend camera | Screen, and what was put in | Old way | New way |
  |---|---|---|---|
  | That of the count | Usual Mac, once tipped by 10 degrees | 0 of 2 | **2 of 2** |
  | | Another phone, once tipped by 10 degrees | 1 of 2 | **2 of 2** |
  | | Exact Mac: a quarter of the light; colour 3.0 | 0 of 1; 0 of 1 | **1 of 1; 1 of 1** |
  | | Usual Mac: half the light; a lens a fifth to a quarter softer | 0 of 1; 0 of 1 | 0 of 1; 0 of 1 |
  | | 24-inch monitor (1× from 15 cm), colour 3.0, tipped by 10 degrees | 0 of 1 | 0 of 1 |
  | The first one (`still/nearer/`, every flaw), `colour=2.5` | Usual Mac | 0 of 2 | **0 of 2** |
  | | Another phone; exact Mac | 1 of 2; 0 of 1 | **2 of 2; 1 of 1** |
  | | Usual Mac at its `colour=1.5`; usual Mac with half its light | 1 of 1; 0 of 1 | 1 of 1; 0 of 1 |
  | **All** | | **3 of 16** | **10 of 16** |

- **What the check could not break.**
  1. The lists were written before the photos were made, and every line on them is there once.
  2. The joint reader was run 26 times in an empty folder with a tracer (strace). It opened the photo, its own programs and its own working files, and made no connection.
  3. A second encoder, written for the check, says that z100 is a real code of the same size: all 398,780 sums come out even for random bytes, and both sizes hold 100,128 bytes (computed).
  4. A second decoder, with made-up hints that get better on the way, came out from 0.585 on for z100 and 0.605 for p100. 0.5875 and 0.605 had been claimed. With hints that do not get better it was 0.725 for both, as claimed.
- **Is the new code worth a new size?** Most of the gain is the reader, and that works for p100 too. In the check it read five of the six p100 photo files of the first list's holds that only the new way had read. A second list of the builders, written after the count and before it was run, took six fresh holds of the hardest kinds: p100 0 of 6, z100 2 of 6, both with the joint reader. Over all 23 holds z100 was read four times where p100 was not, and never the other way round. Chance alone does that once in sixteen (computed). The joint reader gives z100 more rounds and more patience. With the same for p100 those four were still not read (check). One of the four (9218) is no clean comparison: p100's photo had the worse luck with its noise.
- **Where it stops.**
  1. A usual Mac with the first pretend camera, one photo: 0 of 2 either way. It carried 0.55 and 0.56, far from enough.
  2. A Mac at its usual setting with `colour=2.2`, one photo: z100 3 of 5, p100 0 of 5. The three that carried about 0.600 when the code was first asked were read, the two with 0.585 were not.
  3. A phone with `colour=2.2`, one photo: 0 of 2 with either code. It came to 0.55 to 0.57 at best, far off.
  4. An exact Mac with a quarter of the light: z100 2 of 3, p100 0 of 3 (one hold of it from the check). A usual Mac with half the light: 0 of 1.
  5. One raw close-up at 1/120 s with the careful lens of E76: 0 of 4 both ways. The new way carried 0.01 to 0.03 more, 0.44 to 0.52 at best.
- **What it means.** With the camera of the count, one ordinary photo is now enough for a usual Mac (6 of 6 with the check's two) and a phone (5 of 5), with colour as soft as the middle of the real photos. With the project's other pretend camera it is enough for a phone and an exact Mac, but **not for a usual Mac**. So the first write-up said too much with "every kind of screen", and three photos stay the advice for a usual Mac, for softer colour and for little light. The better reader should be taken in any case. z100 is worth taking if the pictures are drawn anew anyway.
- **Caution.** No phone took a picture of the code. One try a line, so these are not rates: a way that reads two photos of three would give four of four one time in five (computed). The better weights live from how the pretend lens softens a cell, and how much real lenses do that was not measured. On the first camera the new way carried only 0.005 to 0.033 more than the old, on those of the count 0.005 to 0.097. A part of the gain on phones and monitors is an old switch: with `LIMIT=4` today's reader reads one of the monitors too (9210), but none of four photos of a phone. The old and the new way see the same hold, light and hand but another picture, so the noise falls otherwise; of three photos only the first is held the same. The mends of E77 are not in the joint reader, so it can still hang on a sum that is no number. It did not in any of these lines. A read of one z100 photo took 144 to 937 seconds on a busy computer, and one photo needed 1.6 to 2.1 GB (measured on this computer).
- **Files.** `still/joint/README.md`, `results.txt` (every line), `read.py`, `trial.py`, `table.py`, `count.jobs`, `same.jobs`, `count.jsonl`, `second.jobs`, `second.jsonl`, `raw.jobs`, `raw.jsonl`, `raw-read.py`, `raw-camera.py`, `raw-trial.py`, `rerun.jsonl`, `check.jobs`, `check.jsonl`. The check in `still/joint/check/`: `results.txt` (every line), `check.jobs`, `extra.jobs`, `same.jobs`, `patient.jobs`, `limit.jobs` and their `.jsonl`, `trial.py`, `patient.py`, `table.py`, `own-code.py`, `own-code.c`, `own-code.txt`, `books.py`, `books.txt`. The code: `still/stronger/README.md`, `x100.py`, `lightcode.py`, `sums.c`, `decoder.py`, `cellcode.py`, `read.py`, `mix.py`, `new.jobs`, `new.jsonl`, `results/`. The weights: `still/weights/README.md`, `finer.py`, `finer.c`, `read.py`, `old.jobs`, `old.jsonl`, `results.txt`, `results/`, `lab/`.

### E80. One whole reader (photos simulated; seconds and memory measured; not attacked by a second worker)

- **Why.** The finding of E77, the speed of E78 and the better weights and code of E79 were in three readers.
- **Method.** `still/whole/read.py` joins them, with new C for what was still slow. 20 old photos or sets, nine near the limit, were read by it and by the reader that had done best on each.
- **Result.** 19 of 20 read, the same 19 as before, no wrong bytes. 3 to 8 times faster, 6 in the middle: an easy photo 16 to 21 s, a hard one 88 to 101 s of one core. At most 793 MB for one photo of p100 or z100, 1,257 MB for three. The first version lost photo 9218 to a narrow vote in the weights; now a narrow vote is tried both ways, and it is read in 3 of 3 draws.
- **What it means.** It is the reader to use.
- **Caution.** No second worker attacked it. The mend of the vote was made on one photo.
- **Files.** `still/whole/README.md`, `read.py`, `swift.py`, `fine.c`, `light.c`, `lab/`, `tests/`.

### E81. The big count on holds drawn by lot: 74 in 100 with one photo, 88 with three, on a camera that E82 puts in doubt (simulated; unfinished; not attacked)

- **Why.** All counts before had fixed settings. How often does it work if light, lens, distance, tilt and colour vary as they would for a person who follows the instructions?
- **Method.** Ranges with their sources, holds and expectations were written down first. Six kinds of screen, code z100, the reader of E80. Up to three photos a hold. A usage limit stopped it after 14 of 16 rounds.
- **Result.** 62 of 84 with one photo (64 to 82 %, computed), 69 with up to two, 74 with up to three (79 to 93 %). Monitors 27 of 28 with one photo, a usual Mac 7 of 14 and 10 of 14 with three. With the harsher camera 5 of 16 and 6 of 16. No wrong bytes in 227 reads. Photos of one hold mostly succeed or fail together.
- **What it means.** If a phone were like our main pretend camera, three photos would nearly always do. E82 says that it is not, in one way that matters.
- **Caution.** The lines that would test just that ("numbers" in `extra.jsonl`) were not run.
- **Files.** `still/whole/count/README.md`, `results.txt`, `ranges.txt`, `plan.txt`, `holds.jsonl`, `count.jsonl`, `extra.jsonl`, `more.jsonl`, `draw.py`, `trial.py`, `table.py`.

### E82. Is our pretend camera like a real iPhone? No, and the reader fails for it (measured on photos others have published; the trials are half real; not attacked)

- **Why.** Everything rests on pretend photos.
- **Method.** 67 published iPhone photos of screens whose picture is known were laid on that picture, and the blur, sharpening, colour smoothing and leftover were measured. 24 published 0.5x close-ups gave the softness towards the sides. Then our code was put through a camera made of those measurements.
- **Result.** (1) On 7 or 8 of 8 pairs the photo is explained better if colour is smoothed on the numbers of the file, not in light. Our camera does it in light and the reader counts on that. (2) Real brightness comes through stronger than in our camera, because phones sharpen. (3) What is left over is 1.1 to 2.4 times as strong in brightness; about two fifths of it comes back in a second photo and so is not noise. (4) A close-up smears outwards and much less across. (5) The reader of E79 read 0 of 6 half-real photos, two of them without any noise. With only the colour smoothing changed to light, the noiseless one was read. With that point put right and the rest as measured it read 0 of 7 at "likely" strength and 2 of 3 at "kind".
- **What it means.** The counts of E73 to E81 hold for a camera that real iPhones are probably not. As it stands the reader is expected to fail on a real photo of the 100 KB code. The pixels still tell about as much of a cell as before (4.3 against 3.9 of 9 bits, computed, one noiseless case), so it may be mended.
- **Caution.** Only 12 of the 67 photos met the worker's own rule for a good fit. The model came out somewhat too harsh in its own check. No flat known picture from 5 cm was found, and nothing beyond 34 degrees, where a quarter of our cells lie. Four of five trial lists were not run to the end.
- **Files.** `still/halfreal/README.md`, `halfreal.py`, `kernels.json`, `trials*.jobs`, `trials*.jsonl`, `sources.txt`, `results/`.

### E83. Half-real photos with real leftover in them, and a first mend: 100 KB not yet, 58 KB in 3 of 4 (half real; unfinished; not attacked)

- **Why.** How far off is the reader on such photos, and does it help to take the phone's work back?
- **Method.** As E82, with leftover cut out of real photos, at three strengths, and the reader of E80. A mend (`read-undo.py`) takes the sharpening and smoothing back on the numbers and puts the smoothing on again in light. A usage limit stopped the lists.
- **Result.** The 100 KB code (z100): 0 of 13. It carried 0.50 to 0.58 on a monitor and 0.26 to 0.41 on close-ups, and about 0.60 is needed. A smaller code, c with 58,035 bytes, was read from one photo on 3 of 4 screens (monitor, exact Mac, phone; not a usual Mac), with the leftover in full. The mend gave the monitor 0.07 to 0.10 more, up to 0.65 and 0.70 at best, but none of 6 was read. No wrong bytes.
- **What it means.** 100 KB is close on a desk monitor and far off on a close-up. The monitor is where to go on. 58 KB would be twenty times what a phone has read so far.
- **Caution.** One try a line. No phone took a picture of any of it.
- **Files.** `still/halfreal/trials/`.

### E84. A real iPhone has read 6.0 KB from one still code, not 2,899 bytes (measured on 22 December 2026 by another session; reached main on 31 December)

- **Why.** E20 gives 2,899 bytes as the most a phone has read from one still code. A later round on the phone did better, on a branch this folder had not seen.
- **Method.** Six dense codes, none wider than 375 page pixels, on a MacBook's screen, read by pointing Bitzy from about a hand's length.
- **Result.** Plus Trio, about 6,000 bytes at 3 bits a cell with cells 2 page pixels wide, opened from its first picture. Codes of 7.8, 9.1 and 10.8 KB at 6 bits a cell, with the same cells, did not. For all six the reader found that the picture's numbers carried more than light did, which agrees with E82.
- **What it means.** 100 KB is about 17 times what a phone has read, not 34.
- **Caution.** One iPhone, its model not noted. The figures carried by each picture are the app's own, worked out from the cells of known colour.
- **Files.** `reader/TESTING.md` (dense codes), `docs/code-research.md`.

### E85. A Lux code: 32 KB in one still picture, read by a real iPhone, and now in Bitzy (one phone, one screen, one reading measured; the rest simulated)

- **Why.** The owner asked for 32 KB in one still picture in Bitzy. The format was made in another repository of the owner's, [ba5eem/100kb](https://github.com/ba5eem/100kb), and is not a descendant of the codes above.
- **Method.** 380 x 380 pixels, eight colours in the size used here, known pixels to learn the camera from, error correction with soft decisions, several photos added up. `tools/lux.js` makes it and `reader/Lux` reads it, both copied from commit 469ba24 there.
- **Result, measured.** On 31 December 2026 an iPhone read a 32 KB test file from a Mac's screen at full brightness with True Tone off, in 1.6 seconds, with the scanner app of that repository. The same phone did not read a 100 KB picture of the same width.
- **Result, simulated.** The two codes on the colour codes page were photographed with that repository's pretend camera at 4.4 camera pixels to a pixel, with the small QR code beside them. Plus Arcade (17,355 bytes) was read from one photo with one kind of sensor, Big Arcade (32,354 bytes) from one photo with each of two kinds. Both also come back whole from a perfect screenshot (`npm run lux-test`).
- **What it means.** 32 KB in 380 pixels works at least once on a real phone, which is more than ten times an ordinary code. 100 KB is still open, and about 3 times what a phone has read, not the 17 times of E84.
- **Caution.** Nobody has scanned one with Bitzy. Which iPhone it was, and from how far, was not noted. E82 found that pretend cameras flatter a reader; the real reading is worth more than all the simulated ones.
- **Files.** `tools/lux.js`, `tools/lux/`, `tools/lux-test.js`, `reader/Lux/`, `apps/lux/`.
