# A check of the reader with trust by place, by others

**Everything here is simulated.** The photos are pretend ones. No real phone has photographed one of these codes.

**NOT FINISHED.** This note is rewritten when the lists are done. Until then it says only what stands in the result files now. `results.txt` has more.

`../read.py` was checked by two who did not make it. The first wrote `count.jobs` and `count2.jobs` and the programs here, ran 41 reads and was cut off. The computer was restarted. The second read the programs again, went on with the lines that had no result, and added `count3.jobs`.

- `results.jsonl` holds the lines of `count.jobs`, `results2.jsonl` those of `count2.jobs`, `results3.jsonl` those of `count3.jobs`. `python3 table.py results.jsonl` shows them side by side.
- Each reader ran shut in, as `trial.py` says: it was given the photo files only.
- Found, measured on this computer: `python3 ../read.py 1.jpg 2.tif` deletes `2.tif`. It takes a last word with an ending it does not know for the file to write, and deletes that file before it starts.

So far, simulated, one try a photo. The number is the share of all the code's bits that the guesses carried when the error-correcting code was first asked after the step on single pixels. `trust` is `../read.py`, `reader` is `../../reader/`, `crooked` is `../../crooked/`, `nolimit` is the version of the maker's count.

results.jsonl
| Seed | Code, taken from | Screen | Put in | reader | trust | crooked |
|---|---|---|---|---|---|---|
| 4001 | p100, 5 cm | phone | nothing | yes, at once, 46 s | yes, at once, 50 s | yes, at once, 55 s |
| 4002 | p100, 5 cm | usual Mac | nothing | yes, 0.810, 1 round, 221 s | yes, 0.869, 1 round, 236 s | yes, 0.761, 1 round, 155 s |
| 4011 | p100, 5 cm | tablet | everything, short exposure, darker edges | **no**, 0.550, 9 rounds, 163 s | yes, 0.645, 8 rounds, 187 s | **no**, 0.604, 14 rounds, 257 s |
| 4012 | p100, 5 cm | usual Mac | everything, short exposure | yes, 0.608, 28 rounds, 425 s | yes, 0.674, 3 rounds, 240 s | **no**, 0.580, 13 rounds, 293 s |
| 4021 | p100, 5 cm, JPEG | exact Mac | turned, coarse JPEG, a bend, short exposure | yes, 0.675, 3 rounds, 104 s | yes, 0.736, 2 rounds, 101 s | yes, 0.733, 2 rounds, 100 s |
| 4022 | p100, 5 cm | usual Mac | a strong ripple, short exposure | yes, 0.679, 4 rounds, 211 s | yes, 0.744, 1 round, 188 s | **no**, 0.528, 6 rounds, 228 s |
| 4023 | p100, 5 cm, the other camera | tablet | nothing | yes, 0.771, 1 round, 97 s | yes, 0.849, 1 round, 108 s | yes, 0.866, 1 round, 90 s |
| 4024 | p100, 5 cm, the other camera | laptop | softer | yes, 0.658, 4 rounds, 262 s | yes, 0.700, 2 rounds, 197 s | yes, 0.658, 4 rounds, 161 s |
| 4025 | p100, 5 cm | tablet | one side soft, short exposure | yes, 0.625, 13 rounds, 156 s | yes, 0.710, 2 rounds, 94 s | yes, 0.705, 2 rounds, 103 s |
| 4026 | p100, 5 cm | exact Mac | one side dark, short exposure | yes, 0.675, 5 rounds, 111 s | yes, 0.769, 1 round, 95 s | yes, 0.759, 1 round, 91 s |
| 4027 | p100, 5 cm | usual Mac | a lamp mirrored, short exposure | yes, 0.664, 23 rounds, 361 s | yes, 0.708, 3 rounds, 324 s | **no**, 0.626, 14 rounds, 475 s |
| 4028 | p100, 5 cm, 3 photos | usual Mac | everything, short exposure | yes, 0.669, 3 rounds, 404 s | yes, 0.707, 2 rounds, 380 s | yes, 0.627, 7 rounds, 411 s |
| 4029 | p100, 5 cm, raw | tablet | short exposure | yes, at once, 46 s | yes, at once, 50 s | yes, at once, 45 s |
| 4030 | p100, 5 cm | exact Mac | held further away (4.9 pixels to a cell), everything, short exposure | **no**, 0.538, 6 rounds, 220 s | **no**, 0.541, 6 rounds, 224 s | **no**, 0.585, 14 rounds, 258 s |
| 4041 | k100, 5 cm | tablet | everything, short exposure | yes, 0.712, 121 rounds, 520 s | yes, 0.785, 4 rounds, 273 s | – |
| 4042 | k100, 20 cm | exact Mac | nothing | yes, 0.706, 47 rounds, 449 s | yes, 0.706, 47 rounds, 494 s | – |
| 4043 | k100, 20 cm, raw | exact Mac | nothing | yes, 0.831, 2 rounds, 136 s | yes, 0.839, 2 rounds, 157 s | – |
| 4044 | k100, 20 cm, 3 photos | tablet | nothing | yes, 0.739, 28 rounds, 635 s | yes, 0.743, 21 rounds, 557 s | – |
| 4045 | k100, one from 5 cm and one from 20 cm | exact Mac | nothing | yes, at once, 92 s | yes, at once, 97 s | – |
| 4046 | k100, 15 cm | usual Mac | nothing | yes, 0.782, 4 rounds, 347 s | yes, 0.782, 4 rounds, 354 s | – |

results2.jsonl
| Seed | Code, taken from | Screen | Put in | reader | trust | crooked |
|---|---|---|---|---|---|---|
| 4051 | p100, 5 cm | tablet | something dark lies on a part, short exposure | **no**, 0.305, 6 rounds, 246 s | **no**, 0.325, 6 rounds, 263 s | **no**, 0.345, 6 rounds, 246 s |
| 4052 | p100, 5 cm | exact Mac | a lamp that washes out a part, short exposure | **no**, 0.485, 6 rounds, 226 s | **no**, 0.533, 6 rounds, 263 s | **no**, 0.550, 6 rounds, 211 s |
| 4053 | k100, one from 5 cm and one from 20 cm | tablet | everything, short exposure, darker edges | yes, 0.698, 89 rounds, 607 s | **no**, 0.753, 30 rounds, 668 s | – |

```
reader: read 19 of 23
trust: read 19 of 23
crooked: read 9 of 16
trust and reader both got 23 photos: reader read and trust did not on [4053]; trust read and reader did not on [4011]
trust and crooked both got 16 photos: crooked read and trust did not on none; trust read and crooked did not on [4011, 4012, 4022, 4027]
```
