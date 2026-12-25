# The 2× button from 20 cm

**Everything here is simulated.** The photos are pretend ones and so are the screens. No real phone has photographed one of these codes, at 2× or any other way. The reader has never run on a phone, and nothing on the site or in the app uses this. What others published about the phones is in `sources.txt`, each fact with where it comes from and how far to trust it.

**Put right on 25 December 2026.** Two others went over this folder and tried to break its claim (`check/`). The answer below is what the count and their attack say together. It is weaker than what stood here before. The list of changes is under "What was put right".

**The columns are kinder than they say** (E73, later the same day). The softness of colour was measured on real photos of screens (`../realcolour/`). What is called the soft end here, `colour=1.5` in the second camera, turned out to be the middle of the real photos. The first camera would need `colour=2.5` to be as soft as that, and it was tried at 1.5. So read the last column as the usual case, and the third as a kind one. It makes the answer below weaker for the small screens, and leaves the desk monitor standing.

## The answer

**In pretend photos it works from a MacBook at its exact setting and from a desk monitor, with two different pretend cameras. From a tablet, another phone or a MacBook Air at its usual setting, it works only if real 2× photos are sharper in colour than most published iPhone photos are. Whether 2× beats the ordinary 1× photo from the same place is open again.** One real photo would tell more than all the lists here.

An iPhone 14 Pro, and every iPhone from the 15 on, has a 2× button that saves the middle of its main camera's sensor at full fineness (published by Apple). From 20 cm each cell of the code on a laptop, a tablet or a phone is then 4.3 to 5.8 camera pixels wide, twice as many as at 1× (computed). The code is p100: 375 × 375 coloured cells, one page pixel each, 100,128 bytes. The question was whether one such photo is enough to get the bytes back.

How many photos were read. One ordinary photo each, held by hand, with all the flaws of the camera in it. No wrong bytes ever came back.

| Screen | First camera, kind in colour | First camera, colour as soft as the middle of real photos | Second camera, set to the middle of real photos | Second camera, at their soft end |
|---|---|---|---|---|
| MacBook at its exact setting | 2 of 2 | not tried | **3 of 3** | 0 of 1 |
| 24-inch monitor of 1920 × 1080 | 2 of 2 | not tried | **1 of 1** | **1 of 1** |
| Tablet | 4 of 4 | 1 of 1 | 1 of 3 | 0 of 1 |
| MacBook at its usual setting | 4 of 4 | 0 of 1 | 0 of 2 | 0 of 1 |
| Another phone | 2 of 3 | 0 of 1 | 0 of 2 | 0 of 1 |
| 15.6-inch laptop at 125% | 0 of 2 (from three photos 2 of 2) | not tried | not tried | not tried |

The first camera is `trial.py`, by the one who made this folder. The second is `check/camera.py`, by the one who attacked it. The first column has two fresh photos that the attacker made, and the tablet's 1 of 3 has one photo that was tried before the attacker's count.

"Exact setting" is the display size at which 2 × 2 real pixels make one page pixel. On a 13-inch MacBook Air that is 1280 × 832, and the Air does not come that way. "Usual" is the size it comes with (published, `../mac/sources.txt`). A 14 or 16-inch MacBook Pro comes at its exact setting, but its cells are smaller, and it was not tried.

**It hangs on two things nobody has measured.**

1. **How soft colour is in a real 2× photo.** Brightness comes through well. Red and blue do not, and they stop the code first. In the first camera an edge between two colours is 2.1 to 2.3 camera pixels wide (simulated). In published iPhone photos it is 1.5 to 3.3, with 2.6 in the middle (measured by this project on photos others took at 1×). False colours on fine patterns do harm too, and the first camera makes none.
2. **Whether 2× gains anything over 1×.** This page used to say that the 1× camera read nothing from the same place, 0 of 5. That was not a fair race: the 1× camera had been given glass more than twice as soft, though on a phone it is one and the same lens. Through the same glass 1× read three of those five holds. With colour smoothed as well, about as much as published 1× photos show it, 1× read neither of the two holds tried. So 2× gains much if the phone's own colour work is what softens colour, and little if the glass is. Which it is in a real phone is not known. See "Against 1×".

