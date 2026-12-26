# The one reader for still codes

**Everything here is simulated.** The photos are pretend ones. No real phone has photographed one of these codes, and nothing on the site or in the app uses this.

```bash
python3 read.py photo.heic out.bin              # .heic .jpg .png, or a raw .dng
python3 read.py 1.heic 2.heic 3.heic out.bin    # several photos of the same code, read together
```

**Checked by another since** (`check/results.txt`, E62 in `../../log.md`). It read 9 of 11 fresh photos, the readers before it 7, and nothing was lost. Three things below don't hold. On screens that show the page pixel for pixel it carries fewer bits than `../crooked/`, so "p100 close-ups did not get worse" is true of what was read and not of what was carried. The net step is not judged fairly: the judging cells had a say in the map underneath. And that step was kept once in the check, and helped. The text below is left as its maker wrote it.

It reads both codes of 100,000 bytes (p100 and k100), from about 5 cm with the 0.5× camera or from 20 cm with the main one. It is given the photo files and nothing else. Which code it is, how far away the phone was, whether the screen shrinks the page and whether the photo is bent, it finds out from the photo. It needs numpy, scipy, Pillow and pillow-heif, and is quicker with a C compiler.

**It read all twelve codes it was tried on.** That is one try a line, so it is no rate. Same photos for both readers; before is `../crooked/` for p100 and `../final/` for k100. The numbers are how much of the known cells came back when the error-correcting code was first asked, then the seconds. p100 needs 0.668 and k100 0.751; the rounds that follow can still make up for a little less.

| Seed, code, taken from | Screen | Put in | Before | Now |
|---|---|---|---|---|
| 1001, p100, 5 cm | usual Mac | nothing | yes, 0.78, 119 s | yes, 0.81, 163 s |
| 1002, p100, 5 cm | usual Mac | a bend, `wave=12` | yes, 0.74, 163 s | yes, 0.78, 231 s |
| 1003, p100, 5 cm, three photos | tablet | everything at once | yes, 0.80, 277 s | yes, 0.72, 323 s |
| 1004, k100, 5 cm | usual Mac | nothing | yes, 0.79, 241 s | yes, 0.79, 198 s |
| 1005, k100, 5 cm | usual Mac | a bend, `wave=12` | **no**, 0.71, 492 s | yes, 0.81, 258 s |
| 1006, k100, 20 cm | exact Mac | nothing | yes, 0.77, 253 s | yes, 0.77, 180 s |
| 1007, k100, 20 cm, three photos | tablet | nothing | yes, 0.750, 498 s | yes, 0.750, 467 s |
| 702, p100, 5 cm | usual Mac | a strong ripple, `ripple=6` | **no**, 0.46, 402 s | yes, 0.73, 194 s |
| 1010, p100, 5 cm | usual Mac | the same, a fresh photo | **no**, 0.49, 294 s | yes, 0.76, 241 s |
| 114, p100, 5 cm, three photos | usual Mac | everything at once | yes, 0.64, 571 s | yes, 0.69, 448 s |
| 111, p100, 5 cm, three photos | usual Mac | everything at once | **no**, 0.61, 720 s | yes, 0.65, 566 s |
| 1008, k100, 20 cm, a raw photo | exact Mac | nothing | not tried | yes, at once, 45 s |

- **p100 close-ups did not get worse**: all that `../crooked/` read are still read, and so are three it could not read: 702 and 1010, the ripple, and 111, everything at once. From one photo a read takes about 45 to 70 seconds longer. The likely reason is the step that works on single pixels: it puts the real pixels of a screen that shrinks the page in between, which `../crooked/` leaves out unless it is told to. That is also the likely reason why it gets more out of 111 and 114. Neither was tried by itself.
- **k100 from 20 cm on a tablet only just works.** 1007 carried 0.7502, less than the code needs, and came out after 25 rounds. The reader before did the same. The map is probably not what is missing: the known cells turned down every finer one.
- 702, 1002 and 1005 are the photos the map was worked out on. 111 and 114 were picked because `../crooked/` had failed or only just managed there. The rest were fresh.

"Everything at once" is `all` with `time=.0083`, as in `../nearer/verify/`: noise taken out by the phone, softer red and blue, brightness evened out in places, glare, a small bend and a short exposure. In 702, 111 and 114 the "before" was measured by others on the same photos (`../crooked/check/`, `../worst/`).

## What it does, in order

