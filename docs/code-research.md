# How much can one code hold? The research so far

Paused on 31 December 2026. This is the write-up, and the place to pick it up again.

## Pick it up here

**The first thing to do takes ten minutes and needs a Mac, an iPhone and nothing else.** The last change has not been on a phone.

1. Get the code and open the app's project:

   ```bash
   git checkout main && git pull
   open reader/MiniReader.xcodeproj
   ```

2. Pick the iPhone at the top of Xcode and press Cmd+R. The last change to the camera code was written without a Mac, so the build may stop on an error.
3. Open the test page on the MacBook's own screen, not an external display:

   ```bash
   open site/color/index.html
   ```

4. Under "A code that isn't a QR code", open D4 and point Bitzy at it from a little nearer than a hand's length, as long as it stays sharp. If nothing happens in three seconds, tap the three-circles button at the bottom right. Then D5, then D6. Scan D1 once as well, to see that it still opens fast.
5. Write down one line for each. If it opened, close the game: the line on the camera screen starts with `S`. If it didn't, it is the code on the card, starting with `D`. For a miss, also tap "Share the picture" and keep the picture (row D8 of `reader/TESTING.md`).

What each result means:

| Result | What it says | Do next |
|---|---|---|
| D5 opens | 9.1 KB from one picture, more than any colour code can hold. The new decoder works on a real phone. | Go for D6: "What to try next", number 1 |
| D4 opens and D5 doesn't | Compare the number after `n` with the table under "Dense codes". | If D5's was 55 or more, a phone's picture is harder than a pretend one: look at a picture of the miss. If less, the picture is the limit: number 1 |
| Neither opens, and the numbers are as high as last time (49 to 59) | The pretend photos are wrong about phones in some way not yet known. | Look at a real picture of a miss before changing anything |
| `D2` or `D1` on the card | The code or its header wasn't found: a different problem from the one worked on last. | The picture again |

To carry on with Claude, start a session on this repository and say: *"Read docs/code-research.md. Here are my results for D4, D5 and D6:"* and paste the lines.

## Where it stands

What a real iPhone has read. Everything else on this page that isn't in this table or marked as a phone result comes from pretend photos.

| Kind | The most read by a phone | What it could hold | State |
|---|---|---|---|
| Black-and-white (`tools/pack.js`) | Works; it is what the library uses | 2,854 bytes | Finished |
| Colour code (`tools/color.js`) | 2,899 bytes (Drop Blocks Plus) | 8,578 bytes | Works at small sizes. At 177 squares one of three layers read. Some codes need their layers split differently, and nobody knows why |
| Moving code (`tools/beam.js`) | 16.8 KB (Plus Arcade), first attempt | 100,000 bytes | Works. Speed and time never measured |
| Dense code (`tools/dense.js`) | 6.0 KB (D3), first picture | 10.8 KB is the biggest on the page | D1 to D3 open fast. D4 to D6 have not opened |
| Lux code (`tools/lux.js`) | 32 KB, one reading in 1.6 seconds, with another app | 34,037 bytes at the size used here | In Bitzy since 31 December 2026, not yet tried on a phone there: rows L1 to L10 of `reader/TESTING.md` |
| Nested code (`tools/nest.js`) | Never tried | 3.5 to 15 KB inside a 1 KB code, by setting | Pretend photos only, no reader in the app |
| Picture code (`tools/pic.js`) | Never tried | 1.7 KB in a 720 by 528 picture | Pretend photos only, no reader in the app |

## Dense codes

### What one is

A square of colour cells in a black frame. Each cell shows red, green and blue at 2, 4, 8 or 16 strengths, which is 3, 6, 9 or 12 bits. One cell in 16 is a colour the reader already knows; from those it learns what the camera did to the picture and undoes it. It doesn't decide each bit there and then: it works out how sure it is of each, and an error-correcting code (LDPC) mends the doubtful ones. A checksum refuses anything that still came out wrong. A very small QR code in the middle holds nothing but tells the camera a dense code is there.

### The six test codes

All are at most 375 pixels wide, the widest the owner wants, and each holds a different nano app. "Needs" is how much of each bit a picture has to carry before the reader gets it back, in pretend photos: compare it with the number after `n` on the card.