A soft lens stops it as well: with the first camera, one and a half times the lens blur left 3 of 6, and twice the blur, held loosely and saved smaller, 0 of 6.

**What to try.** All of this follows from pretend photos.

- **A 24 or 27-inch monitor of 1920 × 1080 is the surest screen.** With most iPhones use 1× from as near as it focuses: 15 cm for a 13 (published), probably about that for a 14, 15, 16, 17 or Air (a guess). With a 14 Pro or 15 Pro, which focus no nearer than 20 cm, press 2×. See `../desk/README.md`.
- **For a laptop, a tablet or a phone, take the close-up with 0.5× from 5 cm if your iPhone can** (13 Pro, 14 Pro, 15 Pro, any 16 but the 16e, 17, 17 Pro, 18 Pro). It was read from every kind of small screen here, also with soft colour, though from a phone's screen it then took three photos (`check/README.md`).
- **With an iPhone 15, 15 Plus, 16e, 17e or Air** there is no such close-up. For them a photo from about 20 cm is the only way to a small screen: press 2×, and use a MacBook at its exact setting.
- **Whoever tries it should take the 1× photo too**, from the same place. It costs a few seconds and answers the second question.

How to do it is under "To try it for real".

## Against 1×: the same glass

A phone's 1× and 2× photos go through one lens. From the same place its blur is equally wide on the sensor, whichever button is pressed. In the count it was not. The careful 1× lens has a blur of 1.2 of its own pixels, which is 2.4 **fine pixels** (a fine pixel is a pixel of a 2× photo, and a 1× pixel is two of them wide). The careful 2× lens has 1.0. One of the checkers found this (`check/numbers.txt`).

So the 1× camera was tried again through the glass that the 2× camera had. The list, `glass.jobs`, was written before it was run, by the one who put this page right, who knew everything else here by then.

| Screen (one hold each, every flaw) | 1× in the count, its own softer glass (part B) | 1× through the 2× glass (part R) | The same, colour smoothed by 1.5 of its own pixels, as at 2× (part S) | 2× in the count (part A) |
|---|---|---|---|---|
| MacBook, exact setting | not read, 0.33 | **read**, 2 slow rounds, 0.75 | not read, 0.46 | read at once, 0.82 |
| MacBook, usual setting | not read, 0.21 | **read**, 9 rounds, 0.51 | not tried | read, 7 rounds, 0.56 |
| Tablet | not read, 0.25 | **read**, 3 rounds, 0.65 | not read, 0.35 | read, 1 round, 0.74 |
| Another phone | the code was not found | the code was not found | not tried | read, 6 rounds, 0.58 |
| 24-inch monitor, cheap | not read, 0.54 | not read, 0.66 | not tried | read at once, 0.86 |

The numbers with a point are the first look, explained under "The count".

- **"1× reads nothing" was the softer glass.** Through the same glass it read 3 of 5, and on those three screens the first look at 2× was only 0.05 to 0.10 higher.
- **What 2× still had to itself:** another phone's screen, where a cell is 2.25 pixels wide at 1× and the reader does not find the code, and the monitor. There the sharper lens did not help 1× enough. The likely reason is false colours from the screen's stripes, as in part D of the count, but that photo was not looked at.
- **With colour smoothed by as many pixels in both photos, 2× is far ahead,** because its pixels are half as big. Part S is the closest to what is published: its edges between colours are 1.6 to 1.7 of its own pixels wide (simulated, `colour-1x.txt`), and those of the two published 12-megapixel chart photos 1.4 to 2.1. In part R they are too sharp to be measured. But two chart photos are little to go by.

