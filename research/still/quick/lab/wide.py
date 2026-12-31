"""python3 wide.py photo [flags for the compiler ...]: the quick reader with its C made for another processor, for instance -march=x86-64-v3, whose numbers are 256 bits wide and not 512.
Says the seconds of the processor in C and in all."""
import importlib.util, sys, time, os
STILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
photo, *more = sys.argv[1:]; sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('quick_reader', STILL + '/quick/read.py')
r = importlib.util.module_from_spec(spec); sys.modules['quick_reader'] = r; spec.loader.exec_module(r)
q = r.quick
rss = int(open('/proc/self/status').read().split('VmRSS:')[1].split()[0]) // 1024
if more: os.environ.pop('KEEP', None); q.LIB = q.compiled(more=more)
real = q.LIB; clock = {}
class Timed:
    def __getattr__(self, n):
        f = getattr(real, n)
        def g(*a):
            t = time.process_time(); x = f(*a); c = clock.setdefault(n, [0, 0.]); c[0] += 1; c[1] += time.process_time() - t; return x
        return g
q.LIB = Timed()
t = time.process_time(); w = time.perf_counter()
data, facts = r.trust.read_photos([photo], log=lambda s: None)
al = time.process_time() - t; c = sum(v[1] for v in clock.values())
print(' '.join(more) or 'native', 'read' if data else 'not', 'rounds', facts.get('rounds'), f'all {al:.1f} s, C {c:.1f}, rest {al - c:.1f}, clock {time.perf_counter() - w:.1f}, load {os.getloadavg()[0]:.1f}, {rss} MB after loading;', ' '.join(f'{n} {v[1]:.2f}' for n, v in sorted(clock.items(), key=lambda x: -x[1][1])[:9]), flush=True)
