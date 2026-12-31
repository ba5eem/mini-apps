# Research: how much can one still code hold?

The question this folder works on: **can one still picture, 375 pixels wide, hold a 100 KB app that an iPhone reads from a screen?** Today's codes hold 2,854 bytes in black and white and up to 8,578 in colour, and the biggest a phone has read holds about 6,000 (E84).

Everything is kept here: every script, every result as it came out, the dead ends, and the sources. Nothing is thrown away, because the highlights are meant for the website and the whole record is meant for a research paper.

This is research. Nothing in this folder is a claim about what Bitzy does today.

## Where it stands

**Paused on 31 December 2026. To go on, start at [`RESUME.md`](RESUME.md).** The write-up is [`notes/2026-12-31-where-100kb-stands.md`](notes/2026-12-31-where-100kb-stands.md). In short: 100,128 bytes come back from pretend photos (74 of 84 with up to three photos, E81), but from photos made like a real iPhone's 0 times of 13, where 58,035 bytes came back 3 times of 4 (half real, E83). No real photo has been taken. The simulated rows below are all from pretend cameras that smooth colour in another way than real iPhones seem to (E82).

**Read by a real iPhone** (measured by other sessions on this repository; E1, E17 and E20 in `log.md`):

| What | Bytes | How we know |
|---|---|---|
| Black-and-white code | 2,854 | Phones read it |
| Colour code, biggest a phone has read (Drop Blocks Plus, 105 squares wide) | 2,899 | A real iPhone, from a screen. At this size some colour codes do not open and nobody knows why: three of the ten Plus games needed their codes redrawn, and of ten other codes 101 and 105 squares wide only one opened (E20). |
| Dense code, the biggest a phone has read (Plus Trio, 2 strengths of each colour, cells 2 page pixels wide, 374 page pixels wide) | about 6,000 | A real iPhone, from a MacBook's screen, by pointing, on 22 December 2026 (E84) |
| Colour code at one screen pixel per square (Orbit) | 970 | A real iPhone, held close |
| Dense code, the densest a phone has read: Orbit Plus with 8 strengths of each colour, cells 3 page pixels wide, half the code spare, 258 page pixels wide | 2,556 | A real iPhone, from a MacBook's screen, at the third press of the picture button |
| Dense code with cells 2 page pixels wide (Plus Arcade, 374 page pixels wide) | 16,751 | Tried once on a real iPhone. It did not open. |
| Colour code, full size (177 squares) | 8,578 | Tried at 8.5 KB on a real iPhone. It read one of the three layers. |
| A moving code (Plus Arcade) | 16,751 | A real iPhone, at the first attempt. Not a still picture, so not an answer to this question. |

**Not read by any phone** (arithmetic and simulation). In short: with our pretend cameras the goal is met. With a camera made from measurements of real iPhone photos it is not (E82, E83). No real photo has been tried.

