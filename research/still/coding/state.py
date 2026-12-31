"""As ../tries/state.py, for any layout of this folder: photographs one (pretend) and keeps the reader as it is before the rounds.

    S=folder python3 state.py NAME LEVELS EVERY EXT SEED [pretend.py options]      LEVELS: 4,8,8  EVERY: one known cell in so many

What the rate is does not matter here: replay.py and plainrounds.py lay any code over the photo afterwards.
"""
import os, pickle, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cellcode, read, shoot                                    # noqa: E402
name, M, every, ext, seed, options = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6:]
rung = 'try ' + name
cellcode.RUNGS = {rung: dict(M=M, every=every, rate=0.6)}
path = f'{os.environ["S"]}/st{os.getpid()}.{ext}'
shoot.shoot(rung, path, seed, options)
rd = read.Reader(path)
f = rd.look()
os.remove(path)
os.remove(path[:-len(ext)] + 'json')
rd.v = rd.X = None
rd.coded = rd.lay.coded(shoot.data_for(rung, seed))
rd.lay._code = None
pickle.dump(rd, open(f'{os.environ["S"]}/R_{name}.pkl', 'wb'))
print(name, M, every, f['errs'], flush=True)
