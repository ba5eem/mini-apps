#!/usr/bin/env python3
"""A separate check of ../read.py: one pretend close-up with a bend its maker did not try, read by ../../nearer/read.py and ../read.py.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED SCREEN [name=value ...]

100,128 bytes (p100), one HEIC, held as in ../../nearer/count40.jobs, by the pretend camera of ../../nearer/verify/harsh.py with one line more.
The bends, all in camera pixels, none of them a lens's.  The code reaches about 1100 pixels to each side of the photo's middle:
  one=12      only the right half is bent: pushed across by up to so much half way out, and nothing at the middle or at the side
  ripple=6    two whole waves, in and out, from the middle of the code to its corner
  kink=12     a slanted seam near the middle.  Beyond it the photo is stretched, by so much at the side.  The seam itself is not torn
  tear=3      the same seam, and all beyond it is moved across by so much as well: a jump
  slip=5      rows read later have slid across by twice so much, and down by half of that, most of it within 300 rows below the middle
Other names go to the camera.  readers=crooked tries only that one.  LIMIT: seconds for each read.

Each reader is a process of its own.  It is given a folder with the photo in it and nothing else.  Afterwards the places it looked at are compared
with the true ones, in green, at 25 x 25 places, a constant shift left out ("map").  No reader sees that.
"""
import io, json, os, re, subprocess, sys, tempfile, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')
HELD = ['hold=10', 'm=5.9', 'nits=400', 'time=.025', 'speed=5', 'vary=1']
OWN = ('one', 'ripple', 'kink', 'tear', 'slip')


def bent(x, y, one=0, ripple=0, kink=0, tear=0, slip=0):
    r = np.hypot(x, y) + 1e-6
    s = x * np.cos(.35) + y * np.sin(.35) - 120                             # how far beyond the seam
    row = np.tanh((y - 250) / 150)
    wave = ripple * np.sin(4 * np.pi * r / 1564) / r
    gx = one * np.sin(np.pi * np.clip(x, 0, 1100) / 1100) ** 2 + wave * x + kink * np.clip(s, 0, None) / 1100 + tear * (s > 0) + slip * row
    gy = wave * y - kink / 2 * np.clip(s, 0, None) / 1100 + slip / 4 * row
    return gx, gy


def photo(seed, screen, more, to, truth, places):
    sys.path.insert(0, os.path.join(STILL, 'nearer', 'verify'))
    import harsh
    own = {k: float(v) for k, v in (e.split('=') for e in more) if k in OWN}
    line, mark = 'd = np.stack([x * k, y * k, np.full(x.shape, f)], -1)', '    # The screen as seen through each of a ladder'

    def opened(path, *a, **k):
        t = open(path, *a, **k).read()
        assert t.count(line) == t.count(mark) == 1
        t = t.replace(line, 'g_ = BENT(x, y); d = np.stack([x * k + g_[0], y * k + g_[1], np.full(x.shape, f)], -1)')
        return io.StringIO(t.replace(mark, '    PLACES(U, V)\n' + mark))
    harsh.open = opened
    D = harsh.load(seed)
    D['BENT'] = lambda x, y: bent(x, y, **own)
    D['PLACES'] = lambda U, V: np.savez(places, U=U[0::8, 1::8], V=V[0::8, 1::8])     # which place on the picture these green camera pixels see
    sys.argv = ['close.py', 'p100', to, truth, screen, 'wide_careful'] + HELD + [e for e in more if e.split('=')[0] not in OWN]
    D['main']()


