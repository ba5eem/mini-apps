#!/usr/bin/env python3
"""Whole reads of photos made by the pretend 2x camera of camera.py.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN PHONE PHOTOS LENS [name=value ...]     one trial
    python3 trial.py list LIST.jobs OUT.jsonl [n/of]                                   every line of a list that OUT has not got yet (n/of: every of-th line, from the n-th)

SCREEN  exact, usual, tablet, phone, desk24.  PHONE  pro2, plain2, and with near.py close (0.5x from 5 cm) and main15 (1x from 15 cm).  LENS  likely, harsh, near-close, near-main15.  name=value: any setting of camera.draw()
A line of a list that starts with "maker" is given to ../trial.py as it is.
The reader is ../../reader/read.py unchanged, by way of ../../desk/read.py, which only says besides what the first look carries.  It is started in an empty folder that holds the photo files
0.heic, 1.heic ... and nothing else, with PATH and thread counts for all its environment.  The true bytes, the seed and the settings are taken out of the folder before it starts.  The bytes
are fresh from the operating system each time; SEED picks the hold, the light, the screen's flaws and the noise.  Photos are made one at a time and only when 5000 MB are free.
A line that ends by a signal (the computer ran out of memory) is not a result; it is written down and run again.   KEEP=folder keeps the photos.
"""
import fcntl, json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..', '..')


def room():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(15)


def make(argv):
    """In a process of its own, so that its memory is given back."""
    sys.path.insert(0, HERE)
    import camera, near
    d, seed, rung, screen, phone, count, lens, *more = argv
    cellcode = camera.module('cellcode', *(('final', 'cellcode.py') if rung == 'k100' else ('nearer', 'cellcode.py')))
    who = near if phone in near.PHONES else camera
    m, rng, notes = near.load(phone) if who is near else camera.load(), np.random.default_rng([int(seed), 77]), []
    truth = os.urandom(cellcode.layout(rung).nbytes)
    code = cellcode.make(rung, truth)
    open(f'{d}/truth', 'wb').write(truth)
    first = None
    for n in range(int(count)):
        s = who.draw(rng, screen, phone, lens)
        if first:                                                          # the same screen, lens and light, held anew
            s = dict(first, **{k: s[k] for k in ('mm', 'tip', 'tip_way', 'turn', 'off_x', 'off_y', 'focus_off', 'shake', 'shake_way')})
        for e in more:
            k, v = e.split('=')
            s[k] = type(s[k])(float(v)) if not isinstance(s[k], str) else v
        while not camera.inside(m, s):                                     # stand back until the code and 10 cells round it are in the photo
            s['mm'] *= 1.005
        first = first or s
        photo, facts = camera.shoot(m, code, s, rng)
        m.save(photo, f'{d}/given/{n}.heic', s['quality'])
        notes.append(dict(facts, file=os.path.getsize(f'{d}/given/{n}.heic'), **{k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()}))
        del photo
    json.dump(notes, open(f'{d}/notes', 'w'))


def one(results, seed, rung, screen, phone, count, lens, *more):
    env = dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
    head = dict(simulated=True, by='check/camera.py', seed=int(seed), rung=rung, screen=screen, camera=phone, reader='desk', photos=int(count), changed=[lens, *more])

    def write(line):
        with open(results, 'a') as f:
            f.write(json.dumps(line) + '\n')
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        os.mkdir(d + '/given')
        with open(os.path.join(tempfile.gettempdir(), 'zoom-photo.lock'), 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            room()
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'make', d, seed, rung, screen, phone, count, lens, *more], capture_output=True, text=True, env=env)
        if r.returncode:
            if r.returncode < 0:
                write(dict(head, read='no', stopped=f'by signal {-r.returncode} while the photo was made', first=[], carried=[], rounds=[], seconds=0, made=[], said=[]))
            sys.exit(f'{seed}: no photo, exit {r.returncode}\n{r.stderr[-1500:]}')
        notes, truth = json.load(open(f'{d}/notes')), open(f'{d}/truth', 'rb').read()
        if os.environ.get('KEEP'):
            subprocess.run(['cp', '-r', d, os.path.join(os.environ['KEEP'], '-'.join([seed, rung, screen, phone, count, lens, *more]))])
        os.remove(f'{d}/truth'), os.remove(f'{d}/notes')
        room()
        t, names = time.time(), sorted(os.listdir(d + '/given'))
        with open(f'{d}/said', 'w') as f:
            try:
                q = subprocess.run([sys.executable, os.path.abspath(os.path.join(STILL, 'desk', 'read.py')), *names, f'{d}/out.bin'], stdout=f, stderr=f, env=env, timeout=1500, cwd=d + '/given')
                stopped = f'by signal {-q.returncode}' if q.returncode < 0 else ''
            except subprocess.TimeoutExpired:
                stopped = 'after 1500 s'
        said = open(f'{d}/said').read().replace(d, '')
        got = open(f'{d}/out.bin', 'rb').read() if os.path.exists(f'{d}/out.bin') else None
    read = 'no' if got is None else 'yes' if got == truth else 'WRONG'
    numbers = lambda what: [float(x) for x in re.findall(what + r' ([\d.]+)', said)]
    line = dict(head, read=read, stopped=stopped, first=numbers('first look: the known cells carry'), colours=[json.loads(x) for x in re.findall(r'red, green, blue (\[.*?\])', said)],
                carried=numbers('(?<!first look: the )(?:known cells carry|judged together:|arried:?)'), rounds=[int(x) for x in re.findall(r"'rounds': (\d+)", said)],
                seconds=round(time.time() - t), made=notes, said=said.strip().splitlines()[-6:])
    write(line)
    print(seed, rung, screen, phone, count, lens, *more, '|', read, 'first', line['first'], line['colours'][:1], 'then', line['carried'][-2:], line['rounds'], line['seconds'], 's', stopped, '| px', notes[0]['pixels_a_cell'],
          'mm', round(notes[0]['mm']), flush=True)


def whole(jobs, out, part='0/1'):
    n, of = map(int, part.split('/'))
    for l in [l.split() for l in open(jobs) if l.strip() and not l.startswith('#')][n::of]:
        maker, what = l[0] == 'maker', l[1:] if l[0] == 'maker' else l
        done = [json.loads(x) for x in open(out)] if os.path.exists(out) else []
        if any([str(x['seed']), x['rung'], x['screen'], x['camera'], str(x['photos']), *x['changed']] == what and (x.get('by') is None) == maker and not x['stopped'].startswith('by') for x in done):
            continue
        subprocess.run([sys.executable, os.path.join(HERE, '..' if maker else '', 'trial.py'), out] + what)


if __name__ == '__main__':
    {'make': lambda: make(sys.argv[2:]), 'list': lambda: whole(*sys.argv[2:])}.get(sys.argv[1], lambda: one(*sys.argv[1:]))()
