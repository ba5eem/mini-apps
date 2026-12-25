# The 2× button from 20 cm

**Everything here is simulated.** The photos are pretend ones and so are the screens. No real phone has photographed one of these codes, at 2× or any other way, the reader has never run on a phone, and nothing on the site or in the app uses this. What others published about the phones is in `sources.txt`, each fact with where it comes from and how far to trust it.

**NOT COMPLETE YET:** `count-three.jobs` and `more.jobs` were still running when this was written. The lines marked "not back yet" below have no result.

An iPhone 14 Pro, and every iPhone from the 15 on, has a main camera of 48 megapixels. Its 2× button saves the middle 12 megapixels, one photosite of the sensor to a pixel (published by Apple). From the same 20 cm a cell of the code is then twice as many camera pixels wide as at 1×. Here that is 4.3 to 5.8, where the 1× camera has 2.2 to 2.9 (computed in `trial.py`). The close-up from 5 cm has about six. A pixel of a 2× photo is called a **fine pixel** below.

The question: **is that enough to read 100,000 bytes from a laptop, a tablet or a phone, without going as near as 5 cm?** The code is p100: 375 × 375 cells, one page pixel each, 100,128 bytes, in one ordinary photo, read by `../reader/read.py` unchanged.

## The answer

**Not settled. It hangs on how sharp a real 2× photo from 20 cm is, and nobody has measured that.** The simulation reads the code on one side of what real photos suggest, and fails on the other.

- **With the lens that the count calls careful, it works on most small screens.** 12 of 15 photos with all the camera's flaws in them were read. A MacBook at its exact setting: 2 of 2, at the first look. A tablet: 3 of 3. A MacBook at its usual setting: 3 of 3, but only after five to seven slow rounds. Another phone's screen: 2 of 3. A 24-inch monitor: 2 of 2. A 15.6-inch laptop at 125%: 0 of 2.
- **The 1× camera from the same place read nothing**: 0 of 5 on the same holds, at 12 megapixels.
- **A softer lens stops it.** One and a half times as soft as the 1× lens, each counted in its own pixels: 3 of 6. With the lens itself exactly twice as soft: 0 of 4, and then the first look carries hardly more than at 1× (0.30 against 0.25 on a tablet). That is what E36 found with the old reader, and it still holds.
- **What limits it is colour, not brightness.** On a tablet the green of the known cells came back nearly whole (0.91 to 0.99 of its bits), red 0.57 to 0.66 and blue 0.48 to 0.58. Behind the 2× button a patch of one colour covers four photosites, so red and blue gain least. How wide an edge between two colours is in a real 2× photo is the least known number of all. See "How sharp is a real 2× photo" below: the careful lens may be too kind there.
- **A 24-megapixel photo at 1×**, which a 15 or later saves unless told otherwise, did nearly as well in two rough stand-ins: 10 of 11.
- **On a 24-inch monitor** the 2× photo from 23 cm was read at once with the careful and with the soft lens, 3 of 3, where the 1× photo from the same place was not read. That is the weak case of E64, a phone that focuses no nearer than 20 cm. One very sharp photo of a flawless monitor was not read.

So this is a thing to try with a real phone, not a thing to promise. One pair of real photos from the same place, one at 1× and one at 2×, would tell more than all the lists here.

## The count

`count.jobs` was written before anything of it was run. Every line is here, read or not: 55 photos or sets of photos, 30 read. The list holds many things that were meant to fail, so 30 of 55 is no rate.

"Careful", "soft", "likely", "honest" and "bad" are lenses, explained in the next part. "All" is all the camera's flaws together, as in `../worst/` and `../desk/`, and the focus off by up to 5 mm. "Cheap" is the likely flaws of a cheap screen (`../desk/flaws.py`). The phone is held by hand, 20 to 23 cm away, tipped by up to 10 degrees. "First look" and "slow rounds" are explained under the table.