| What | Bytes | How we know |
|---|---|---|
| **A still code of 375 × 375 plain colour cells, from one ordinary hand-held photo with the close-up camera, 4 to 6 cm away** | **100,128** | Simulation only. **One photo is enough for a tablet and for a Mac at its exact display setting (5 of 5 each); three photos together for a Mac at its usual setting (6 of 6) and for another phone's screen (5 of 6), where one is not (0 of 5 each).** That is with colour as soft as in real iPhone photos of screens, which was measured (E73 to E75). A better reader and a stronger code of the same size have since read one photo of a usual Mac 6 times of 6 and of another phone 5 of 5 with the same pretend camera, but a usual Mac 0 of 2 with our harsher one (E79). A bigger count is being made. Earlier counts were better, 14 of 14 with one photo (E46), and 8 of 8 from a second pretend camera (E51), because those cameras were sharper in colour than most real ones. It also needs a lens about as sharp as in the real close-ups that were measured (E44), and a middle that is not blown out (or three photos of unlike brightness, E54). |
| **The same code on an ordinary desk monitor of 1920 × 1080, 24 or 27 inches, from one hand-held photo with the ordinary 1× camera, 15 to 20 cm away** | **100,128** | Simulation only: 29 of 29 photos with a careful lens or with every likely flaw of the camera and of a cheap monitor together (E64), and 40 of 40 by a checker with a second pretend camera and flaws of its own (E65). With colour as soft as in real photos, one photo from 15 cm was read 5 times of 6, and 4 of 6 at the softest tenth of real photos (E74, E75). Every iPhone has that camera. It has least to spare with a phone that focuses no nearer than 20 cm in front of a 24-inch monitor, where a slightly soft lens stops it. Not read: an older TV of 1920 × 1080, a laptop set to 125%, a backlight that flickers strongly. A 4K TV was read 6 of 6. |
| **The same code in a raw photo, as an app can take it, before the phone smooths the colour** | **100,128** | Simulation only: one close-up was enough on all four kinds of small screen, 8 of 8, with a lens as sharp as real files speak for (E76). With a softer lens and less light it takes three photos at a longer time, 5 of 7. Nobody has shown that an iPhone gives an app a raw photo from its 0.5× camera at 5 cm: some say so, others report errors. |
| The same width on the page with 750 × 750 cells, each one real pixel of the screen | 100,192 and 197,396 | Simulation only, one try each (E45). Not on a Mac at its usual setting, and not with the main camera. The picture file is 750 pixels wide. |
| The densest dense code a phone has read, made 375 page pixels wide | 6,238 | Arithmetic (E17). 100 KB is 16 times this. |
| Picture code, 375 × 375, 512 colours per pixel | 95,000 to 124,000 | Simulation only |
| Picture code, 375 × 667, 64 colours per pixel | 107,000 to 147,000 | Simulation only |
| Picture code, 375 × 375, on a 13-inch MacBook Air at its usual display setting, which re-scales what a page draws | 90,000 to 96,000 | Simulation only, from a pretend RAW photo, with a guess at how a Mac re-scales (E16, E18). At the setting that doesn't re-scale: 137,000 to 143,000. |
| The same, from a pretend ordinary iPhone photo at 1×, at three distances | 63,000 to 93,000 | Simulation only (E18, `chart/results/v2/expect.txt`). At the setting that doesn't re-scale: 98,000 to 131,000. |
| The same, if real photos are as soft as the phone's dense-code results suggest (blur 3.5 camera pixels where the rows above assume 1.5) | 23,000 to 26,000 with cells 2 page pixels wide, 13,000 to 17,000 with cells 1 wide | Simulation only, fitted to one real result (E19) |
| A 375 × 375 picture opened as a file instead of photographed, 64 colours | 105,000 | Arithmetic and a file test. No reader exists. |
| Roughly the most a photo could hold with a better reader, at 3.5 camera pixels to a cell, for levels used evenly (and for the loosest estimate) | 133,000 (163,000) at a blur of 1.5; 80,000 (108,000) at 2.5; 44,000 (67,000) at 3.5 | Computed from the model, after an assumed 85% code (E22, corrected in E26). The cell-by-cell reader gets nine tenths of the first figure in a sharp photo and under half in a soft one. |
| A wave code that really returned its bytes from a pretend raw photo (data written as waves, not cells) | 101,887 with 4 camera pixels to a cell and a blur of 1.5; 88,761 at 3.5 and 1.5; 36,203 at 3.5 and 3.5 | Simulation only, but decoded bytes checked by SHA-256, not an estimate (E24). An ideal photo: the reader was told exactly where the cells are, and the biggest codes fail with any one ordinary flaw, such as 6% darker corners or cells placed a twentieth of a cell wrong (E26). |
| **A still code of plain colour cells, from one ordinary (HEIC) photo at 1×, the reader told nothing but the file** | **101,586 to 131,265** from a sharp photo of a screen that draws the page exactly; 85,133 at a Mac's usual setting; 24,162 at a blur of 3.0 and nothing at 3.5 | Simulation only. Decoded bytes checked by SHA-256, three of three photos each (E35), and checked separately (E33), E37). With photos saved as coarsely as an iPhone saves them and a lens slightly out of focus: 110,296, 101,586 with everything at once, one photo each (E37). |
| The same with the camera's 2× button | 131,265 at a blur of 2.0; 92,876 at 3.5; at a Mac's usual setting 101,586 at 1.5 and 58,035 at 3.5 | Simulation only (E36). It gains nothing if 2× photos are exactly twice as soft, which is what the optics say; real photos did not settle it (E39). |
| The same from three photos read together | 101,586 at a Mac's usual setting at 1×; 110,296 at 2× and a blur of 3.5 | Simulation only (E35, E36) |
| How many levels of each colour a real iPhone can tell apart in a cell one page pixel wide | not known | The test picture in `chart/` measures it |

