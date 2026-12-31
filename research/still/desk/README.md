# From an ordinary monitor or a TV, with the ordinary camera

**Everything here is simulated.** The photos are pretend ones and so are the screens. No real phone has photographed one of these codes from a monitor or a TV, the reader has never run on a phone, and nothing on the site or in the app uses it. Numbers that others published are in `sources.txt`, each with where it comes from and how far to trust it.

**Checked by another since** (`check/README.md`, E65 in `../../log.md`). On a 1080p monitor at 100% the claim held, within limits: 40 of 40 on the checker's first list, with a second pretend camera among them. Four things below don't hold as written. Windows at 125% or 150% stops it only when the code is drawn 375 page pixels wide; `../show.html` keeps whole screen pixels to a cell, and then a 4K monitor at 150% was read 2 of 2 and a 15.6-inch laptop at 125% 0 of 3. A soft lens is likelier than this page lets on: one real photo in six was softer than 1.5 (E38), and that stops a phone that focuses from 20 cm in front of a 24-inch monitor. "Read at the first look with 4.3 camera pixels to a cell" is true of one pretend camera only. A 15, 16, 17 or Air saves 24 megapixels unless told otherwise, which helps and is not counted here. The text below is left as its maker wrote it.

**Counted again with colour as soft as in real iPhone photos** (`../recount/`, E74 and E75, 25 December 2026). The cameras here were sharper in colour than most real ones. With the second pretend camera at 15 cm in front of a cheap 24-inch monitor, one photo was read 5 times of 6 at the middle of the real photos and 4 of 6 at their softest tenth. So take three.

The best way so far is a close-up from 5 cm with the 0.5× camera (`../README.md`). It needs a phone whose 0.5× camera can focus. The phone has to be that near because the squares are small: on a MacBook a page pixel is 0.2 mm wide.

A desk monitor has bigger pixels: 0.275 mm at 24 inches and 1080p, 0.311 mm at 27 inches (computed). So the question here is: **can the ordinary 1× camera, which every iPhone has, read the same code from the nearest it can focus, 15 to 20 cm?** The code is p100: 375 × 375 squares, one page pixel each, 100,128 bytes, in one ordinary photo.

## The answer

In the simulation, yes. From a 24 or 27-inch 1080p monitor it came back from **24 of 24** photos: 8 of 8 with a careful lens and nothing else wrong, and 16 of 16 with all the camera's flaws and all the likely flaws of a cheap monitor put in together. Three other phones: 5 of 5.

It is not safe yet, for four reasons.

- **A phone that focuses no nearer than 20 cm has little to spare in front of a 24-inch monitor.** That is the 14 Pro and the 15 Pro. A square is then only 3.6 to 3.8 camera pixels wide. All four photos with the likely flaws were read, but none at the first look. Each took three to six slow rounds. With the 13, which focuses at 15 cm, all eight such photos from the two monitors were read at the first look.
- **A light that flickers** stops the reader. With every flaw at its bad size it was 0 of 6, and the flicker alone is enough.
- **A 1080p TV** stops it, set up for a computer or not: 0 of 5. A 4K TV was read either way: 5 of 5.
- **Windows at 125% or 150%** stops it: 0 of 6.

The flicker, and the TV that is set up, could be mended afterwards. See "Two small mends" below.

**To try it for real:** a 24 or better a 27-inch 1080p monitor, turned up bright, with Windows and the browser at 100%. Show p100 with `../show.html`. If the view jumps and a small flower appears when you come near, tap the flower, so that the phone stays with its 1× camera. If it jumps and there is no flower, turn Macro Control on in Settings, Camera, and look again. (This page used to say "turn Macro Control off". That was wrong: it takes the flower away.) Go as near as it focuses sharply, with the whole code and some white round it in the photo. Then `python3 ../anylens/read.py photo.heic out.bin`, the newest reader. The one it is built on reads what the reader of this count reads (`../trust/other/`). If it fails on a TV or with a flickering backlight, try `python3 mended/read.py`. Keep the photo, read or not.

## The count

`count.jobs` was written before anything of it was run. Every line is here, read or not: 60 photos, 39 read. The list was made to hold many things that were likely to fail, so 39 of 60 says nothing about how often it works. "All" is all the camera's flaws together. "Cheap" is all the likely flaws of a cheap monitor together, "bad" the same at their bad sizes (`flaws.py`). "First look" is explained under the table.