The other fair pair was in the lists all along: 2× through the soft glass of the careful 1× lens. It read 0 of 4, as 1× did, with a first look of 0.18 to 0.36.

What this does not say: that a real 1× photo is as good. The phone itself may soften a 1× photo after the lens, when it joins four photosites into one pixel or cleans the picture up. Then 2× gains more. Published photos allow anything from no gain at all to a clear one:

- One pair from one place, a 17 Pro Max: the 2× photo is 1.0 to 2.5 times as soft as the 1× photo, each in its own pixels (E39). At 2.0 nothing is gained.
- One 2× photo of a test chart by a 14 Pro, measured by its author: very sharp in brightness, a blur of about 0.55 fine pixels in the middle and 1.1 in the softest corner (read off his map by eye by two of us, `sources.txt`, part 11). That is sharper than the careful lens here, and it speaks for the button. It is one sharpened raw file from an ordinary distance, and says nothing about colour.

The iPhones of the 15, 16 and 17 series and the Air save 24 megapixels at 1× unless told otherwise (published). So for those phones the rival is not the 12-megapixel photo of these lists but that one, and it did nearly as well as 2×: 10 of 11 in two rough stand-ins (below).

## The count

`count.jobs` was written before anything of it was run. Every line is here, read or not: 55 photos or sets of photos, 30 read. The list holds many things that were meant to fail, so 30 of 55 is no rate.

"Careful", "soft", "likely", "honest" and "bad" are lenses, explained in the next part. "All" is all the camera's flaws together, as in `../worst/` and `../desk/`, and the focus off by up to 5 mm. "Cheap" is the likely flaws of a cheap screen (`../desk/flaws.py`). The phone is held by hand, 20 to 23 cm away, tipped by up to 10 degrees.

**First look.** One cell in 32 is known to the reader beforehand. Their colours tell how much of the code the photo carries. p100 needs 0.668. If the first look carries clearly more, the code is read at once, in about a minute. If it carries less, slow rounds with the error-correcting code can make up for some of it.

| Part | Screen | Camera | Lens and flaws | Read | First look | Slow rounds, where read | Camera pixels to a cell |
|---|---|---|---|---|---|---|---|
| A | MacBook, exact setting | Pro at 2× | careful, all | 2 of 2 | 0.77, 0.82 | 0 | 5.8 |
| | MacBook, usual setting | | | 3 of 3 | 0.56 to 0.57 | 5 to 7 | 5.2 to 5.5 |
| | Tablet | | | 3 of 3 | 0.65 to 0.74 | 1 to 2 | 5.1 to 5.2 |
| | Another phone | | | 2 of 3 | 0.46 to 0.61 | 4 and 6 | 4.3 to 4.5 |
| | 15.6-inch laptop at 125% | | careful, all, cheap | **0 of 2** | 0.62, 0.64 | | 4.9 |
| | 24-inch monitor | | careful, all, cheap | 2 of 2 | 0.83, 0.86 | 0 | 6.8 |
| B | MacBook, exact setting | Pro at 1×, 12 megapixels, the same holds, softer glass than at 2× (see above) | careful, all | **0 of 1** | 0.33 | | 2.9 |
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
| | MacBook, usual setting | the same at 1×, 12 megapixels, softer glass (these phones save 24 by themselves) | careful, all | **0 of 1** | 0.21 | | 2.7 |
| | MacBook, usual setting | at 2× from 18 cm | careful, all | **0 of 1** | 0.59 | | 6.5 |
| | Another phone | at 2× from 16 cm | careful, all | 1 of 1 | 0.80 | 0 | 6.3 |
| G | MacBook, exact setting | Pro at 2×, the code k100 | careful, all | 1 of 1 | 0.91 | 0 | 5.8 |
| | MacBook, usual setting | | | 1 of 1 | 0.64 | 4 | 5.2 |
| | Tablet | | | 1 of 1 | 0.87 | 0 | 5.1 |
| | Another phone | | | 1 of 1 | 0.69 | 4 | 4.5 |
| H | Usual MacBook, tablet, phone | Pro at 2×, three photos read together | bad, all | **0 of 3** | 0.19 to 0.31 | | 4.5 to 5.2 |

