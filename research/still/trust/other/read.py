#!/usr/bin/env python3
"""The reader of ../ (trust by place), unchanged, for the trials of ../../desk/ and ../../zoom/.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]

It says besides how much its first look carries, in the words of ../../desk/read.py, so that the lines can be laid beside theirs.
LIMIT=4 in the environment moves the limit under which an ordinary photo is judged the old way from 5.2 camera pixels to a cell to 4 (../check/results.txt, part 12).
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


trust = load('trust_reader', '..', 'read.py')
with open(os.path.join(HERE, '..', '..', 'desk', 'read.py')) as f:                      # its carries() alone: loading the whole file would load a second reader
    _text = f.read()
_from, _to = _text.index('def carries'), _text.index('class Reader')
names = dict(base=trust.base, np=trust.np)
exec(compile(_text[_from:_to], 'desk/read.py, carries', 'exec'), names)
LIMIT = float(os.environ.get('LIMIT', 0))
if LIMIT:
    SIDE = trust.judge.SIDE                                           # with four parts every pixel stands for itself, so counting them says how many there are to a cell
    trust.judge.far = lambda shot: not shot.raw and len(shot.parts) > 1 and sum(len(p['home']) for p in shot.parts) ** .5 / (SIDE + 2) < LIMIT


class Reader(trust.Reader):
    def look(self, rungs=None):
        facts = super().look(rungs)
        if 'why' not in facts:
            whole, each = names['carries'](self.lay, self.Y)
            self.say(f'first look: the known cells carry {whole:.4f} of their bits; red, green, blue {each}')
        return facts


trust.base.Reader = Reader
if __name__ == '__main__':
    trust.main(sys.argv[1:])