| | Size | Bits a cell | Cell | Rate | Needs, old decoder | Needs, new decoder | The phone's picture carried | On the phone (22 December, old decoder) |
|---|---|---|---|---|---|---|---|---|
| D1 | 2.6 KB | 3 | 3 px | 21/32 | | | 100 | Opened |
| D2 | 4.6 KB | 6 | 3 px | 19/32 | | | 88 | Opened |
| D3 | 6.0 KB | 3 | 2 px | 20/32 | | | 80 | Opened |
| D4 | 7.8 KB | 6 | 2 px | 13/32 | 67 | about 49 | 49 | Missed |
| D5 | 9.1 KB | 6 | 2 px | 15/32 | 72 | about 55 | 59 | Missed |
| D6 | 10.8 KB | 6 | 2 px | 18/32 | 68 | about 64 | 55 | Missed |

So, if pretend photos are right about this: D5 should open, D4 is on the edge and D6 should not. D4, D5 and D6 have the same cells, so 49, 59 and 55 are really three pictures, not three codes. The picture with 8 camera pixels to a cell carried 49 and the two with 9 carried 59 and 55, which is why nearer should help. At the edge it also depends on the bytes: two codes alike in every other way can differ by a step.

The exact lines from each round are in `reader/TESTING.md`, with what every part of a card's code means.

### What was learned, in order

1. **Evenly spaced numbers are the wrong strengths.** A lens blurs light, and a screen turns numbers into light along a curve. The codes now space their strengths by the light they give, and the reader works in light. That did not get 9 bits a cell to read.
2. **A phone smooths the colour of its pictures.** It keeps brightness sharp and colour soft, and it does that to the picture's numbers, not to light. This began as a guess that fits: red and blue landed about twice as far from their strengths as green, and when the reader was given both ways to measure, all six codes came out better as numbers. Photos others have published say the same (see "Other work that touches this"). No picture from this phone has been looked at.
3. **Counting how much a picture carries beats measuring how rough it is.** The roughness figures stop rising once cells can't be told apart. The `n` figure doesn't, and it is what showed the next point.
4. **The decoder was the weak part, not the camera.** D4 and D5's pictures carried more than their codes' rates and still missed. The old error-correcting decoder (min-sum) is a short cut that is fine when most bits are clear and poor when many are nearly a coin toss, as red and blue are. The new one (sum-product, from a table) needs much less. **It has not been on a phone.**
5. **More tries help only when the last one was close.** Each try trains on the one before. After the second, another is made only when few of the checks still fail.
6. **Slow reads are not acceptable.** Early builds took many seconds. Now a hopeless picture is given up on before the long sums, the long sums are done once on the look that carries most, there are two pictures at most, and test builds are optimised. Easy reads took 0.2 to 0.4 seconds in all on the phone.
7. **No more than 6 bits a cell for now.** One 9-bit code read once, at the third press. Nothing at 12 bits has read. Smaller cells at fewer bits hold more than bigger cells at more bits.

### Didn't help, or not worth repeating

- 16 strengths of a colour: held less than 8, even in pretend photos.
- Undoing the blur as light only.
- Stopping the tries by how fast they improve: it lost reads that a limit on failing checks keeps.
- A stricter limit on which pictures are worth trying: small codes read with only 4 or 5 to spare.
- An external display: no dense code has read from one. Why isn't known.

### What to try next, in this order

1. **Ask the camera for an unprocessed picture.** The stills come from VisionKit's `capturePhoto()`, already smoothed. A camera session of the app's own (`AVCaptureSession` with a RAW photo) would give colour nobody has smoothed, and that smoothing looks like the limit for D6 and for 9 bits a cell. It is the biggest likely gain and the most work. Not started.
2. **Look at one real picture of a miss.** Never done. It would show what this phone does, which much of the above rests on. Do it first if anything surprising happens.
3. **Add several pictures together.** Each has its own noise. The sums already produce how sure they are of each bit, so two pictures can be added before the decoder.
4. **Better error correction.** The present code needs about 8 to 9 hundredths more than its rate. A better-designed one might halve that. It changes the format, so old dense codes would stop reading.
5. **Run the pretend-photo table again** (`node tools/dense-sim.js`, about an hour). The one on the `/color/` page was counted with an older reader, and the page says so.

## Other work that touches this

