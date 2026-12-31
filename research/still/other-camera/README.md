# A second pretend camera, written by a sceptic (simulated)

The claim put to the test: a square of 375 × 375 coloured cells holding 100,128 bytes, shown 375 page pixels wide on a tablet or a laptop, can be photographed by hand with an iPhone's ultra-wide camera from about 5 cm, and `../nearer/read.py` gets every byte back from that one ordinary photo. Until now it had been shown only with the pretend camera in `../nearer/close.py`, which comes from the same hands as the reader.

`camera.py` is another pretend camera, written from physics and public facts. Its writer had read the README and seven entries of the log, but none of the cameras or screen models in this folder, and not the reader's code before the camera was finished. The camera has not changed since the first photo below was read. The reader's code was read while the trials were still running, so the last few settings to vary were chosen after seeing it. The reader was not changed.

**Everything here is simulated. No real phone, screen or photo was used.**

## What the camera does

- **The screen.** Page colours are turned into the screen's own wider colours (Display P3) and rounded to 8 bits, so a red cell also lights the green stripe a little. Then real pixels: 2 × 2 a cell on a tablet at 264 an inch, or 750 drawn pixels blended down to 653 on a laptop at 224 an inch, by one of three rules (shared area, straight line, cubic), at a random place between the pixels. Upright red, green and blue stripes with dark gaps. Seen from 45 degrees the screen has about a fifth to a quarter of its light left, and its middle tones look a little lighter.
- **The lens.** Its own darkening towards the corners (0.41 at 45 degrees). Blur made of a disc and a Gaussian, longer outwards than across, lopsided near the corners, with a faint wide halo; more blur where the slanted phone is out of focus; red and blue shifted apart; a bend that goes one way and then back.
- **The hand.** A smear of 2 to 8 mm a second while the shutter is open, and the photo's rows taken one after another while the hand moves.
- **The sensor.** A red-green-blue pattern, light counted in electrons from the screen's brightness, the opening and the time, shot noise, read noise, uneven photosites, 12 bits. White gives 2,000 to 7,000 electrons in the middle of the photo and about a tenth of that at the code's corners.
- **The phone.** Colours filled in along the edges, white balance slightly off, noise reduction that keeps edges, a colour matrix slightly off, dark parts of the picture lifted, a tone curve with a toe and a shoulder, sharpening, HEIC at quality 60 with halved colour (3 to 4 MB a photo).

`camera.draw` has the exact ranges. "Mild" and "careful" are drawn at random within them. "Middle" is always the same: the middle of the careful ranges, for changing one thing at a time.

## How a trial goes

`python3 trial.py results.jsonl NOTE mild|careful|middle tablet|laptop [setting=value ...]`

Fresh bytes from the operating system, one photo, the reader in a process of its own with only the photo's name and the name of the file to write, then the two files are compared byte by byte. Every trial adds a line to `results.jsonl`, read or not, with all its settings; all 16 that were started are there. "Not kept" in the table means that the reader reported the number but the line was not saved.

## Results (simulated, one photo a line)

8 of 8 photos within the claim's own ranges came back byte for byte: 6 of 6 drawn at random (three on a tablet, three on a laptop at its usual setting) and two with the middle settings, one of them with the phone a quarter turn round. The other lines change one thing on the laptop or the tablet, with everything else at the middle of the careful ranges.

