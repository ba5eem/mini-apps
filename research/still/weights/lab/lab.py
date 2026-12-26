"""What the trials in this folder share: a kept state (../../shared/snap.py) opened again, the reader's first looks from it, and what is really carried.
SIMULATION ONLY: it holds the true bytes, to say what is carried and to learn weights from them.  The reader itself (../read.py) does not import this.

    LIMIT=4  as in ../../trust/other/read.py: photos with 4 camera pixels to a cell and more are judged the new way
"""
import copy, importlib.util, os, pickle, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.environ.get('WEIGHTS_SCRATCH', '/tmp/claude-0/s/527848912626/scratchpad/weights')
KEPT = [SCRATCH + '/kept', os.path.join(SCRATCH, '..', 'kept')]
READER = os.environ.get('READER', os.path.join(HERE, '..', '..', 'trust', 'read.py'))
sys.argv, ARGS = ['read.py'], sys.argv[1:]
spec = importlib.util.spec_from_file_location('trust_reader', READER)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
judge = sys.modules['judge']
import cellcode, glass, pixels, rounds                                    # noqa: E402
import read as base                                                       # noqa: E402
_text = open(judge.__file__).read()                                       # how bright a pixel is, is read off the photo as it was, also when a filtered one is put in its place
for _a in ('picked', 'at'):
    assert f"p['Y'][{_a}, :3] @ pixels.LIGHT" in _text
    _text = _text.replace(f"p['Y'][{_a}, :3] @ pixels.LIGHT", f"(p['B'][{_a}] if 'B' in p else p['Y'][{_a}, :3] @ pixels.LIGHT)")
exec(compile(_text, judge.__file__, 'exec'), judge.__dict__)
SHOW = {k: k.show for k in (pixels.Cells, pixels.Screen)}                 # as they were, before any trial changes them
if os.environ.get('FINER', '1') != '0':
    sys.path.insert(0, os.path.join(HERE, '..'))
    import finer                                                         # noqa: E402
SIDE, N = pixels.SIDE, pixels.N
LIMIT = float(os.environ.get('LIMIT', 0))
if LIMIT:
    judge.far = lambda shot: not shot.raw and len(shot.parts) > 1 and sum(len(p['home']) for p in shot.parts) ** .5 / (SIDE + 2) < LIMIT
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *a, flush=True)




class Eye:
    pass


