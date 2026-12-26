#!/usr/bin/env python3
"""The whole back and forth between the reader's guesses and a code, on a kept photo, with any code put in the place of p100's.  SIMULATION ONLY: it needs the true bytes.

    python3 loop.py SEED CODE [CODE ...]            CODE: p100, or a design from designs.json

The photo is of a p100 picture.  But what a reader sees are levels, and the levels of the photo are a code word of any other code too, once the right bits are turned round
beforehand (the "scramble", which the reader knows).  So here the scramble is worked out from the true bits and the new code's all-noughts word.  The reader has no use of that:
it is told the same sort of thing as always, which places belong together in a sum.  What comes out is what a picture made with the new code would have given.
The reader starts from a state kept by ../shared/snap.py, and its first looks are kept in SCRATCH/begun so that they are paid once.  LIMIT=4: as in ../trust/other/read.py.
"""
import importlib.util, json, os, pickle, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = '/tmp/claude-0/s/527848912626/scratchpad'
SCRATCH = os.environ.get('SCRATCH', BASE + '/x100')
KEPT = [BASE + '/kept', BASE + '/weights/kept', SCRATCH + '/kept']
sys.argv, ARGS = ['read.py'], sys.argv[1:]
spec = importlib.util.spec_from_file_location('trust_reader', os.path.join(HERE, '..', 'trust', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
import cellcode, glass, pixels, rounds                                    # noqa: E402
sys.path.append(HERE)
import decoder                                                            # noqa: E402
LIMIT = float(os.environ.get('LIMIT', 0))
if LIMIT:
    m.judge.far = lambda shot: not shot.raw and len(shot.parts) > 1 and sum(len(p['home']) for p in shot.parts) ** .5 / (cellcode.SIDE + 2) < LIMIT
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *a, flush=True)


class Eye:
    pass


def start(seed):
    """-> layout of the photo, joint state, bits, first guesses, +1 or -1 by place: which sign is right"""
    d = next(k for k in KEPT if os.path.exists(f'{k}/{seed}.pkl'))
    kept = f'{SCRATCH}/begun/{seed}-{LIMIT:g}.pkl'
    lay = cellcode.layout('p100')
    bits = lay.coded(open(f'{d}/{seed}/truth', 'rb').read())
    turn = np.empty(lay.nbits, np.float32)
    turn[lay.perm] = 1 - 2.0 * (bits ^ lay.scramble)
    if not os.path.exists(kept):
        one = pickle.load(open(f'{d}/{seed}.pkl', 'rb'))
        assert one['size'] == 'p100'
        shots, eyes = [], []
        for s in one['shots']:
            q = pixels.Shot.__new__(pixels.Shot)
            for p in s['parts']:
                p.pop('image', None), p.pop('uv', None)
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
        jt, bt, cells = rounds.begin(lay, shots, one['x'], one['v'], one['p'], lambda s: None, eyes, one['T'], None)
        os.makedirs(os.path.dirname(kept), exist_ok=True)
        del one, eyes
        lay.__dict__.pop('_code', None)
        lay._code = None
        pickle.dump((jt, bt, cells), open(kept + '.part', 'wb'), 4)
        os.rename(kept + '.part', kept)
        say('first looks kept', os.path.getsize(kept) >> 20, 'MB')
    jt, bt, cells = pickle.load(open(kept, 'rb'))
    return lay, jt, bt, cells, turn


def true(cells, lay, turn):
    l = np.concatenate([x[lay.data.ravel()].ravel() for x in cells]) * turn
    return 1 - np.logaddexp(0, -l).mean() / np.log(2)


class Other:
    """The layout with another code over the same places."""

    def __init__(self, lay, code, place, turn):
        self.__dict__.update({k: v for k, v in lay.__dict__.items() if k not in ('perm', 'scramble', '_code')})
        self.perm, self.code = place, code
        self.scramble = (turn[place] < 0).astype(np.uint8)                # so that the photo shows the word of all noughts


NEW = float(os.environ.get('NEW', 0))                                    # look at all pixels again only when the code tells so much more than last time (0: every third round)


def go(seed, code, place, passes=50, most=60, wait=5, least=.003, tell=say):
    lay, jt, bt, cells, turn = start(seed)
    other = Other(lay, code, place, turn)
    bt.lay = other
    dec, was = decoder.Decoder(code), []
    first, looked = true(cells, lay, turn), 0.
    for r in range(1, most + 1):
        bits, good, add = dec.run(bt.to_code(cells), passes)
        told = float(np.mean(rounds.carried(add)))
        was.append(told)
        tell(f'round {r}: TRUE {true(cells, lay, turn):.4f}, the code tells {told:.4f}, wrong {bits.mean():.4f}')
        if good:
            tell('READ' if not bits.any() else 'every sum holds, WRONG bits')
            return True, r, first, max(was)
        if r > wait + 3 and max(was[-wait:]) < max(was[:-wait]) + least:
            break
        jt.give(bt.from_code(add))
        jt.pass_on()
        if r % 3 == 2 if not NEW else told > looked + NEW:
            looked = told
            jt.together()
            jt.look(1.0)
        jt.judge()
        jt.tune()
        cells = jt.out()
    return False, r, first, max(was)


if __name__ == '__main__':
    import designs
    for name in ARGS[1:]:
        code, place = designs.get(name)
        say(f'==== {ARGS[0]} {name} limit {LIMIT:g}')
        say(f'==== {ARGS[0]} {name}', go(ARGS[0], code, place))