| What | Screen | Kind | Blur, middle / corner | Smear | Tipped | Electrons at white | Bits carried | Read |
|---|---|---|---|---|---|---|---|---|
| Drawn at random, as the claim says | tablet | mild | 0.98 / 1.9 | 2.0 | 4° | 5584 | not needed | yes |
| Drawn at random, as the claim says | tablet | careful | 1.20 / 2.7 | 2.6 | 7° | 2239 | 0.834 | yes |
| Drawn at random, as the claim says | laptop (area) | mild | 0.99 / 2.3 | 1.7 | 5° | 5447 | 0.789 | yes |
| Drawn at random, as the claim says | laptop (cubic) | careful | 1.13 / 2.8 | 2.9 | 6° | 2089 | 0.736 | yes |
| Drawn at random, as the claim says | tablet | careful | 1.19 / 2.8 | 4.5 | 8° | 2949 | 0.799 | yes |
| Drawn at random, as the claim says | laptop (linear) | careful | 1.17 / 2.9 | 2.5 | 7° | 2429 | not kept | yes |
| Open 1/120 of a second | laptop (cubic) | middle | 1.15 / 2.8 | 1.4 | 6° | 1046 | not kept | yes |
| Middle settings, nothing changed | laptop (cubic) | middle | 1.15 / 2.8 | 3.4 | 6° | 2510 | 0.754 | yes |
| Phone a quarter turn round | laptop (cubic) | middle | 1.15 / 2.8 | 3.4 | 6° | 2510 | 0.754 | yes |
| A softer lens | laptop (cubic) | middle | 1.55 / 3.8 | 3.4 | 6° | 2510 | not kept | **no** |
| A hand that moves 11 mm a second | laptop (cubic) | middle | 1.15 / 2.8 | 6.8 | 6° | 2510 | 0.710 | yes |
| Exposure too high (0.1% of photosites full) | laptop (cubic) | middle | 1.15 / 2.8 | 3.4 | 6° | 2510 | 0.751 | yes |
| A softer lens | tablet | middle | 1.80 / 4.4 | 3.4 | 6° | 2510 | not kept | **no** |
| A softer lens | laptop (cubic) | middle | 1.35 / 3.3 | 3.4 | 6° | 2510 | 0.696 | yes |
| Strong noise reduction | laptop (cubic) | middle | 1.15 / 2.8 | 3.4 | 6° | 2510 | 0.751 | yes |
| Exposure too high (2.2% of photosites full) | laptop (cubic) | middle | 1.15 / 2.8 | 3.4 | 6° | 2510 | not kept | **no** |

Blur is the lens alone, as a spread in photo pixels, 0 degrees and 45 degrees off the axis; the smear is how far the hand moves the picture while the shutter is open, in photo pixels. A cell is 5.8 to 6.3 photo pixels. "Bits carried" is what the reader itself reports from the known cells; the code needs 0.67 as a bare minimum.

- **What breaks it: a softer lens.** On the laptop 1.35 in the middle and 3.3 at the corners was read, with little to spare; 1.55 and 3.8 was not (8% of the bits still unsure after the reader's 14 rounds, and falling slowly). On the tablet 1.8 and 4.4 was not; nothing between that and 2.8 was tried there. One photo each.
- **What did not break it.** Less than half the light (1/120 of a second in place of 1/50, which also makes the smear shorter), a hand moving 11 mm a second (a smear longer than a cell), strong noise reduction, a quarter turn.
- **Exposure.** With the gain set so that white straight ahead is 1.35 times what the sensor's numbers can hold, only 0.1% of the photosites were full, so that line says little. At 2.5 times 2.2% were full, all of them in the bright middle, and the photo was not read. The reader stopped after its 14 rounds with 1.9% of the bits unsure and still falling, so more rounds might have got there; that was not tried. A photo that is too bright in the middle is a likely mistake for a real phone, because from this near the code's corners get about a tenth of the light of its middle.
- **The laptop is the weak screen.** At careful or middle settings it carried 0.74 to 0.75 of the bits, the tablet 0.80 to 0.83.

## The reader

- **Nothing leaks.** `strace` on one trial shows the reader opening the photo, its own source files, a compiled copy of its own inner loop, and system files; no other data file and no network. The bytes were random and the settings were known only to the process that made the photo.
- It learns the blur, the colours, the tone curve and the light from the photo itself, by way of the known cells, and that is why a camera it had never met did not upset it.
- It does lean on some things: white page all round the code, all four sides inside the photo, and a first guess at the light made with a 13 mm or 24 mm lens in mind.

## What it leaves out

- How a real phone really processes a close-up of a screen: several frames merged into one, brightness evened out by what it takes the picture to be, colours filled in by a trained program. This is the biggest unknown.
- The phone picking the camera, the focus and the exposure by itself, and the person hitting the distance.
- Flicker of the screen, dust, finger marks, a film on the glass, light and the phone's own shape mirrored in the screen.
- An OLED screen's layout, a dark page, anything but white beside the code.
- The blur, the noise reduction and the sharpening are guesses. Nobody here has measured this lens 45 degrees off its axis at 5 cm.

One photo a line is not a rate.
