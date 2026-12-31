#!/usr/bin/env python3
"""The reader of ../trust/, unchanged, which also says how much its first look carries.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]

"first look: the known cells carry 0.80 of their bits" is what ../desk/read.py says, worked out the same way: from the known cells alone, before any slow round.
p100 needs 0.668, k100 0.751.  Nothing in the reading is changed by it.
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


trust = load('trust_reader', '..', 'trust', 'read.py')
with open(os.path.join(HERE, '..', 'desk', 'read.py')) as f:                             # its carries() alone: loading the whole file would load a second reader
    _text = f.read()
names = dict(base=trust.base, np=trust.np)
exec(compile(_text[_text.index('def carries'):_text.index('class Reader')], 'desk/read.py, carries', 'exec'), names)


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
