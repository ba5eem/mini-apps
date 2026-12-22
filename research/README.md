# Research: how much can one still code hold?

The question this folder works on: **can one still picture, 375 pixels wide, hold a 100 KB app that an iPhone reads from a screen?** Today's codes hold 2,854 bytes in black and white and 8,578 bytes in colour.

Everything is kept here: every script, every result as it came out, the dead ends, and the sources. Nothing is thrown away, because the highlights are meant for the website and the whole record is meant for a research paper.

This is research. Nothing in this folder is a claim about what Bitzy does today.

## Where it stands

| What | Bytes | How we know |
|---|---|---|
| Black-and-white code | 2,854 | Phones read it |
| Colour code, biggest a phone has read (Orbit Plus) | 2,556 | A real iPhone, from a screen, not every time |
| Colour code at one screen pixel per square (Orbit) | 970 | A real iPhone, held close |
| Colour code, full size | 8,578 | Pretend photos only |
| Picture code, 375 × 375, 512 colours per pixel | 95,000 to 124,000 | Simulation only |
| Picture code, 375 × 667, 64 colours per pixel | 107,000 to 147,000 | Simulation only |
| Picture code, 375 × 375, on a 13-inch MacBook Air at its usual display setting, which re-scales what a page draws | 89,000 to 96,000 | Simulation only, with a guess at how a Mac re-scales (E16 in `log.md`). At the setting that doesn't re-scale: 137,000 to 144,000. |
| A 375 × 375 picture opened as a file instead of photographed, 64 colours | 105,000 | Arithmetic and a file test. No reader exists. |
| How many levels of each colour a real iPhone can tell apart at one pixel per cell | not known | The test picture in `chart/` measures it |

The last row decides the rest. See `notes/2026-12-22-100kb-in-375-pixels.md` for the reasoning and `log.md` for every experiment.

The tool that measures the last row is built: a test picture and a script that reads photos of it, in `chart/`. So far the script has read pretend photos only, and on those it agrees with the simulation within 0.12 bits a cell. The next step is real photos: `photos/README.md`.

## What is in here

| Path | What it is |
|---|---|
| `log.md` | The lab notebook: every experiment, dated, with its method, result and files |
| `notes/` | Dated write-ups. One question each. |
| `prior-art.md` | Every outside source, what it was used for and how far to trust it |
| `sim/` | Pretend-photo simulations and their results (`sim/README.md`) |
| `chart/` | The test picture for real screens and the script that reads photos of it (`chart/README.md`) |
| `photos/` | Real photos of the test picture and what was measured from them (`photos/README.md`) |

## Rules for this folder

- **Say which kind of number it is.** Measured on a real phone, simulated, or arithmetic. Never mix them in one sentence without saying so.
- **Keep everything.** A result that was wrong stays, with a note saying why. Don't overwrite a result file from an earlier date; add a new one.
- **Date it.** Notes are named `YYYY-MM-DD-topic.md`, and every entry in `log.md` has a date.
- **Make it rerunnable.** Every number in a note comes from a script in this folder, with fixed random seeds.
- **Sources go in `prior-art.md`** with a link and a word on how far to trust them.
- **The website's rules still apply.** Nothing here goes on the site as a claim until a phone has done it (`docs/research-and-positioning.md`, "What it must not claim yet"). The `/color/` page's "Not known yet" list must stay true.

## For the website and the paper

Each entry in `log.md` has a number (E1, E2, and so on) so a page or a paper can point at it. When a highlight goes on the site, it comes from a result file through the build, as `tools/site/color-tests.json` does now.