| Part | Screen | Camera | Lens and flaws | Read | First look | Slow rounds, where read | Camera pixels to a cell |
|---|---|---|---|---|---|---|---|
| A | MacBook, exact setting | Pro at 2× | careful, all | 2 of 2 | 0.77, 0.82 | 0 | 5.8 |
| | MacBook, usual setting | | | 3 of 3 | 0.56 to 0.57 | 5 to 7 | 5.2 to 5.5 |
| | Tablet | | | 3 of 3 | 0.65 to 0.74 | 1 to 2 | 5.1 to 5.2 |
| | Another phone | | | 2 of 3 | 0.46 to 0.61 | 4 and 6 | 4.3 to 4.5 |
| | 15.6-inch laptop at 125% | | careful, all, cheap | **0 of 2** | 0.62, 0.64 | | 4.9 |
| | 24-inch monitor | | careful, all, cheap | 2 of 2 | 0.83, 0.86 | 0 | 6.8 |
| B | MacBook, exact setting | Pro at 1×, 12 megapixels, the same holds | careful, all | **0 of 1** | 0.33 | | 2.9 |
| | MacBook, usual setting | | | **0 of 1** | 0.21 | | 2.6 |
| | Tablet | | | **0 of 1** | 0.25 | | 2.5 |
| | Another phone | | | **0 of 1** | the code was not found | | 2.2 |
| | 24-inch monitor | | careful, all, cheap | **0 of 1** | 0.54 | | 3.4 |
| C | MacBook, exact setting | Pro at 2× | soft, all | 1 of 1 | 0.66 | 2 | 5.8 |
| | MacBook, usual setting | | | **0 of 1** | 0.43 | | 5.2 |
| | Tablet | | | 1 of 1 | 0.57 | 5 | 5.1 |
| | Another phone | | | **0 of 1** | 0.44 | | 4.5 |
| | Laptop at 125% | | soft, all, cheap | **0 of 1** | 0.45 | | 4.9 |
| | 24-inch monitor | | soft, all, cheap | 1 of 1 | 0.84 | 0 | 6.8 |
| D | Exact, tablet, phone, laptop at 125% | Pro at 2× | likely, no flaws | 4 of 4 | 0.79 to 0.93 | 0 | 4.5 to 5.8 |
| | MacBook, usual setting | | | 1 of 1 | 0.69 | 1 | 5.2 |
| | 24-inch monitor | | | **0 of 1** | 0.74 | | 6.8 |
| | MacBook, usual setting | | honest, no flaws | **0 of 1** | 0.58 | | 5.2 |
| | Tablet | | | 1 of 1 | 0.83 | 0 | 5.1 |
| | Another phone | | | 1 of 1 | 0.68 | 10 | 4.5 |
| E | All six screens | Pro at 2× | bad, all (cheap on the last two) | **0 of 6** | 0.20 to 0.46 | | 4.5 to 6.0 |
| F | MacBook, usual setting | 15, 16, 17 or Air at 2×, 20 cm | careful, all | 1 of 1 | 0.54 | 9 | 5.4 |
| | Tablet | | | 1 of 1 | 0.73 | 1 | 5.3 |
| | Another phone | | | 1 of 1 | 0.65 | 3 | 4.8 |
| | Laptop at 125% | | careful, all, cheap | **0 of 1** | 0.71 | | 5.2 |
| | MacBook, usual setting | the same at 1×, 12 megapixels | careful, all | **0 of 1** | 0.21 | | 2.7 |
| | MacBook, usual setting | at 2× from 18 cm | careful, all | **0 of 1** | 0.59 | | 6.5 |
| | Another phone | at 2× from 16 cm | careful, all | 1 of 1 | 0.80 | 0 | 6.3 |
| G | MacBook, exact setting | Pro at 2×, the code k100 | careful, all | 1 of 1 | 0.91 | 0 | 5.8 |
| | MacBook, usual setting | | | 1 of 1 | 0.64 | 4 | 5.2 |
| | Tablet | | | 1 of 1 | 0.87 | 0 | 5.1 |
| | Another phone | | | 1 of 1 | 0.69 | 4 | 4.5 |
| H | Usual MacBook, tablet, phone | Pro at 2×, three photos read together | bad, all | **0 of 3** | 0.19 to 0.31 | | 4.5 to 5.2 |

**First look.** One cell in 32 is known to the reader beforehand. Their colours tell how much of the code the photo carries. p100 needs 0.668 and k100 needs 0.751. If the first look carries clearly more, the code is read at once, in about a minute. If it carries less, slow rounds with the error-correcting code can make up for it, here down to about 0.5. More than the code needs is not always enough: the laptop of part F carried 0.71 and was not read. One to three tries a line, so "3 of 3" is not a rate. It only says the thing isn't rare.

