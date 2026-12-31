#!/usr/bin/env python3
"""The whole reader (../../whole/read.py), which works out from its own guesses what the phone made of them, and takes that off.  EXPERIMENT, tried on half-real photos only.

    python3 read-back.py photo [photo ...] [out.bin]

The reader looks for straight sums of light.  A phone sharpens brightness and smooths colour on the numbers of the file (../README.md, part 1), and the difference between the two is not noise: whoever
knows the cells can work it out.  So, once the reader has guesses at all the cells (their means, unsure as they are):
  picture     the guesses are drawn as light at every pixel, softened a little (LENS pixels) and made as bright as the photo there;
  phone       that picture goes through the phone's kernel on the numbers, and once more in light;
  take off    what differs between the two is taken off the light of the photo, and all looks are made again from the start, TIMES times; and before every later look at the whole picture.
What is taken off is right in the first order even where the guesses are poor: it hangs on how a cell and its neighbours differ, and is small where the guesses say nothing.  The known cells are not used for it,
the reader's guesses at them are, so that they can still stand in for the others.
KERNEL, VOTE    as in read-undo.py, on which this stands.  KERNEL=none*m: nothing is undone first, and m is the kernel that is worked with here.          LENS=1.1          TIMES=3
"""
import copy, importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = os.environ.get('KERNEL', 'vote')
if KEEP.startswith('none*'):
    os.environ['KERNEL'] = 'none'
_s = importlib.util.spec_from_file_location('read_undo', os.path.join(HERE, 'read-undo.py')); first = importlib.util.module_from_spec(_s); sys.modules['read_undo'] = first; _s.loader.exec_module(first)
import numpy as np                                                                    # noqa: E402
from scipy import ndimage as ndi                                                      # noqa: E402
import glass, pixels, rounds                                                                 # noqa: E402
undo, SIDE, base = first.undo, first.SIDE, first.base
LENS, TIMES = float(os.environ.get('LENS', 1.1)), int(os.environ.get('TIMES', 3))


def kept(rd):
    """-> what stands for the phone: one that has been undone before (read-undo.py), one that has not (KERNEL=none*m), or None"""
    if KEEP.startswith('none*'):
        M, k = first.kernel(KEEP[5:]); p = undo.Phone.__new__(undo.Phone); p.M, p.again = undo.finer(M), ''
        return p
    return None if getattr(rd, 'way', 'none') == 'none' else rd.phone


class Picture:
    """one photo: its light before the phone, how bright the reader takes the light to be, and where on the code each pixel lies"""

    def __init__(self, rd, cut, uv):
        self.phone, (self.u, self.v) = copy.copy(kept(rd)), uv; self.even = np.ones(3, np.float32) if rd.even is None else np.asarray(rd.even[cut], np.float32)
        if self.phone.again:
            self.seen = rd.before[cut].astype(np.float32); rd.before = None
            if self.phone.again == 'even':
                self.phone.slow = self.phone.slow[cut]
        else:
            soft, rd.soften = rd.soften, 0; self.seen = rd.light(cut) * self.even; rd.soften = soft
        a, b = self.seen, lambda s: slice(None, None, s); self.few = [ndi.gaussian_filter(a, (2, 2, 0))[b(7), b(7)], ndi.gaussian_filter(a, (40, 40, 0)).astype(np.float16)]; self.seen = None

    def draw(self, jt):
        """what the reader takes the cells to be -> light at the pixels, behind the lens.  A screen that blends the cells into real pixels of its own (../../final/glass.py) is drawn as such"""
        g = jt.src.grid
        if g is None:
            X, s, down, over, first_ = np.pad(np.asarray(jt.x, np.float32).reshape(SIDE, SIDE, 3), ((5, 5), (5, 5), (0, 0)), constant_values=1.), 1., 0., 0., -5
        else:
            X, s, down, over, first_ = glass.draw(g, jt.p, jt.lay, pixels.FAST)[0], g.s, g.down, g.across, g.first()[0]
        out = np.zeros(self.u.shape + (3,), np.float32); top = len(X) - 1
        for a in (-.25, .25):
            for b in (-.25, .25):                                                      # four places in a pixel
                u, v = self.u + a * self.du[0] + b * self.du[1], self.v + a * self.dv[0] + b * self.dv[1]
                out += X[np.clip(np.floor(v * s + down).astype(np.int32) - first_, 0, top), np.clip(np.floor(u * s + over).astype(np.int32) - first_, 0, top)]
        return ndi.gaussian_filter(out / 4, (LENS, LENS, 0))

    @property
    def du(self):
        return [float(np.median(np.diff(self.u[::50], axis=1))), float(np.median(np.diff(self.u[:, ::50], axis=0)))]

    @property
    def dv(self):
        return [float(np.median(np.diff(self.v[::50], axis=1))), float(np.median(np.diff(self.v[:, ::50], axis=0)))]

    def off(self, jt):
        """what the phone's work on the numbers adds to the light, compared with the same work in light"""
        P, p = self.draw(jt), self.phone; a, b = ndi.gaussian_filter(P, (2, 2, 0))[::7, ::7], self.few[0]; u, v = self.u[::7, ::7], self.v[::7, ::7]
        q = (u > 3) & (u < SIDE - 3) & (v > 3) & (v < SIDE - 3)
        for c in range(3):                                                             # brightness and haze: one line for the whole picture, then a smooth map of what is left
            k, d = np.polyfit(a[..., c][q], b[..., c][q], 1); P[..., c] = np.maximum(P[..., c] * k + d, 1e-4)
        P *= np.clip(self.few[1] / np.maximum(ndi.gaussian_filter(P, (40, 40, 0)), 1e-4), .3, 3)
        N = undo.through(undo.number(P).astype(np.float32) @ undo.TO.T, p.M) @ undo.BACK.T                        # what the phone writes into the file
        if p.again:
            D = p.finish(p.lighten(N)) - p.finish(P)
        else:
            D = undo.light(np.clip(N, 0, 1.6)) - undo.through(P @ undo.TO.T, p.M) @ undo.BACK.T
        return (D / self.even).astype(np.float32)


