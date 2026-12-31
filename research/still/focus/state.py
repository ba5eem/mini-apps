"""Takes a pretend photo, reads it with ../read.py as far as the last fit, and keeps the reader, so that what comes after
can be tried quickly and always on the same photo.  Simulated photos only.

    S=folder python3 state.py NAME RUNG EXT SEED [EFFECT=NUMBER ...] [-- pretend.py's own options]

The effects are those of ../check/harsh.py.  The bytes come from the seed, so that the truth can be worked out again.
"""
import os, pickle, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '..'), os.path.join(H, '..', 'check'), os.path.join(H, '..', '..', 'chart')]


def photo(rung, path, seed, rest):
    """One pretend photo with the effects of harsh.py, of bytes that follow from the seed."""
    import cellcode, harsh, pretend, shoot
    cut = rest.index('--') if '--' in rest else len(rest)
    fx, opts = {k: float(v) for k, v in (e.split('=') for e in rest[:cut])}, rest[cut + 1:]
    a = pretend.arguments().parse_args([path, '--seed', str(seed)] + opts)
    if fx:
        pretend.screen, pretend.ndi, pretend.write_processed = harsh.make_screen(fx), harsh.Lens(fx, a), harsh.write_processed(fx)
    code = cellcode.make(rung, shoot.data_for(rung, seed))
    pretend.pretend(a, rgb=shoot.desk(code) if 'desk' in fx else code)


if __name__ == '__main__':
    import read, shoot
    name, rung, ext, seed, rest = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5:]
    path = f'{os.environ["S"]}/P_{name}.{ext}'
    photo(rung, path, seed, rest)
    rd = read.Reader(path)
    f = rd.look()
    rd.X, rd.v = None, None
    rd.coded = rd.lay.coded(shoot.data_for(rung, seed))
    rd.lay._code = None
    pickle.dump(rd, open(f'{os.environ["S"]}/R_{name}.pkl', 'wb'))
    print(name, rung, seed, ' '.join(rest), '|', {k: v for k, v in f.items()}, flush=True)
