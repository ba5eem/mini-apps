"""One kept photo (state.py): the share of the coded bits that the guesses carry, round by round, before the error-correcting
code has helped, with the model of ../focus/field.py and with glass.py.  Simulated photos only.

    S=folder python3 try.py NAME field|glass|both|exact [rounds] [true]       true: the first model is learnt from the true cells

The grid is found from the reader's own guesses."""
import os, pickle, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import numpy as np
import read, talk, field, glass                                    # noqa: E402

name, which, rounds, true = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3, 'true' in sys.argv
S = os.environ['S']
rd = pickle.load(open(f'{S}/R_{name}.pkl', 'rb'))
lay, sg, t0 = rd.lay, 1 - 2.0 * rd.coded, time.time()
say = lambda *a: print(name, f'{time.time() - t0:4.0f} s', *a, flush=True)
info = lambda tk, cells: round(float(1 - np.mean(np.logaddexp(0, -tk.to_code(cells) * sg)) / np.log(2)), 4)
kept = f'{S}/T_{name}.pkl'
if os.path.exists(kept):
    tk = pickle.load(open(kept, 'rb'))
else:
    talk.Talk.together = lambda self, say: None
    tk = talk.Talk([rd], lay, rd.last, say)
    tk.photos, tk.say, tk.lay = None, None, None
    pickle.dump(tk, open(kept, 'wb'))
tk.lay, tk.say = lay, say
phase = tk.phase[0]
say('one by one', info(tk, tk.first), 'known cells say', round(tk.score(tk.first), 4), 'repeat', phase)
x = tk.levels(tk.first)
v, p = tk.spread(tk.first, x), glass.chances_of(tk.first, lay)
mine = x, v, p
if true:
    sym = lay.symbols(rd.coded).reshape(-1, 3)
    x = np.stack([lay.level[c][sym[:, c]] for c in range(3)], -1)
    x[lay.frame.ravel()] = 0
    v, p = np.zeros_like(x), [np.eye(lay.M[c])[sym[:, c]] for c in range(3)]
def run(f, *start):
    f.start(*start)
    for r in range(rounds):
        if r:
            f.pass_on()
        f.learn()
        if true and not r:                                          # the truth is for learning only: judging starts from nothing
            f.x[f.on], f.v[f.on] = mine[0][f.on], mine[1][f.on]
            if hasattr(f, 'p'):
                f.p = mine[2]
                f.again()
        f.cavity()
        f.s0, f.c0 = f.s.copy(), f.c.copy()
        f.scale[:] = 1
        f.at, f.each = [l.copy() for l in lay.level], [np.ones(m) for m in lay.M]
        f.check()
        raw = info(tk, f.out())
        f.mend()
        f.check()
        out = f.out()
        say(f.__class__.__name__, 'round', r, 'before mending', raw, 'after', info(tk, out), 'known cells say', round(tk.score(out), 4), 'spreads off', f.scale.round(1).tolist())
if which in ('field', 'both'):
    run(field.Field(lay, tk.Z, phase), x, v)
if which == 'exact':                                                # a screen that draws exactly, seen the same way: 2 real pixels to a cell
    run(glass.Glass(lay, tk.Z, [rd], glass.Grid(2.0, 0, 0)), x, v, p)
if which in ('glass', 'both') and phase:
    g = f'{S}/G_{name}.pkl'
    grid = pickle.load(open(g, 'rb')) if os.path.exists(g) else glass.choose([rd], lay, tk.Z, *mine, phase, tk.score, say)[0]
    if not os.path.exists(g):
        pickle.dump(grid, open(g, 'wb'))
    say(grid)
    run(glass.Glass(lay, tk.Z, [rd], grid), x, v, p)
