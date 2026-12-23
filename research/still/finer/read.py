#!/usr/bin/env python3
"""The reader of ../focus/read.py with front.py (a copy of ../nearer/front.py) before it, for codes with cells smaller than a page pixel.

    python3 read.py photo [photo ...] [out.bin]

It knows the sizes of cellcode.py here.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
FOCUS = os.path.join(HERE, '..', 'focus')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module                                         # talk.py and field.py ask for them by these names
    spec.loader.exec_module(module)
    return module


sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
load('cellcode', os.path.join(HERE, 'cellcode.py'))
sys.path.insert(0, FOCUS)
base = load('read', os.path.join(FOCUS, 'read.py'))
front = load('front', os.path.join(HERE, 'front.py'))
Reader, SIDE = front.put_into(base), base.SIDE
read_several = base.read_several

if SIDE != 375:                                                        # the frame is looked for in page pixels, as ever; everything after it is in cells
    def finder(img, plain=front.find_frames, k=375 / SIDE):
        front.SIDE = 375
        found = list(plain(img))
        front.SIDE = SIDE
        for pl, m, fit in found:
            pl.Hinv = pl.Hinv @ base.np.diag([k, k, 1])
        return [(pl, m * k, fit / k) for pl, m, fit in found]
    base.find_frames, front.SIDE = finder, SIDE


class Early(Exception):
    """The bytes are there already."""


class Eager(base.Reader):
    """Asks the error-correcting code after every look, and stops as soon as the SHA-256 matches."""

    def judge(self, lay, Y):
        import hashlib
        found = super().judge(lay, Y)
        self.looks = getattr(self, 'looks', 0) + 1
        bits, good, _ = base.Correct(lay.code).run(found[0], 30)
        raw = base.np.packbits(bits).tobytes()
        if hashlib.sha256(raw[32:]).digest() == raw[:32]:
            self.say(f'the error-correcting code holds after look {self.looks}')
            raise Early(raw[32:])
        return found

    def bend(self, lay, T, sure):
        """With each colour only off or on, a curve learnt from the first guesses ran away (results/tryout.txt), and is not missed."""
        if max(lay.M) > 2:
            super().bend(lay, T, sure)

    def finish(self, lay, T, llr, rounds, photos=None):
        """Step 7, by quilt.py."""
        import hashlib
        quilt = sys.modules['quilt']
        q, dec, best = quilt.Quilt(photos or [self], lay, T, self.say), base.Correct(lay.code), []

        def ask():
            bits, good, add = dec.run(q.to_code(), 25)
            raw = base.np.packbits(bits).tobytes()
            right = hashlib.sha256(raw[32:]).digest() == raw[:32]
            unsure = float(base.np.mean(base.np.abs(q.to_code() + add) < 3))
            self.say(f'{100 * unsure:.1f}% of the bits are still unsure' if not right else 'SHA-256 matches')
            return (raw[32:] if right else None), add, unsure
        self.say(f'patch by patch, first: the known cells carry {q.score():.3f} of their bits')
        data, r = ask()[0], 0
        while data is None and r < rounds:
            r += 1
            q.round()
            if r > 1:                                                  # after the first the patches talk among themselves once more
                data, add, unsure = ask()
                best.append(unsure)
                if data is not None or (len(best) > 6 and min(best[-3:]) > 0.995 * min(best[:-3])):
                    break
                q.give(add)
            q.pass_on()
        return data, dec.passes, r

    def read(self, rungs=None, rounds=14):
        try:
            return super().read(rungs, rounds)
        except Early as e:
            return e.args[0], dict(rung=self.lay.name, looks=self.looks)


Reader = base.Reader = Eager
load('quilt', os.path.join(HERE, 'quilt.py'))
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = Reader(sys.argv[1], log=print).read() if len(sys.argv) == 2 else read_several(sys.argv[1:], log=print)
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
