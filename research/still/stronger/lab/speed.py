"""How long a pass takes and how many are needed, old decoder and new.  SIMULATED hints, every bit alike, 0.01 more than the code needs."""
import os, sys, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'final')]
import numpy as np
import decoder, designs, trials
import importlib.util
spec = importlib.util.spec_from_file_location('final_read', os.path.join(HERE, '..', '..', 'final', 'read.py'))
final = importlib.util.module_from_spec(spec); spec.loader.exec_module(final)
print('cores busy with other things (load):', os.getloadavg()[0])
for name, start in (('p100', .735), ('x100', .725)):
    code, _ = designs.get(name)
    e = trials.Even(0, code.n); e.ready(start); l = e.hints()
    for what, dec in (('old', final.Correct(code)), ('new', decoder.Fast(code))):
        t, n = time.perf_counter(), 0
        while n < 400:
            bits, good, _ = dec.run(l, 5); n += 5
            if good: break
        t = time.perf_counter() - t
        print(f'{name} from {start}: the {what} decoder {"came out" if good and not bits.any() else "did not"} after {dec.passes} passes, {t / dec.passes:.3f} s each, {t:.1f} s', flush=True)
