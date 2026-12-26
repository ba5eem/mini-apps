"""Every function of swift.py against the one whose place it takes, on what it is really given while a photo is read.

    python3 test.py out.json photo [photo ...]

The whole reader reads the photo.  At some calls of each function the old one is asked too, with copies of the same things, and the reader goes on with what the quick one said.
Kept: how often it was called and compared, the seconds of both on the same calls, and for everything it gives back the biggest difference and the usual one (the root of the mean square), each as a
share of how much the numbers themselves vary.  What is learnt is compared by what it is for: what the weights say a pixel should show (100,000 pixels), against how far off the pixels are anyway.

  Layers     has another order of the sums than ../stronger/decoder.py, so the messages after some passes are not the same.  What the code adds is compared by what it is worth (the mean of what hints so
             strong carry), after each run, and whether the sums hold.
EXACT=1 in the environment also takes the sums of lesson() for 3,000 pixels apart from the rest: by the slow way with no blocks and bins, and with more and more of them."""
import copy, importlib.util, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
out, *photos = sys.argv[1:]
spec = importlib.util.spec_from_file_location('whole', os.path.join(HERE, 'read.py'))
r = importlib.util.module_from_spec(spec)
sys.modules['whole'] = r
spec.loader.exec_module(r)
swift, quick, finer, pixels, base = r.swift, r.quick, r.finer, r.pixels, r.base
CALLS, found, inside = {0, 1, 2, 4, 7, 12, 20, 40, 80}, {}, [False]


def off(label, what, new, old, unit=None):
    new, old = np.asarray(new, float), np.asarray(old, float)
    f = found[label]['off'].setdefault(what, dict(most=0., usual=0.))
    size = unit or float(np.std(old)) or 1.
    f['most'], f['usual'] = max(f['most'], float(np.abs(new - old).max()) / size), max(f['usual'], float(np.sqrt(np.mean((new - old) ** 2))) / size)


def twice(label, where, name, compare):
    """compare(old, args) -> seconds of the old one, and a function that is given what the quick one gave."""
    new, old = where.__dict__[name], swift.DONE['finer.' + label][2]
    f = found[label] = dict(calls=0, compared=0, quick=0., slow=0., off={})

    def call(*a, **k):
        if inside[0]:
            return new(*a, **k)
        then = None
        if hasattr(a[0], 'parts') and a[0].parts[0]['P'] is None:       # weights that are the same everywhere: ../quick/ has tried those
            return new(*a, **k)
        n, f['calls'] = f['calls'], f['calls'] + 1
        if n in CALLS:
            inside[0] = True
            try:
                then = compare(old, *a, **k)
            finally:
                inside[0] = False
        t = time.process_time()
        given = new(*a, **k)
        if then:
            f['compared'] += 1
            f['quick'] += time.process_time() - t
            f['slow'] += then(given)
        return given
    setattr(where, name, call)


def twin(shot):
    """The same photo once more, for the old functions: nothing they change is changed in the real one."""
    s = copy.copy(shot)
    s.rng, s.parts = copy.deepcopy(shot.rng), [dict(p) for p in shot.parts]
    s.src = copy.copy(shot.src)
    quick.unplaned(s.src)
    for p in s.parts:
        for k in ('for', 'finely', 'steps'):
            p.pop(k, None)
        if p['P'] is not None:
            p['ku'], p['kv'] = p['ku'][:], p['kv'][:]                 # as numbers: then only the old functions know what to do with them
    return s


