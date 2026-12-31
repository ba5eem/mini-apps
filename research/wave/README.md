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

## Experiments that came after

| Folder | What it is | State |
|---|---|---|
| `x-cells/` | A code of plain cells, really decoded, against the wave code. Also why waves failed in very sharp photos. | Done (E27, E28) |
| `x-register/` | Finding where every cell is, first with marker waves, then from the code's own waves | The second way works in the one kind of photo it was tried on (E29). Not joined to the wave reader in `wave.py`. |
| `x-photo/` | Wave codes through pretend HEIC and JPG photos | Done for an exact screen; the usual Mac setting was not reached (E29) |
| `x-peaks/` | What limits a wave code, and a better reader | The first part is done (E29). The better reader, `wave3.py`, is unfinished. |
| `x-routes/` | Every way left to get more into the picture, on one scale | Done, computed (E30) |

## Not done

- Carrying the number of bytes and the loading in the picture. The reader is handed both.
- Reading a wave code from a photo file with nothing else told. That was done for plain cells instead, in `../still/`, because they hold more in a sharp photo.
- A real photo.
