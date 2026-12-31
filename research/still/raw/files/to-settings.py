#!/usr/bin/env python3
"""From what the photosites show to what close.py wants.  COMPUTED.   python3 to-settings.py > results/to-settings.txt

close.py's red= and blue= are blurs of red and blue LIGHT against green light (the lens), and then each photosite sees some of the other colours' light (chart/pretend.py, XT).
The photos give the blur at the photosites.  This undoes the mixing: which red= and blue= make photosites that look as measured, for a grey edge.
"""
import numpy as np
XT = np.array([[1.00, .25, .03], [.13, 1.00, .28], [.02, .22, 1.00]])
XT /= XT.sum(1, keepdims=True)


def light(r, b):
    """r, b: red and blue photosites' blur against the green ones'.  -> red=, blue="""
    A = np.array([[XT[0, 0] - r * r * XT[1, 0], XT[0, 2] - r * r * XT[1, 2]], [XT[2, 0] - b * b * XT[1, 0], XT[2, 2] - b * b * XT[1, 2]]])
    y = np.array([r * r * XT[1, 1] - XT[0, 1], b * b * XT[1, 1] - XT[2, 1]])
    return np.sqrt(np.maximum(0, np.linalg.solve(A, y)))


print('COMPUTED.  Photosites\' blur against green (red, blue)  ->  close.py\'s red= and blue=')
for r, b in ((1.0, 1.0), (1.05, 1.0), (1.05, 1.05), (1.1, 1.05), (1.1, 1.1), (1.15, 1.1), (1.15, 1.2), (1.15, 1.3), (1.15, 1.35), (1.25, 1.15), (1.25, 1.4)):
    q = light(r, b)
    print(f'   {r:.2f} {b:.2f}   ->   red={q[0]:.2f} blue={q[1]:.2f}')
