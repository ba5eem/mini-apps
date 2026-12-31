# An attack on the desk monitor claim

**Everything here is simulated.** No real phone, monitor, TV or photo of a code was used. Numbers that others published are in `sources.txt`.

The claim (`../README.md`): 100,128 bytes, shown 375 page pixels wide on an ordinary 24 or 27-inch 1080p monitor, come back from one ordinary photo taken by hand with an iPhone's ordinary 1× camera from 15 to 20 cm. Whoever wrote this check made none of it and tried to break it.

## What came out

**On a 1080p monitor at 100% the claim holds in the simulation, within limits.** It was tried with a second pretend camera and a second pretend monitor, whose code shares nothing with the maker's. Both cameras use the same published numbers for the phones, so if those are wrong, both are wrong. It was hard to break. What breaks it is a soft lens on a phone that cannot focus nearer than 20 cm.

| Part | What | Read |
|---|---|---|
| A | The other camera, monitors, a careful person's photo and the bad end of what is likely | 15 of 15 |
| A | The same, a 4K TV | 1 of 1 |
| B | The maker's camera with all its flaws, fresh numbers, 24 and 27 inches | 6 of 6 |
| C | One thing worse than usual, 24 and 27 inches | 15 of 15 |
| D | The mended reader, a light that flickers, but not deeply | 3 of 3 |
| E | Windows at 125% on a laptop, drawn as `../../show.html` draws it | **0 of 3** |
| E | Windows at 150% on a 27-inch 4K monitor, drawn as `../../show.html` draws it | 2 of 2 |
| H to J | Several bad things together, to find the limit | 18 of 20 |
| K | Deep flicker, 200 times a second at 1/120 s, two holds: the reader as it is | 1 of 2 |
| K | The same two holds: the mended reader | 2 of 2 |

A to D are `count.jobs`, E is in `more.jobs`, H to J are `third.jobs`, K is `fifth.jobs`. Each list was written before it was run, and every line is in `results.txt`. No wrong bytes ever came back. These are single tries, picked to be hard, so they are no rate.

One line of the count gave no photo, because this camera can't make the size it asked for (24 megapixels). It was run again at a size it can make, as the first line of the third list.

## The second camera

`camera.py` is the pretend camera of `../../other-camera/`. Its writer says there that they had read none of the other cameras or screen models here. It was given the 1× lens, and a monitor was written for it here. It has its own screen, lens, noise, tone curve and sharpening. It fills in the colours along edges, and does not simply average neighbours. Its monitor has flaws that `../flaws.py` does not have, and flaws of another shape:

- an LCD's change of voltage from column to column, which a short photo catches
- a Mac's change into the monitor's own colours, with rounding
- a night light that takes away blue
- contrast set too high
- a flipping 6-bit panel with another pattern, and a flicker with soft edges
- lamp light on one side.

"Hard" means all the likely flaws at their bad end: a blur of 1.1 to 1.35 in the middle and up to 1.8 at the sides, 3 to 11 degrees tipped, 120 to 200 nits, a hand of 3 to 8 mm a second.

**The two cameras agree.** For the 14 Pro type at 24 inches the first look carried 0.64 to 0.66 of the known cells' bits in the four hard photos of the count here. In the maker's photos with all flaws it was 0.58 to 0.64, and in four fresh ones made here with that same camera 0.58 to 0.62. The code needs 0.668, and slow rounds made up the rest every time: one round here, three to six there. The 13 type was read at the first look at 24 inches in both.

**In one thing they don't.** The maker's rule, that 4.3 camera pixels to a square are read at the first look and 3.6 to 3.8 need slow rounds, is only that camera's. Here 3.7 was often read at once. And one photo with 6.1, from a 27-inch monitor with the 13 type, took two rounds. The likely reason is that the code's corners are then nearly 29 degrees off to the side, where the lens is softer.

One line of code, `paired`, was added to `camera.py` while the count was running, when its first two parts were nearly done. It does nothing unless it is asked for, and no line of the count asks for it.

## Where the simulation is kinder than a real phone

1. **The lens.** This is the weak spot.
   - The maker's lens is never softer than 1.2 in the middle, except in four lines. With the 14 Pro type at 24 inches the maker's limit lies between 1.35 and 1.5. Here 1.5 was read three times of three, after one to eight slow rounds, and 1.7 was not. In the maker's camera with all its flaws 1.35 was read after 13 slow rounds and 1.5 was not, so that limit stands on a second hold.
   - This project has measured real photos of screens (E38): **about one in six was softer than 1.5**. Those weren't even taken from the nearest focus. `../README.md` doesn't say so. So with a 14 Pro at a 24-inch monitor some photos will fail for the lens alone. How many isn't known.
   - The same lens of 1.7 was read at 27 inches, and with the 13 type. Three photos of it read together at 24 inches were read too. One try each.
