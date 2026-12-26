# An attack on the 2× button

**Later the same day (E73):** `colour=1.5`, called the soft end of real photos here, is their middle (`../../realcolour/`, measured on photos of screens). About one real photo in ten is softer than 2.2. The text below is left as it was written.

**Everything here is simulated.** The photos are pretend ones and so are the screens. No real phone was used, and no real photo of one of these codes exists. This was made by someone who made none of `../` and whose task was to break its claim.

The claim (`../README.md`): from about 20 cm the 2× button gives twice as many camera pixels to a cell as 1×, and with a lens called "careful" one photo of a MacBook, a tablet, another phone or a monitor gives 100,128 bytes back. 1× from the same place gives nothing. With a softer lens it fails.

A pixel of a 2× photo is called a **fine pixel**. p100 and k100 are the two codes of 100,000 bytes. The **first look** is the share of the code's bits that the photo carries before the slow work begins. p100 needs 0.668 and k100 needs 0.751. **Slow rounds** can make up for some of what is missing.

## The answer

**It holds with limits, and the limits are tighter than `../README.md` says.** With a camera set to the middle of what real photos show, the 2× photo was read from a MacBook at its exact setting and from a 24-inch monitor. From a tablet it was read once in three tries. It was not read from a MacBook at its usual setting or from another phone.

- **My likely camera, one photo, the count: 3 of 8 read.** MacBook at its exact setting 1 of 1, 24-inch monitor 1 of 1, tablet 1 of 2, MacBook at its usual setting 0 of 2, another phone 0 of 2. Two more holds of the MacBook at its exact setting, tried afterwards, were read as well (`third.jobs`).
- **My harsh camera: 1 of 5.** Only the monitor was read, and that at the first look.
- **Three photos together did not mend it: 0 of 2.** Nor did the code that asks less of red and blue (k100): 0 of 2.
- **The maker's own camera with fresh seeds: 2 of 2 read**, a tablet and a MacBook at its usual setting. So the count of `../README.md` can be repeated. The difference lies in the camera, not in luck.
- **Colour is what decides, in two ways.** One is how wide an edge between two colours is. The other is how the phone fills the colours in, and whether it makes false colours there. The maker's camera is on the kind side in both.

## The camera

`camera.py`. It starts from the second pretend camera of `../../other-camera/` and uses nothing of the maker's camera.

| Part | What it does | Why that is fair | How sure |
|---|---|---|---|
| Sensor | A patch of one colour covers 2 × 2 photosites. Each photosite is one pixel of the 2× photo | Apple says the 2× photo is the middle of the sensor, one photosite to a pixel (`../sources.txt`, part 1) | high |
| Filling in the colours | Two steps. The blocks are first turned into the ordinary pattern, then an ordinary filling in follows. Both follow the edge they think they see and carry the detail of one colour over to the others. Where they guess wrong they make false colours and pairs of pixels | A maker of such sensors describes the two steps. A paper on them reports false colour bands and zips along edges (`sources.txt`). A small code is just the fine pattern that goes wrong | that it happens: fair. How strongly on an iPhone: not known. The exact sums are mine |
| Noise reduction | Weaker on brightness, stronger on colour. Then the colour differences are blurred once more | Real iPhone photos have edges between colours two to six times as wide as edges in brightness (measured by this project on photos others published, `../chart.txt`) | set so that the edges come out as in those photos |
| Sharpening | Of the brightness, held back at strong edges | As in the second pretend camera | fair |
| Saving | HEIC at quality 60, colour at half the fineness | Real iPhone files are like that (E37) | high |
| Lens | Soft in its own mix, softer outwards, red and blue softer and shifted apart. Sharp on a slightly bowl-shaped surface and not on a flat page | Owners of a 16 Pro find flat pages from 20 cm soft at the edges (forum posts) | low. The size of the bowl is a guess |
| The rest | Every flaw of the maker's count: held by hand, tipped up to 10 degrees, 1/120 s, focus off by up to 5 mm, stray light, a leftover bend | The same as in the count | as there |

**How soft it is.** Two settings were made before any whole read. Both were measured with the project's own star and its own measure of colour edges (`edges.py`, `edges.txt`). All in fine pixels:

