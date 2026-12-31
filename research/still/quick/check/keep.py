"""Runs a reader as it is, and keeps every set of guesses it hands to the error-correcting code.  The reader is told nothing, and nothing in it is changed.  Used by run.py.

    DUMP=folder python3 keep.py /path/to/read.py photo [photo ...] out.bin

What is kept: before each try of the code the guesses for all coded bits (run-*.npy), and after each look at all the pixels the guesses then (look-*.npy), in 16 bits.  What they are worth is worked out
afterwards by another program that has the true bytes.  DICE=4: another draw of the pixels that the reader learns from (the readers' own draw is 3)."""
import importlib.util, os, sys, time
import numpy as np
path, *words = sys.argv[1:]
folder, dice = os.environ.pop('DUMP'), os.environ.pop('DICE', None)
sys.argv = [path, *words]
spec = importlib.util.spec_from_file_location('the_reader', path)
r = importlib.util.module_from_spec(spec)
sys.modules['the_reader'] = r
spec.loader.exec_module(r)
import rounds, pixels                                                     # the reader's own, by the paths it has set; it would load them itself a little later
base = sys.modules['read']
n = [0]


def put(kind, llr):
    np.save(f'{folder}/{n[0]:03d}-{kind}.npy', np.clip(np.asarray(llr, np.float32), -100, 100).astype(np.float16))
    n[0] += 1


run, score = base.Correct.run, rounds.Bits.score


def run_(self, llr, passes):
    put('run', llr)
    return run(self, llr, passes)


def score_(self, cells, who=None):
    now = score(self, cells, who)
    if who is not None and who.sum() > 1000 and sys._getframe(1).f_code.co_name == 'full' and now:
        put('look', self.to_code(cells))
    return now


base.Correct.run, rounds.Bits.score = run_, score_
if dice:
    if hasattr(r, 'quick'):
        r.quick.DICE = int(dice)
    first = next(c for c in reversed(pixels.Shot.__mro__) if '__init__' in c.__dict__ and c is not object)
    plain = first.__init__

    def init(self, *a, **k):
        plain(self, *a, **k)
        self.rng = np.random.default_rng(int(dice))
    first.__init__ = init
if hasattr(r, 'quick'):
    print(f'{len(r.names)} functions are quick ones; changed: {r.quick.CHANGED}', flush=True)
r.trust.main(words)