class Lab:
    def __init__(self, seed):
        self.seed = str(seed)
        d = next(k for k in KEPT if os.path.exists(f'{k}/{seed}.pkl'))
        one = self.one = pickle.load(open(f'{d}/{seed}.pkl', 'rb'))
        self.lay = lay = cellcode.layout(one['size'])
        self.coded = lay.coded(open(f'{d}/{seed}/truth', 'rb').read())
        i, j = np.nonzero(lay.data)
        ring = np.minimum((np.hypot(i - 187, j - 187) / (187 * 2 ** .5) * 8).astype(int), 7)
        self.where, self.colour = (np.concatenate([np.repeat(x, b) for x, b in zip(y, lay.b)])[lay.perm] for y in ([ring] * 3, [np.full(lay.nd, c) for c in range(3)]))
        self.shots, self.eyes = [], []
        for s in one['shots']:
            q = pixels.Shot.__new__(pixels.Shot)
            for p in s['parts']:
                p.pop('image', None), p.pop('uv', None)
                if pixels.Shot.__module__ == 'finer':
                    p['P'] = True
            q.raw, q.parts, q.rng = s['raw'], s['parts'], np.random.default_rng(3)
            self.shots.append(q)
        for e in one['eyes'] or []:
            q = Eye()
            q.img, q.pl = e['img'], e['pl']
            self.eyes.append(q)
        self.sym = lay.symbols(self.coded).reshape(-1, 3)
        self.true = np.stack([lay.level[c][self.sym[:, c]] for c in range(3)], -1)
        self.true[lay.frame.ravel()] = 0

    def carried(self, cells):
        l = np.concatenate([x[self.lay.data.ravel()].ravel() for x in cells])
        l = (l[self.lay.perm] * (1 - 2.0 * self.lay.scramble)).astype(np.float32) * (1 - 2.0 * self.coded)
        return 1 - np.logaddexp(0, -l) / np.log(2)

    def spy(self, cells):
        got = self.carried(cells)
        return f'TRUE {got.mean():.4f} | ' + ' '.join(f'{got[self.where == r].mean():.2f}' for r in range(8)) + ' | ' + ' '.join(f'{got[self.colour == c].mean():.3f}' for c in range(3))

    def begin(self, talk=False):
        """The reader's own first looks; kept in a file, for they take minutes."""
        name = f'{SCRATCH}/begun/{self.seed}-{LIMIT:g}{os.environ.get("OFF", "").replace(" ", "")}{os.environ.get("TAG", "")}.pkl'
        if os.path.exists(name):
            return self.back(pickle.load(open(name, 'rb')))
        one = self.one
        if one['far'] < 1.8:
            rounds.which_screen = lambda *a: pixels.Cells()
        else:
            glass.repeat = lambda rd, T: (one['often'], one['far'])
        jt, bt, cells = rounds.begin(self.lay, self.shots, one['x'], one['v'], one['p'], say if talk else (lambda s: None), self.eyes, one['T'], self.spy if talk else None)
        os.makedirs(SCRATCH + '/begun', exist_ok=True)
        pickle.dump(self.state(jt), open(name, 'wb'), 4)
        say('begun', self.spy(cells))
        return jt

    KEEP = ('W', 'seen', 'where', 'mix')

    def state(self, jt):
        return dict(level=[l.copy() for l in jt.lay.level], jt={k: v for k, v in jt.__dict__.items() if k not in ('lay', 'shots', 'src', 'G', 'Z', 'm', 'P', 'mu', 'raw', 'c', 's')}, grid=jt.src.grid,
                    shots=[dict(band=s.band, moved=getattr(s, 'moved', None), parts=[dict({k: p[k] for k in self.KEEP if k in p}, var=float(p['var'].mean())) for p in s.parts]) for s in self.shots])

    def back(self, kept, src=None):
        src = src or (pixels.Cells() if kept['grid'] is None else pixels.Screen(kept['grid']))
        jt = pixels.Joint.__new__(pixels.Joint)
        for k, v in pickle.loads(pickle.dumps(kept['jt'])).items():
            setattr(jt, k, v)
        jt.lay, jt.shots, jt.src = self.lay, self.shots, src
        if kept['jt'].get('own_levels'):
            jt.lay = copy.copy(self.lay)
            jt.lay.level = [l.copy() for l in kept['level']]
        for s, q in zip(self.shots, kept['shots']):
            s.through(src)
            s.band = q['band']
            if hasattr(s, 'move_to'):
                s.move_to(q.get('moved'))
            for p, w in zip(s.parts, q['parts']):
                for k in self.KEEP:
                    p.pop(k, None)
                p.update({k: w[k] for k in self.KEEP if k in w and not (k == 'mix' and 'mix' in judge.OFF)})
                if pixels.Shot.__module__ == 'finer' and len(p['W']) == finer.EVEN + 6 * 36 * 3 + 7:            # weights of the old kind: only what is the same everywhere is kept
                    W = np.zeros((finer.EVEN * (1 + finer.Q) + 1 + finer.Q, p['W'].shape[1]), np.float32)
                    W[:finer.EVEN], W[-1 - finer.Q] = p['W'][:finer.EVEN], p['W'][-7]
                    p['W'] = W
                p['var'] = np.full((len(p['home']), p['many']), w['var'], np.float32)
        return jt

    def oracle(self, jt):
        """The true levels, to learn from.  What a screen's blending does is worked out at the guesses there are, as the reader does it."""
        src, true = jt.src, np.stack([jt.lay.level[c][self.sym[:, c]] for c in range(3)], -1)       # the levels as jt takes them to be
        true[self.lay.frame.ravel()] = 0
        show = SHOW[type(src)].__get__(src)
        if src.grid is None:
            src.X = jt.wide(true, 1)
            return src.X, jt.wide(true * 0, 0)
        guess, x, v, jt.p = jt.p, jt.x, jt.v, [np.eye(m)[self.sym[:, c]] for c, m in enumerate(self.lay.M)]
        jt.x, jt.v = true, true * 0
        X, _ = show(jt)
        jt.p, jt.x, jt.v = guess, x, v
        show(jt)
        return X, X * 0
