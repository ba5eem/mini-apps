#!/usr/bin/env python3
"""The reader of ../reader/, unchanged, which also says how much its first look at a photo carries.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]

"first look: the known cells carry 0.80 of their bits": the share of the known cells' bits that the first guesses carry, before any slow round.  That is what ../nearer/ and ../worst/ call "carried", but
taken before the single pixels are looked at.  The code of p100 needs 0.668, that of k100 0.751.  The more there is above that, the more is to spare.  It is worked out from
the known cells alone, and nothing in the reading is changed by it.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                        # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
spec = importlib.util.spec_from_file_location('one_reader', os.path.join(HERE, '..', 'reader', 'read.py'))
one = importlib.util.module_from_spec(spec)
spec.loader.exec_module(one)
base = one.base


def carries(lay, Y):
    """The share of the bits of each colour that the answers Y carry, at the known cells.  The same sums as Bits.score in ../final/rounds.py."""
    out = []
    for c, b in enumerate(lay.b):
        sym = lay.known_sym[:, :, c][lay.known]
        r = base.Guess(lay, c, Y[:, :, c][lay.known], sym, Y[:, :, c][lay.data]).chance(Y[:, :, c][lay.known])
        G, l = base.gray(b)[0], []
        for q in range(b):
            is1 = (G >> (b - 1 - q)) & 1 == 1
            l.append((np.log(r[:, ~is1].sum(1) + 1e-30) - np.log(r[:, is1].sum(1) + 1e-30)) * np.where(is1[sym], -1, 1))
        out.append((b, 1 - np.mean(np.logaddexp(0, -np.clip(l, -base.CLIP, base.CLIP))) / np.log(2)))
    return float(sum(b * x for b, x in out) / sum(b for b, _ in out)), [round(float(x), 3) for _, x in out]


class Reader(one.Reader):
    def look(self, rungs=None):
        facts = super().look(rungs)
        if 'why' not in facts:
            whole, each = carries(self.lay, self.Y)
            self.say(f'first look: the known cells carry {whole:.4f} of their bits; red, green, blue {each}')
        return facts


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