One to three tries a line, so "3 of 3" is not a rate. It only says the thing isn't rare.

- **A MacBook at its usual setting** is the weak one among Apple's screens. It draws the page a little smaller than its pixels, and that blurs every cell before the camera sees it. A sharper lens did not help there.
- **The monitor with the likely lens and no flaw at all was not read.** That photo was looked at: it shows the screen's red, green and blue stripes one by one, and the sensor's colour pattern makes false colours of them. One try. The second pretend camera had the same trouble at 1× (`../desk/check/`).
- **k100** is the other code of 100,000 bytes (100,146). It has 16 levels of green and 4 each of red and blue, where p100 has 8 of each, and it needs 0.751 at the first look. With the careful lens it had more to spare on a tablet than p100. With softer colour it was no way out: 0 of 1 here (part Q below) and 0 of 2 in `check/`.

**Three photos read together.** The rule was written at the end of `count.jobs` before anything was run: every line of parts A, C and F that one photo did not manage is tried again with three (`count-three.jobs`, made by `three.py`).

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

5 of 8: all five with the careful lens, none of three with the soft one. With the second camera, at the middle of real photos, three together did not help either, 0 of 2. So three photos mend a photo that falls a little short. They do not mend soft colour or a soft lens.

## How sharp is a real 2× photo?

This decides everything above. Nothing below is a 2× photo of a screen: none was found.

| | In the pretend camera | Brightness: all of it as one blur, in fine pixels | An edge between two colours, in fine pixels | Softer than the careful 1× lens, each in its own pixels |
|---|---|---|---|---|
| Likely | the ordinary colour pattern, lens blur 1.0, colour blurred by 1.4 more | 0.9 | 1.8 | 0.9 times |
| Honest | colour patches of 2 × 2 photosites as on the real sensor, lens blur 0.7 | 1.2 | 1.5 | 1.1 times |
| **Careful** | patches of 2 × 2, lens blur 1.0, colour blurred by 1.5 more, noise reduction | 1.3 | 2.1 to 2.3 | 1.2 times |
| Careful, part P | the same, colour blurred by 2.2 more | 1.3 | 2.7 | 1.2 times |
| Soft | patches of 2 × 2, lens blur 1.5, colour blurred by 2.0 more, noise reduction | 1.6 | 2.7 to 2.9 | 1.5 times |
| Bad | patches of 2 × 2, lens blur 2.0, colour blurred by 2.5 more, 1/240 s, a smaller file, held loosely | 1.95 | wider than the measure can find, over 3 | 1.8 times |
| **The second camera** (`check/camera.py`), likely | patches of 2 × 2 filled in along edges, with false colours | 0.96 | 2.6 | |
| The second camera, harsh | the same, softer | 1.90 | 3.3 | |
| Real: eight published 24-megapixel photos of a printed chart, at 1× | | 0.8 to 1.3, middle 0.95 | 1.5 to 3.3, middle 2.6 | |
| Real: one published 2× photo of a chart, 14 Pro, raw file | | about 0.55 in the middle, 1.1 in the softest corner | not measured | |
| Real: seven published 48-megapixel raw photos (E39) | | sharpest edges 1.0 to 1.9 | not measured | |

The pretend numbers are simulated: a drawn star or chart and drawn colour patches through each pretend phone's own steps, with no screen (`quad-test.txt`, `colour-more.txt`, `colour-all.txt`, `check/edges.txt`). The chart photos and raw photos were measured in this project on pictures that others published (`chart.txt`, E39). The 2× photo was measured by the one who published it.

**Brightness looks safe.** The careful lens is as soft as the softest of the chart photos and softer than the one real 2× photo. But those were taken from an ordinary distance and not from the nearest the lens can focus. One owner of a 16 Pro finds a flat page soft at 20 cm (a forum post, low trust).

