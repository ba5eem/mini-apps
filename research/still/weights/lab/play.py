#!/usr/bin/env python3
"""The whole reading from a kept state, first looks and rounds with the error-correcting code, with what is really carried after each.  SIMULATION ONLY: it needs the true bytes to say so;
the reader itself does not get them.

    [LIMIT=4] [OLD=1] python3 play.py SEED [WAIT]        OLD=1: the reader of ../../trust/ as it is.  WAIT: stops when so many rounds brought less than 0.005 (3, as the reader does); 0: only the first looks
"""
import inspect, os, sys, time
if os.environ.get('OLD'):
    os.environ['FINER'] = '0'
from lab import *                                                        # noqa: E402,F403
import lab as _lab
seed, wait = ARGS[0], int(ARGS[1]) if len(ARGS) > 1 else 3
if wait not in (0, 3):
    text = inspect.getsource(rounds.plain)
    a, b = 'r > 5 and max(was[-3:]) < max(was[:-3]) + 0.005', f'r > {wait + 2} and max(was[-{wait}:]) < max(was[:-{wait}]) + 0.005'
    assert a in text
    exec(compile(text.replace(a, b), 'rounds.plain, patient', 'exec'), rounds.__dict__)
lab = Lab(seed)
lay, one, best = lab.lay, lab.one, [0]


def spy(cells):
    got = lab.spy(cells)
    best[0] = max(best[0], float(got.split()[1]))
    return got


def whole(b, good):
    right = (b[:lay.code.k] == lab.coded[:lay.code.k]).all()
    if right or good:
        say('THE RIGHT BITS' if right else 'ALL SUMS HOLD, WRONG BITS')
    return b'read' if right else None


if one['far'] < 1.8:
    rounds.which_screen = lambda *a: pixels.Cells()
else:
    glass.repeat = lambda rd, T: (one['often'], one['far'])
if not wait:
    rounds.begin(lay, lab.shots, one['x'], one['v'], one['p'], say, lab.eyes, one['T'], spy)
    say('best TRUE before the code', best[0])
    sys.exit()
data, passes, r = rounds.plain(lay, lab.shots, one['x'], one['v'], one['p'], say, whole, lab.eyes, one['T'], spy=spy)
say('READ' if data else 'not read', r, 'rounds, best TRUE', best[0])
