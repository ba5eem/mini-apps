#!/usr/bin/env python3
"""The step on single pixels alone, from a state kept by snap.py, with things changed one at a time.  SIMULATION ONLY: it needs the true bytes to say what was carried.

    python3 lab.py SNAP.pkl TRUTH begin|rounds [plain]

plain: with ../../reader/ as it is, not with ../judge.py.  OFF="mend band ..." leaves parts of ../judge.py out.  JUDGE=lab/judge-first.py with TRUST="..."
is an earlier version of it with more switches, for things that were tried and not kept.
begin stops when the code would be asked for the first time.  EXTRA=2: two more looks after that.
ORACLE=1: in those looks the weights and the noise are learnt from the true levels, ORACLE=2: from the guesses, but with the true errors.

carried: the share of all the code's bits; then in eight rings from the middle to the corners; then by colour; "right strength": what the same guesses would
carry if in each ring all had been made stronger or weaker by the factor that suits it best (after it, the factors)."""
import importlib.util, os, pickle, re, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
snaps, truth, mode, *change = sys.argv[1:]
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('one_reader', os.path.join(HERE, '..', '..', 'reader', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
import cellcode, glass, pixels, rounds                                    # noqa: E402
if 'plain' not in change:                                                 # plain: ../../reader/ as it is
    path = os.path.join(HERE, '..', os.environ.get('JUDGE', 'judge.py'))
    spec = importlib.util.spec_from_file_location('judge', path)
    judge = importlib.util.module_from_spec(spec)
    sys.modules['judge'] = judge
    spec.loader.exec_module(judge)
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *a, flush=True)
kept = [pickle.load(open(s, 'rb')) for s in snaps.split(',')]
one = kept[0]
lay = cellcode.layout(one['size'])
coded = lay.coded(open(truth, 'rb').read())
bits = coded
i, j = np.nonzero(lay.data)
ring = np.minimum((np.hypot(i - 187, j - 187) / (187 * 2 ** .5) * 8).astype(int), 7)
where, colour = (np.concatenate([np.repeat(x, b) for x, b in zip(y, lay.b)])[lay.perm] for y in ([ring] * 3, [np.full(lay.nd, c) for c in range(3)]))
bt = None


def spy(cells):
    l = np.concatenate([x[lay.data.ravel()].ravel() for x in cells])
    l = (l[lay.perm] * (1 - 2.0 * lay.scramble)).astype(np.float32) * (1 - 2.0 * bits)
    got = 1 - np.logaddexp(0, -l) / np.log(2)
    share = lambda q, k: 1 - np.logaddexp(0, -k * l[q]).mean() / np.log(2)
    best = [max(np.geomspace(.2, 3, 24), key=lambda k: share(where == r, k)) for r in range(8)]
    right = sum(share(where == r, k) * (where == r).mean() for r, k in enumerate(best))
    return (f'\n      TRUE {got.mean():.4f} | ' + ' '.join(f'{got[where == r].mean():.2f}' for r in range(8)) + ' | ' + ' '.join(f'{got[colour == c].mean():.3f}' for c in range(3))
            + f' | right strength {right:.4f}: ' + ' '.join(f'{k:.2f}' for k in best))


def whole(b, good):
    right = (b[:lay.code.k] == coded[:lay.code.k]).all()
    if right or good:
        say('THE RIGHT BITS' if right else 'ALL SUMS HOLD, WRONG BITS')
    return b'read' if right else None


class Eye:
    pass


shots, eyes = [], []
for s in one['shots']:
    q = pixels.Shot.__new__(pixels.Shot)
    q.raw, q.parts, q.rng = s['raw'], s['parts'], np.random.default_rng(3)
    shots.append(q)
for e in one['eyes'] or []:
    q = Eye()
    q.img, q.pl = e['img'], e['pl']
    eyes.append(q)
if one['far'] < 1.8:
    rounds.which_screen = lambda *a: pixels.Cells()
else:
    glass.repeat = lambda rd, T: (one['often'], one['far'])
if mode == 'begin':
    jt, bt, cells = rounds.begin(lay, shots, one['x'], one['v'], one['p'], say, eyes, one['T'], spy)
    say('END', spy(cells))
    for more in range(int(os.environ.get('INNER', 0))):                      # is the passing on between the cells finished after two or three times?
        jt.judge()
        jt.tune()
        jt.pass_on(float(os.environ.get('MUCH', .7)))
        say(f'once more judged {more + 1}', jt.say(), spy(jt.out()))
    if os.environ.get('ORACLE'):                                              # weights and noise learnt from the true levels: what is lost by learning from guesses?
        true = np.stack([lay.level[c][lay.symbols(coded).reshape(-1, 3)[:, c]] for c in range(3)], -1)
        true[lay.frame.ravel()] = 0
        if os.environ['ORACLE'] == '1':
            jt.src.show = lambda jt: (setattr(jt.src, 'X', jt.wide(true, 1)), (jt.src.X, jt.wide(true * 0, 0)))[1]
        else:                                                                 # the guesses as they are, but how their errors go together is known
            jt.errors = lambda: true - jt.x
    for more in range(int(os.environ.get('EXTRA', 0))):                     # begin() stops when there is plenty: what would more looks have brought?
        jt.look(1.0)
        for _ in range(2):
            jt.judge()
            jt.tune()
            jt.pass_on()
        jt.together()
        say(f'extra look {more + 1}', jt.say(), spy(jt.out()))
    if os.environ.get("DUMP"):
        np.savez(os.environ['DUMP'], c=jt.c, s=jt.s, raw=jt.raw, at=np.array(jt.at, object), each=np.array(jt.each, object), scale=jt.scale, x=jt.x, v=jt.v, held=jt.held, told=jt.told, sym=lay.symbols(coded).reshape(-1, 3), pi=jt.pi, slope=jt.slope, floor=jt.floor)
else:
    data, passes, r = (rounds.chained if lay.start else rounds.plain)(lay, shots, one['x'], one['v'], one['p'], say, whole, eyes, one['T'], spy=spy)
    say('READ' if data else 'not read', r, 'rounds')