| | What it is | Where to pick it up |
|---|---|---|
| 100 KB in one still picture | Whether one 375-pixel picture can hold 100 KB. In simulation it can; on photos built from measurements of real iPhone photos it doesn't yet. No real photo has been taken. Its first test needs no app build | [`research/RESUME.md`](../research/RESUME.md) |
| Lux codes | One still picture of 380 pixels, read at 32 KB by a real iPhone. The format, the reader and the tests are in another repository; `tools/lux/` and `reader/Lux/` are copies | [ba5eem/100kb](https://github.com/ba5eem/100kb), `docs/RESEARCH.md`; E85 in `research/log.md` |
| A file by moving code | Sending any file, up to 5 MB. Never built in Xcode or tried on a phone. It changed the app's moving-code reader, so an Xcode error in a `Beam` or `FileFound` file comes from there | [`docs/moving-code-pick-up.md`](moving-code-pick-up.md) |
| [Pull request 51](https://github.com/ba5eem/mini-apps/pull/51), a draft, not on main | A dense reader for bent, glary and blurred pictures. The bend and glare parts are not in the reader here and look useful, above all for the external display | Written against the reader as it was before the changes above, so it conflicts in `Dense.swift` and `tools/dense.js`. Carry the ideas over; don't take its files whole. Its "blur as light" part is already here in another form |

The first of these laid published iPhone photos of screens on the pictures they showed and measured the difference (E73 and E82 in `research/log.md`). Red and blue were about three times as blurred as brightness, and on 7 or 8 of 8 pairs the smoothing fitted better on the picture's numbers than in light. That is separate support for point 2 above.

## Moving codes

Colour codes shown one after another. Each of the three layers of each frame carries one packet, and any packets will do in any order (a fountain code), so a missed frame costs little. A real iPhone read Plus Arcade, 16.8 KB, at the first attempt. Still to measure: how long it takes, the fastest speed that works, and what happens when it is interrupted: rows M1 to M9 of `reader/TESTING.md`. For anything above about 10 KB this is the only thing a phone has read.

## Colour codes

Three QR codes on top of each other in cyan, magenta and yellow. Small ones read reliably from a screen, down to one screen pixel to a square for Orbit. Snake Plus, Doubles Plus and Mines Plus would not read until the same data was split between the layers in different places (`move` in `apps/plus.json`). Size, mask, packing and joining were checked and don't explain it, and another QR reader (ZXing) reads every layer, so Apple's reader is the suspect. Never tried on paper.

## Nested and picture codes

- **Nested**: a normal QR code whose squares are cut into cells, with the pattern of flipped cells carrying a second payload that is read up close. In pretend photos 3.5 KB reads from about 8 camera pixels to a square and 15 KB from 12.
- **Picture**: bytes hidden in an ordinary picture as faint colour changes. It read every pretend photo at medium roughness and none with a video's softened colour. Point 2 above says phone pictures have softened colour, so expect this to be hard on a real phone.

Neither has a reader in the app. Each tool file explains its format.

## Where everything is

| | |
|---|---|
| `tools/dense.js` | Makes dense codes, and the reader in JavaScript |
| `reader/MiniReader/Dense.swift` | The same reader for the app, step for step. Change both together |
| `reader/MiniReader/DensePicture.swift`, `ScannerView.swift`, `ScanScreen.swift` | Pictures in, how many are taken, and the cards |
| `tools/dense-lab/` | The bench: runs the app's reader and its tests on Linux, and tries it on pretend photos smoothed like a phone's. No Mac or phone needed |
| `tools/dense-sim.js`, `dense-cam.js` | Two more pretend cameras: a quick one for the page's table, and a slow physical one |
| `tools/check.js` | The tool's own checks (`npm run check`) |
| `reader/TESTING.md` | The phone checklist, every round of results, and what each card's code means |
| `reader/misses/` | Where pictures that didn't read go. Empty so far. The repository is public, so run `python3 research/chart/place.py` on a picture before committing it: it says whether the file gives away where it was taken |
| `tools/build-site.js` | Picks the six test codes, in `colorPage` |
| `tools/site/color.html` | The public page, with its "Not known yet" list |

How to work on the reader: write the failing test first, in `tools/check.js` or `DenseTests.swift`; change `tools/dense.js` and `Dense.swift` together; run `npm run check`, `tools/dense-lab/lab.sh test`, `types` and `ladder`; then a phone. Pretend photos have been too kind at every stage, so nothing counts until a phone has done it.

## Not known

- Which iPhone the tests were made on.
- Whether the new decoder reads D4 and D5 on a phone.
- What a phone's picture of a miss looks like.
- Why nothing dense reads from an external display.
- Whether any of this works on paper.