**Three notes on the table.**

- A MacBook at its usual setting is the weak one among Apple's screens, at 2× as it was in the close-up. It draws the page a little smaller than its pixels, and that blurs every cell before the camera sees it. A sharper lens did not help there: the honest lens was not read, and the careful one with a lens blur of 0.7 in place of 1.0 took 12 slow rounds in place of 7 (`break.jobs`).
- The monitor with the likely lens and no flaw at all was not read, though the same hold was read at once with the careful and the soft lens and a cheap monitor's flaws. That photo was looked at: it shows the screen's red, green and blue stripes one by one, and the sensor's colour pattern makes false colours of them. One try. Whether a cheap monitor's blur mends it was not tried. `../desk/check/` saw the same with its own camera at 1×.
- k100 is the other code of 100,000 bytes (100,146). It has 16 levels of green and 4 each of red and blue, where p100 has 8 of each. On a MacBook at its exact setting and on a tablet it was read at once, with more to spare than p100 on the tablet (0.87 where it needs 0.751). That fits what limits the 2× photo, which is red and blue.

## Three photos read together

The rule was written at the end of `count.jobs` before anything was run: every line of parts A, C and F that one photo did not manage is tried again with three photos (`count-three.jobs`, made by `three.py`). Eight lines.

| Screen | Camera | Lens and flaws | One photo | Three photos | Reader's time |
|---|---|---|---|---|---|
| Laptop at 125% (hold 6041) | Pro at 2× | careful, all, cheap | not read, 0.62 | **read** after 3 slow rounds | 484 s |
| Laptop at 125% (hold 6042) | Pro at 2× | careful, all, cheap | not read, 0.64 | **read** after 2 slow rounds | 333 s |
| Another phone (hold 6032) | Pro at 2× | careful, all | not read, 0.46 | **read** after 20 slow rounds | 837 s |
| Laptop at 125% | 15, 16, 17 or Air at 2× | careful, all, cheap | not read, 0.71 | **read** at once | 154 s |
| MacBook, usual setting | the same, from 18 cm | careful, all | not read, 0.59 | **read** after 1 slow round | 362 s |
| MacBook, usual setting | Pro at 2× | soft, all | not read, 0.43 | not read | 959 s |
| Another phone | Pro at 2× | soft, all | not read, 0.44 | not read | 480 s |
| Laptop at 125% | Pro at 2× | soft, all, cheap | not read, 0.45 | not read | 534 s |
| Usual MacBook, tablet, phone (part H of the count) | Pro at 2× | bad, all | not read, 0.20 to 0.32 (part E) | not read, 0 of 3 | |

**5 of 8.** With the careful lens every line that one photo left unread was read from three: 5 of 5. With the soft lens none was: 0 of 3, and with the bad lens 0 of 3. So three photos mend a photo that falls a little short. They do not mend a lens that is too soft: there the three photos together carried 0.50 to 0.53 where 0.668 is needed.

Taken together, with one photo or, where that failed, three: with the careful lens and all flaws every hold at 2× was read in the end. That is 15 of 15 holds for the Pro (part A) and 6 of 6 for a 15, 16, 17 or Air (part F). It says nothing about how often, and it holds for the careful lens only. The price is time: three photos took the reader 2.5 to 16 minutes on this computer, and nobody has made it fast.

## How sharp is a real 2× photo?

This decides everything above, so here is what each lens stands for and what is known about real photos. Nothing below is a 2× photo of a screen: none was found.

| | In the pretend camera | Brightness: all of it as one blur, in fine pixels | An edge between two colours, in fine pixels | Softer than the careful 1× lens, each in its own pixels |
|---|---|---|---|---|
| Likely | the ordinary colour pattern, lens blur 1.0, colour blurred by 1.4 more | 0.9 | 1.8 | 0.9 times |
| Honest | colour patches of 2 × 2 photosites as on the real sensor, lens blur 0.7 | 1.2 | 1.5 | 1.1 times |
| **Careful** | patches of 2 × 2, lens blur 1.0, colour blurred by 1.5 more, noise reduction | 1.3 | 2.1 to 2.3 | 1.2 times |
| Soft | patches of 2 × 2, lens blur 1.5, colour blurred by 2.0 more, noise reduction | 1.6 | 2.7 to 2.9 | 1.5 times |
| Bad | patches of 2 × 2, lens blur 2.0, colour blurred by 2.5 more, 1/240 s, a smaller file, held loosely | 1.95 | wider than the measure can find, over 3 | 1.8 times |
| Real: eight published 24-megapixel photos of a printed chart, at 1× | | 0.8 to 1.3, middle 0.95 | 1.5 to 3.2, middle 2.6 | |
| Real: seven published 48-megapixel raw photos (E39) | | sharpest edges 1.0 to 1.9 | not measured | |