init = pixels.Shot.__init__


def shot_init(self, rd, *a, **k):
    init(self, rd, *a, **k)
    if self.raw or not kept(rd):
        return
    rows, cols = self.cut; y0, x0, h, w = rows.start, cols.start, rows.stop - rows.start, cols.stop - cols.start
    uv = [m.astype(np.float32) for m in pixels.Shot.back(rd.pl, 1, x0, x0 + w, y0, y0 + h)]
    self.pic = Picture(rd, self.cut, uv)
    f = self.fold = 1 if len(self.parts) == 4 else int(round(np.sqrt(((uv[0] > -1) & (uv[0] < SIDE + 1) & (uv[1] > -1) & (uv[1] < SIDE + 1)).sum() / len(self.parts[0]['home'])))); self.at, off = [], 0.
    self.Y0 = [p['Y'].copy() for p in self.parts]                                      # blocks of f x f pixels are averaged and count as one
    for p in self.parts:                                                               # which pixel is which: the reader knows only where on the code each lies
        x, y = [np.concatenate(q) for q in zip(*(rd.pl(p['u'][s:s + 200000].astype(float), p['v'][s:s + 200000].astype(float), 1) for s in range(0, len(p['u']), 200000)))]
        x, y = (x - x0 - (f - 1) / 2) / f, (y - y0 - (f - 1) / 2) / f; i, j = np.clip(np.round(y), 0, h // f - 1).astype(np.int64), np.clip(np.round(x), 0, w // f - 1).astype(np.int64)
        off = max(off, float(np.quantile(np.hypot(x - j, y - i), .99))); self.at.append(i * (w // f) + j)
    rd.say(f'which pixel is which: off by up to {off:.3f}, blocks of {f}')


pixels.Shot.__init__ = shot_init


def take_off(jt, say=None):
    """the shots of the whole picture get their light anew, by the guesses of jt"""
    size = []
    for s in jt.shots:
        pic = getattr(s, 'pic', None)
        if pic is None:
            continue
        D, f = pic.off(jt), s.fold; size.append(D[::3, ::3].std((0, 1)).round(4).tolist()); h, w = D.shape[0] // f, D.shape[1] // f
        D = D[:h * f, :w * f].reshape(h, f, w, f, 3).mean((1, 3)).reshape(-1, 3) if f > 1 else D.reshape(-1, 3)
        for p, y, at in zip(s.parts, s.Y0, s.at):
            p['Y'][:] = y - D[at]
    if say and size:
        say(f'taken off what the phone did on the numbers: {size} of white, red green blue')


begin = rounds.begin


def again(lay, shots, x, v, p, say, readers, T, spy=None):
    out = begin(lay, shots, x, v, p, say, readers, T, spy)
    if not any(getattr(s, 'pic', None) for s in shots):
        return out
    olds, src = (rounds.which_screen, rounds.sharper), out[0].src
    try:
        rounds.which_screen, rounds.sharper = lambda *a, **k: src, lambda jt, *a, **k: jt.src                    # the photo itself is let go by now, and the screen is known
        for n in range(TIMES):
            jt, bt, cells = out; take_off(jt, say)
            before = bt.score(cells, jt.held)
            for s in shots:
                for q in s.parts:
                    q['W'] = q['var'] = None
            out = begin(lay, shots, jt.x, jt.v, jt.p, say, readers, T, spy)
            now = out[1].score(out[2], out[0].held); say(f'all looks made again, time {n + 1}: carried {now:.4f}, before {before:.4f}')
            if now < before + .003:
                break
    finally:
        rounds.which_screen, rounds.sharper = olds
    out[0].taking = True                                                               # from now on before every look
    return out


look = pixels.Joint.look


def later(self, *a, **k):
    if getattr(self, 'taking', False):
        take_off(self)
    return look(self, *a, **k)


pixels.Joint.look = later
rounds.begin = again
if __name__ == '__main__':
    first.whole.main(sys.argv[1:])
