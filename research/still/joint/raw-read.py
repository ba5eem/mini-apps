#!/usr/bin/env python3
"""The joint reader (read.py) for raw photos of the trials in ../raw/: that folder's last reader, read4.py, with the same two new things put in.  EXPERIMENT, tried on pretend photos only.

    python3 raw-read.py photo [photo ...] [out.bin]

../raw/read4.py is ../trust/read.py with mends for raw photos (wrong photosites, sums that are no numbers, small bright screens).  It is loaded first, unchanged, and read.py's join() does the rest.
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


four = load('raw_read4', '..', 'raw', 'read4.py')
stronger, finer = load('joint_reader', 'read.py').join(four.trust)
if __name__ == '__main__':
    four.trust.main(sys.argv[1:])
