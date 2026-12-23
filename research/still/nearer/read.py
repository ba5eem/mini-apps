#!/usr/bin/env python3
"""The reader of ../focus/read.py with front.py put in front of it, for photos taken from very near.

    python3 read.py photo [photo ...] [out.bin]

It knows the sizes of cellcode.py here (those of ../joined/cellcode.py), the chained ones too.
"""
import hashlib, importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                    # noqa: E402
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
sys.path[:0] = [os.path.join(HERE, '..', 'mac'), FOCUS] if os.environ.get('GLASS', '0') == '1' else [FOCUS]        # talk.py: with ../mac's way of judging, or without
base = load('read', os.path.join(FOCUS, 'read.py'))
front = load('front', os.path.join(HERE, 'front.py'))
SIDE = base.SIDE


class Enough(Exception):
    pass


class Reader(front.put_into(base)):
    def say(self, s):
        super().say(s)
        if s.startswith('once more, judging one by one'):                  # ../focus/read.py's last resort: it never helped from near
            raise Enough

    def finish(self, lay, T, llr, rounds, photos=None):
        if not lay.start:
            try:
                return super().finish(lay, T, llr, rounds, photos)
            except Enough:
                return None, 0, rounds
        # a chained code (../coding): its own rounds, started from ../focus/field.py's answers (../check3/joined)
        load('chaintalk_base', os.path.join(HERE, '..', 'coding', 'chaintalk.py'))
        tk = load('chaintalk', os.path.join(HERE, '..', 'check3', 'joined', 'chaintalk.py')).ChainTalk(photos or [self], lay, T, self.say)
        bits, good, r = tk.rounds(lay.code)
        raw = np.packbits(bits[:lay.code.k].astype(np.uint8)).tobytes()
        right = good and hashlib.sha256(raw[32:]).digest() == raw[:32]
        self.say(f'error-correcting code: {"holds" if good else "does not hold"}; SHA-256 {"matches" if right else "does not match"}')
        return (raw[32:] if right else None), int(tk.work), r


base.Reader = Reader
read_several = base.read_several
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = Reader(sys.argv[1], log=print).read() if len(sys.argv) == 2 else read_several(sys.argv[1:], log=print)
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
