#!/usr/bin/env python3
"""The one reader with both new things: the stronger code z100 (../stronger/) and the better learnt weights (../weights/).  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else, and finds out itself which size it looks at.  Nothing new is worked out here.  The two were made side by side, and this file puts them together:

  ../stronger/read.py     knows the size z100, has the faster decoder, and more patient rounds between the reader and the code.  Those rounds are for z100 alone
  ../weights/finer.py     learns better how the photo makes a cell.  That goes for every size, so p100 too is read better than by ../trust/read.py

They change different steps, but one must be loaded before the other: finer.py builds on the steps that it finds.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
os.environ.setdefault('LIMIT', '4')                                    # ../trust/other/read.py reads it.  It is what ../weights/read.py takes
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..'))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def join(trust=None):
    """trust: a reader that is loaded already, for example the one for raw photos (raw-read.py); None: ../trust/other/read.py."""
    if trust is None:
        stronger = load('stronger_read', 'stronger', 'read.py')
    else:                                                              # the same file, but it takes the reader that is there in place of loading its own
        at = os.path.join(STILL, 'stronger', 'read.py')
        text, own = open(at).read(), "trust = load('other_reader', '..', 'trust', 'other', 'read.py').trust"
        assert text.count(own) == 1
        stronger = sys.modules['stronger_read'] = type(sys)('stronger_read')
        stronger.__dict__.update(__file__=at, trust=trust)
        exec(compile(text.replace(own, ''), at, 'exec'), stronger.__dict__)
    plain = sys.modules['rounds'].plain
    finer = load('finer', 'weights', 'finer.py')
    pixels, rounds = sys.modules['pixels'], sys.modules['rounds']
    # each change sits where it should
    assert pixels.Shot is finer.Shot and pixels.Joint is finer.Joint and rounds.plain is plain and stronger.base.Correct is stronger.which and stronger.x100.NAME in stronger.one.FIRST
    return stronger, finer


if __name__ == '__main__':
    stronger, _ = join()
    stronger.trust.main(sys.argv[1:])