**Colour does not.** There is one measurement, and it can be read in two ways. In pixels of the file, an edge between colours is 1.1 to 2.3 wide in all ten chart photos. If a 2× file is like that, the careful lens is at the soft end and the count stands. Counted in photosites, the eight 24-megapixel files have 1.5 to 3.3, and the careful lens is sharper in colour than 11 of those 15 readings. Which holds for a 2× photo is not known. The measurement is weak besides, 5 to 35 edges a photo. A better one, on real photos of screens, was being made in `../realcolour/` when this was written.

So the careful lens was tried again with colour of the second kind (`more.jobs`, written after the count and before it was run):

| Part | Screen | Code | Lens and flaws | Read | First look (before) | Slow rounds (before) |
|---|---|---|---|---|---|---|
| P | Tablet | p100 | careful, all, colour edges 2.7 | 1 of 1 | 0.62 (0.74) | 3 (1) |
| | MacBook, usual setting | p100 | the same | **0 of 1** | 0.47 (0.56) | (7) |
| | Another phone | p100 | the same | **0 of 1** | 0.49 (0.58) | (6) |
| Q | Tablet | k100 | careful, all, colour blurred twice as much as careful | **0 of 1** | 0.56, needs 0.751 (0.87) | 57, not enough |

"Before" is the same hold with the careful lens as it was, all four of them read. So colour as soft as the middle of published photos took two of these three screens away, in the first camera too.

**What the attack found about colour** (`check/README.md`, one try a line). With a blur of about 1 in brightness and with false colours, a tablet was read up to an edge between colours of 2.05 and not at 2.25. A MacBook at its usual setting and another phone were read at 1.7 and not at 2.05. A MacBook at its exact setting was read at 2.6, three times of three, and not at 2.95 when only the colour was smoothed. The monitor was read all the way to 3.3. And the width is not all: with the plain filling-in of `trial.py`, which makes no false colours, the same tablet was read at 2.6.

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
| **2×, second camera at the middle of real photos:** MacBook, exact setting | 0.62 to 0.67 | 0.76 to 0.83 |
| Tablet, usual MacBook, another phone | 0.42 to 0.52 | 0.75 where read |
| 1× from the same place, small screens: its own softer glass | 0.21 to 0.33 | 0.28 to 0.49, not read |
| the glass of the 2× camera, colour not smoothed further | 0.51 to 0.75 | 0.74 to 0.80, read |
| the same with colour smoothed as at 2× | 0.35, 0.46 | 0.46 to 0.58, not read |

The colours do not share alike. In the photo of a tablet with the careful lens green carried 0.91 to 0.99 of its bits, red 0.57 to 0.66 and blue 0.48 to 0.58 (`colours.txt`). Behind the 2× button a patch of one colour covers four photosites, so red and blue gain least. On a MacBook at its usual setting green too brought only 0.71 to 0.72: there it is not colour alone.

## What breaks it first

Each line is one hold of part A with one thing changed (`break.jobs`, written before it was run, 35 lines, 22 read). One try each, so a line says "this can break it" or "this did not", not how often. The number in brackets is the first look.

| Changed | Tablet (count: 0.74, read after 1 slow round) | MacBook, exact setting (count: 0.82, read at once) |
|---|---|---|
| Lens blur 1.5 (careful is 1.0) | read, 2 rounds (0.64) | read, 1 round (0.72) |
| Lens blur 2.0 | **not read** (0.41) | read, 4 rounds (0.53) |
| Lens blur 2.4, the glass of the careful 1× lens | **not read** (0.30) | **not read** (0.36) |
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

The hold's own chance comes on top of some of these. The screen was 11.6, 8.4 and 18.4 mm out of focus in the three lines on focus, and the light drawn for this tablet hold made its nits 61 where the line says 50, and 31 where it says 25.

