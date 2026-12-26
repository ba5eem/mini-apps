#!/usr/bin/env python3
"""Whole reads of photos made by the other pretend camera (camera.py here) of a code on a desk monitor or a TV.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED SCREEN PHONE KIND PHOTOS [name=value ...]        one trial
    python3 trial.py list LIST.jobs OUT.jsonl [n/of]                                  every line of a list that OUT has not got yet (n/of: every of-th line, from the n-th)

SCREEN, PHONE: see camera.py.  KIND: fair, hard or middle.  name=value: any setting of camera.draw().  A line that starts with "maker" is given to ../trial.py as it is.
The reader is ../read.py (../../reader/, which besides says what its first look carries), or READER=folder of ../../ .  It is started in an empty folder that holds the photo files 0.heic, 1.heic ...
with PATH and thread counts for all its environment.  The true bytes, the seed and the settings never leave this process.  WATCH=file: strace writes down every file it opens.
The bytes are fresh from the operating system each time; SEED only picks the settings, the screen's flaws and the noise.
"""
import json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(STILL, 'nearer')]


def room():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(20)


def make(argv):
    """In a process of its own, so that its memory is given back."""
    import camera, cellcode
    d, seed, screen, phone, kind, count, *more = argv
    m, rng, notes = camera.load(), np.random.default_rng(int(seed)), []
    truth = os.urandom(cellcode.layout('p100').nbytes)
    code = cellcode.make('p100', truth)
    first = None
    for n in range(int(count)):
        while True:
            s = camera.draw(rng, screen, phone, kind)
            s['screen_seed'] = int(rng.integers(2 ** 31))
            if first:                                                          # the same screen, phone and light, held anew
                s = dict(first, **{k: s[k] for k in ('mm', 'tip', 'tip_way', 'turn', 'off_x', 'off_y', 'focus_off', 'shake', 'shake_way', 'screen_seed')})
            for e in more:
                k, v = e.split('=')
                s[k] = type(s[k])(float(v))
            if camera.fits(m, s) or any(e.startswith('mm=') for e in more):
                break
        first = first or s
        photo, facts = camera.shoot(m, code, s, rng)
        m.save(photo, f'{d}/given/{n}.heic', s['quality'])
        notes.append(dict(facts, file=os.path.getsize(f'{d}/given/{n}.heic'), **{k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()}))
        del photo
    open(f'{d}/truth', 'wb').write(truth)
    json.dump(notes, open(f'{d}/notes', 'w'))


def one(results, seed, screen, phone, kind, count, *more):
    env = dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        os.mkdir(d + '/given')
        room()
        r = subprocess.run([sys.executable, os.path.abspath(__file__), 'make', d, seed, screen, phone, kind, count, *more], capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(f'{seed}: no photo, exit {r.returncode}\n{r.stderr[-1500:]}')
        notes, truth = json.load(open(f'{d}/notes')), open(f'{d}/truth', 'rb').read()
        if os.environ.get('KEEP'):
            subprocess.run(['cp', '-r', d, os.path.join(os.environ['KEEP'], '-'.join([seed, screen, phone, kind, count, *more]))])
        os.remove(f'{d}/truth'), os.remove(f'{d}/notes')
        room()
        t, reader = time.time(), os.environ.get('READER', 'desk')
        watch = ['strace', '-f', '-e', 'trace=file,network', '-o', os.environ['WATCH']] if os.environ.get('WATCH') else []
        names = sorted(os.listdir(d + '/given'))
        with open(f'{d}/said', 'w') as f:
            try:
                q = subprocess.run(watch + [sys.executable, os.path.abspath(os.path.join(STILL, reader, 'read.py')), *names, f'{d}/out.bin'], stdout=f, stderr=f, env=env, timeout=1500, cwd=d + '/given')
                stopped = f'by signal {-q.returncode}' if q.returncode < 0 else ''
            except subprocess.TimeoutExpired:
                stopped = 'after 1500 s'
        said = open(f'{d}/said').read().replace(d, '')
        got = open(f'{d}/out.bin', 'rb').read() if os.path.exists(f'{d}/out.bin') else None
    read = 'no' if got is None else 'yes' if got == truth else 'WRONG'
    numbers = lambda what: [float(x) for x in re.findall(what + r' ([\d.]+)', said)]
    line = dict(simulated=True, by='check/camera.py', seed=int(seed), screen=screen, phone=phone, kind=kind, reader=reader, photos=int(count), changed=more, read=read, stopped=stopped,
                first=numbers('first look: the known cells carry'), carried=numbers('(?<!first look: the )(?:known cells carry|judged together:|arried:?)'),
                rounds=[int(x) for x in re.findall(r"'rounds': (\d+)", said)], seconds=round(time.time() - t), made=notes, said=said.strip().splitlines()[-6:])
    with open(results, 'a') as f:
        f.write(json.dumps(line) + '\n')
    print(seed, screen, phone, kind, count, *more, '|', read, 'first', line['first'][-1:], 'then', line['carried'][-2:], line['rounds'], line['seconds'], 's', stopped, '| px', notes[0]['pixels_a_cell'], 'mm', round(notes[0]['mm']), flush=True)


def whole(jobs, out, part='0/1'):
    n, of = map(int, part.split('/'))
    lines = [l.split() for l in open(jobs) if l.strip() and not l.startswith('#')][n::of]
    for l in lines:
        reader = [e[7:] for e in l if e.startswith('reader=')]
        l = [e for e in l if not e.startswith('reader=')]
        env = dict(os.environ, **({'READER': reader[0]} if reader else {}))
        what = l[1:] if l[0] == 'maker' else l
        done = [json.loads(x) for x in open(out)] if os.path.exists(out) else []
        if any(str(x['seed']) == what[0] and x['changed'] == (what[5:]) and x['reader'] == env.get('READER', 'desk') and not x['stopped'].startswith('by') for x in done):
            continue
        subprocess.run([sys.executable, os.path.join(HERE, '..' if l[0] == 'maker' else '', 'trial.py'), out] + what, env=env)


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make(sys.argv[2:])
    elif sys.argv[1] == 'list':
        whole(*sys.argv[2:])
    else:
        one(*sys.argv[1:])
