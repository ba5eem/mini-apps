# Wave codes

An experiment, started 22 December 2026. **Simulation only: no camera has seen one.**

A wave code does not write data into cells. It writes it into waves across the whole picture: every ripple a grid of cells can show gets its own height and position, and the picture is all of them added up. It looks like soft coloured static.

Why: blur spreads a cell over its neighbours, and a reader that decides each cell by itself counts that spill as noise. Blur does not mix waves. It only makes the fine ones fainter, by an amount the reader can learn from a few known waves. So coarse waves, which a camera sees well, carry many steps, fine ones few, and the finest none. It is how DSL modems get data down bad telephone lines. The reasoning and the ceiling it is aiming at are in E22 to E24 of `../log.md`.

| File | What it is |
|---|---|
| `wave.py` | The code: bytes to picture, and what a camera saw of each cell back to bytes, checked by SHA-256 |
| `ldpc.py` | The error-correcting code it uses. Run it by itself for a self-check. |
| `trial.py` | Makes codes, photographs them with the pretend camera of `../sim/sim.py`, reads them back |
| `diag.py` | For one pretend photo, where the information went |
| `results/` | What came out |
| `review/` | The check of 23 December that found how fragile the big codes are (E26) |

```bash
python3 ldpc.py                 # the error-correcting code against plain noise
python3 trial.py design 3.5 3.5 # the plan for a photo with 3.5 camera pixels a cell and a blur of 3.5
python3 trial.py quick 3.5 3.5 3 0.8
python3 trial.py run            # the table in results/trial.txt, about 50 minutes
python3 trial.py ladder         # five fixed codes against 28 kinds of photo -> results/ladder.txt
```

Needs `numpy` and `scipy`.

**Read E26 before quoting a size.** The biggest codes read only an ideal photo. They fail with corners 6% darker, or with cells placed a twentieth of a cell wrong.

## Not done

- Carrying the number of bytes and the loading in the picture. The reader is handed both.
- Evening out the brightness before reading.
- Finding the picture in a photo. The reader is told where the cells are, as in every simulation in `../sim/`.
- An ordinary phone photo. So far only a raw sensor photo.
- A Mac that re-scales what the page draws.
- A page that shows one. The picture exists only as numbers.
