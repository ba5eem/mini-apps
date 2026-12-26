#!/usr/bin/env python3
"""One pretend close-up with a bend left in it, read by the reader before (../nearer/read.py) and the one here.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED SCREEN close [name=value ...]        the pretend camera of ../nearer/verify/harsh.py: wave=12 and so on
    python3 trial.py OUT.jsonl SEED SCREEN other [name=value ...]        the one of ../other-camera/camera.py: bend=2.5 (per cent), screen laptop or tablet

100,128 bytes (p100), one HEIC.  close is held as in ../nearer/count40.jobs, other is drawn as "careful" there.  The same SEED is the same bytes, hold, light and
noise, so two lines with one SEED differ only in what was put in.  More names for close: dent=6 pushes one spot of the photo in by so many camera
pixels (about 380 across), wobble=3 lets its rows swing by so many pixels, once in 900 rows.  readers=crooked tries only that one.
Each reader is a process of its own that is given the photo and nothing else.
"""
import io, json, os, re, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY, OTHER, NEAR = (os.path.join(HERE, '..', *p) for p in (('nearer', 'verify'), ('other-camera',), ('nearer',)))
HELD = ['hold=10', 'm=5.9', 'nits=400', 'time=.025', 'speed=5', 'vary=1']


def close(seed, screen, more, photo, truth):
    sys.path.insert(0, VERIFY)
    import harsh
    own = {k: next((float(e.split('=')[1]) for e in more if e.startswith(k + '=')), 0.0) for k in ('dent', 'wobble')}
    old = 'd = np.stack([x * k, y * k, np.full(x.shape, f)], -1)'
    new = (f"g_ = {own['dent']} * np.exp(-((x - 500) ** 2 + (y + 300) ** 2) / (2 * 160 ** 2)); w_ = {own['wobble']} * np.sin(2 * np.pi * y / 900); "
           'd = np.stack([x * k + g_ + w_, y * k + g_, np.full(x.shape, f)], -1)')

    def opened(path, *a, **k):                                              # harsh.py changes a few lines of close.py as it loads it; this changes one more
        text = open(path, *a, **k).read()
        assert text.count(old) == 1
        return io.StringIO(text.replace(old, new) if any(own.values()) else text)
    harsh.open = opened
    D = harsh.load(seed)
    sys.argv = ['close.py', 'p100', photo, truth, screen, 'wide_careful'] + HELD + [e for e in more if e.split('=')[0] not in own]
    D['main']()


def other(seed, screen, more, photo, truth):
    sys.path[:0] = [OTHER, NEAR]
    import numpy as np, camera, cellcode
    rng = np.random.default_rng(seed)
    while True:
        s = camera.draw(rng, 'careful')
        s['screen'] = screen
        for k, v in (e.split('=') for e in more):
            s[k] = type(s[k])(float(v))
        if camera.fits(s):
            break
    data = rng.bytes(cellcode.layout('p100').nbytes)
    out, facts = camera.shoot(cellcode.make('p100', data), s, rng)
    camera.save(out, photo, s['quality'])
    open(truth, 'wb').write(data)


def read(reader, photo, truth, out, env):
    t, trouble = time.time(), ''
    with open(out + '.said', 'w') as f:
        try:
            subprocess.run([sys.executable, '-u', os.path.join(NEAR, 'say.py'), os.path.join(HERE, '..', reader), photo, out], stdout=f, stderr=f, env=env, timeout=float(os.environ.get('LIMIT', 480)))
        except subprocess.TimeoutExpired:
            trouble = 'stopped for time'
    said = open(out + '.said').read()
    same = os.path.exists(out) and open(out, 'rb').read() == open(truth, 'rb').read()
    carried = [float(x) for x in re.findall(r'(?:carried:|known cells carry|judged together:) ([\d.]+)', said)]
    return dict(reader=reader, read='yes' if same else 'WRONG' if os.path.exists(out) else 'no', carried=[carried[0], max(carried)] if carried else None,
                rounds=len(re.findall(r'round \d+:', said)), wrong=re.findall(r'(?:first guesses|again): known cells wrong (\[.*?\])', said)[-1:],
                seconds=round(time.time() - t), trouble=trouble or ('' if same or carried else said[-200:]))


if __name__ == '__main__':
    if sys.argv[1] == 'photo':
        (close if sys.argv[4] == 'close' else other)(int(sys.argv[2]), sys.argv[3], sys.argv[7:], *sys.argv[5:7])
        sys.exit()
    results, seed, screen, camera, more = *sys.argv[1:5], sys.argv[5:]
    readers = next((e[8:].split(',') for e in more if e.startswith('readers=')), ['nearer', 'crooked'])
    more = [e for e in more if not e.startswith('readers=')]
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        r = subprocess.run([sys.executable, __file__, 'photo', seed, screen, camera, f'{d}/p.heic', f'{d}/truth'] + more, capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(r.stderr[-1500:])
        for reader in readers:
            line = dict(seed=int(seed), screen=screen, camera=camera, changed=more, **read(reader, f'{d}/p.heic', f'{d}/truth', f'{d}/{reader}.out', env))
            open(results, 'a').write(json.dumps(line) + '\n')
            print(json.dumps(line), flush=True)
