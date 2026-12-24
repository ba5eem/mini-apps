# The 2× button from 20 cm

**Everything here is simulated, and it is NOT FINISHED.** This note is rewritten when the lists are done. No real phone has photographed one of these codes.

The question: an iPhone 14 Pro, and every iPhone from the 15 on, has a 2× button that saves the middle of its 48-megapixel sensor. From 20 cm a cell of the code is then twice as many camera pixels wide as at 1×. Is that enough to read 100,000 bytes from a laptop, a tablet or a phone without going as near as 5 cm?

- `sources.txt`: what others published about the 2× button, the sensors and how near they focus, each with where it comes from and how far to trust it. Parts 7 and 8 are measured here, on chart photos that a reviewer published (`chart.txt`, `star.py`, `chart-edges.py`). Those photos are not kept here.
- `trial.py`: the pretend 2× camera and one whole read. `count.jobs`, `big.jobs` and `break.jobs` are the lists, each written down before any of its lines was run. `count.jsonl` and the other `.jsonl` files hold the results as they came out.
- `python3 counts.py count.jobs` adds up what has been run so far.

No entry in `../../log.md` yet: it is written when the count is done and another has tried to break it.