def shown(shot, X, W=None):
    """What the weights say 100,000 pixels of each class should show, by the old functions."""
    res = []
    r_ = np.arange(-(shot.src.V // 2), shot.src.V // 2 + 1)
    around = (r_[:, None] * shot.src.across + r_).ravel()
    for p in shot.parts:
        at = np.sort(np.random.default_rng(9).permutation(len(p['home']))[:100000])
        for s in range(0, len(at), 10000):
            q = at[s:s + 10000]
            H, rest = shot.weights(p, q, p['W'])
            x = X[p['seat'][q][:, None] + around].reshape(len(q), -1)
            res.append(np.stack([np.einsum('na,na->n', h, x) for h in H], 1) + rest)
    return np.concatenate(res)


def learn(old, self, X, E, *a, **k):
    s = twin(self)
    t = time.process_time()
    old(s, X, E, *a, **k)
    t = time.process_time() - t

    def then(_):
        now, was = shown(twin(self), X), shown(s, X)
        Y = np.concatenate([p['Y'][np.sort(np.random.default_rng(9).permutation(len(p['home']))[:100000])] for p in self.parts])
        left = float(np.std(Y - was))
        off('learn', 'what the pixels should show, against what is left over', now, was, left)
        off('learn', 'what is left over, all pixels', [np.std(Y - now) / left], [1.], 1.)
        return t
    return then


def places(old, self, X, *a, **k):
    s = twin(self)
    t = time.process_time()
    old(s, X, *a, **k)
    t = time.process_time() - t

    def then(_):
        off('places', 'the map of shifts, cells', self.moved, s.moved, 1.)
        return t
    return then


def lean(old, self, *a, **k):
    s = copy.copy(self)
    s.rng = copy.deepcopy(self.rng)
    t = time.process_time()
    was = old(s, *a, **k)
    t = time.process_time() - t

    def then(given):
        off('lean', 'what the guesses go wrong by', given, was)
        return t
    return then


twice('learn', finer.Shot, 'learn', learn)
twice('places', finer.Shot, 'places', places)
twice('lean', finer.Joint, 'lean', lean)

# noise() and add_up() are quick.py's, but what they call for the finer weights is new: against ../trust/judge.py's, called with the same weights
judge = r.judge
new_noise, new_add = judge.Shot.noise, judge.Shot.add_up
old_noise, old_add = quick.DONE['trust.noise'][2], quick.DONE['add_up'][2]
for l in ('noise', 'add_up'):
    found[l] = dict(calls=0, compared=0, quick=0., slow=0., off={})


def noise(self, X, E, *a, **k):
    f = found['noise']
    if self.parts[0]['P'] is None or r.judge.far(self):
        return new_noise(self, X, E, *a, **k)
    n, f['calls'] = f['calls'], f['calls'] + 1
    if n not in CALLS:
        return new_noise(self, X, E, *a, **k)
    s = twin(self)
    t = time.process_time()
    old_noise(s, X, E, *a, **k)
    f['slow'] += time.process_time() - t
    t = time.process_time()
    got = new_noise(self, X, E, *a, **k)
    f['quick'], f['compared'] = f['quick'] + time.process_time() - t, f['compared'] + 1
    for p, q in zip(self.parts, s.parts):
        off('noise', 'how far off the pixels are, by brightness', np.log([a[1] for a in p['seen']]), np.log([a[1] for a in q['seen']]), 1.)
        off('noise', 'and by place', np.log(p['where']), np.log(q['where']), 1.)
    return got


def add_up(self, G, z, *a, **k):
    f = found['add_up']
    if self.parts[0]['P'] is None or getattr(self, 'quick_rows', None) is not None or r.judge.far(self):
        return new_add(self, G, z, *a, **k)
    n, f['calls'] = f['calls'], f['calls'] + 1
    if n not in CALLS:
        return new_add(self, G, z, *a, **k)
    s, g, y = twin(self), np.zeros((pixels.NW, 3, 123), np.float32), np.zeros_like(z)
    s.src = copy.copy(self.src)
    for p in s.parts:
        p['var'] = p['var'].copy()
    quick.unplaned(s.src)
    t = time.process_time()
    old_add(s, g, y, 15000)
    f['slow'] += time.process_time() - t
    before, z0 = G.full(), z.copy()
    t = time.process_time()
    new_add(self, G, z, *a, **k)
    f['quick'], f['compared'] = f['quick'] + time.process_time() - t, f['compared'] + 1
    off('add_up', 'the big table', G.full() - before, g)
    off('add_up', 'the numbers beside it', z - z0, y)
    for p, q in zip(self.parts, s.parts):
        off('add_up', 'how far off each pixel is', np.log(p['var']), np.log(q['var']), 1.)


judge.Shot.noise, judge.Shot.add_up = noise, add_up

# the code
make, stronger = base.Correct, r.stronger
f = found['Layers'] = dict(calls=0, compared=0, quick=0., slow=0., off={}, runs=[])


def which(code):
    dec = make(code)
    if type(dec).__name__ != 'Layers':
        return dec
    other, run = stronger.Patient(code), dec.run

    def both(llr, passes):
        f['calls'] += 1
        a, b, t = dec.passes, other.passes, time.process_time()
        bits, good, add = run(llr, passes)
        t2 = time.process_time()
        bits0, good0, add0 = other.run(llr, passes)
        f['quick'], f['slow'], f['compared'] = f['quick'] + t2 - t, f['slow'] + time.process_time() - t2, f['compared'] + 1
        f['runs'].append(dict(quick=dict(tells=round(float(np.mean(base_carried(add))), 4), passes=dec.passes - a, holds=bool(good)), old=dict(tells=round(float(np.mean(base_carried(add0))), 4), passes=other.passes - b, holds=bool(good0)),
                              bits_apart=int((bits != bits0).sum())))
        return bits, good, add
    dec.run = both
    return dec


base_carried = quick.DONE['carried'][2] if 'carried' in quick.DONE else sys.modules['rounds'].carried
base.Correct = which

if os.environ.get('EXACT'):
    once, plain_learn = [False], finer.Shot.learn
    found['lesson'] = []

    def exact(self, X, E, *a, **k):
        plain_learn(self, X, E, *a, **k)
        if once[0] or self.parts[0]['P'] is None or self.parts[0]['W'] is None:
            return
        once[0] = True
        s, p, X, E = twin(self), self.parts[0], quick.f32(X), quick.f32(E)
        at = np.sort(np.random.default_rng(1).permutation(len(p['home']))[:3000])
        S = np.ascontiguousarray(finer.shapes(p['W'][:finer.EVEN]), np.float32)
        w = quick.f32(1 / p['var'][at].mean(1))
        much = np.zeros_like(w)
        much[::3] = 3 * w[::3]
        F = s.rows(s.parts[0], S, at, X, 1.).astype(float)
        E_ = s.rows(s.parts[0], S, at[::3], E, 0.).astype(float)
        G, Y = (F * w[:, None]).T @ F + (E_ * much[::3, None]).T @ E_, (F * w[:, None]).T @ p['Y'][at]
        size = np.sqrt(np.diag(G))
        for blocks, bins in ((10, 7), (20, 14), (40, 28), (80, 56), (160, 100)):
            f_, g, y = swift.classed(self, p), np.empty_like(G), np.empty_like(Y, dtype=float)
            t = time.process_time()
            swift.LIB.fine_lesson(swift.ctypes.byref(f_), swift.c_long(len(at)), quick.at(at), quick.at(w), quick.at(much), quick.at(X), quick.at(E), quick.at(S), swift.c_int(S.shape[1]), swift.c_int(blocks),
                                  swift.c_int(bins), swift.c_int(1), quick.at(g), quick.at(y))
            d, dy = (g - G) / size[:, None] / size, (y - Y) / size[:, None] / np.sqrt((w[:, None] * p['Y'][at] ** 2).sum(0))
            found['lesson'].append(dict(blocks=blocks, bins=bins, most=float(np.abs(d).max()), usual=float(np.sqrt((d ** 2).mean())), numbers_most=float(np.abs(dy).max()), s=round(time.process_time() - t, 2)))
            print(found['lesson'][-1], flush=True)
    finer.Shot.learn = exact
try:
    r.trust.main(photos)
except SystemExit as e:
    print('exit', e)
finally:
    with open(out, 'w') as o:
        json.dump(dict(photos=[os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(p)))) for p in photos], functions=found), o, indent=1)
    for label, f in found.items():
        if label == 'lesson':
            continue
        print(f'{label:10} {f["calls"]:4} calls, {f["compared"]:3} compared: {f["slow"]:8.2f} s, now {f["quick"]:7.2f} s')
        for k, w in f['off'].items():
            print(f'      {k:60} most {w["most"]:.2g}   usual {w["usual"]:.2g}')
        for x in f.get('runs', []):
            print('      ', x)