On a MacBook at its usual setting the ordinary colour pattern brought the first look from 0.56 to 0.64 and the slow rounds from 7 to 2. No more blur of the colour brought it to 0.63 and 3 rounds, and a sharper lens (0.7) to 0.57 and 12. The small sensor of a 16e or 17e, with 1.4 times the noise, was read on a tablet like the bigger one.

In words: the lens and the colour come first, then the distance. From 26 cm a tablet is lost, so the phone must be at 20 to 23 cm, and most Pros focus no nearer than 20. That leaves a few centimetres. At 2× a miss in focus costs twice the pixels that it costs at 1× (computed). The hand does not have to be still, and the phone does not have to be straight. Only a very dim screen does harm.

## 24 and 48 megapixels

Rough tries (`big.jobs`, written before it was run). How an iPhone makes a 24-megapixel photo out of several frames is not known in full, so both ways below are stand-ins. All with the careful lens and all flaws, on holds of the count.

| Part | What | Read | First look | Slow rounds | Pixels of that photo to a cell |
|---|---|---|---|---|---|
| K | 48 megapixels at 1×: the 2× picture in the middle of a file of 8064 × 6048. Exact MacBook, tablet | 2 of 2 | 0.82, 0.74 | 0, 1 | 5.8, 5.1 |
| L | 24 megapixels, the kind way: as if the sensor had 24 million colour patches. Exact, usual, tablet, phone | 4 of 4 | 0.77, 0.52, 0.70, 0.55 | 0, 6, 1, 16 | 3.2 to 4.1 |
| M | 24 megapixels, the harsh way: the 2× photo made smaller. The same four | 4 of 4 | 0.76, 0.50, 0.66, 0.53 | 0, 15, 2, 26 | 3.2 to 4.1 |
| N | The harsh way as a whole file of 5712 × 4284. Tablet | 1 of 1 | 0.65 | 2 | 3.6 |
| O | A 15, 16 or 17, the kind way. Usual MacBook, tablet | 1 of 2 | 0.49, 0.68 | 2 on the tablet | 3.8 |

Part K only asks whether the reader finds the code in so big a file. It does. In this simulation a 48-megapixel photo is the 2× photo with more page round it, so it can't come out better or worse.

Parts L to O say: if a 24-megapixel photo keeps what the 48-megapixel sensor saw, it is nearly as good as the 2× photo, at the first look 0.04 to 0.09 less. The harsh way took more slow rounds. The kind way took more on a phone and one fewer on a usual MacBook. The chart photos do not show that it keeps so much: they hold little more real detail than 12-megapixel photos did, though in far darker light (`sources.txt`, part 7).

## Where the pretend camera is kind, or harsh

`trial.py` was read line by line by someone who did not write it, before the last lists were run. A checker then worked its sums out again from published sizes: geometry, light, noise and focus are right, all 103 single photos stand where their seeds put them, and the reader opened the photo and its own code and nothing else (`check/numbers.txt`).

- **Kind: the colour**, by one of the two readings above.
- **Kind: what goes wrong.** The filling-in is plain and invents nothing. Real phones make false colours and pairs of pixels on fine patterns (E38). On one tablet of the attack this was the difference between read and not read, though the plain way also evens out some noise and the two were not tried apart. The 17 Pro and later redraw the 2× photo with a trained program (the makers of a camera app). Nothing like that is in any pretend camera here.
- **Kind: the lens is focused on a flat plane.** The second camera has a slightly bowl-shaped one, and its size is a guess.
- **Harsh: brightness.** The plain filling-in is soft by itself. All in, the careful lens comes to 1.3 fine pixels, where the chart photos have 0.95 in the middle and the one real 2× photo about 0.55.
- **Harsh by 3 to 4%:** a lens that is focused near enlarges a little more than the sum here has (`sizes.py`), and the hand stands up to 10% farther back than it must.
- **Harsh to 1×: its lens in parts B and F.** See "Against 1×".