| Screen | Camera | Put in | Read | First look | Camera pixels to a square |
|---|---|---|---|---|---|
| 24 inches, 1080p | 14 Pro, 15 Pro (20 cm) | careful lens only | 2 of 2 | 0.82 to 0.83 | 3.7 |
| | 13 (15 cm) | the same | 2 of 2 | 0.90 | 5.3 to 5.5 |
| 27 inches, 1080p | 14 Pro, 15 Pro | the same | 2 of 2 | 0.91 to 0.92 | 4.0 to 4.1 |
| | 13 | the same | 2 of 2 | 0.85 to 0.89 | 5.8 to 5.9 |
| 24 inches, 1080p | 14 Pro, 15 Pro | all, cheap | 4 of 4, after 3 to 6 slow rounds | 0.58 to 0.64 | 3.6 to 3.8 |
| | 13 | all, cheap | 4 of 4 | 0.83 to 0.87 | 5.1 to 5.4 |
| | 13 Pro, 14 | all, cheap | 1 of 1 | 0.88 | 5.3 |
| | 15, 16, 17, Air (15 cm is a guess) | all, cheap | 2 of 2 | 0.79 to 0.82 | 5.3 to 5.5 |
| | 12 (12 cm, that of the 12 Pro) | all, cheap | 2 of 2 | 0.85 to 0.87 | 6.1 to 6.2 |
| 27 inches, 1080p | 14 Pro, 15 Pro | all, cheap | 4 of 4, three after 2 slow rounds | 0.72 to 0.78 | 4.0 to 4.3 |
| | 13 | all, cheap | 4 of 4 | 0.83 to 0.87 | 5.9 to 6.2 |
| 24 and 27 inches | both | all, **bad** | **0 of 6**, the code was not found | none | 3.6 to 5.9 |
| 27 inches, 1440p | 14 Pro, 15 Pro | all, cheap | **0 of 2** | 0.46 to 0.51 | 3.2 to 3.3 |
| | 13 | all, cheap | 2 of 2 | 0.77 to 0.78 | 4.4 to 4.6 |
| 27 inches, 4K at 200% | both | all, cheap | 2 of 2 | 0.76 and 0.91 | 4.3 and 6.2 |
| 15.6-inch laptop at 125%, drawn hard | 13 | all, cheap | **0 of 2** | 0.36 to 0.39 | 4.3 to 4.4 |
| the same, drawn blended | 13 | all, cheap | **0 of 1** | 0.42 | 4.1 |
| 27 inches, 4K at 150%, drawn hard | 13 | all, cheap | **0 of 2** | 0.40 to 0.41 | 4.4 to 4.6 |
| the same, drawn blended | 13 | all, cheap | **0 of 1** | 0.51 | 4.6 |
| 43-inch TV, 1080p, set to PC | both | all, TV | **0 of 3** | 0.73 to 0.75 | 5.7 to 6.3 |
| 43-inch TV, 4K, set to PC | both | all, TV | 3 of 3 | 0.90 to 0.94 | 5.9 to 6.4 |
| 43-inch TV, 1080p, as out of the shop | both | all, TV | **0 of 2** | 0.12 | 5.9 to 6.3 |
| 43-inch TV, 4K, as out of the shop | both | all, TV | 2 of 2 | 0.76 to 0.78 | 5.8 to 6.1 |
| 43-inch 4K TV that enlarges 1080p itself, blended | both | all, TV | **0 of 2** | 0.57 to 0.60 | 5.9 to 6.3 |
| the same, each pixel plainly repeated | 14 Pro, 15 Pro | all, TV | 1 of 1 | 0.89 | 6.1 |

**First look.** Some of the squares are known to the reader beforehand. Their colours tell how much of the code the photo carries. The code needs 0.668. If the first look carries clearly more, the code is read at once, in about a minute. If it carries less, slow rounds can help, down to about 0.53 here. More than 0.668 is not always enough. If the errors pile up in one colour or in one place, the code still fails, as on the 1080p TV. Few tries were made of each kind, so "4 of 4" is not a rate. It only says that the thing isn't rare.

## What breaks it first

Every line below is one and the same photo, with all the camera's flaws and one flaw of the screen more (`break.jobs`, `break2.jobs`, `break3.jobs`). One try each. "Usual" is what a cheap monitor or an ordinary TV is likely to do, "bad" is a bad one. Many of these sizes are guesses (`sources.txt`, part 5).

