#!/usr/bin/env python3
"""What the 2x button is worth, by how much softer it is.  COMPUTED from the table in ../README.md (simulated, E35 and
E36, one ordinary photo): the size at a blur between two that were tried is a straight line between them, so read these
to the nearest 10,000 or so.

    python3 gain.py > gain.txt

'softness ratio' is the blur at 2x divided by the blur at 1x, each in the camera pixels of its own photo, from the same place.
"""
import numpy as np

TABLE = {  # blur: bytes, at 1x then at 2x.  131,265 is the biggest size there is.
    'exact setting': ({1.0: 131265, 1.5: 110296, 2.0: 77391, 2.5: 38679, 3.0: 24162, 3.5: 0}, {2.0: 131265, 2.5: 117070, 3.5: 92876, 5.0: 38679}),
    'usual setting': ({1.0: 85133, 1.5: 77391, 2.0: 38679, 2.5: 24162}, {1.5: 101586, 2.0: 92876, 2.5: 77391, 3.5: 58035}),
    "another phone's screen": ({1.0: 101586, 1.5: 67713}, {2.0: 110296, 3.5: 38679})}


def size(t, b):
    k = sorted(t)
    if b > k[-1] + 1e-9:
        return None                                                   # softer than anything tried
    return ('at least ' if b < k[0] - 1e-9 else '') + f'{int(np.interp(b, k, [t[q] for q in k])):,}'


if __name__ == '__main__':
    print(__doc__.split('\n\n')[0], '\n')
    for name, (one, two) in TABLE.items():
        print(name)
        print(f"  {'blur at 1x':>10s} {'size at 1x':>18s} | size at 2x if the softness ratio is " + ' '.join(f'{r:>18.1f}' for r in (1.3, 1.6, 1.8, 2.0)))
        for b in (.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5):
            print(f"  {b:10.2f} {size(one, b) or 'not tried':>18s} |                                     " + ' '.join(f"{size(two, b * r) or 'not tried':>18s}" for r in (1.3, 1.6, 1.8, 2.0)))
        print()