1. **Opens the photo** and finds the four sides of the code. What lies outside them is thrown away.
2. **Tells which code it is** and which way up, by the known cells: one cell in 32 has a colour the reader knows beforehand.
3. **Finds the place of every cell** with the known cells alone, before anything is guessed. This is `places.py`, and it is what is new here:
   - The picture is cut into patches, and in each the known cells are looked for up to four cells to every side.
   - What the patches found is made into a map in two ways: one smooth surface, as a lens bends a picture, and a net of 15 × 15 points, which may have any shape. The better one is taken.
   - From there the map is made finer by following the slope of the picture, with smooth surfaces and then with the net.
4. **Guesses every cell**, works out the phone's tone curve, and makes the map finer with the guesses. Twice.
5. **Asks the error-correcting code.** If the SHA-256 matches, that was all.
6. If not, **goes back to the single pixels** of all the photos. The known cells say whether the screen shrinks the page. Then every cell is judged with all its neighbours in view, in rounds with the error-correcting code.

Steps 1, 2 and 4 to 6 are those of `../final/`, which is imported and not changed. Step 3 started from `../crooked/`.

| File | What it is |
|---|---|
| `read.py` | The reader: the order of the steps |
| `places.py` | Step 3 |
| `lean.py` | The same sums as in `../final/`, with less memory |
| `trial.py` | Makes a code and photos of it, runs readers on them, compares the bytes |
| `results.txt` | Every trial |

## Why it is built on `../final/`

`../crooked/` cannot read k100: that code needs the single pixels, and its chained error-correcting code. `../final/` has both, and only the map was weak. So the map moved, not the rest.

## The four mends

**1. A fair check for the map.** In `../crooked/` the cells that judged a new map had helped to make it, and a checker found that they said yes 100 times out of 100. Now the known cells are split into four parts. Each part is judged on a map that was fitted without it, and a new map is kept only if it is better by three times the doubt. It does say no now: on the seven photos without a bend (1001, 1004, 1006, 1007, 1008) it turned down the orders 6, 7 and 8 and the net every time (`results.txt` has every vote). Making four whole maps besides the real one was tried first; it was fair too, but took 68 seconds a photo. Now only the search makes four, and the finer steps are worked out four times from the same slopes: 17 to 29 seconds for the whole map.

**2. The strong ripple** (seed 702, `ripple=6`: rows and columns that swing by up to six camera pixels, which no lens does). In `../crooked/` the patches had to agree with a smooth surface, and no smooth surface has that shape. Now their findings may also go straight on to the net. How far the map was off before the first guess, in cells, a constant shift left out:

| | On average | At worst |
|---|---|---|
| The four sides alone | 0.762 | 1.38 |
| Patches on a smooth surface | 0.679 | 4.28 |
| Patches on the net | 0.067 | 0.30 |
| `../crooked/`, when it was done | 0.577 | 5.65 |

The mend was worked out on that photo. A fresh one (1010, the same ripple, another hold) was then read at the first try, and there the map was off by 0.063, at worst 0.22.

**3. k100.** It was thought to have half as many known cells as p100. That is a mistake in `../crooked/README.md` ("one cell in sixteen"): both have one in 32, 4,301 cells, and p100 only comes to 100,128 bytes that way. So the search and the net have as much to go by in k100. With `wave=12` the held-back cells left over 0.73 of what they vary before the search, 0.07 after it, and 0.06 after the finer steps.

**4. Memory.** A read of one photo needs about 1.25 GB in place of 2 to 3, and of three photos 1.4 to 1.6 GB in place of 2.4 to 3.8. The biggest savings: the photo stays as the whole numbers from the file, and only the piece round the code is turned into light; sums over all pixels are done in pieces and in single precision; the sums of one look are thrown away before the next. The new sums were compared with the old ones and agree to about 1e-8.

## Not known

- **Anything about a real photo.** No one has taken one. The pretend camera and this reader were written by the same hands, and may share mistakes.
- How often it reads. Each kind of photo was tried once or twice.
- One photo of p100 on a usual Mac with everything at once (`all`). `../crooked/` could not read that; it was not tried here.
- k100 from near on a tablet or a phone's screen, and k100 with everything at once.
- **The net after the first guess has never been of use.** It was offered three times for each of 20 photos and never kept. It costs a few seconds and could go. The net in the search is another matter: it is what reads the ripple.
- The limit of three times the doubt was picked by looking at three of the photos above, not worked out.
- A bend so sudden that patches about 50 cells wide can't follow it: a tear, or rows that slid. `trial.py` can make them, but none was tried.