| Flaw | 14 Pro or 15 Pro from 20 cm, 3.75 camera pixels to a square | 13 from 15 cm, 5.4 camera pixels |
|---|---|---|
| None but the camera's own | read, 2 slow rounds | read at once |
| Lens softer than careful (blur 1.2 in the middle) | read at 1.35, **not at 1.5** | read at 1.5 and at 1.8 |
| Light that goes on and off 200 times a second | read if it is on 60% of the time, **not at 30%** | **not at 30%** |
| The same, 500 times | **not at 30%** | not tried |
| Sparkle of a matt screen (usual 3.5%, bad 7%) | read at 5%, **not at 7%** | read at 7%, **not at 10%** |
| TV: bright and dark blue pixels in turn (guess: 30%) | read at 20%, **not at 30%** | **not at 30%** |
| TV: the same in all three colours, as strong as can be | **not read** | not tried |
| TV: edges drawn too strong (usual 0.2) | read at 0.1, **not at 0.2** | read at 0.2 |
| TV: black and white cut off | **not read** | read at once |
| TV: colour sent for every second pixel only | **not read** | not tried |
| TV: picture enlarged by 3% | **not read** | not tried |
| VA panel whose pixels light by halves | **not read** | read at once |
| Rows lighter and darker (usual 0.5%, bad 2%) | read at 2%, **not at 5%** | not tried |
| Light that follows the picture (bad 20%) | read at 20%, **not at 40%** | not tried |
| Colours that change when seen aslant, VA (bad 0.25) and TN (bad 0.4) | read at 0.5 and at 0.8 | not tried |
| Blur of the matt surface | read at 0.15 of a square | read at 0.15 |
| Uneven light (bad 10%) | read at 20% | not tried |
| 6-bit panel that flips, dim screen of 100 nits, blue stripe first | read | not tried |

In words:

1. **The number of camera pixels to a square decides most.** With all the likely flaws of a monitor, every photo in the count with 4.3 or more on whole pixels was read at the first look. From 4.0 to 4.2 it took two slow rounds, and from 3.6 to 3.8 three to six. At 3.3 and below nothing with these flaws was read. This is why the 14 Pro and 15 Pro want a 27-inch screen, not a 24-inch one. The likely reason, not tried by itself: along each row only every second photosite can see red, or blue.
2. **Then the lens.** At 20 cm a lens a quarter softer than the careful one is too soft. At 15 cm one half as soft again was still read. Out of focus counts as a softer lens.
3. **Then the light behind the screen.** RTINGS says that nearly 90% of the monitors they tested don't flicker (published by others).
4. **Windows at 125% or 150% and TVs in their ordinary picture mode** break it by what they do to the picture before it is shown. Half of the colour is gone then, or squares are of uneven width. By reasoning, holding the phone nearer can't bring that back. That was not tried. On a 4K TV each square has four real pixels, and that saves it.

## How much is to spare

The first look can be compared with that of the close-up from 5 cm. Its photos were made again with the same reader (`near.jobs`, 8 photos of a Mac, a phone and a tablet, all read).

| | First look | At its best in the slow rounds |
|---|---|---|
| Needed | 0.668 | 0.668 |
| Close-up from 5 cm | 0.51 to 0.62 | 0.79 to 0.91 |
| 24 and 27 inches, both cameras, careful lens only | 0.82 to 0.92 | not needed |
| 24 inches, 13, all and cheap | 0.83 to 0.87 | not needed |
| 27 inches, 14 Pro, all and cheap | 0.72 to 0.78 | 0.77 to 0.81 |
| 24 inches, 14 Pro, all and cheap | 0.58 to 0.64 | 0.75 to 0.78 |

So from 15 cm there is more to spare than in the close-up. The reader took about one minute there, and two to five for the close-ups, on the same busy computer. From 20 cm, on a 24-inch screen, there is less to spare than in the close-up.

**From 30 cm** (`far.jobs`), where no iPhone changes to its 0.5× camera: a careful lens and nothing else, 1 of 4 (27 inches, 13, 3.1 camera pixels to a square). With the likely flaws, 0 of 2, and from about 27 cm 0 of 2. So 30 cm is too far for the 1× camera.

**Held loosely**, tipped by up to 20 degrees, turned by up to 15, and with a hand two and a half times as unsteady: 4 of 4, two of them with all the likely flaws. The hold is not what breaks it.

**Three photos read together:** read after one slow round, on the 24-inch monitor with the 14 Pro's camera and the likely flaws, where one photo took three to six. One try. Three photos with every flaw at its bad size were not read, because of the flicker.

## Two small mends, tried after the count