| | Brightness, all of it as one blur | An edge between two colours |
|---|---|---|
| Real: eight published 24-megapixel photos of a chart, at 1× (`../chart.txt`, measured by this project) | 0.8 to 1.3, middle 0.95 | 1.5 to 3.2, middle 2.6 |
| **Likely**, the middle of the real ones | 0.96 | 2.6 |
| **Harsh**, their soft end and a little past it | 1.90 | 3.3 |
| The maker's "careful" (`../colour-all.txt`) | 1.3 | 2.1 to 2.3 |

So "likely" is sharper in brightness than the maker's "careful" lens, and softer in colour. The harsh one takes its blur from the raw photos of E39 (up to 1.9), not from the chart photos (up to 1.3).

One published map of a real 2× photo (14 Pro, a raw file, read off by eye by another checker, `numbers.txt`) comes to a blur in brightness of about 0.57 in the middle and 1.06 in the softest corner. So in brightness my likely lens is not too kind, if anything a little harsh. The map says nothing about colour.

Two things were left out, and they would count against the claim. If each four photosites shared one tiny lens, 2× would give hardly more than 1×. It was looked for: nothing says iPhones have that, and two finds speak against it (`sources.txt`). And the trained program that redraws 2× photos on the 17 Pro and later is not in here.

A crop was looked at. With the likely lens the cells can be seen one by one, with false colours, small zips along the edges and colours that run into each other. With the harsh one they melt together.

## The count

`count.jobs` was written before any line of it was run, and nothing was left out. The reader is `../../reader/read.py`, unchanged. It got the photo files and nothing else. No try gave wrong bytes. The whole list with more numbers is in `results.txt`.

| Lens | Screen | Code, photos | Read | First look (red, green, blue) | Slow rounds | Camera pixels to a cell |
|---|---|---|---|---|---|---|
| Likely | MacBook, exact setting | p100, 1 | 1 of 1 | 0.62 (0.50, 0.84, 0.52) | 3 | 5.9 |
| | 24-inch monitor, cheap | p100, 1 | 1 of 1 | 0.79 (0.72, 0.92, 0.72) | 0 | 6.8 |
| | Tablet | p100, 1 | 1 of 2 | 0.45 not read, 0.52 read | 3 where read | 5.0 |
| | MacBook, usual setting | p100, 1 | **0 of 2** | 0.43, 0.42 | | 5.2, 5.3 |
| | Another phone | p100, 1 | **0 of 2** | 0.45, 0.42 | | 4.5, 4.3 |
| | MacBook, usual setting | k100, 1 | **0 of 1** | 0.52 (needs 0.751) | | 5.2 |
| | Tablet | k100, 1 | **0 of 1** | 0.53 (needs 0.751) | | 5.0 |
| | MacBook, usual setting | p100, 3 together | **0 of 1** | 0.45 to 0.50 | | 5.2 |
| | Another phone | p100, 3 together | **0 of 1** | 0.34 to 0.45 | | 4.5 |
| Harsh | 24-inch monitor, cheap | p100, 1 | 1 of 1 | 0.74 (0.73, 0.94, 0.57) | 0 | 6.8 |
| | MacBook, exact setting | p100, 1 | **0 of 1** | 0.39 (0.30, 0.61, 0.25) | | 5.9 |
| | Tablet | p100, 1 | **0 of 1** | 0.28 | | 5.0 |
| | MacBook, usual setting | p100, 1 | **0 of 1** | 0.29 | | 5.2 |
| | Another phone | p100, 1 | **0 of 1** | 0.30 | | 4.5 |
| The maker's `trial.py`, careful, all flaws | Tablet | p100, 1 | 1 of 1 | 0.67 | 2 | 5.0 |
| | MacBook, usual setting | p100, 1 | 1 of 1 | 0.57 | 4 | 5.4 |

19 lines, 6 read. The list was made to find where it fails, so this is no rate. One more tablet, tried before the count to see that everything ran, was not read either (`dev.txt`). So with the likely camera a tablet was read once in three tries.

The monitor was read at once with both lenses, from one hold. The cells are bigger there, and in this test that was worth more than the step from the harsh lens to the likely one.

## Where it stops

`more.jobs` and `third.jobs` were written before they were run. Each line is one hold of the count with one thing changed, and one try.

**A tablet, hold 7003, about 5 camera pixels to a cell**

