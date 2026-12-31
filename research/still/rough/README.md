# Rougher photos

Troubles that a real photo of a real screen can have and that the pretend cameras left out: bands from a screen that flickers, dust, finger marks, a phone that evens out bright and dark parts by itself, a panel with fewer steps, a softer lens, a shorter time open. Simulated only.

`rough.py` adds them to the close-up camera in `../nearer/close.py`. `trial.py` makes a code of fresh random bytes, takes the photo, and gives the reader nothing but the photo file. Every trial is one line of `results/one.jsonl`, read or not. The lists that were run are the `.jobs` files (`./jobs.sh one.jobs results/one.jsonl`).