Two of the failures had a plain and small reason. The mends are in `mended/read.py`, a copy that imports `../reader/` and changes nothing there. It was written after the count, with three of the failed photos at hand (`tries.jsonl`). So the numbers in this part are weaker than the count.

- **TVs that make one blue pixel brighter and its neighbour darker**, as on a chessboard. The reader learns one rule for all squares, and here two kinds of squares need two. With a rule for each kind, a 43-inch 1080p TV set to PC went from 0 of 3 to 3 of 3, and 2 of 2 fresh photos were read too.
- **Flicker.** The photo gets dark bands, and at 200 times a second the reader doesn't even find the code. But the white page beside the code shows the same bands, so they can be measured there and evened out. A cheap monitor that flickers 200 times a second was then read from 2 of 2 fresh photos, and so were the two photos of the list above that flicker alone had stopped at 20 cm (200 and 500 times a second). With every flaw at its bad size the code was found in all six photos and read from 2 of them, both taken with the 13's camera (one of the six is in `tries.jsonl`).

Three photos that had been read before were read again, so the mends did no harm there. Three photos are few.

What they did not help: Windows at 125% (one try), the TV's bright and dark pixels at a TV's full strength on a 24-inch screen from 20 cm (one try), and the VA panel whose pixels light by halves (one try). The slow rounds still know one kind of square only.

## What was changed in `trial.py`

`trial.py` was looked over before the count. These things were wrong or too kind, and were changed:

- The light: 200 nits and not 250. 250 is a monitor turned up nearly all the way.
- The squares: 0.2745 mm on a 24-inch monitor and not 0.2767. The TV's likewise, a little smaller.
- The 13's lens opening: 3.19 mm and not 3.3.
- The phone now stands back until the whole code and ten squares round it are in the photo. Before, a corner could be cut off.
- Raw photos: the lens bends the picture by 3% and not 12%. This is a guess, and no raw photo was tried here.

The three scouts from before (`scout.jsonl`, all read) are kept. They were made with the kinder numbers. One of them was made again with the old numbers, to check that nothing else had changed: the photo file has the same size, to the byte. The first two changes make it a little harder. The others do little here.

The pretend screen was looked at by eye with each flaw by itself, and so were a few of the photos. With all flaws off the screen is the same, number for number, as the one in `../../chart/pretend.py`.

## Not known, and not tried

- **No real photo.** All of this is one pretend camera and one pretend screen, by people who also wrote the reader's tests. The first real photo can overturn any line.
- **How near the phones focus.** 15 cm for the 13 and 20 cm for the 14 Pro have good sources. For the 15, 16, 17 and Air 15 cm is a guess, between reports of 10 and 20. For the 12 it is the 12 Pro's 12 cm. For the 11, 14, 16e and 17e nothing was found.
- **Phones that change to the 0.5× camera by themselves when near.** The 13 Pro does it at about 14 cm and the 16 Pro at 15 to 18 cm (published by others). That is just this distance. Tap the flower that then appears, or this isn't the 1× camera at all.
- **The sizes of the flaws.** Several are guesses: how strong a TV's bright and dark pixels are, how much a TV sharpens, how a TN panel changes from top to bottom. How much a matt screen sparkles was published for three panels, none of them a named monitor.
- **Not tried:** screens with a fourth, white stripe, raw photos, other sizes than p100, TV and monitor flaws on more than one or two holds each, a photo in a bright room, reflections of the phone or of a lamp, a browser zoomed to something other than 100%.
- `sources.txt` was written before the trials. Its last line, that none of the flaws had been tried, is no longer true.

## What is here

| File | What it is |
|---|---|
| `trial.py` | Makes a pretend photo of a code on such a screen and lets the reader read it |
| `flaws.py` | What monitors and TVs do wrong, each by a name, off unless given |
| `read.py` | `../reader/`, which besides says how much the first look carries |
| `mended/read.py` | The same with the two mends. `READER=desk/mended` in `trial.py` |
| `count.jobs`, `count.jsonl` | The list that was written first, and what came out |
| `break*.jobs`, `far.jobs`, `near.jobs`, `more.jobs`, `more2.jobs`, each with its `.jsonl` | One flaw at a time; farther and loosely; the close-up from 5 cm; the mended reader. Each list was written before it was run |
| `try.jsonl`, `tries.jsonl`, `scout.jsonl` | Tried while things were being written. Not counted |
| `results.txt` | Every trial in one table, by `table.py` |
| `jobs.sh`, `near.sh` | Run a list |
| `sources.txt`, `sizes.py`, `sizes.txt` | What others published about phones and screens, and what was computed from it |