| Edge between colours | Blur in brightness | Filling in | Read | First look | Slow rounds |
|---|---|---|---|---|---|
| 1.7 | 0.97 | mine | yes | 0.61 | 3 |
| 2.05 | 0.97 | mine | yes | 0.56 | 6 |
| 2.25 | 0.97 | mine | **no**, came to 0.642 of 0.668 | 0.53 | 19 |
| 2.6 (likely, the count) | 0.96 | mine | **no** | 0.45 | 6 |
| 2.6, blurred at the very end instead | 0.96 | mine | **no** | 0.47 | 6 |
| 2.45 | 1.45 | mine | **no** | 0.48 | 7 |
| 2.6 | 1.52 | plain, as in the maker's camera: no false colours | yes | 0.56 | 3 |

**A MacBook at its usual setting (hold 7001) and another phone (hold 7005)**

| Edge between colours | Usual MacBook | Another phone |
|---|---|---|
| 1.7 | read after 9 slow rounds (0.58) | read after 59 slow rounds, 16 minutes (0.56) |
| 2.05 | **no**, came to 0.641 (0.54) | **no** (0.52) |
| 2.6 (likely, the count) | **no** (0.43) | **no** (0.45) |

**A MacBook at its exact setting, hold 7007**

| Edge between colours | Blur in brightness | Read | First look | Slow rounds |
|---|---|---|---|---|
| 2.6 (likely, the count) | 0.96 | yes | 0.62 | 3 |
| 2.85 | 1.34, a softer lens | yes | 0.58 | 3 |
| 3.1 | 1.66, a softer lens still | yes | 0.54 | 5 |
| 2.95 | 0.96, only the colour smoothed more | **no**, came to 0.59 | 0.55 | 7 |
| 3.3 (harsh, the count) | 1.90 | **no** | 0.39 | 6 |

In words, with a blur of about 1 in brightness and with false colours:

- a **tablet** is read up to an edge between colours of about 2.1 fine pixels. At 2.25 it is just not read, at 2.6 it depends on the hold;
- a **MacBook at its usual setting** and **another phone** are read at 1.7 and not at 2.05;
- a **MacBook at its exact setting** is read at 2.6, on all three holds tried. If the lens makes the edges wider, it is read up to 3.1 with a blur of 1.66. If the phone smooths only the colour, 2.95 is too much. So there is not much to spare in colour here either;
- a **24-inch monitor** is read all the way, at 3.3 with a blur of 1.9.

**The width of the edge is not all.** What made the edge so wide counts too, as the last table shows. And with the plain filling in of the maker's camera, the same tablet with the same colour width was read, although its brightness was softer. The plain way spreads each colour by itself. It makes no false colours, and it evens out some of the noise. Which of the two did it was not tried apart, and it is one hold and one try. But it explains much of the gap between the two cameras, and it means that one width can't settle the question alone.

## What to try first

The other two ways, as they stand. All simulated.