The first real photo decides the rest. See `notes/2026-12-22-100kb-in-375-pixels.md` for the first reasoning and `log.md` for every experiment.

Two things are certain without any model. 100 KB in 375 × 375 page pixels needs cells about one page pixel wide: with cells 2 wide it would need 29 bits a cell, and a screen pixel has 24 (E18). And the biggest still code a phone has read holds about 6,000 bytes, a seventeenth of 100 KB (E84).

The simulations say a cell one page pixel wide carries 5 to 9.5 bits in an ordinary photo at 1×. The one place the model can be held against a real phone is the dense codes, and there the phone did much worse than the model expects. The project's own dense reader, run on this folder's pretend photos, opens every dense code in the first table every time (E19). So the stills the real phone read from were worse than the pretend photos, and the simulated figures above are too high for them.

How much too high depends on one thing: how sharp the real photo is. What the phone did looks like a photo two to three times as soft as the model assumes, and at that softness the model gives 23 to 26 KB in 375 × 375 with cells 2 page pixels wide, and 13 to 17 with cells 1 wide (E19). That is fitted to one result, with the distance and the size of the app's still both guessed. The first real photo of the test picture measures the sharpness directly.

The tool that settles it is built: a test picture and a script that reads photos of it, in `chart/`. It shows the dense codes' own cells, at the sizes a phone has tried, next to cells one page pixel wide, and says how many bits each carried. So far the script has read pretend photos only, and on those it agrees with the simulation within 0.17 bits a cell. The next step is real photos: `photos/README.md`. A photo of a still code says more, and says it at once: open `still/show.html` on another screen, press the blue button, and photograph it as the page says.

## What is in here

| Path | What it is |
|---|---|
| `RESUME.md` | Where to pick the work up, and the first thing to do |
| `log.md` | The lab notebook: every experiment, dated, with its method, result and files |
| `notes/` | Dated write-ups. One question each. |
| `prior-art.md` | Every outside source, what it was used for and how far to trust it |
| `sim/` | Pretend-photo simulations and their results (`sim/README.md`) |
| `chart/` | The test picture for real screens and the script that reads photos of it (`chart/README.md`) |
| `wave/` | Wave codes: data written as waves across the picture, with a maker and a reader that return real bytes in simulation (`wave/README.md`) |
| `still/` | The furthest this has got: a code of plain colour cells, a reader that is given a photo file and nothing else, a page that shows the codes, and hundreds of trials on pretend photos (`still/README.md`) |
| `photos/` | Real photos of the test picture and what was measured from them (`photos/README.md`). The original photos are kept here, by the owner's choice, and each is checked before it is committed, because this repository is public. |

## Rules for this folder

- **Say which kind of number it is.** Measured on a real phone, simulated, or arithmetic. Never mix them in one sentence without saying so.
- **Keep everything.** A result that was wrong stays, with a note saying why. Don't overwrite a result file from an earlier date; add a new one.
- **Date it.** Notes are named `YYYY-MM-DD-topic.md`, and every entry in `log.md` has a date.
- **Make it rerunnable.** Every number in a note comes from a script in this folder, with fixed random seeds.
- **Sources go in `prior-art.md`** with a link and a word on how far to trust them.
- **The website's rules still apply.** Nothing here goes on the site as a claim until a phone has done it (`docs/research-and-positioning.md`, "What it must not claim yet"). The `/color/` page's "Not known yet" list must stay true.

## For the website and the paper

Each entry in `log.md` has a number (E1, E2, and so on) so a page or a paper can point at it. When a highlight goes on the site, it comes from a result file through the build, as `tools/site/color-tests.json` does now.
