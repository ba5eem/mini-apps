# How 100 KB comes back from one still picture

Written 23 December 2026. It follows [the first note](2026-12-22-100kb-in-375-pixels.md), which ended with "not ruled out". This one says how it was done, and what is still missing. The numbers with an E are entries in `../log.md`.

**Everything here is simulated unless it says measured.** No real photo of one of these codes exists yet.

## Verdict

A square picture, 375 page pixels wide, holds 100,128 bytes. One ordinary photo, taken by hand from about 5 cm with an iPhone's 0.5× camera, is enough to get them all back. In simulation that worked for 14 of 14 fresh photos of four kinds of screen (E46), and for 8 of 8 from a second pretend camera that was written without looking at the first (E51). The picture is 375 × 375 coloured cells and looks like TV static. The reader is given the photo and nothing else.

## What made it possible

1. **Get closer.** This was the biggest step, and it needs no new mathematics. The main camera can't focus nearer than 15 to 20 cm, where a cell is two or three camera pixels wide. The 0.5× camera of many iPhones since the 13 Pro focuses at 2 cm. From 5 cm a cell is six camera pixels wide (E44). At 20 cm the same code is on the edge even with the best reader here (E43, E49).
2. **Let the picture teach the reader.** One cell in 32 has a colour the reader knows beforehand. From those it learns this camera, this screen and this light, and it never needs to be told which phone took the photo.
3. **Place every cell to within a thirtieth of its width.** Marks in the corners can't do that. If the reader looks slightly to one side, what it gets wrong follows how steeply the picture changes there. So the slip is solved for over the whole picture at once (E31).
4. **Judge each cell with its neighbours in view.** A soft photo mixes neighbours together. The reader guesses all cells, takes the neighbours' light out of each, and guesses again (E32, E40).
5. **Let the error-correcting code join in.** A third of what is stored is spare. After every round the code says which guesses can't be right, and the next round starts from better ones. The bytes come out only if their checksum matches, so a wrong answer can't pass for a right one.
6. **Even out the light first.** Seen from 5 cm, a laptop's screen is about ten times darker at the code's corners than in its middle (E44).

## Why 375 × 375 is enough

100,128 bytes in 140,625 cells is 5.7 bits a cell. Each cell shows one of 8 strengths of red, of green and of blue, which is 9 bits. Two thirds of them are data. The rest is what the reader spends on noise and blur. Close-ups of the hardest screen, a Mac at its usual setting, carried 71 to 75% of the bits at the first judging, and 67% are needed (E46).

## What was tried and is not the way

- **Waves instead of cells** (E23 to E29). Good in ideal photos, poor in ordinary ones.
- **Fewer, bigger cells.** With cells two page pixels wide, 100 KB needs more bits a cell than a screen pixel has (E18).
- **The 2× button.** It gains little if the photo is twice as soft, which is what the optics say (E36, E39).
- **Four times as many cells** (E45). It reads very well on a screen that draws the cells one to one, and even 197,396 bytes came back. It fails on a Mac at its usual setting, so it is a second way, not the first.

## What is not known

- Whether a real photo looks like the pretend ones. The pretend camera is set from Apple's published figures and from about 140 close-ups that others have published. None of those is of a screen from 5 cm.
- Whether the lens is sharp enough at the edge of the photo. It may be a little softer than in the real close-ups that were measured, and not much more (E51).
- What the phone does by itself. It will probably hold the photo open for 1/120 of a second (E50, measured on other close-ups). Then one photo is enough for a tablet, a phone or an exact Mac, and a Mac at its usual setting needs three (E53). If it makes the middle of the photo plain white, one photo can be too little (E51). Three photos of unlike brightness make up for that, and a photo that is too dark hardly matters (E54).
- How evenly the phone straightens a wide-angle photo. Nobody has measured what bend is left. The first reader failed at 12 pixels (E55), the newest one still reads at 40 if the bend is a smooth one (E57).
- How fast this can be on a phone. The reader is a Python script that takes one to four minutes.

One photo of `../still/show.html` answers the first question.
