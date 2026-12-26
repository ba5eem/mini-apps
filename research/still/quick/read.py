#!/usr/bin/env python3
"""../anylens/read.py, quicker and with less memory.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

The same words, the same steps and, but for the last digits of the sums, the same numbers.  The slow functions are in C here (quick.py, *.c), and put in the place of the old ones by their names.
Without a compiler the old ones run, and it takes longer than before (check/clock.txt).

BASE=../stronger/read.py in the environment puts them under another reader that stands on the same files.  THREADS=4 shares the work out.
KEEP=folder keeps the compiled files, which take 5 seconds to make."""
import importlib.util, os, sys, time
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


reader = load('slow_reader', *(os.environ['BASE'].split('/') if 'BASE' in os.environ else ('..', 'anylens', 'read.py')))
if hasattr(reader, 'join'):                                              # ../joint/read.py puts its parts together only when it is asked to
    reader = reader.join()[0]
quick = load('quick', 'quick.py')
trust = getattr(reader, 'trust', reader)
names = quick.put_in()
read_photos = trust.read_photos

if __name__ == '__main__':
    print(f'{len(names)} functions are quick ones' if names else 'no compiler here: the old functions, as slow as before', flush=True)
    if quick.CHANGED:
        print('changed since the quick ones were made, so left as they are:', ', '.join(quick.CHANGED), flush=True)
    try:
        trust.main(sys.argv[1:])
    except Exception as e:                                            # a file that is no picture, as a rule: what ../anylens/read.py says too
        import traceback
        traceback.print_exc()
        sys.exit(f'not read: {type(e).__name__}, {e}')
