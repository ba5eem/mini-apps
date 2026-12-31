# 100,146 bytes from fresh pretend photos

**Simulated.** No real photo was read. Made by `table.py` from `counts.jsonl`: 12 trials, each a new code of random bytes and new photos, read from the files alone and compared byte by byte. Eight earlier trials are not in it: they came before two faults were mended, four of them were not read, and they are in `counts-before-mend.jsonl`. A box says how many were read of how many were tried; "–" was not tried. One trial is one trial, not a rate.

## The close-up camera, 4 to 6 cm away, one ordinary photo

"Careful" lens, held by hand: tilt, turn, place, light and movement drawn at random.

| Mac, exact | Mac, usual setting | tablet | phone |
| --- | --- | --- | --- |
| 1 of 1 | 1 of 1 | 1 of 1 | 1 of 1 |

## The main camera, 20 cm away

Tilt, turn and place drawn at random. "Photos" is how many were read together.

| Screen | Photos | typical | careful | typical, raw | careful, raw |
| --- | --- | --- | --- | --- | --- |
| Mac, exact | 1 | 1 of 1 | 1 of 1 | – | – |
| Mac, exact | 3 | – | – | – | – |
| Mac, usual setting | 1 | – | – | – | – |
| Mac, usual setting | 3 | – | – | 1 of 1 | 1 of 1 |
| tablet | 1 | – | – | – | – |
| tablet | 3 | 1 of 1 | – | – | 1 of 1 |
| phone | 1 | – | – | – | – |
| phone | 3 | 0 of 1 | – | – | 0 of 1 |

## Every trial

"Carried" is the share of the known cells' bits that the guesses carried when all pixels were first judged, and at best. The code's rate is 0.751. Somewhat less can still be read, because the parts of the code that are finished help to judge the cells near them. A dash there: the first guesses were enough. The seconds are from a computer that did other work at the same time.

| Screen | Camera | Photos | Read | Carried | Seconds |
| --- | --- | --- | --- | --- | --- |
| Mac, exact | close | 1 | yes | 0.68, 0.83 | 123 |
| Mac, exact | typical | 1 | yes | 0.71, 0.78 | 211 |
| Mac, exact | careful | 1 | yes | 0.68, 0.71 | 364 |
| Mac, usual setting | close | 1 | yes | 0.68, 0.80 | 266 |
| Mac, usual setting | typical, raw | 3 | yes | 0.77, 0.81 | 325 |
| Mac, usual setting | careful, raw | 3 | yes | 0.73, 0.76 | 666 |
| tablet | close | 1 | yes | 0.63, 0.81 | 145 |
| tablet | typical | 3 | yes | 0.65, 0.75 | 634 |
| tablet | careful, raw | 3 | yes | 0.79, 0.79 | 244 |
| phone | close | 1 | yes | 0.59, 0.85 | 125 |
| phone | typical | 3 | no | 0.43, 0.53 | 488 |
| phone | careful, raw | 3 | no | 0.49, 0.53 | 598 |
