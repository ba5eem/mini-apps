# The mended reader on desk monitors and TVs

**Simulated.** `../read.py` was made and counted on close-ups (E66 to E68 in `../../../log.md`). The way with a desk monitor and the ordinary 1× camera (`../../desk/`) was counted with `../../reader/`. Can the newer reader do that too, so that there is one reader for everything?

**Yes: it reads what the older one reads, and no more.** 22 photos or sets, the same files for both readers: 18 read by each, the same 18, no wrong bytes. The first looks are the same to 0.007, and so are the slow rounds, but for two TV photos that neither reads.

That was to be expected. Under 5.2 camera pixels to a cell the newer reader judges an ordinary photo the old way, and most of these photos have 3.5 to 4.6. The eight hardest ones that the older reader ever read from 20 cm are on the list, and nothing was lost.

`desk.jobs` was written before any of it was run. Lines with seeds from 3011 to 3093 are old photos of `../../desk/count.jobs`, chosen because they were hard, or not read, or of another kind. 3701 to 3705 are fresh.

Not in it: the two mends of `../../desk/mended/` for a strongly flickering backlight and an older TV. They were never counted, and this reader does not have them.

## Should the new steps start lower?

The check of the reader had found that the 5.2 might be too strict (`../check/results.txt`, part 12). `LIMIT=3.4` in the environment moves it for one run. On four of these monitor photos all were read either way, with 8, 2, 3 and 1 slow rounds where the reader as it is took 6, 2, 3 and 2. So nothing to gain and nothing lost here. A fifth, of a monitor with smaller pixels, stayed unread. These are trials and no count. On photos with the 2× button, 4.3 to 5.2 pixels to a cell, the lower limit did help in four tries (first looks about 0.05 higher). The limit stays where it is until a count says otherwise.

## Files

| File | What it is |
|---|---|
| `read.py` | `../read.py` unchanged. It says besides what its first look carries, and takes `LIMIT=` |
| `desk.jobs`, `desk.jsonl` | The list and what came of it |
| `limit.jsonl` | The five lines with `LIMIT=3.4` |
| `table.py`, `results.txt` | All of it in one table |
