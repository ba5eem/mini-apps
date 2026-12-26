#!/usr/bin/env python3
"""The one reader for still codes: p100 or k100, from near or far, one photo or several, straight or bent.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else, and works out the rest.  It is ../final/read.py with another way of finding the places of the
cells (places.py), and with less memory (lean.py).  In order:

  open     the numbers in the file, kept as they are.
  frame    the four sides of the code, wherever it lies in the photo (../final/frame.py).  What lies outside them is let go.
  which    the light is evened out, and the known cells say which code it is and which way up.
  places   where every cell lies, from the known cells alone, before anything is guessed (places.py).
  guesses  the level of every cell, the phone's tone curve, and the places once more; twice (../final/read.py).
  code     the error-correcting code.  If the SHA-256 matches, that was all.
  pixels   if not: back to the single pixels of all the photos, every cell judged with all the others in view, in rounds with the code
           (../final/pixels.py, rounds.py).  If the known cells say that the screen shrinks the page, its real pixels are put in between (glass.py).

MEM=1 says with every step how much memory is held.
"""
import importlib.util, os, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                    # noqa: E402
from scipy import ndimage as ndi                                      # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, '..', 'final')


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(*path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module                                         # the files of ../final/ ask for each other by these names
    spec.loader.exec_module(module)
    return module


sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
base = load('read', FINAL, 'read.py')
import cellcode                                                       # noqa: E402  (all from ../final/)
from cellcode import SIDE, decode_srgb                                # noqa: E402
from frame import terms, where                                        # noqa: E402
places, lean = load('places', HERE, 'places.py'), load('lean', HERE, 'lean.py')
FIRST = ('p100', 'k100')                                               # the codes the page shows; the older sizes are tried if it is neither
MARGIN = 14                                                            # cells kept round the code


class Reader(base.Reader):
    def __init__(self, path, log=None):
        self.t0, self.log = time.time(), log
        self.v, self.processed, self.sites = lean.open_photo(path)
        self.curve, self.soften, self.even, self.X = None, 0.0, None, None
        self.img = self.brightness()                                    # until it is known where the code lies
        self.say(f'opened {self.v.shape[1]} x {self.v.shape[0]}, {"ordinary" if self.processed else "raw"} photo')

    def say(self, s):
        if self.log and os.environ.get('MEM'):
            s = '{:5d} {:5d} MB  '.format(*lean.memory()) + s
        super().say(s)

    def brightness(self):
        """The light in the middle of the three colours: (rows, columns, 1).  It is all that finding the sides needs."""
        out = np.empty(self.v.shape[:2] + (1,), np.float32)
        for s in range(0, len(out), lean.ROWS):
            v = self.v[s:s + lean.ROWS]
            out[s:s + lean.ROWS, :, 0] = (decode_srgb(v).astype(np.float32) if self.processed else v).mean(-1)
        return out

    def light(self, cut=np.s_[:, :]):
        """../final/read.py's, some rows at a time."""
        H, W = self.v.shape[:2]
        (y0, y1, _), (x0, x1, _) = cut[0].indices(H), cut[1].indices(W)
        out = np.empty((y1 - y0, x1 - x0, 3), np.float32)
        for s in range(y0, y1, lean.ROWS):
            v = self.v[s:min(y1, s + lean.ROWS), x0:x1]
            if self.curve is not None:
                v = np.stack([np.interp(v[:, :, p], self.curve[0], self.curve[1][p]) for p in range(3)], -1)
            elif self.processed:
                v = decode_srgb(v)
            out[s - y0:s - y0 + lean.ROWS] = v
        if self.soften:                                                 # after the curve, so that it is light that is averaged
            for p in range(3):
                out[:, :, p] = ndi.gaussian_filter(out[:, :, p], self.soften)
        for s in range(y0, y1 if self.even is not None else y0, lean.ROWS):
            out[s - y0:s - y0 + lean.ROWS] /= self.even[s:min(y1, s + lean.ROWS), x0:x1]
        return out

    def level_out(self):
        """../final/read.py's, but the light at every camera pixel is worked out only where it is asked for."""
        self.even = self.img = None
        plain = self.light()
        u, v = base.middles(np.ones((SIDE, SIDE), bool))
        P, glow = 25, []                                                # in 25 x 25 blocks, without the black rings
        keep = (np.minimum(u, v) > 3) & (np.maximum(u, v) < SIDE - 3)
        block = ((v / SIDE * P).astype(int) * P + (u / SIDE * P).astype(int))[keep]
        mean = lambda q: np.bincount(block, q[keep], P * P) / np.bincount(block, minlength=P * P)
        A = terms((mean(u) - SIDE / 2) / (SIDE / 2), (mean(v) - SIDE / 2) / (SIDE / 2), 6)
        for p in range(3):
            x, y = self.pl(u, v, p)
            t = np.log(np.maximum(mean(ndi.map_coordinates(plain[:, :, p], [y, x], order=1, mode='nearest')), 1e-4))
            glow.append(np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ t))
        self.glow = np.stack(glow, -1)
        self.glow[0] -= self.glow[0].mean()                             # the middle stays about as it was, the colours' own balance too
        H, W = self.v.shape[:2]
        ys, xs = np.linspace(0, H - 1, H // 16), np.linspace(0, W - 1, W // 16)
        gu, gv = self.pl.back(*np.meshgrid(xs, ys))
        self.even = lean.Even(self.lightness(np.clip(gu, -6, SIDE + 6), np.clip(gv, -6, SIDE + 6)), (H, W))
        spread = self.lightness(*[z.ravel() for z in np.meshgrid(np.linspace(0, SIDE, 9), np.linspace(0, SIDE, 9))])
        self.say(f'light over the picture: the darkest part has {(spread.min(0) / spread.max(0)).round(2).tolist()} of the brightest')
        for s in range(0, H, lean.ROWS):
            plain[s:s + lean.ROWS] /= self.even[s:s + lean.ROWS, :]
        self.img, self.X = plain, None

    def cut_out(self, frame, whole):
        """Only the part of the photo round the code from now on."""
        t = np.linspace(-MARGIN, SIDE + MARGIN, 40)
        e = np.full(40, -MARGIN)
        x, y = frame(np.concatenate([t, t, e, SIDE - e]), np.concatenate([e, SIDE - e, t, t]), 1)
        v, sites = whole
        H, W = v.shape[:2]
        x0, x1, y0, y1 = max(0, int(x.min())) // 2 * 2, min(W, int(x.max()) + 2), max(0, int(y.min())) // 2 * 2, min(H, int(y.max()) + 2)
        self.v = lean.Numbers(v.a[y0:y1, x0:x1].copy()) if self.processed else v[y0:y1, x0:x1].copy()
        self.sites = sites and tuple(s[y0:y1, x0:x1].copy() for s in sites)
        self.frame = frame.moved(x0, y0)

    def look(self, rungs=None):
        """../final/read.py's steps 2 to 6, with the places found first.  Leaves the answers in self.Y, the levels taken in self.last and the soft
        guesses in self.llr."""
        best, whole, seen = (-1,), (self.v, self.sites), self.img
        self.img = None
        frames = places.find_frames(seen)
        for sizes in [rungs] if rungs else [FIRST, [r for r in cellcode.RUNGS if r not in FIRST]]:
            for n, (frame, m, fit) in enumerate(frames):
                self.cut_out(frame, whole)
                q, k, r = self.which(sizes)
                self.say(f'frame: {m:.2f} camera pixels to a cell, sides fit to {fit:.3f} cells: code {r}, {k} quarter turns, known cells agree {q:.3f}')
                if q > best[0]:
                    best = (q, k, r, n)
                if q > 0.5:
                    break
            if best[0] > 0.25:
                break
        if best[0] < 0:
            return dict(why=where(seen)['say'])
        q, k, r, n_best = best
        frame, m, _ = frames[n_best]
        if n != n_best:                                                 # not the last one tried
            self.cut_out(frame, whole)
            self.pl = self.frame
            self.level_out()
        del seen, whole
        for other in [o for o in cellcode._made if o != r]:             # 14 MB each
            del cellcode._made[other]
        facts = dict(m=m, rung=r, turns=k, agree=float(q))
        if q < 0.25:
            return dict(facts, why='the known cells of no code are there')
        lay, self.pl = cellcode.layout(r), self.frame.turned(k)
        self.lay = lay
        # the fits look at 9 places in 3 cells.  In a photo taken close those are several camera pixels apart, and what
        # lies between them would go to waste
        self.soften = base.SOFTEN * np.sqrt(max(0.0, (base.REACH * 2 / (base.K - 1) * m) ** 2 - 1.3 ** 2))
        if self.soften:
            self.say(f'taken close: averaging over {self.soften:.2f} camera pixels')
            self.img = None
            self.img = self.light()
        known = places.Known(self, lay)
        self.pl = known.alone(self.pl)
        T0 = np.stack([lay.level[c][lay.known_sym[:, :, c]] for c in range(3)], -1)
        Y = self.answers(lay, T0, lay.known.astype(float))
        llr, T, sure, errs = self.judge(lay, Y)
        self.say(f'first guesses: known cells wrong {np.round(errs, 3).tolist()}')
        sure[lay.frame] = 0
        inside = 1.0 - lay.frame
        for step in range(2):
            if self.processed:
                self.bend(lay, T, sure)
            self.settle(lay, T, sure, 5 + step, 4)
            self.pl = known.again(self.pl, T, sure)
            self.X = None
            self.T = T
            Y = self.answers(lay, T, inside, blocks=1 + 2 * step)
            llr, T, sure, errs = self.judge(lay, Y)
            sure[lay.frame] = 0
            self.say(f'again: known cells wrong {np.round(errs, 3).tolist()}')
        self.llr, self.last, self.Y, self.X = llr, T, Y, None
        return dict(facts, errs=errs)


base.Reader = Reader
read_photos = base.read_photos
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = read_photos(sys.argv[1:], log=lambda s: print(s, flush=True))
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
