"""Kept photos (state.py) from their last fit to the bytes, with the true share of the bits that the guesses carry in every round.
Simulated photos only: the truth is needed.

    S=folder python3 carried.py NAME[,NAME ...] rounds        (or PHOTO:TRUTH in place of NAME) the rounds with the code (several names: photos of one code, read together)
    S=folder python3 carried.py NAME[,NAME ...] room          how much the guesses would carry if the code told more and more, and the most
                                                              bytes that a perfectly fitted code could hold (the area under that curve)"""
import os, pickle, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import read, cellcode, pixels, rounds
from pixels import N
S, names, what = os.environ['S'], sys.argv[1].split(','), sys.argv[2]
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *a, flush=True)
rds = []
for k, n in enumerate(names):
    if ':' in n:                                                  # a photo and the bytes in it: kept as state.py keeps one
        photo, truth = n.split(':')
        rd = read.Reader(photo)
        rd.look()
        data, names[k] = open(truth, 'rb').read(), os.path.basename(photo).split('.')[0]
        rd.coded = rd.lay.coded(data)
    else:
        rd = pickle.load(open(f'{S}/R_{n}.pkl', 'rb'))
        photo = [f'{S}/P_{n}.{e}' for e in ('dng', 'heic', 'png') if os.path.exists(f'{S}/P_{n}.{e}')][0]
        rd.lay = cellcode.layout(rd.lay if isinstance(rd.lay, str) else rd.lay.name)
    rd.v, rd.processed, rd.sites = read.open_photo(photo)
    rd.img = rd.light()
    rds.append(rd)
names = ','.join(names)
rd = rds[0]
lay, coded, data = rd.lay, rd.coded, rd.lay.data.ravel()
sym = lay.symbols(coded).reshape(-1, 3)


def bits_a_cell(cells):
    return [float(lay.b[c] * (1 - np.mean(np.logaddexp(0, -x[data] * rounds.zero(lay, c, sym[data, c]))) / np.log(2))) for c, x in enumerate(cells)]


def spy(cells):
    b = bits_a_cell(cells)
    return f'true: {sum(b) / sum(lay.b):.4f}, bits a cell {np.round(b, 3).tolist()}'


def whole(bits, good):
    right = (bits == coded[:lay.code.k]).all()
    if right or good is not None:
        say('the right bits, and ' + ('all sums hold' if good else 'not all sums hold') if right else 'ALL SUMS HOLD, WRONG BITS' if good else 'the code does not hold')
    return b'read' if right else None


Y = np.stack([r.Y for r in rds])
if len(rds) > 1:
    T, llr = read.put_together(rds, lay)
else:
    T, llr = rd.last, rd.llr
x, v, chance = read.Reader.levels(rd, lay, T, llr)
shots = [pixels.Shot(r) for r in rds]
wanted = 8 * (lay.nbytes + 32) / lay.nd
if what == 'rounds':
    out = (rounds.chained if lay.start else rounds.plain)(lay, shots, x, v, chance, say, whole, rds[:2], T, spy=spy)
    say(names, lay.name, lay.nbytes, 'bytes:', 'READ' if out[0] else 'not read', f'after {out[2]} rounds')
else:
    jt, bt, cells = rounds.begin(lay, shots, x, v, chance, say, rds[:2], T, spy)
    strong = np.linspace(0, 12, 400)
    noise = np.random.default_rng(0).normal(size=4000)
    worth = np.maximum.accumulate([1 - np.mean(np.logaddexp(0, -(s * s / 2 + s * noise))) / np.log(2) for s in strong])
    rng, curve = np.random.default_rng(1), [(0, sum(bits_a_cell(cells)))]
    for told in (.25, .5, .75, .95):
        s, hints = np.interp(told, worth, strong), []
        for c in range(3):
            z = rounds.zero(lay, c, sym[:, c])
            hints.append(np.clip(z * (s * s / 2 + s * rng.normal(size=z.shape)), -read.CLIP, read.CLIP))
        jt.give(hints)
        jt.pass_on()
        for _ in range(3):
            jt.judge()
            jt.tune()
            jt.pass_on()
        b = bits_a_cell(jt.out())
        curve.append((told, sum(b)))
        say(f'told {told}: bits a cell {np.round(b, 3).tolist()}')
    t, y = np.array(curve).T
    t, y = np.append(t, 1), np.append(y, y[-1] + (y[-1] - y[-2]) / 4)
    area = np.sum((t[1:] - t[:-1]) * (y[1:] + y[:-1]) / 2)
    say(f'{names} {lay.M}: {curve[0][1]:.3f} bits a cell told nothing, {y[-1]:.3f} told all, area {area:.3f}; {lay.name} wants {wanted:.3f}; at most {int(area * lay.nd / 8 - 32)} bytes')
