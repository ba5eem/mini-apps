"""Are the two holes of check/bounds.txt closed?  A true reading of one photo, but with one number of a place spoilt just before each of the two C functions that ended Python by signal 11.
Does the quick reader now hand that step to the old function, and does it end with an answer?  SIMULATED photo; how it ends is MEASURED.

    python3 mended.py WAY photo out.bin        WAY: none, spots8 (a place in bend() is no number), pixels_of (the coarse map of the places holds one)
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('the_reader', os.path.join(HERE, '..', 'read.py'))
r = importlib.util.module_from_spec(spec); sys.modules['the_reader'] = r; spec.loader.exec_module(r)
import numpy as np, pixels                                             # noqa: E402
quick, base, way, hits = r.quick, sys.modules['read'], sys.argv.pop(1), [0]
if way == 'pixels_of':
    plain = quick.coarse_back
    def coarse_back(*a):
        out = [np.array(x, float) for x in plain(*a)]
        hits[0] += 1
        out[0].flat[out[0].size // 2 + 7] = np.nan
        return out
    quick.coarse_back = coarse_back
if way == 'spots8':
    bend = base.Reader.bend
    def spoilt(self, *a):
        pl = self.pl
        class Bad:
            def __call__(_, u, v, p, *more):
                x, y = pl(u, v, p, *more)
                if np.ndim(x) == 1 and len(x) == 40000:
                    x = np.array(x, float); x[11] = np.nan; hits[0] += 1
                return x, y

            def __getattr__(_, name):
                return getattr(pl, name)
        self.pl = Bad()
        try:
            return bend(self, *a)
        finally:
            self.pl = pl
    base.Reader.bend = spoilt
try:
    r.trust.main(sys.argv[1:])
finally:
    print(f'{way}: spoilt {hits[0]} times', flush=True)