The pretend numbers are simulated: a drawn star and drawn colour patches through the pretend phone's own steps, with no screen (`quad-test.txt`, `colour-more.txt`, `colour-all.txt`). The real ones were measured in this project on photos that others published (`chart.txt`, E39). The lens blur grows towards the sides, but the code's corners are only 12 to 15 degrees off the axis at 2×, so it grows little across the code.

**Brightness.** The careful lens is as soft as the softest of the eight chart photos, and the soft lens is softer than all of them. That looks safe. It is not as safe as it looks: those are 1× photos from an ordinary distance, in a dim room, and not 2× photos from the nearest the lens can focus. E39's raw photos reach 1.9, which is the bad lens. One owner of a 16 Pro finds a flat page soft at 20 cm (a forum post, low trust).

**Against 1×.** How much softer a 2× photo is than a 1× photo, each counted in its own pixels, has three hints. All are from photos that others published, and none is of a screen (`sources.txt`, part 7). One pair from a 14 Pro, as the phone saved them: 1.2 times. Raw photos, E38 against E39: about 1.4 to 1.5 times. The chart photos: 1.6 to 2.6 times, but there the 24-megapixel ones were taken in far darker light. The careful lens stands for 1.2, the soft one for 1.5, and at 2 nothing is gained over 1×.

**Colour.** This was looked at after the count, when the first look showed that red and blue are the limit. There are two ways to read the one measurement there is, and they disagree.

- In all ten chart photos an edge between colours is 1.1 to 2.3 pixels of the file wide, whether the file has 12 megapixels or 24. If a 2× file is like that in its own pixels, the careful lens (2.1 to 2.3) is at the soft end and the count stands.
- Counted in photosites, the eight 24-megapixel files have 1.5 to 3.2, middle 2.6. If that is what a 2× photo has, the careful lens is sharper in colour than 11 of those 15 readings. `sources.txt`, part 8, says the careful lens has "colour softer than most". By this reading that is wrong.

Which of the two holds for a 2× photo is not known. The measurement is weak besides: 5 to 35 edges a photo. So part P of `more.jobs` tries the second reading: the careful lens with the colour blurred until its edges are 2.7 wide.

| Part | Screen | Code | Lens and flaws | Read | First look | Slow rounds |
|---|---|---|---|---|---|---|
| P | Tablet | p100 | careful, all, colour edges 2.7 | not back yet | | |
| | MacBook, usual setting | p100 | the same | not back yet | | |
| | Another phone | p100 | the same | not back yet | | |
| Q | Tablet | k100 | careful, all, colour blurred twice as much as careful | not back yet | | |

For part Q: with that colour blur p100 was not read on this hold (first look 0.47, `break.jobs`).

## How much is to spare

The first look, with the same reader each time. The close-up and the monitor at 1× are from `../desk/README.md` (E64).

| | First look | At its best in the slow rounds |
|---|---|---|
| Needed for p100 | 0.668 | 0.668 |
| Close-up from 5 cm, 0.5× camera | 0.51 to 0.62 | 0.79 to 0.91 |
| 24-inch monitor, 1× from 15 cm | 0.83 to 0.87 | not needed |
| 24-inch monitor, 1× from 20 cm | 0.58 to 0.64 | 0.75 to 0.78 |
| **2×, careful lens, all flaws:** MacBook, exact setting | 0.77, 0.82 | not needed |
| Tablet | 0.65 to 0.74 | 0.78 to 0.81 |
| MacBook, usual setting | 0.56 to 0.57 | 0.77 to 0.80 |
| Another phone | 0.46 to 0.61 | 0.74 and 0.77 where read |
| 24-inch monitor, from 23 cm | 0.83, 0.86 | not needed |
| 1× from the same place, small screens | 0.21 to 0.33 | 0.28 to 0.49, not read |