def watch(where, photo, out, kept):
    """In the reader's process: what ../../nearer/say.py does, and the places the reader looks at are written down after each step."""
    sys.path.insert(0, os.path.join(STILL, 'nearer'))
    sys.path.insert(0, where)
    if os.path.basename(where) == 'nearer':
        sys.path.insert(1, os.path.join(STILL, 'focus'))
    import read, talk
    R, steps = read.Reader, []
    old, nxt = R.settle, talk.Talk.next
    q = (np.arange(25) + .5) * 15
    v, u = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))

    def settle(self, lay, T, sure, order, *a, **k):
        if order == 2:
            steps.append(('sides', np.stack(self.pl(u, v, 1))))
        r = old(self, lay, T, sure, order, *a, **k)
        steps.append((f'order {order}', np.stack(self.pl(u, v, 1))))
        np.savez(kept, names=[s[0] for s in steps], at=np.stack([s[1] for s in steps]))
        return r

    def again(self, *a, **k):
        r = nxt(self, *a, **k)
        print(f'carried: {self.score(r):.4f}', flush=True)
        return r
    R.settle, talk.Talk.next = settle, again
    data, facts = R(photo, log=lambda s: print(s, flush=True)).read()
    print(facts)
    if data is not None:
        open(out, 'wb').write(data)


def slips(kept, places):
    """-> after each step: how far the places are off, in cells (root mean square, worst), a constant shift left out."""
    from scipy import ndimage as ndi
    k, t = np.load(kept), np.load(places)
    q = (np.arange(25) + .5) * 15
    v, u = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
    res = {}
    for name, (x, y) in zip(k['names'], k['at']):
        d = np.stack([ndi.map_coordinates(t[n], [y / 8, (x - 1) / 8], order=3, mode='nearest') - w for n, w in (('U', u), ('V', v))])
        d -= np.median(d, 1, keepdims=True)
        off = np.hypot(*d)
        res[str(name)] = [round(float(np.sqrt((off ** 2).mean())), 3), round(float(off.max()), 2)]
    return res


def read(reader, d, env):
    t, trouble, out, kept = time.time(), '', f'{d}/{reader}.out', f'{d}/{reader}.npz'
    with open(out + '.said', 'w') as f:
        try:
            subprocess.run([sys.executable, '-u', os.path.abspath(__file__), 'watch', os.path.abspath(os.path.join(STILL, reader)), f'{d}/given/p.heic', out, kept], stdout=f, stderr=f, env=env,
                           timeout=float(os.environ.get('LIMIT', 480)))
        except subprocess.TimeoutExpired:
            trouble = 'stopped for time'
    said = open(out + '.said').read()
    if os.environ.get('KEEP'):
        open(os.path.join(os.environ['KEEP'], os.path.basename(d) + '.' + reader + '.said'), 'w').write(said)
    same = os.path.exists(out) and open(out, 'rb').read() == open(f'{d}/truth', 'rb').read()
    carried = [float(x) for x in re.findall(r'(?:carried:|known cells carry|judged together:) ([\d.]+)', said)]
    return dict(reader=reader, read='yes' if same else 'WRONG' if os.path.exists(out) else 'no', carried=[carried[0], max(carried)] if carried else None, rounds=len(re.findall(r'round \d+:', said)),
                wrong=[json.loads(w) for w in re.findall(r'(?:first guesses|again): known cells wrong (\[.*?\])', said)], map=slips(kept, f'{d}/places.npz') if os.path.exists(kept) else None,
                seconds=round(time.time() - t), trouble=trouble or ('' if same or carried else said[-200:]))


if __name__ == '__main__':
    if sys.argv[1] == 'photo':
        photo(int(sys.argv[2]), sys.argv[3], sys.argv[7:], *sys.argv[4:7])
        sys.exit()
    if sys.argv[1] == 'watch':
        watch(*sys.argv[2:])
        sys.exit()
    results, seed, screen, more = *sys.argv[1:4], sys.argv[4:]
    readers = next((e[8:].split(',') for e in more if e.startswith('readers=')), ['crooked', 'nearer'])
    more = [e for e in more if not e.startswith('readers=')]
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        os.mkdir(f'{d}/given')
        r = subprocess.run([sys.executable, os.path.abspath(__file__), 'photo', seed, screen, f'{d}/given/p.heic', f'{d}/truth', f'{d}/places.npz'] + more, capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(r.stderr[-1500:])
        made = next((l.strip() for l in r.stdout.splitlines() if 'simulation' in l), '')
        for reader in readers:
            line = dict(seed=int(seed), screen=screen, changed=more, **read(reader, d, env), made=made)
            open(results, 'a').write(json.dumps(line) + '\n')
            print(json.dumps(line), flush=True)
