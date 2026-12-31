"""Runs a reader as it is, and keeps every set of guesses it hands to the error-correcting code.  Nothing in it is changed.  ../../quick/check/keep.py's, which does not know that a size may have a decoder of its own.
Used by compare.py.

    DUMP=folder python3 keep.py /path/to/read.py photo [photo ...] out.bin

run-*.npy: the guesses for all coded bits before each try of the code, look-*.npy: after each look at all the pixels.  What they are worth is worked out afterwards by another program, which has the true
bytes.  DICE=4: another draw of the pixels that the reader learns from (the readers' own is 3).  BETTER=9: the vote
in ../../weights/finer.py whether the colours of a pixel are taken apart always says no, -9: always yes."""
import importlib.util, os, sys
import numpy as np
path, *words = sys.argv[1:]
folder, dice, BETTER = os.environ.pop('DUMP'), os.environ.pop('DICE', None), os.environ.pop('BETTER', None)
sys.argv = [path, *words]
spec = importlib.util.spec_from_file_location('the_reader', path)
r = importlib.util.module_from_spec(spec)
sys.modules['the_reader'] = r
spec.loader.exec_module(r)
trust = getattr(r, 'trust', None) or (r.four if hasattr(r, 'four') else r.join()[0]).trust        # ../../joint/read.py puts its parts together only when it is started
import rounds, pixels                                                     # noqa: E402  the reader's own, by the paths it has set
base = sys.modules['read']
n, make, score = [0], base.Correct, rounds.Bits.score


def put(kind, llr):
    np.save(f'{folder}/{n[0]:03d}-{kind}.npy', np.clip(np.asarray(llr, np.float32), -100, 100).astype(np.float16))
    n[0] += 1


def kept(code):
    dec = make(code)
    run = dec.run

    def run_(llr, passes, *a):
        put('run', llr)
        return run(llr, passes, *a)
    dec.run = run_
    return dec


def score_(self, cells, who=None):
    now = score(self, cells, who)
    if who is not None and who.sum() > 1000 and sys._getframe(1).f_code.co_name == 'full' and now:
        put('look', self.to_code(cells))
    return now


base.Correct, rounds.Bits.score = kept, score_
if dice:
    if hasattr(r, 'quick'):
        r.quick.DICE = int(dice)
    first = next(c for c in reversed(pixels.Shot.__mro__) if '__init__' in c.__dict__ and c is not object)
    plain = first.__init__

    def init(self, *a, **k):
        plain(self, *a, **k)
        self.rng = np.random.default_rng(int(dice))
    first.__init__ = init
if BETTER:
    sys.modules['finer'].BETTER = float(BETTER)
if hasattr(r, 'said'):
    print(*r.said(), sep='\n', flush=True)
trust.main(words)
