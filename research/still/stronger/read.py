#!/usr/bin/env python3
"""The one reader, ../trust/read.py, for z100 pictures too.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else, and works out from the known cells which size it looks at.  Pictures of the older sizes are read as before, by the same steps: for
them nothing changes.  For z100 (and x100 and y100, which came before it)

  the code       is the one of lightcode.py, and its messages are passed by decoder.py;
  the rounds     between the reader and the code are those of ../final/rounds.py, but for two things.  This code gains slowly and then all at once, so it is given 80 rounds in
                 place of 60, and they stop when five brought less than 0.003, not three less than 0.005.  And the reader learns from all the pixels anew when the code tells 0.05
                 more than it did last time, not every third round: learning again from the same made a hard photo worse, not better.

LIMIT=4 in the environment: as in ../trust/other/read.py.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


trust = load('other_reader', '..', 'trust', 'other', 'read.py').trust
import numpy as np                                                       # noqa: E402
import cellcode                                                          # noqa: E402  (../final/)
x100, decoder = load('x100', 'x100.py'), load('decoder', 'decoder.py')
x100.add(vars(cellcode))
base, one = trust.base, sys.modules['one_reader']
one.FIRST = tuple(x100.SIZES) + tuple(one.FIRST)
decoder.Slow = Correct = base.Correct
PASSES = 2                                                               # so many passes for each one asked for
MOST, WAIT, LEAST = 80, 5, .003
NEWS = .05


class Patient(decoder.Fast):
    def run(self, llr, passes):
        return super().run(llr, PASSES * passes)


def which(code):
    """The decoder that goes with a code."""
    return Patient(code) if hasattr(code, 'table') and decoder.LIB is not None else Correct(code)


base.Correct = which


def plain(lay, shots, x, v, p, say, whole, readers, T, spy=None):
    """../final/rounds.py's plain(), with more patience.  -> the bytes or None, how often the code went over its sums, rounds"""
    jt, bt, cells = rounds.begin(lay, shots, x, v, p, say, readers, T, spy)
    dec, was, looked = base.Correct(lay.code), [], 0.
    for r in range(1, MOST + 1):
        bits, good, add = dec.run(bt.to_code(cells), 25)
        data = whole(bits, good)
        was.append(float(np.mean(rounds.carried(add))))
        say(f'round {r}: the code tells {was[-1]:.3f}')
        if data is not None or r > WAIT + 3 and max(was[-WAIT:]) < max(was[:-WAIT]) + LEAST:
            break
        jt.give(bt.from_code(add))
        jt.pass_on()
        if was[-1] > looked + NEWS:
            looked = was[-1]
            jt.together()
            jt.look(1.0)
        jt.judge()
        jt.tune()
        cells = jt.out()
        say(f'carried: {bt.score(cells, jt.held):.4f} (rate {lay.rate}) in round {r}; {jt.say()}' + (f' | {spy(cells)}' if spy else ''))
    return data, dec.passes, r


import rounds                                                            # noqa: E402  (../final/)
older = rounds.plain
rounds.plain = lambda lay, *a, **k: (plain if lay.name in x100.SIZES else older)(lay, *a, **k)
if __name__ == '__main__':
    trust.main(sys.argv[1:])
