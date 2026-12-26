#!/usr/bin/env python3
"""The one reader, ../trust/read.py, with better learnt weights.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else.  Everything goes as in ../trust/, but for the step on single pixels.  What is new is in finer.py, and README.md says what each part is worth:

  finer    how the photo makes a cell may change over the picture in finer ways than before, and is learnt from more pixels
  levels   the eight levels are taken to be where the known cells show them, not evenly spaced as they were sent
  lean     the guesses that the weights are learnt from are put right first, by what they have in common with the guesses round them
  places   where on the picture each pixel lies is put right by what is left over
  mix      taking the three colours of a pixel apart is left out, unless the known cells vote for it after the first looks
  best     if the last of the first looks made it worse, as the known cells tell, it is taken back
  limit    an ordinary photo is judged place by place from 4 camera pixels to a cell on; before, from 5.2 on

OFF="lean places levels" in the environment leaves some of them out (OFF=best the vote too), ON=mix does the colours' step always.
The error-correcting code is the old one and is not touched here.  README.md says how to join the two.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
os.environ.setdefault('LIMIT', '4')                                    # ../trust/other/read.py reads it
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


trust = load('trust_other', '..', 'trust', 'other', 'read.py').trust     # ../trust/read.py, and it says besides what the first look carries
finer = load('finer', 'finer.py')                                      # puts its own steps in the places of ../trust/'s
base, read_photos, main = trust.base, trust.read_photos, trust.main
Reader = base.Reader                                                   # ../reader/check/watch.py asks for it

if __name__ == '__main__':
    main(sys.argv[1:])
