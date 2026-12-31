#!/usr/bin/env python3
"""The reader of ../trust/, which now finds the code whatever the lens did to it, and always ends.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It takes the same words as ../trust/read.py, is given the photo files and nothing else, and stands on it.  What is new:

  find      if the usual way finds no code, or something on which the known cells do not agree well, find.py looks as well.  Its answer is taken only if the known cells agree
            clearly better on it.  So a photo that the usual way finds goes the usual way.
  whole     if the sides bow outwards so far that cells would be left out, the photo is cut out round the bowed sides and not round the four corners.
  numbers   sums that come out as no number, or without end, no longer stop the reader for ever: such a cell counts as not known.  If the sums break down for good, it says "not read" and where.
  clock     if there is no word for half an hour (the longest so far was 6 minutes), it stops, says at which line it stood, and exits with 1.
"""
import faulthandler, importlib.util, inspect, os, sys, textwrap, traceback
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                    # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


trust = load('trust_reader', '..', 'trust', 'read.py')
lens, find = load('lens', 'lens.py'), load('find', 'find.py')
base, places, pixels, SIDE = trust.base, sys.modules['places'], sys.modules['pixels'], find.SIDE
BETTER = .05                                                          # so much better must the known cells agree on what find.py found
QUIET = 1800                                                          # seconds without a word
BROKEN = np.linalg.LinAlgError, ValueError, TypeError, ArithmeticError, IndexError


# ------------------------------------------------------------------------------------------------ numbers

def careful(plain, instead):
    """numpy's lstsq and svd never come back from some matrices that hold an infinite number, and hold on to Python meanwhile (hang.txt).  They never see one now."""
    def f(A, *more, **names):
        return plain(A, *more, **names) if np.isfinite(A).all() else instead(A, *more, **names)
    return f


def without(A, b, *more, **names):
    """Least squares without the lines that hold no numbers."""
    good = np.isfinite(A).all(1) & np.isfinite(b.reshape(len(b), -1)).all(1)
    if good.sum() > 2 * A.shape[1]:
        return least(A[good], b[good], *more, **names)
    return np.zeros((A.shape[1],) + b.shape[1:]), None, 0, None


def give_up(A, *more, **names):
    raise np.linalg.LinAlgError('a matrix with an infinite number in it')


least = np.linalg.lstsq
np.linalg.lstsq, np.linalg.svd = careful(least, without), careful(np.linalg.svd, give_up)


class Joint(pixels.Joint):
    """A cell whose sums are no numbers counts as not known (from ../raw/read3.py).  The reader has an answer to a bad first try, which is to learn again from the whole picture, and gets there now."""

    def judge(self, *a, **k):
        with np.errstate(invalid='ignore', over='ignore'):
            super().judge(*a, **k)
        bad = ~(np.isfinite(self.c) & np.isfinite(self.s) & np.isfinite(self.mu) & (self.s > 0))
        if bad.any():
            self.c[bad], self.s[bad], self.mu[bad], self.raw[bad] = .5, 1e3, .5, 1e3
            self.lost = int(bad.any(1).sum())

    lost = 0

    def say(self):
        lost, self.lost = self.lost, 0
        return super().say() + (f', {lost} cells whose sums were no numbers' if lost else '')


pixels.Joint = Joint


# ------------------------------------------------------------------------------------------------ whole

def edges(pl):
    """What the single pixels are cut out by: the four corners, as before.  If any cell with something in it lies outside their box, all of the rim."""
    corners = np.array([[-1.5, -1.5], [SIDE + 1.5, -1.5], [SIDE + 1.5, SIDE + 1.5], [-1.5, SIDE + 1.5]])
    x, y = pl(corners[:, 0], corners[:, 1], 1)
    t = np.linspace(0, 1, 60)
    way = lambda a, b: np.concatenate([np.stack([a + (b - a) * t, np.full(60, a)], 1), np.stack([np.full(60, b), a + (b - a) * t], 1),
                                       np.stack([b - (b - a) * t, np.full(60, b)], 1), np.stack([np.full(60, a), b - (b - a) * t], 1)])
    q = way(2, SIDE - 2)
    u, v = pl(q[:, 0], q[:, 1], 1)
    inside = u.min() >= x.min() - 1 and v.min() >= y.min() - 1 and u.max() <= x.max() + 1 and v.max() <= y.max() + 1
    return corners if inside else way(-1.5, SIDE + 1.5)


