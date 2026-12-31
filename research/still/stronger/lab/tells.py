"""What a code tells the reader while it does not come out yet.  SIMULATED: the first guesses of a kept photo (as they are, told nothing), made weaker or stronger, and the real decoder.

    python3 tells.py PHOTO CODE [CODE ...] [at=.59,.60,.61]          the reader's guesses do not get better here: this is one round
"""
import os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import decoder, designs
from trials import Kept, carried
words = dict(w.split('=') for w in sys.argv[1:] if '=' in w)
photo, *names = [w for w in sys.argv[1:] if '=' not in w]
ph = Kept(photo)
codes = {n: designs.get(n) for n in names}
print(f'{photo}: carried' + ''.join(f'{n:>8s}' for n in names))
for st in words.get('at', '.59,.60,.61,.62,.63,.64').split(','):
    ph.ready(float(st))
    l, out = ph.hints(), []
    for code, place in codes.values():
        dec = decoder.Fast(code)
        bits, good, add = dec.run(l[place], 100)
        out.append('   READ ' if good else f'{carried(add).mean():8.3f}')
    print(f'      {float(st):.4f} ' + ''.join(out), flush=True)