So with the careful lens the 2× photo of a tablet or of a MacBook at its exact setting has more to spare at the first look than the close-up has. On a MacBook at its usual setting and on a phone it has about as much as the close-up. The reader took 45 to 76 seconds where the first look was enough, and up to seven minutes with slow rounds in part A, on a computer that did other work.

The first look by colour (`colours.txt`), careful lens, all flaws:

| | Red | Green | Blue |
|---|---|---|---|
| 2×, MacBook at its exact setting | 0.71, 0.77 | 0.96, 0.99 | 0.64, 0.69 |
| 2×, tablet | 0.57 to 0.66 | 0.91 to 0.99 | 0.48 to 0.58 |
| 2×, MacBook at its usual setting | 0.51 to 0.52 | 0.71 to 0.72 | 0.46 |
| 2×, another phone | 0.33 to 0.47 | 0.79 to 0.96 | 0.26 to 0.39 |
| 1×, tablet | 0.18 | 0.46 | 0.12 |
| 1×, MacBook at its exact setting | 0.25 | 0.58 | 0.16 |

## What breaks it first

Each line is one hold of part A with one thing changed (`break.jobs`, written before it was run, 35 lines, 22 read). One try each, so a line says "this can break it" or "this did not", not how often. The number in brackets is the first look.

| Changed | Tablet (count: 0.74, read after 1 slow round) | MacBook, exact setting (count: 0.82, read at once) |
|---|---|---|
| Lens blur 1.5 (careful is 1.0) | read, 2 rounds (0.64) | read, 1 round (0.72) |
| Lens blur 2.0 | **not read** (0.41) | read, 4 rounds (0.53) |
| Lens blur 2.4, twice the careful 1× lens | **not read** (0.30) | **not read** (0.36) |
| The same on a usual MacBook and on a phone | **not read** (0.23 and 0.18) | |
| Screen of 100 nits (count: 200) | read, 1 round (0.72) | not tried |
| 50 nits | read, 3 rounds (0.69) | read, 2 rounds (0.74) |
| 25 nits | **not read** (0.62) | **not read** (0.66) |
| The ordinary colour pattern, one photosite to a patch | read at once (0.82) | not tried |
| No more blur of the colour | read at once (0.81) | not tried |
| Colour blurred twice as much | **not read** (0.47) | read, 5 rounds (0.56) |
| Hand twice as fast | read, 1 round (0.74) | not tried |
| Hand four times as fast, a smear of 3 to 4 fine pixels | read, 1 round (0.74) | read at once (0.83) |
| From 26 to 27 cm | **not read** (0.50), 4.1 pixels to a cell | read, 3 rounds (0.63), 4.7 pixels |
| From 32 to 33 cm | **not read** (0.32), 3.4 pixels | **not read** (0.44), 3.9 pixels |
| Phone 1 cm nearer than the lens is focused | read, 4 rounds (0.58) | not tried |
| Phone 1 cm farther than the lens is focused | read, 2 rounds (0.65) | not tried |
| Phone 1.5 cm nearer than the lens is focused | not tried | **not read** (0.41) |
| Held loosely: tipped by up to 20 degrees, turned by up to 15 | read, 1 round (0.73) | not tried |
| Strong sharpening | read at once (0.75) | not tried |
| Three times the noise reduction | read, 1 round (0.74) | not tried |
| A file a third as big (quality 40, 0.43 million bytes) | **not read** (0.59) | not tried |

Also: on a MacBook at its usual setting the ordinary colour pattern brought the first look from 0.56 to 0.64 and the slow rounds from 7 to 2, and no more blur of the colour brought it to 0.63 and 3 rounds. The small sensor of a 16e or 17e, with 1.4 times the noise, was read on a tablet like the bigger one, after 1 round.

In words:

1. **The lens.** A tablet is read with a lens blur of 1.5 and not with 2.0. Out of focus counts as a softer lens: 1 cm too near is read, 1.5 cm is not. At 2× the same miss costs twice the pixels that it costs at 1× (computed).
2. **The colour.** Twice the colour blur stops a tablet.
3. **The distance.** From 26 cm a tablet is lost and a MacBook at its exact setting only just read. So the phone must be at 20 to 23 cm, and most Pros focus no nearer than 20. That leaves a few centimetres. The hand does not have to be still, and the phone does not have to be straight.
4. **A dim screen** only below 50 nits, and a file saved far more coarsely than real iPhones save (E37 measured their quality).