first = next(c for c in reversed(pixels.Shot.__mro__) if '__init__' in c.__dict__ and c is not object)
text = textwrap.dedent(inspect.getsource(first.__init__))
old = 'c = np.array([[-1.5, -1.5], [SIDE + 1.5, -1.5], [SIDE + 1.5, SIDE + 1.5], [-1.5, SIDE + 1.5]])'
assert text.count(old) == 1
pixels.edges = edges
kept = {}
exec(text.replace(old, 'c = edges(pl)'), pixels.__dict__, kept)
first.__init__ = kept['__init__']


# ------------------------------------------------------------------------------------------------ find

class Frames:
    """What the usual way found; and only when somebody has gone through all of that and asks for more, what find.py finds."""

    def __init__(self, img, say):
        self.img, self.say = img, say
        try:
            self.all = list(usual(img))
        except BROKEN:                                                # a patch that is no view of anything
            self.all = []

    def __iter__(self):
        yield from self.all
        if self.img is not None:
            img, self.img = self.img, None
            more = find.find(img)
            self.say(f'the usual way found {len(self.all)} things with four sides and the known cells of no code surely in them; looking for bent sides of any shape: {len(more)} more')
            self.all = self.all + more
            yield from more

    def __getitem__(self, n):
        return self.all[n]


usual = places.find_frames
with open(os.path.join(HERE, '..', 'desk', 'read.py')) as f:          # its carries() alone, as in ../raw/read.py: it only says something
    _text = f.read()
_names = dict(base=base, np=np)
exec(compile(_text[_text.index('def carries'):_text.index('class Reader')], 'desk/read.py, carries', 'exec'), _names)


class Reader(trust.Reader):
    agreed = -1.

    def say(self, s):
        faulthandler.dump_traceback_later(QUIET, exit=True)           # the clock runs from the last word.  It works while numpy holds on to Python
        super().say(s)

    def frames(self, img):
        self.found = Frames(img, self.say)
        return self.found

    def cut_out(self, frame, whole):
        try:
            super().cut_out(frame, whole)
            self.no_view = False
        except BROKEN:                                                # one bad find must not cost the others
            self.no_view = True

    def which(self, sizes):
        q, k, r = -1., 0, sizes[0]
        if self.no_view:
            return q, k, r
        try:
            q, k, r = super().which(sizes)
        except BROKEN:
            pass
        q = float(q) if np.isfinite(q) else -1.
        if not isinstance(self.frame.k1, find.Lens):
            self.agreed = max(self.agreed, q)
        elif self.agreed > 0 and q < self.agreed + BETTER:
            self.say(f'the known cells agree {q:.3f}, not clearly better than {self.agreed:.3f} before: not taken')
            q = -1.
        if q > .5:
            self.found.img = None                                     # not needed any more, and big
        return q, k, r

    def look(self, rungs=None):
        places.find_frames = self.frames
        try:
            facts = super().look(rungs)
        except BROKEN as e:
            return dict(why=broken(e))
        finally:
            places.find_frames = usual
        if 'why' in facts:
            return facts
        if not (np.isfinite(self.Y).all() and np.isfinite(self.llr).all() and np.isfinite(self.last).all()):
            return dict(facts, why='the first guesses are no numbers')
        whole, each = _names['carries'](self.lay, self.Y)
        self.say(f'first look: the known cells carry {whole:.4f} of their bits; red, green, blue {each}')
        return facts


def broken(e):
    at = traceback.extract_tb(e.__traceback__)[-1]
    return f'the sums broke down: {type(e).__name__}, {e} ({os.path.basename(at.filename)}, line {at.lineno})'


base.Reader = Reader


def read_photos(paths, log=None, plain=base.read_photos):
    try:
        return plain(paths, log)
    except BROKEN as e:
        if not {'put_together', 'single', 'finish'} & {f.name for f in traceback.extract_tb(e.__traceback__)}:
            raise                                                     # not in the sums after the first look: a file that is no picture says ValueError too, and main() deals with that
        return None, dict(why=broken(e))


base.read_photos = trust.read_photos = read_photos
faulthandler.dump_traceback_later(QUIET, exit=True)
if __name__ == '__main__':
    try:
        trust.main(sys.argv[1:])
    except Exception as e:                                            # a file that is no picture, as a rule
        traceback.print_exc()
        sys.exit(f'not read: {type(e).__name__}, {e}')