2. **A lens that focuses on a bowl.** Owners of a 15 Pro and a 17 Pro complain that flat paper is sharp in the middle and soft at its edges (forum posts, low trust, `sources.txt`). `../trial.py` has a flat plane of focus. A full bowl, where the lens is sharp only at one distance from itself in every direction, was read 4 times of 4, two of them with all the rest at its bad end. A lens could be worse than that.
3. **Standing too near.** 1 cm nearer than the 14 Pro type can focus, and 0.8 cm for the 13 type: both read at once. The squares get bigger, and that makes up for the blur.
4. **A lens that is sharper than "careful".** In this camera a sharp lens (0.6) is worse than a middling one at 3.7 camera pixels to a square: 0.71 of the bits and not 0.82. The likely reason is false colours, because the stripes come through and only every second photosite sees red or blue. In the maker's camera it is the other way round: 0.80 with a sharp lens (0.7, one photo) against 0.58 to 0.64. So the two cameras don't agree on this, and how a phone fills in the colours decides it. Read 4 times of 4 here.
5. **What the phone does to a photo.** Strong noise reduction, a strong second tone curve and strong sharpening, all together with the hard settings: read with the 13 type at once, with the 14 Pro type only after 30 slow rounds. That is on the edge. "Pixels in pairs across", which E38 saw in real photos, was read 3 times of 3. What a real iPhone does to such a pattern is still the biggest thing nobody knows.
6. **The rest was checked and is fair, or on the hard side.** The sizes of the real pixels, the focal lengths, how far off the axis the corners lie and the light on the sensor were worked out again (`geometry.txt`) and agree to about 1%, the light to 7%. Its colour stripes are narrower than real ones, which is on the hard side.

## Mistakes and gaps in `../README.md`

- **"Windows at 125% or 150% stops it: 0 of 6" is not what our own page does.** `../../show.html` doesn't draw 375 page pixels there. It draws whole real pixels, and 99.3% or more of them are exactly right (`page.txt`, measured in Chromium without a screen).
  - At 150% each square is 2 × 2 real pixels, and the code is 500 page pixels wide. On a 27-inch 4K monitor that is the same as at 200%. It was read, 2 of 2.
  - At 125% each square is one real pixel, and the code is 300 page pixels wide. On a 15.6-inch laptop that is 0.18 mm, too small: 0 of 2 with the 13 type from 15 cm, 0 of 1 with the 14 Pro type from 20 cm. One of them carried 0.71 at its best, so it was close.
  - So 125% stops it, and 150% doesn't. But neither is 375 page pixels wide any more. The page also shows a warning at 150% that isn't right for the way it draws.
- **The page sends people to the wrong camera.** `../README.md` says to show p100 with `../../show.html` and to use the 1× camera. On that page p100 stands under "up close, with 0.5×", and its advice for other phones is another code (k100) from 20 cm. k100 was not tried on a monitor by anybody.
- **24 megapixels.** The 15, 16, 17 and Air save photos of 24 megapixels unless told otherwise (Apple). `../trial.py` makes 12 for all of them, and `../README.md` doesn't mention it. A pretend 24-megapixel photo with the 14 Pro's lens carried 0.97 where the same hold at 12 carried 0.82. The hold that a lens of 1.7 was too soft for was read with the same lens at 24 megapixels, after 5 slow rounds. It is a crude stand-in: the phone works out such a photo from several, and whether it does so from its nearest focus isn't known.
- **"A light that flickers stops the reader" is a little too strong.** It can. On for 30% of the time, 200 times a second, and the photo open for 1/120 s: with the 13 type the code wasn't found, with the 14 Pro type another photo was read after 3 slow rounds. Open for a little longer (1/87 s), the bands are shallow, and a third photo was read at once. So part D above says little about the mend, and part K was added. In part K the mended reader read both.
- **One wrong number in the maker's report**, not in `../README.md`: one flaw at a time, 14 Pro type, "21 of 35". The files hold 36 such lines with 23 read, or 21 of 34 without the two that have no single flaw.
- Everything else that was looked up holds. The 60 lines of the count are all there, 39 read. `../results.txt` is what `../table.py` makes of the files. The numbers in the tables agree with the files. Two photos of the count made again gave the same result to the last digit. Seven of eight sources that were opened again say what `../sources.txt` says, and the eighth did not open.

## No leak

The reader gets the photo and nothing else. `strace` wrote down every file it opened while it read one of the maker's photos, with the true bytes lying one folder above, as `../trial.py` leaves them. It opened the photo, its own source files, system files and a compiled copy of its inner loop. It never opened the true bytes, never listed a folder of photos and used no network.

In the trials here the reader ran in an empty folder with only the photo, and the true bytes were taken away before it started. They were fresh from the operating system each time.

## What to tell people

Use a 27-inch 1080p monitor with the display and the browser at 100%. A 24-inch one will do for a phone that focuses at 15 cm. A 4K monitor or a 4K TV at 200% will do too. Set it bright. Turn Macro Control off (wrong, put right later: leave it on and tap the small flower that appears). Come as near as the 1× camera focuses and take three photos, because a soft one is likely now and then. Leave the photo at 24 megapixels if the phone makes such photos (tried twice, in a crude simulation). A laptop at 125% is not worth the try, and neither is a 1080p TV with the reader as it is.

## Not tried

- Anything real. One real photo is worth more than all of this.
- A 1080p TV, a 1440p monitor and Windows' own blending were not tried again. The maker's failures there, and the mend for the TV, are taken as they are.
- 48 megapixels, raw photos, a dark room, reflections of a lamp's shape, a monitor turned on its side, screens with a fourth white stripe.
- The two cameras were written by different hands, but both are guesses about the same unknown phone.

## What is here

| File | What it is |
|---|---|
| `camera.py`, `trial.py` | The second camera in front of a monitor, and whole reads with it |
| `count.jobs`, `more.jobs`, `third.jobs`, `fourth.jobs`, `fifth.jobs`, each with its `.jsonl` | The lists and what came out. Part F in `more.jobs` is two of the maker's lines made again, G is a photo like those of part A |
| `dev.jsonl` | The one photo made to see that the camera works. Not counted |
| `results.txt`, `table.py` | Every trial in one table |
| `geometry.py`, `geometry.txt` | The sizes, the light and the stripes worked out again |
| `page.js`, `page.py`, `page.txt` | What `../../show.html` really draws at each display scale |
| `sources.txt` | What was looked up |
