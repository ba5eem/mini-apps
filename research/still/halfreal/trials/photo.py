#!/usr/bin/env python3
"""A half-real photo of our code: the measured camera of ../halfreal.py, with what is left over in REAL photos as its noise, beside the noise of our own pretend sensor.  HALF REAL.

    from photo import photo
    picture, notes = photo(cells, seed, lens='close', screen='usual', rest='full', shot=0, REST=folder, word=value ...)

../halfreal.py is not changed: two places of its text are replaced when it is loaded, and it is stopped if they are not there.
  noise      in place of noise made up by a law come two real or real-sized things, both on the numbers of the file, before the phone's tone curve:
               own    what the noise of the pretend sensor (near.py: photons, reading, filling in, cleaning, sharpening) changes in the photo of this very hold: near.py's photo with noise less the one without
               rest   pieces of what was left over in real photos by the same phone and lens (rest.py), laid over the code
             The second is made as strong as it must be for both together to have the strength that is asked for, in brightness and the two colours each
  strength   at the size of a cell of 4.4 pixels, % of white, brightness, red and blue less brightness; ../README.md part 2, busiest pictures, medians over the photos:
               ours   what near.py leaves over on such pictures          full   what real photos leave over, all of it          half   the middle between the two
               none   nothing at all, and no own noise                   grown  twice full: what the law of ../kernels.json foretells for a picture as strong as ours (../results/check.txt).  A guess
             and any number: that many times full

Words:  version=clean       the pieces without what a further local fit explains and without sharp moire peaks (rest.py), but just as strong
        colour_in_light=1   colour smoothed in light as near.py does it, not on the numbers
        bright=near         brightness comes through as in near.py's photos, not sharpened as in real ones            colour=near   the same for the colours
        sides=0             the lens as sharp at the sides as in the middle                                           sides=near    the sides of near.py's lens
        tone=0              no tone curve
        own=0               no noise of our own sensor
        same=.44            so much of the pieces' strength (mean square) is the same in every photo of a hold, and moves with the code; the rest is another one in each photo.  Without it all of it is another one
        and all settings of ../halfreal.py and near.py
KEEP_LIGHT=folder keeps the light and the own noise of a hold, so that the same hold with another word takes a third of the time.
"""
import hashlib, json, os, sys, tempfile
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.environ.get('HALFREAL') or os.path.dirname(HERE)
import numpy as np                                                                    # noqa: E402
from scipy import ndimage as ndi                                                      # noqa: E402
sys.path.insert(0, HERE)
import rest as R                                                                      # noqa: E402
FULL = dict(close=(2.5, .8, 1.3), main=(2.2, 1.2, 1.4), main13=(2.4, .9, 1.3))
OURS = dict(close=(1.5, .8, 1.0), main=(1.3, .6, .8), main13=(2.2, .9, 1.1))          # near.py close; main15; main15 with UHDM's pictures
PRE, NEAR = dict(close='w_', main='m_', main13='u_'), dict(close='c_i', main='p_', main13='pu_')


def halfreal():
    at = os.path.join(REAL, 'halfreal.py'); text = open(at).read()
    a = text.index("        added = np.zeros(2)\n"); b = text.index("        s['noise_y'], s['shown_y']")
    text = text[:a] + "        added = LEFT(out, s, box)\n" + text[b:]
    old = "    m.sense = lambda li, s_, r: (li, None, 1., 0.)\n"
    assert text.count(old) == 1
    text = text.replace(old, "    m.sense = OWN(m, s, cells)\n")
    H = type(sys)('halfreal'); H.__file__ = at
    exec(compile(text, at + ', with real leftovers', 'exec'), H.__dict__)
    return H


class Still:
    """a die that always falls on the middle"""
    def poisson(s, x): return x
    def standard_normal(s, size, dtype=np.float32): return np.zeros(size, dtype)


