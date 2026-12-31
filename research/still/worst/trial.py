#!/usr/bin/env python3
"""Whole reads of pretend close-ups with everything against them that ../nearer/verify/harsh.py can put in.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN READER PHOTOS [p3=1] [raw=1] [name=value ...]

RUNG: p100 (100,128 bytes) or k100 (100,146).  READER: nearer, final or another folder of ../ with a read.py that takes photos and a file to write.
PHOTOS: how many of the same code, the hand having moved in between, read together.
raw=1: raw photos (.dng), as an app can take them: no noise reduction, no sharpening, not straightened, not squeezed.
p3=1: the page's colours are changed into the screen's own wider ones (Display P3) and rounded to 8 bits before anything else, as on every recent Mac,
iPhone and iPad.  Without it the pretend screen shows the page's own colours, which is what a page gets that draws in display-p3.
The names are those of ../nearer/close.py and ../nearer/verify/harsh.py.  "all" stands for what the checker put together there:
nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4.  The same SEED gives the same bytes (for one RUNG), hold, light, hand and noise.
"""
import importlib.util, json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
P3 = np.array([[.8225, .1774, 0], [.0332, .9669, 0], [.0171, .0724, .9108]])            # light of an sRGB page -> light of a P3 screen
HOLD = 'hold=10 m=5.9 nits=400 time=.025 speed=5 vary=1'.split()
ALL = 'nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4'.split()


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def shoot(seed, rung, screen, photos, truth, wide, more):
    D = module('harsh', 'nearer', 'verify', 'harsh.py').load(seed)
    code = D['cellcode'] = module('codes', 'final' if rung == 'k100' else 'nearer', 'cellcode.py')
    if wide:
        plain = D['page']
        D['page'] = lambda rgb, *a, **k: plain(np.round(255 * code.encode_srgb(code.decode_srgb(np.asarray(rgb) / 255) @ P3.T)).astype(np.uint8), *a, **k)
    sys.argv = ['close.py', rung, ','.join(photos), truth, screen, 'wide_careful'] + more
    D['main']()


def main():
    if sys.argv[1] == 'photo':
        seed, rung, screen, photos, truth, wide, *more = sys.argv[2:]
        return shoot(int(seed), rung, screen, photos.split(','), truth, wide == '1', more)
    results, seed, rung, screen, reader, count, *rest = sys.argv[1:]
    wide = 'p3=1' in rest
    more = HOLD + [x for e in rest if e not in ('p3=1', 'raw=1') for x in (ALL if e == 'all' else [e])]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        photos = [f'{d}/{i}.{"dng" if "raw=1" in rest else "heic"}' for i in range(int(count))]
        r = subprocess.run([sys.executable, __file__, 'photo', seed, rung, screen, ','.join(photos), f'{d}/truth', str(int(wide))] + more, capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(r.stderr[-1500:])
        t = time.time()
        with open(f'{d}/said', 'w') as f:
            try:
                q = subprocess.run([sys.executable, os.path.join(STILL, reader, 'read.py'), *photos, f'{d}/out.bin'], stdout=f, stderr=f, env=env, timeout=1500)
                stopped = f'by signal {-q.returncode}' if q.returncode < 0 else ''              # 9: the computer ran out of memory.  Not a result
            except subprocess.TimeoutExpired:
                stopped = 'after 1500 s'
        said = open(f'{d}/said').read().replace(d, '')
        got = open(f'{d}/out.bin', 'rb').read() if os.path.exists(f'{d}/out.bin') else None
        read = 'no' if got is None else 'yes' if got == open(f'{d}/truth', 'rb').read() else 'WRONG'
    line = dict(simulated=True, seed=int(seed), rung=rung, screen=screen, reader=reader, photos=int(count), changed=rest, read=read, stopped=stopped,
                carried=[float(x) for x in re.findall(r'(?:known cells carry|judged together:|arried) ([\d.]+)', said)], seconds=round(time.time() - t),
                made=[l.strip() for l in r.stdout.splitlines() if 'simulation' in l], said=said.strip().splitlines()[-6:])
    with open(results, 'a') as f:
        f.write(json.dumps(line) + '\n')
    print(seed, rung, screen, reader, count, *rest, '|', read, line['carried'], line['seconds'], 's', stopped and 'STOPPED ' + stopped, flush=True)


if __name__ == '__main__':
    main()
