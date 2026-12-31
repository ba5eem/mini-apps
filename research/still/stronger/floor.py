#!/usr/bin/env python3
"""Does the code come out whole, or are a few bits left wrong while every sum holds?  SIMULATED, with the real decoder, no reader.

    python3 floor.py CODE [CODE ...] [times=40]

Each time the hints are those of the kept photo 9015 when nearly everything has been told (guesses.py, step .95; they carry 0.753 of the bits), or made-up ones that carry 0.735, every bit
alike; dealt out anew over the bits of the code by lot each time.  That is easy for any of these codes.  What is left wrong then comes from rings: a handful of light bits that can all be
turned round without breaking a sum.
"""
import sys
import numpy as np
import decoder, designs
from trials import Even, Kept
words = dict(w.split('=') for w in sys.argv[1:] if '=' in w)
real, made = Kept('9015').guess[-1].astype(np.float32), Even(0, 1200060)
made.ready(.735)
made = made.hints()
for name in [w for w in sys.argv[1:] if '=' not in w]:
    code, _ = designs.get(name)
    for what, l in (('9015', real), ('made up', made)):
        rng, left = np.random.default_rng(5), []
        for t in range(int(words.get('times', 40))):
            dec, hints = decoder.Fast(code), rng.permutation(l)
            for _ in range(8):
                bits, good, _ = dec.run(hints, 50)
                if good:
                    break
            left.append(int(bits.sum()) if good else -1)
        left = np.array(left)
        print(f'{name}, hints {what}: {(left == 0).sum()} of {len(left)} whole; every sum holds but bits are wrong {(left > 0).sum()} times ({left[left > 0].tolist()} bits); not out {(left < 0).sum()}', flush=True)