| Way | Phones | Small screens | A 24 or 27-inch monitor (1080p, 100%) |
|---|---|---|---|
| **Close-up from 5 cm, 0.5×** (`../../worst/results/count-*.jsonl`, E61 and after) | 13 Pro, 14 Pro, 15 Pro, 16, 16 Plus, 16 Pro, 17, 17 Pro, 18 Pro | One photo 16 of 20, two or three photos with every flaw 18 of 18. The 4 that failed are tablets that get darker towards the edge. With a second pretend camera 8 of 8 (E51, no phone's screen among them). Slow: 100 to 780 s there, up to 970 s here | not needed |
| **1× from 15 cm** (`../../desk/`, E64, E65) | the 13 and most others. For the 15, 16, 17 and Air the 15 cm is a guess. 20 cm for the 14 Pro and 15 Pro | nothing read | 21 of 21 of five kinds of phone with a cheap monitor's likely flaws, and 15 of 15 with a second pretend camera. From 15 cm at the first look |
| **2× from 20 cm** (this page) | 14 Pro, 15 Pro and every iPhone from the 15 on | MacBook at its exact setting. The rest only with a kind camera | read at once, 2 of 2 here. In `../count.jsonl` 3 of 3 with the careful and the soft lens. Not with the bad lens, and not with a very sharp one in front of a monitor without a flaw |

That comparison was not quite fair yet. The photos of the close-up and of 1× were counted with edges between colours of about 1.25 pixels (simulated, `../sources.txt`, part 8), where two published 12-megapixel photos have 1.4 to 2.1. So both were tried with my treatment too (`near.py`): noise reduction on colour and edges of 2.1 to 2.25, the soft end.

| Way, colour edges 2.1 to 2.25 of its own pixels | Screen | Read | First look | Slow rounds |
|---|---|---|---|---|
| Close-up from 5 cm, one photo | MacBook, exact setting | yes | 0.56 | 3 |
| | MacBook, usual setting | yes | 0.53 | 13 |
| | Tablet | yes | 0.55 | 6 |
| | Another phone | **no**, came to 0.56 | 0.47 | 6 |
| | The same, colour not smoothed further | **no**, came to 0.66 | 0.52 | 19 |
| **Close-up from 5 cm, three photos** | The same phone | **yes** | 0.42 to 0.47 | 9 |
| 1× from 15 cm, one photo | 24-inch monitor, cheap | 2 of 2 | 0.84, 0.75 | 0, 1 |

(`more.jobs` part H and `fourth.jobs`, one try a line.) So the close-up loses something too when colour is as soft as in published photos: one photo of a phone was not enough. Three were. Three 2× photos of the same kind of screen, with the likely lens and the same seed, were not enough. The close-up did better although it was given the soft end of what is known of its colour, and the 2× photo only the middle. The monitor was read either way.

**So, to try first:**

1. **If there is a 24 or 27-inch monitor, use it.** That is the way with the most to spare. With most iPhones use 1× and go as near as the phone focuses. That is 15 cm for the 13 and 13 Pro (published). For the 14, 15, 16, 17 and Air 15 cm is a guess. With a 14 Pro or 15 Pro, which focus no nearer than 20 cm, press 2×. Turn Macro Control off (wrong, put right later: leave it on and tap the small flower that appears).
2. **A MacBook, a tablet or a phone, and an iPhone whose 0.5× camera can focus** (13 Pro, 14 Pro, 15 Pro, any 16 but the 16e, 17, 17 Pro, 18 Pro): the close-up from 5 cm, three photos. It is slow and awkward, and it is the only way that was read from every small screen here with colour as soft as in published photos.
3. **A MacBook and an iPhone 15, 15 Plus, 16e, 17e or Air.** These have no 0.5× camera that can focus near. For them 2× is the only way to a small screen. Set the MacBook to its exact setting: in Displays, the size at which 2 × 2 real pixels make one page pixel. On the 13-inch MacBook Air of these tests that is 1280 × 832. Take three photos. In this simulation a tablet worked now and then, and a phone or a MacBook at its usual setting did not.
4. A plain 13, a 14 or older has neither. Only a monitor.

Anyone who can do the close-up should still take one photo at 2× besides. It costs a few seconds and answers the question below.

## How one real photo settles it

**Show p100 with `../../show.html` on a MacBook at its exact setting or on a tablet, press 2×, take the photo from 20 to 22 cm, and run `python3 ../../desk/read.py photo.heic out.bin`.** The line "first look" says how much of red, green and blue came through. It has everything in it, the false colours too. Compare. The numbers for my cameras are from one to three photos each:

| First look: all (red, green, blue) | MacBook, exact setting | Tablet | What it means |
|---|---|---|---|
| Like the maker's careful camera | 0.77 to 0.82 (0.71 to 0.77, 0.96 to 0.99, 0.64 to 0.69) | 0.65 to 0.74 (0.57 to 0.66, 0.91 to 0.99, 0.48 to 0.58) | The claim stands for small screens |
| Like my likely camera | 0.62 to 0.67 (0.50 to 0.55, 0.84 to 0.92, 0.52 to 0.56) | 0.45 to 0.52 (0.32 to 0.35, 0.74 to 0.84, 0.31 to 0.36) | The MacBook at its exact setting and a monitor, a tablet now and then |
| Like my harsh camera | 0.39 (0.30, 0.61, 0.25) | 0.28 (0.16, 0.54, 0.13) | Monitor only |

All 37 single photos of p100 in these lists, whatever the camera: under 0.51 none of 12 was read, from 0.51 to 0.55 4 of 9, and from 0.555 up all 16. So the first look of one real photo says more than the simulation can.

**The width and the blur by themselves:** show `patches.html`, turn the phone 5 to 10 degrees, take the same photo at 2×, and run `python3 settle.py photo.heic`. It gives the two numbers of the tables above in fine pixels, by the project's own measure of edges. It was tried on seven pretend photos of that page (`settle.txt`). The blur comes out clearly on a tablet and on a MacBook at its exact setting. A MacBook at its usual setting blurs the page itself, so don't use that one for this. For colour look at "half size" and at the middle edge, the second number, which spreads more than the first:

| Edge between colours by the chart measure | On `patches.html` on a tablet, half size, the middle edge, blue and red |
|---|---|
| 1.7 | 2.4, 2.3 |
| 2.05, a tablet is still read | 2.7, 2.65 |
| 2.6, a tablet is read now and then | 3.3, 3.3 |
| 3.3, only a monitor is read | 4.1, 3.9 |

A third photo from the same place at 1× would say what 2× gains at all.

## What is wrong or missing in `../README.md`

Nothing outside `check/` was changed. These are for whoever mends it.

1. **The lines "not back yet" are back** (`../more.jsonl`). They are the maker's own test of edges between colours as wide as the middle of real photos, 2.7. Tablet: read after 3 slow rounds, first look 0.62. MacBook at its usual setting: **not read**, 0.47. Another phone: **not read**, 0.49. The tablet with k100 and the colour blurred twice as much as careful: **not read** after 57 slow rounds. So the maker's own camera agrees with mine on the usual MacBook and on the phone.
2. **"It works on most small screens" rests on a lens that is sharper in colour than most real photos.** The page says so further down ("may be too kind there"). It belongs in the headline. With the middle of the real photos it is one small screen of the four, and the tablet now and then.
3. **The filling in without false colours** is listed as a kindness without a size. On one tablet it was the difference between read and not read, at the same colour width.
4. **"Three photos mend a photo that falls a little short"** is true with the careful lens. With my likely camera 0 of 2.
5. **k100 as a way out for red and blue** did not work with colour of the middle width, 0 of 2 here and 0 of 1 there.
6. **"To try it for real"** names a tablet or a MacBook. It should name the MacBook at its exact setting, or a 24-inch monitor, and tell people whose 0.5× camera can focus to do the close-up first.
7. `../sources.txt`, part 8, still calls the careful lens's colour "softer than most". `../README.md` already says that this is wrong by one reading of the measurement.
8. `../../worst/` has no README, though this check was told to compare with one. Its numbers are in `../../worst/results/` and in the log (E59, E61).

Nothing wrong was found in the counting. The table of `../README.md` agrees with `../count.jsonl`: 55 lines, 30 read. The other lists agree too: 5 of 8, 22 of 35, 12 of 13. There are no wrong bytes in any of them.

## Not tried

- **No real photo.** Two pretend cameras by two people are still pretend. Both rest on the same few published photos.
- Real 2× photos may be worse in colour than "likely". The pretend lens, the blocks and the phone's colour work are all counted in fine pixels. If in the 12-megapixel files (edges 1.4 to 2.1 of their own pixels wide) it was the size of the colour patches that made the edges so wide, the same patches are twice as many pixels wide at 2×, and the edges would be 2.8 to 4.2 (computed, a line of reasoning and not a measurement).
- They may be better too. A phone that joins several frames would have less noise and could fill in colours better.
- A 1× photo of a small screen with this camera. That 1× reads nothing there is the maker's result and was not tried again.
- MacBooks other than the 13-inch Air. A 14 or 16-inch MacBook Pro has smaller pixels.
- One or two tries a line. That shows what can happen, not how often.
- A 27-inch monitor at 2×, a laptop with Windows at 125%, the photos of 24 and 48 megapixels, a dim screen, the smaller sensors of the 15, 16, 17 and Air, and the reader of `../../trust/`.
- Another reader might get more out of the same photos. "Not read" means not read by this reader.

## Files

| File | What it is |
|---|---|
| `camera.py`, `near.py` | The pretend 2× camera, and the close-up and the 1× photo with the same treatment |
| `edges.py`, `edges.txt` | How sharp each lens is, by the project's own measures |
| `sources.txt` | What the camera rests on, each with a link and how far to trust it |
| `trial.py` | One whole read, or a whole list |
| `count.jobs`, `more.jobs`, `third.jobs`, `fourth.jobs` | The four lists, each written before it was run. The fourth is about the close-up |
| `count.jsonl`, `more.jsonl`, `third.jsonl`, `fourth.jsonl` | What came out: 42 lines, 21 read, no wrong bytes |
| `results.txt`, `table.py` | Every read in one table |
| `patches.html`, `settle.py`, `settle.txt` | A page of coloured patches and a measure for one real photo of it, tried on pretend photos |
| `numbers.txt`, `numbers-again.py` | Not part of this check: another person's working out of the numbers of `../README.md`. It also says why the comparison with 1× is not fair yet |
| `dev.txt` | Photos made to look at before the count, and what was changed in `camera.py` while the count ran |