## To try it for real

1. An iPhone 14 Pro, or any iPhone from the 15 on. Not the 14 or 14 Plus. If the view jumps and a small flower appears when you come near, tap the flower: that keeps the phone with its main camera. If the view jumps and there is no flower, turn Macro Control on in Settings, Camera (Apple). One tester's 2× photo on a 16 Pro came from the 0.5× camera, and then a cell has far fewer true pixels: 1.3 to 3.5 (computed, `sizes.txt`).
2. Show p100 with `../show.html` on a MacBook at its exact setting: in Displays the size that is half its real pixels, 1280 × 832 on a 13-inch Air. Or on a 24-inch monitor of 1920 × 1080 with everything at 100%. A tablet is the next best. Turn the screen up.
3. Press 2×. Hold the phone 20 to 22 cm away, a little more for a monitor, so that the whole code is in the picture with white round it. From 20 cm there is 0.7 to 2 cm to spare on each side of a small screen's code (computed). If the picture is not sharp, go a little farther, not nearer.
4. Take three photos at 2×. Then, from the same place, one at 1× as the phone saves it, and one at 48 megapixels if the phone can.
5. `python3 ../desk/read.py photo.heic out.bin`, for each photo by itself. It is the reader of these lists and says what the first look carries. Then all three 2× photos together. Keep every photo, read or not. `../explain/explain.py` says what a photo looks like to the reader.

**What the first look of that one photo says** (in brackets red, green, blue):

| MacBook, exact setting | Tablet | Then real photos are like |
|---|---|---|
| 0.77 to 0.82 (0.71 to 0.77, 0.96 to 0.99, 0.64 to 0.69) | 0.65 to 0.74 (0.57 to 0.66, 0.91 to 0.99, 0.48 to 0.58) | the first camera. Most small screens should do |
| 0.62 to 0.67 (0.50 to 0.55, 0.84 to 0.92, 0.52 to 0.56) | 0.45 to 0.52 (0.32 to 0.35, 0.74 to 0.84, 0.31 to 0.36) | the second camera. A MacBook at its exact setting and a monitor, a tablet now and then |
| 0.39 (0.30, 0.61, 0.25) | 0.28 (0.16, 0.54, 0.13) | the second camera at the soft end. Only a monitor |

In all lists of this folder and of `check/` there are 117 single 2× photos of p100, stand-ins for 24 and 48 megapixels among them. With a first look under 0.50 none of 33 was read, from 0.50 to 0.60 it was 20 of 27, from 0.60 to 0.75 it was 34 of 40, and above 0.75 all 17. If the 1× photo from the same place says about the same as the 2× photo, the button gains nothing. `check/patches.html` and `check/settle.py` measure the width of a colour edge by itself, tried on pretend photos only.

## Not known, and not tried

- **No real photo.** Two pretend cameras by two people, resting on the same few published photos.
- **How soft colour is in a 2× photo from 20 cm**, and how strongly an iPhone makes false colours there. No measurement by anyone was found.
- **How much 2× gains over 1× in a real phone.**
- **Whether a 2× photo is one frame or several joined**, and so how noisy it is. What the trained program of the 17 Pro and later does to small coloured cells.
- **How near the phones focus.** 20 cm for the 14 Pro and 15 Pro has fair sources. For the 15, 16, 17 and Air 15 cm is a guess, and for the 16e, 17e and 18 Pro nothing was found. Whether a phone changes to its 0.5× camera at 2× by itself: one tester's photo on a 16 Pro was made that way, though the same page's list names only 1×, 3× and 5×.
- **Rates.** One to four tries a line.
- **Not tried:** a 14 or 16-inch MacBook Pro, which draws a page exactly as it comes out of the box (published, `../mac/sources.txt`) but with smaller cells than the Air's, 0.20 mm; the monitor from 30 cm at 2×, where every phone focuses; the monitor with the likely lens and a cheap monitor's flaws; a 27-inch or a 1440p monitor; raw photos; a 48-megapixel photo with a soft lens; a bright room and reflections; the reader of `../trust/`; 1× with the second camera, or with k100 or three photos through the same glass as 2×.