## 24 and 48 megapixels

Rough tries (`big.jobs`, written before it was run). The pretend sensor is never bigger than the middle 4032 × 3024 photosites, which hold the code. How an iPhone makes a 24-megapixel photo out of several frames is not known, so both ways below are stand-ins. All with the careful lens and all flaws, on holds of the count.

| Part | What | Read | First look | Slow rounds | Pixels of that photo to a cell |
|---|---|---|---|---|---|
| K | 48 megapixels at 1×: the 2× picture in the middle of a file of 8064 × 6048. Exact MacBook, tablet | 2 of 2 | 0.82, 0.74 | 0, 1 | 5.8, 5.1 |
| L | 24 megapixels, the kind way: as if the sensor had 24 million colour patches. Exact, usual, tablet, phone | 4 of 4 | 0.77, 0.52, 0.70, 0.55 | 0, 6, 1, 16 | 3.2 to 4.1 |
| M | 24 megapixels, the harsh way: the 2× photo made smaller. The same four | 4 of 4 | 0.76, 0.50, 0.66, 0.53 | 0, 15, 2, 26 | 3.2 to 4.1 |
| N | The harsh way as a whole file of 5712 × 4284. Tablet | 1 of 1 | 0.65 | 2 | 3.6 |
| O | A 15, 16 or 17, the kind way. Usual MacBook, tablet | 1 of 2 | 0.49, 0.68 | 2 on the tablet | 3.8 |

Part K only asks whether the reader finds and reads the code in so big a file. It does, in 72 and 136 seconds. In this simulation a 48-megapixel photo is the 2× photo with more page round it, so it can't come out better or worse.

Parts L to O say: if a 24-megapixel photo keeps what the 48-megapixel sensor saw, it is nearly as good as the 2× photo, at the first look 0.04 to 0.09 less. It needs more slow rounds on a usual MacBook and a phone. The chart photos do not show that it keeps so much: they hold little more real detail than 12-megapixel photos did, though in far darker light (`sources.txt`, part 7). `../desk/check/` found the same gain in a rough try on a monitor.

## What was checked in `trial.py`

It was read line by line by someone who did not write it, before the last lists were run.

- The sums are right: the focal length in fine pixels, the focus that misses, the lens's leftover bend counted over the whole sensor, the noise of one photosite (twice that of a 1× pixel), the hold. One seed gives the same hold, light and hand at 1×, 2× and 24 megapixels (checked in the results).
- Crops of eight photos were looked at. The code fills half the width of the 2× photo and a quarter of the 1× one. Cells, stripes and blur look as they should.
- The hand's smear was doubted, because four times the smear did not change the first look. It acts: a point comes out 1.5 fine pixels wide along the hand's way where it was 1.0 (tested apart). The reader simply stands it.
- No mistake was found that changes a result. No line was run again.

Where it is kind, or harsh:

- **Kind: the colour**, by one of the two readings above.
- **Kind: what goes wrong.** The filling-in is plain and invents nothing. Real phones make false colours and pairs of pixels on fine patterns (E38), and the 17 Pro and later redraw the 2× photo with a trained program (the makers of a camera app). Nothing like that is in it.
- **Kind: the lens is focused on a flat plane.** A lens that is sharp in the middle and soft at the edge of a flat page, as owners of a 15 Pro and 17 Pro complain of, was not tried at 2×.
- **Harsh: brightness.** With the patches of 2 × 2 photosites the plain filling-in is soft by itself: even a lens blur of 0.5 comes out as 1.07 all in (simulated, `quad-test.txt`). Brightness edges are 1.2 fine pixels wide with the careful lens, and 0.55 to 0.81 in the real 24-megapixel photos.
- **Harsh by 3 to 4%:** a lens that is focused near enlarges a little more than the sum here has (`sizes.py`), and the hand stands up to 10% farther back than it must.
- **The 1× lens of part B** is the careful lens of `../desk/`: a blur of 1.2 of its own pixels, which is 2.4 fine pixels. So the count takes the 2× photo to be 1.2 times as soft as the 1× photo, each in its own pixels, everything counted in. The whole gain over 1× rests on that. The lines with a lens blur of 2.4 are the case where it is twice.