def photo(cells, seed, lens='close', screen='usual', rest='full', shot=0, REST=None, **words):
    H = halfreal(); w = dict(own=1, version='E', bright='real', colour='real', tone=1, same=0); w.update({k: words.pop(k) for k in list(words) if k in w})
    sides = words.pop('sides', None); near = sides == 'near'
    table = json.load(open(os.path.join(REAL, 'kernels.json'))); k = H.FILE[lens]
    theirs = json.load(open(os.path.join(REAL, 'results', 'kernels-pretend.json')))[NEAR[lens]]
    mid = np.array(table[k]['mid'])
    if w['bright'] == 'near':
        mid[:, 0] = np.array(theirs['mid'])[:, 0]
    if w['colour'] == 'near':
        mid[:, 1:] = np.array(theirs['mid'])[:, 1:]
    table[k]['mid'] = mid.tolist()
    if not int(w['tone']):
        table[k]['ramps'] = [table[k]['shown']] * 3; table[k]['mix'] = np.eye(3).tolist()
    if near:                                                                          # near.py's own extra softness, outwards and across, at the angles of the table
        at, c = (1.0, H.load('near', '..', 'zoom', 'check', 'near.py').LENS['close']) if lens == 'close' else (.45, H.load('near', '..', 'zoom', 'check', 'near.py').LENS['main15'])
        r = np.minimum(np.tan(np.radians(H.DEG)) / at, 1.25); g = c['blur'] + (c['blur_corner'] - c['blur']) * r ** 2; e = .12 * np.minimum(r, 1)
        H.SIDES[lens] = tuple(np.sqrt(np.maximum((g * q) ** 2 - c['blur'] ** 2, 0)) for q in (1 + e, 1 - e))
        words['sides'] = 1.
    elif sides is not None:
        words['sides'] = float(sides)
    if isinstance(rest, str) and rest in ('ours', 'half', 'full', 'grown', 'none'):
        o, f = np.array(OURS[lens]), np.array(FULL[lens]); aim = dict(ours=o, half=(o + f) / 2, full=f, grown=2 * f, none=0 * f)[rest] / 100
    else:
        aim = float(rest) * np.array(FULL[lens]) / 100
    own, notes, keep, here = {}, {}, os.environ.get('KEEP_LIGHT'), {}
    die = np.random.default_rng([int(seed), int(shot), 97])                           # which pieces, and how they are turned

    def OWN(m, s, cells):
        here['m'] = m
        sense, develop, seen = m.sense, m.develop, m.seen
        skip = ('left', 'law', 'expose', 'colour_in_light', 'quality')
        name = hashlib.sha256(repr((lens, near, sorted((k, str(v)) for k, v in s.items() if k not in skip), cells.tobytes())).encode()).hexdigest()[:20]
        at = f'{keep}/{name}' if keep else None

        def light(code, s_):
            if at and os.path.exists(at + '-l.npz'):
                z = np.load(at + '-l.npz'); shade = z['shade'].astype(np.float32)
                return z['li'].astype(np.float32), shade, m.Seat(s_)
            li, shade, seat = seen(code, s_)
            if at:
                np.savez(at + '-l.npz', li=li.astype(np.float16), shade=shade.astype(np.float16))
            return li, shade, seat

        def f(li, s_, r):
            if aim.any() and int(w['own']):
                if at and os.path.exists(at + '-n.npy'):
                    own['n'] = np.load(at + '-n.npy')
                else:
                    H_, W_ = li.shape[:2]; yy, xx = np.ogrid[:H_, :W_]
                    shade = m.shading(np.hypot((xx + .5 - W_ / 2) / m.FOCAL, (yy + .5 - H_ / 2) / m.FOCAL)).astype(np.float32); two = []
                    for d in (np.random.default_rng([int(seed), int(shot), 5]), Still()):
                        raw, cfa, white, _ = sense(li, s_, d)
                        two.append(develop(raw, cfa, shade, white, s_, np.random.default_rng([int(seed), 6])).astype(np.float32)); del raw
                    own['n'] = ((two[0] - two[1]) / 255 @ H.TO.T).astype(np.float16); del two
                    if at:
                        np.save(at + '-n.npy', own['n'])
            return li, None, 1., 0.
        if at:
            m.seen = light
        return f

    def LEFT(out, s, box):
        a, b, c, d = box; q = np.s_[max(0, a - 60):b + 60, max(0, c - 60):d + 60]
        if not aim.any():
            return np.zeros(1)
        total = np.zeros(out[q].shape, np.float32); o = np.zeros(3)
        if 'n' in own:
            total += own['n'][q]; o = R.cellwise(total); out[:] += own['n']
        e = R.Pool(REST, PRE[lens]).lay(*total.shape[:2], die, w['version'])
        if float(w['same']):                                                           # laid on the code, PX pixels a cell, and seen from where the phone is
            PX, m = dict(close=6., main=5.2, main13=5.2)[lens], here['m']; side = int(385 * PX)
            f = R.Pool(REST, PRE[lens]).lay(side, side, np.random.default_rng([int(seed), 98]), w['version'])
            (ya, yb), (xa, xb) = ((q[a].start, q[a].start + e.shape[a]) for a in (0, 1)); y, x = np.arange(ya, yb + 8, 8.) + .5, np.arange(xa, xb + 8, 8.) + .5
            half = m.half_mm(s); at = np.mgrid[0:e.shape[0], 0:e.shape[1]].astype(np.float32) / 8
            v, u = [ndi.map_coordinates((k_ / half + 1) * 187.5 + 5, at, order=1) * PX - .5 for k_ in m.Seat(s).look(x[None], y[:, None])[1::-1]]
            f = np.stack([ndi.map_coordinates(f[..., c_], (v, u), order=3, mode='reflect') for c_ in range(3)], -1); k_ = float(w['same'])
            e = np.sqrt(1 - k_) * e / R.cellwise(e).astype(np.float32) + np.sqrt(k_) * f / R.cellwise(f).astype(np.float32)
        r = R.cellwise(e); g = np.sqrt(np.maximum(aim ** 2 - o ** 2, 0)) / r
        out[q] += e * g.astype(np.float32); total += e * g.astype(np.float32)
        notes.update(own=(100 * o).round(2).tolist(), times=g.round(2).tolist(), put_in=(100 * R.cellwise(total)).round(2).tolist(), all_finenesses=(100 * total.std((0, 1))).round(2).tolist())
        return np.array([total[..., 0].var()])
    H.OWN, H.LEFT = OWN, LEFT
    with tempfile.NamedTemporaryFile('w', suffix='.json') as f:
        json.dump(table, f); f.flush()
        out, facts = H.photo(cells, int(seed), lens, screen, 'likely', int(shot), table=f.name, **words)
    return out, dict(facts, rest=rest, **{'word_' + k: v for k, v in w.items()}, **notes)
