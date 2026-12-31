"""How many sums and how much memory traffic the quick functions take to read a photo, function by function.  Computed from what each call is given; the seconds are measured on the way.

    python3 sums.py photo [photo ...]

A sum here is one multiplication and one addition of 32-bit numbers, done whether it is needed or not (sixteen at a time, with empty places among them).  Logarithms and the like count as the
sums they are made of.  Traffic: what cannot lie in the nearest two caches (2 MB) from one use to the next, so every use reads it afresh; for a phone, whose caches are other ones, a rough guide."""
import importlib.util, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
photos, sys.argv = sys.argv[1:], ['read.py']
spec = importlib.util.spec_from_file_location('quick_reader', os.path.join(HERE, 'read.py'))
r = importlib.util.module_from_spec(spec)
sys.modules['quick_reader'] = r
spec.loader.exec_module(r)
q, real, F = r.quick, r.quick.LIB, 13
v = lambda x: getattr(x, 'value', x)
pad = lambda n: (n + 15) // 16 * 16
CELL, BIG = 41 * 9 * 400, 1e6


def around(a, out):
    n, K = v(a[5]), v(a[8])
    looks = n * 3 * K * K * (3 if a[12] is not None else 1)
    return looks * 6, n * 3 * 36 * 2 * 1.5                             # six cells' width of photo or so to a row of cells: about 36 pixels to a cell, and what else is in their lines


def see(a, out):
    return v(a[5]) * v(a[8]) * 3 * 6, v(a[5]) * v(a[8]) * 3 * 8


def gram(a, out):
    n, m, t = v(a[0]), v(a[1]), v(a[2])
    return n * (m * m / 2 + m * t), n * m * 4 * 2


def weigh(c):
    if not c.seat:
        return c.C * (F + 5) * 4 * 16
    return c.C * (F + c.V) * 3 * 4 * 16


def add_up(a, out):
    c, screen = a[0]._obj, a[2]
    n = c.n
    each = weigh(c) + (c.C * 5 * 15 * 16 * 3 if a[14] is not None or a[13] is not None else 0)
    if screen is not None:
        each += c.C * c.V * 3 * 16 * (2 + screen._obj.L ** 2)
    cells = min(n, 140625)
    return n * each + cells * 25 * 41 * 9 * 2, n * (4 + 8 + 4 * c.C * 2) + cells * 3 * 123 * (4 * 3 + 2 * 2)


def lesson(a, out):
    c, n, blocks, bins = a[0]._obj, v(a[1]), v(a[8]), v(a[9])
    line = c.V * 3
    m, nd, wide = c.V * line, F * line, pad(c.V * line + c.C + 1)
    keys = min(blocks ** 2 * bins ** 2, n)
    return n * 4 / 3 * m * wide / 2 + keys * (c.V * 4 * line * wide + nd * c.V * 4 * pad(line)) + keys / bins * (F * c.V * 4 * 3 * line * 16 + 507 * c.V * 4 * 3 * 16), n * 4 / 3 * m * 4


def guess(a, out):
    c = a[0]._obj
    return v(a[1]) * (weigh(c) + c.C * c.V * pad(c.V * 3) * 2), v(a[1]) * c.V * 64 * 2


def middles(a, steps):
    free = r.quick.np.ctypeslib.as_array(q.ctypes.cast(a[3], q.ctypes.POINTER(q.ctypes.c_ubyte)), (385, 385))
    rows = min(385, int(free.any(1).sum()) + 8)
    return (steps + 2) * rows * CELL * 2 * 1.1, (steps + 2) * rows * CELL * 2


def nearby(a, out):
    n, J = v(a[1]), 3 * (2 * v(a[3]) + 1) ** 2
    return n * (J ** 3 / 6 + J * J / 2), n * min(J * J / 2, 9 * 45) * 2 * 2


def passes(a, k):
    edges = q.np.ctypeslib.as_array(q.ctypes.cast(a[2], q.ctypes.POINTER(q.c_int)), (v(a[1]) + 1,))[-1]
    return (k + 1) * int(edges) * 60, (k + 1) * int(edges) * (12 + 2 * 64)


def likely(a, out):
    return v(a[0]) * v(a[1]) * 60, v(a[0]) * v(a[1]) * 4 * 2


KNOWN = dict(around=around, see=see, gram=gram, add_up=add_up, lesson=lesson, guess=guess, middles=middles, nearby=nearby, passes=passes, likely=likely,
             alike=lambda a, o: (v(a[1]) * 75 ** 3, v(a[1]) * 5e3))
total = {}


class Counted:
    def __getattr__(self, name):
        f = getattr(real, name)

        def g(*a):
            t = time.perf_counter()
            out = f(*a)
            e = total.setdefault(name, [0, 0., 0., 0.])
            e[0] += 1
            e[1] += time.perf_counter() - t
            if name in KNOWN:
                s, b = KNOWN[name](a, out)
                e[2] += s
                e[3] += b
            return out
        return g


q.LIB, start = Counted(), time.perf_counter()
data, facts = r.read_photos(photos, log=lambda s: None)
all_ = time.perf_counter() - start
print('read' if data else 'not read', f'{all_:.1f} s, of them in C {sum(e[1] for e in total.values()):.1f} s, load {os.getloadavg()[0]:.1f}')
print('| step | calls | seconds here | thousand millions of sums | of them a second | GB from far memory | GB a second |\n|---|---|---|---|---|---|---|')
for name, (n, t, s, b) in sorted(total.items(), key=lambda x: -x[1][1]):
    if t > .1:
        print(f'| {name} | {n} | {t:.2f} | {s / 1e9:.1f} | {s / t / 1e9:.0f} | {b / 1e9:.1f} | {b / t / 1e9:.0f} |' if s else f'| {name} | {n} | {t:.2f} | | | | |')
known = [e for k, e in total.items() if k in KNOWN]
print(f'| those with numbers | | {sum(e[1] for e in known):.2f} | {sum(e[2] for e in known) / 1e9:.0f} | | {sum(e[3] for e in known) / 1e9:.0f} | |')