## To try it for real

1. An iPhone 14 Pro, or any iPhone from the 15 on. Not the 14 or 14 Plus. In Settings, Camera, turn Macro Control off, so that the phone stays with its main camera. With it on, one tester's 2× photo on a 16 Pro came from the 0.5× camera, and then a cell has far fewer true pixels: 1.3 to 3.5 (computed, `sizes.txt` and `sources.txt`).
2. Show p100 with `../show.html` on a tablet or on a MacBook, with the screen turned up.
3. Press 2×. Hold the phone 20 to 22 cm away, so that the code fills a good half of the picture's width. If the picture is not sharp, go a little farther, not nearer.
4. Take three photos at 2×. Then, from the same place, one at 1× as the phone saves it, and one at 48 megapixels if the phone can.
5. `python3 ../reader/read.py photo.heic out.bin`. Keep every photo, read or not. `../explain/explain.py` says what a photo looks like to the reader.

The pair at 1× and 2× from the same place is what E36 and E39 asked for. It tells how sharp the 2× photo really is, in brightness and in colour, and that is the number this whole page lacks.

## Not known, and not tried

- **No real photo.** One pretend camera and one pretend screen, by people who also know the reader. The second pretend camera of `../other-camera/` was not used here, and nobody else has tried to break this yet.
- **How sharp a 2× photo from 20 cm is.** No 2× photo and no 48-megapixel photo of a chart or a screen was found. No lab or review gives a number.
- **Whether a 2× photo is one frame or several joined**, and so how noisy it is. What the trained program of the 17 Pro and later does to small coloured cells.
- **How near the phones focus.** 20 cm for the 14 Pro and 15 Pro has fair sources. For the 15, 16, 17 and Air 15 cm is a guess, and for the 16e, 17e and 18 Pro nothing was found. Whether a phone changes to its 0.5× camera at 2× by itself: one tester saw it on a 16 Pro.
- **Rates.** One to three tries a line.
- **Not tried:** the monitor from 30 cm at 2×, where every phone focuses; the monitor with the likely lens and a cheap monitor's flaws; a 27-inch or a 1440p monitor; k100 with a soft lens; raw photos; a 48-megapixel photo with a soft lens; a lens that focuses on a bowl; a bright room and reflections; the reader of `../trust/`.

## What is here

| File | What it is |
|---|---|
| `trial.py` | The pretend 2× camera in front of each screen, and one whole read. It imports `../desk/trial.py`, `../nearer/close.py` and `../nearer/verify/harsh.py` and changes none of them |
| `count.jobs`, `count.jsonl` | The list that was written first, parts A to H, and what came out |
| `count-three.jobs`, `count-three.jsonl`, `three.py` | Three photos for what one did not manage, by the rule in `count.jobs` |
| `break.jobs`, `break.jsonl` | One thing changed at a time |
| `big.jobs`, `big.jsonl` | 24 and 48 megapixels, parts K to O |
| `more.jobs`, `more.jsonl` | Four lines written last, parts P and Q |
| `try.jsonl` | One hold tried while `trial.py` was being written. Not counted |
| `results.txt`, `table.py` | Every trial in one table |
| `counts.py` | Adds a list up part by part: `python3 counts.py count.jobs` |
| `colours.txt`, `colours.py` | The first look by colour, pulled out of what the reader said |
| `jobs.sh`, `rest.sh`, `rest.py` | Run a list, or what is left of one |
| `sizes.py`, `sizes.txt` | What the pretend cameras see from each distance (computed) |
| `sources.txt` | What others published about the 2× button, the sensors and the nearest focus, and what was measured here on published chart photos. A note at its end says what has changed since |
| `chart.txt`, `chart-table.py`, `star.py`, `star.jsonl`, `star-test.py`, `star-test.txt`, `chart-edges.py`, `chart-edges.jsonl` | The measuring of ten published chart photos, which are not kept here |
| `quad-test.py`, `quad-test.txt`, `quad-colour.py`, `quad-colour.txt` | How sharp the pretend camera's two colour patterns are |
| `colour-more.py`, `colour-more.txt`, `colour-set.txt`, `colour-all.txt` | The same with the more blur of the colour that each lens has |
