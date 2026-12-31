#!/usr/bin/env python3
"""../../read.py with one change: it goes on bending its map of the picture (surfaces of order 7 and 8 after 6) as long as that helps.

    python3 read.py photo [photo ...] [out.bin]

../../read.py stops at order 6.  When the phone has not straightened a close-up quite evenly, what is left over still falls at that point (../harsh.txt, wave=12).
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
spec = importlib.util.spec_from_file_location('near_read', os.path.join(HERE, '..', '..', 'read.py'))
near = importlib.util.module_from_spec(spec)
spec.loader.exec_module(near)


class Reader(near.Reader):
    def settle(self, lay, T, sure, order, rounds, lam=1e-3):
        moved = super().settle(lay, T, sure, order, rounds, lam)
        if order == 6 and self.pl.order == 6:
            for more in (7, 8):
                moved = super().settle(lay, T, sure, more, rounds, lam)
        return moved


near.base.Reader = Reader
read_several = near.base.read_several
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and sys.argv[-1].endswith('.bin') else None
    data, facts = Reader(sys.argv[1], log=print).read() if len(sys.argv) == 2 else read_several(sys.argv[1:], log=print)
    print(facts)
    if data is None:
        sys.exit('not read')
    if out:
        open(out, 'wb').write(data)
