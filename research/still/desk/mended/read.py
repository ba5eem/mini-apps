#!/usr/bin/env python3
"""The reader of ../../reader/ with two mends, for screens on which the cells are of several kinds that repeat, and for screens that flicker.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]

../../reader/ learns one rule for all cells: "so much light at these places round a cell means this level".  On some screens the cells are not all alike:
  - Some TVs make one pixel brighter and its neighbour darker, as on a chessboard, so that people who sit aside see better colour (../sources.txt, part 5g).
  - Where Windows draws a page at 125% or 150%, some cells are one real pixel wide and some two, and that repeats every four cells or every two.
Then one rule for all is wrong for each kind in its own way.

The mend: cells that lie at the same place in a repeat of 2 x 2 or of 4 x 4 cells are looked at together.  The data is scrambled, so every such kind holds the same mix of levels.
If the reader's answers for the kinds differ in brightness or in spread by more than DIFFER, each of the 4 or 16 kinds gets a rule of its own: at first only as bright and as strong as
all are together, and once there are guesses at all cells a whole rule, learnt from the cells of its kind.  If they don't differ, nothing is changed.
Only the first look is mended.  The slow rounds, which go back to the single pixels, still know one kind of cell only.

The other mend is for a screen whose light goes on and off (../sources.txt, part 5l).  A phone reads its rows one after another, and the photo gets dark bands.  ../../reader/ then
doesn't even find the code.  But the white page left and right of the code shows the same bands.  So before anything else the light at the photo's two edges is followed from row to row
(and at the other two from column to column, for a phone held upright).  If it goes up and down on both sides together, it is evened out over the whole photo.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                        # noqa: E402
from scipy import ndimage as ndi                                          # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
spec = importlib.util.spec_from_file_location('desk_reader', os.path.join(HERE, '..', 'read.py'))
desk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desk)
base, SIDE = desk.base, desk.one.SIDE
DIFFER = .015                                                            # by how much of the way from black to white kinds must differ, or by what share their spreads
I, J = np.mgrid[:SIDE, :SIDE]


class Reader(desk.Reader):
    every = None                                                         # the cells are of every x every kinds
    bands, banded, start = (None, None), False, (0, 0)

    def __init__(self, path, log=None):
        super().__init__(path, log)
        if not self.processed:
            return
        H, W = self.v.shape[:2]
        n = W // 16
        edges = [np.stack([np.median(e, 1 - axis) for e in ((self.v[:, :n], self.v[:, W - n:]) if axis == 0 else (self.v[:n], self.v[H - n:]))]) for axis in (0, 1)]
        for axis in (0, 1):                                              # rows, columns
            a, b = self.up_and_down(edges[axis])
            alike = float(np.corrcoef(a, b)[0, 1])
            if alike > .8 and min(a.std(), b.std()) > .01:
                self.say(f'bands: the light at both edges goes up and down together ({alike:.2f}) by {np.ptp(a + b) / 2:.2f} from {"row to row" if axis == 0 else "column to column"}: evened out')
                self.bands = tuple(edges[axis] if q == axis else self.bands[q] for q in (0, 1))
        if any(b is not None for b in self.bands):
            self.img = self.brightness()

    def up_and_down(self, edges):
        """The numbers of the white page along two edges of the photo -> how the logarithm of its light goes up and down, without what changes slowly: one row for each edge."""
        x = np.linspace(-1, 1, edges.shape[1])
        out = []
        for e in edges:
            if self.curve is None:
                y = desk.one.decode_srgb(e).mean(-1)
            else:
                y = np.mean([np.interp(e[:, p], self.curve[0], self.curve[1][p]) for p in range(3)], 0)
            y = ndi.gaussian_filter1d(np.log(np.maximum(y, 1e-4)), 8)
            out.append(y - np.polynomial.chebyshev.chebval(x, np.polynomial.chebyshev.chebfit(x, y, 4)))
        return np.stack(out)

    def band(self, axis, n=None, start=0):
        """How bright the light is in each of n rows (columns) from start on."""
        return np.exp(self.up_and_down(self.bands[axis]).mean(0)).astype(np.float32)[start:n and start + n]

    def brightness(self):
        out = super().brightness()
        for axis in (0, 1):
            if self.bands[axis] is not None:
                out /= self.band(axis, out.shape[axis]).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
        return out

    def cut_out(self, frame, whole):
        super().cut_out(frame, whole)
        self.start = tuple(int(round(frame.centre[q] - self.frame.centre[q])) for q in (1, 0))

    def light(self, cut=np.s_[:, :]):
        out = super().light(cut)
        for axis in (0, 1):
            if self.bands[axis] is not None:
                a = cut[axis].indices(self.v.shape[axis])[0]
                out /= self.band(axis, out.shape[axis], self.start[axis] + a).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
        return out

    def lightness(self, u, v):
        g = super().lightness(u, v)
        if self.banded:                                                  # asked for by bend(), which looks at the photo's own numbers
            for axis in (0, 1):
                if self.bands[axis] is not None:
                    at = np.clip(np.round(self.pl(u, v, 1)[1 - axis]).astype(int) + self.start[axis], 0, self.bands[axis].shape[1] - 1)
                    g = g * self.band(axis)[at][..., None]
        return g

    def bend(self, lay, T, sure):
        self.banded = True
        super().bend(lay, T, sure)

    def level_out(self):
        self.banded = False
        super().level_out()

    def answers(self, lay, T, sure, blocks=1):
        Y = super().answers(lay, T, sure, blocks)
        inside = ~lay.frame
        if self.every is None:
            # The data is scrambled, so the levels are the same mix in every kind of cell.  If the answers of one kind are higher, or lie farther apart, that is the screen's doing.
            # The known cells can't show that a chessboard is there: all of them lie on squares of one colour (row and column add up to an even number)
            found = {}
            for every in (2, 4):
                kinds = np.where(inside, I % every * every + J % every, every ** 2)
                y = [Y[kinds == q] for q in range(every ** 2)]
                found[every] = max(np.std([q.mean(0) for q in y], 0).max(), np.std([np.log(q.std(0)) for q in y], 0).max())
            self.say(f'cells that repeat every 2 or every 4 differ by {found[2]:.3f} and {found[4]:.3f}')
            if max(found.values()) > DIFFER:
                self.every = 4 if found[4] > 1.2 * found[2] else 2
                self.say(f'the cells are of {self.every} x {self.every} kinds: each kind gets a rule of its own')
        if self.every:
            kinds = np.where(inside, I % self.every * self.every + J % self.every, -1)
            if (sure > 0).sum() < 20000:                                  # there are no guesses yet: every kind is made as bright and as strong as all are together
                mean, wide = Y[inside].mean(0), Y[inside].std(0)
                for q in range(self.every ** 2):
                    y = Y[kinds == q]
                    Y[kinds == q] = (y - y.mean(0)) / y.std(0) * wide + mean
            else:                                                         # what the common rule leaves over is learnt for each kind, from the other half of its cells
                half, left, w = np.random.default_rng(4).integers(0, 2, SIDE * SIDE), (T - Y).reshape(-1, 3), sure.ravel()
                add = np.zeros_like(left)
                for q in range(self.every ** 2):
                    for h in (0, 1):
                        l, m = (np.flatnonzero((kinds.ravel() == q) & (half == k) & (w > 0)) for k in (1 - h, h))
                        add[m] = base.use(base.solve(self.X[l], left[l], w[l], lam=1e-3), self.X[m])
                Y = Y + add.reshape(Y.shape)
        return Y


base.Reader = Reader
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = base.read_photos(sys.argv[1:], log=lambda s: print(s, flush=True))
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