## What was put right

Before 25 December 2026 this page said more than was shown. The version before is in the repository's history. No line of results was changed.

- **"The 1× camera from the same place read nothing"** was true of glass 2.4 times as soft as the 2× camera's. Seven new photos (`glass.jobs`) show the difference. See "Against 1×".
- **"It works on most small screens"** was true of a lens that is sharper in colour than most published photos. The answer now has the second camera and the softer colour beside it.
- **"No lab or review gives a number"** for a 2× photo was wrong for brightness. `sources.txt` had misread one page. It is marked there.
- **Three hints on 2× against 1×** left out the only pair from one place, and called two sets of photos a pair that were taken from different distances (`sources.txt`, part 7).
- **Parts P and Q and the three photos** were still running, and have come in. `results.txt` and `colours.txt` were behind and were made again.
- **"Turn Macro Control off"** in the phone's settings was the wrong advice. By Apple's page that takes away the flower, and the flower is what tells the phone to stay with its main camera.
- Smaller things: the code's corners are 11 to 16 degrees off the lens's axis on small screens and 16 to 18 on the monitor (12 to 15 stood here). A 24-megapixel photo took fewer slow rounds on a usual MacBook in one of the two ways, not more in both. The true focus and light of some lines are given now. `more.jobs` says that no result of the three photos was known when it was written, but by the file times one had come five minutes before.
- One sentence of `check/README.md` is too wide as well. It says that every photo with a first look from 0.555 up was read. That is true of its own four lists. In the lists of this folder nine such 2× photos were not.

## What is here

| File | What it is |
|---|---|
| `trial.py` | The pretend 2× camera in front of each screen, and one whole read. It imports `../desk/trial.py`, `../nearer/close.py` and `../nearer/verify/harsh.py` and changes none of them |
| `count.jobs`, `count.jsonl` | The list that was written first, parts A to H, and what came out |
| `count-three.jobs`, `count-three.jsonl`, `three.py` | Three photos for what one did not manage, by the rule in `count.jobs` |
| `break.jobs`, `break.jsonl` | One thing changed at a time |
| `big.jobs`, `big.jsonl` | 24 and 48 megapixels, parts K to O |
| `more.jobs`, `more.jsonl` | Softer colour, parts P and Q |
| `glass.jobs`, `glass.jsonl` | 1× through the same glass as 2×, parts R and S, written after both checks |
| `check/` | The attack: a second pretend camera with four lists of its own, and the numbers of this page worked out again |
| `try.jsonl` | One hold tried while `trial.py` was being written. Not counted |
| `results.txt`, `table.py` | Every trial in one table |
| `counts.py` | Adds a list up part by part: `python3 counts.py count.jobs` |
| `colours.txt`, `colours.py` | The first look by colour, pulled out of what the reader said |
| `jobs.sh`, `rest.sh`, `rest.py` | Run a list, or what is left of one |
| `sizes.py`, `sizes.txt` | What the pretend cameras see from each distance (computed) |
| `sources.txt` | What others published about the 2× button, the sensors and the nearest focus, and what was measured here on published chart photos. Parts 10 and 11 say what has changed since |
| `chart.txt`, `chart-table.py`, `star.py`, `star.jsonl`, `star-test.py`, `star-test.txt`, `chart-edges.py`, `chart-edges.jsonl` | The measuring of ten published chart photos, which are not kept here |
| `quad-test.py`, `quad-test.txt`, `quad-colour.py`, `quad-colour.txt` | How sharp the pretend camera's two colour patterns are |
| `colour-more.py`, `colour-more.txt`, `colour-set.txt`, `colour-all.txt`, `colour-1x.txt` | The same with the more blur of the colour that each lens has. The last is for the 1× cameras |
