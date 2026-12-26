#!/usr/bin/env python3
"""Is the noise that table.py gives right?  Made-up photos with known noise.  SIMULATED.

    python3 -I noisetest.py shown.jpg [shown.jpg ...] > results/noisetest.txt
"""
import importlib.util, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


T, B = load('test'), load('table')
V, J = T.V, T.J
F = np.array([.05, .07, .10, .125, .15, .20])
print('SIMULATED.  Noise that was put in and that table.py finds, amplitude for each cycle a pixel, % of white x pixel, at', *F)
for path in sys.argv[1:]:
    for case in ('c3.0', 'c3.0-noisy'):
        k = dict(T.BASE, **T.CASES[case])
        a, b, _ = T.make(path, **T.CASES[case])
        q = V.summary(V.measure(J.light(a), J.light(b, True), planes=J.planes(a)), n_boot=2)
        N = B.noise(q)
        # the colour noise of test.py is smooth (0.8 pixels), was made before the phone's smoothing of colour, and goes through it
        put = [100 * k['noise'] * np.ones(len(F)), 100 * k['cnoise'] / .35 * V.gauss(F, .8) * V.gauss(F, np.sqrt(k['sr'] ** 2 - k['sy'] ** 2))]
        for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
            got = 100 * np.sqrt(np.exp(np.interp(F, V.MID, np.log(N[:, c, c]))))
            print(f"{path.split('/')[-1][-24:]} {case:<11} {n:<4} put in", ' '.join(f'{v:.2f}' for v in put[min(c, 1)]), '  found', ' '.join(f'{v:.2f}' for v in got), flush=True)
