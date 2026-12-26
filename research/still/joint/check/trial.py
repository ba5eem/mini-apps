#!/usr/bin/env python3
"""Fresh holds, the old way and the new way, run by a program of the check's own.  SIMULATION ONLY: no phone, no real photo.

    W=folder python3 trial.py LIST.jobs OUT.jsonl          every line of a list that OUT has not got yet, one after another, one program at a time

A line:  WAY SEED CAMERA SCREEN [name=value ...]        one photo a line
  WAY     old      p100, read by ../../trust/other/read.py with nothing set (today's way)
          new      z100, read by ../read.py (the joint reader)
          same     the photo file of the "old" line once more, read by ../read.py
          patient  the photo file KEEP/SEED... of the count of ../ (p100) once more, read by patient.py: the joint reader, but p100 gets the decoder and the rounds that z100 gets
  limit    a p100 photo file of the count or of the "old" lines once more, read by today's reader with LIMIT=4 in its environment
  CAMERA  close, main15    ../../zoom/check/near.py, held as there: one SEED is the hold, light, hand and screen that ../trial.py would give it
          first            the first pretend camera, from other hands: ../../nearer/close.py as ../../nearer/verify/harsh.py and ../../zoom/trial.py change it, "wide_careful" with every flaw
                           ("all"), 5 cm, 1/120 s.  colour= is its own and 2.5 is the middle of the real photos (../../realcolour/README.md).  Here both codes get the very same noise and bytes
How it is kept fair: the true bytes are fresh.  They are taken out of the folder into memory and wiped from the disk before the reader starts.  The reader is started in an empty
folder that holds 0.heic and nothing else, with PATH and the thread counts for its whole environment, and strace writes down every file it opens and every connection.
W: a folder for the files of the moment, and where what the readers say is kept (W/said) and the photos (W/photos).
"""
import glob, importlib.util, json, os, re, resource, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
READER = dict(old=f'{STILL}/trust/other/read.py', new=f'{STILL}/joint/read.py', same=f'{STILL}/joint/read.py', patient=f'{HERE}/patient.py', limit=f'{STILL}/trust/other/read.py')
THEIRS = os.environ.get('THEIRS', '')                                    # the photos that ../trial.py kept
FIRST = 'hold=10 m=5.9 nits=400 time=.0083 speed=5 vary=1 nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4 colour=2.5'.split()


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def near(d, seed, size, camera, screen, more):
    """As ../../zoom/check/trial.py makes a photo, with the sizes of ../../stronger/."""
    sys.path.insert(0, f'{STILL}/zoom/check')
    import camera as cam, near as N
    code = module('codes', 'stronger', 'cellcode.py')
    m, rng = N.load(camera), np.random.default_rng([seed, 77])
    truth = os.urandom(code.layout(size).nbytes)
    s = N.draw(rng, screen, camera, 'near-' + camera)
    for k, v in more.items():
        s[k] = type(s[k])(float(v))
    while not cam.inside(m, s):
        s['mm'] *= 1.005
    photo, facts = cam.shoot(m, code.make(size, truth), s, rng)
    m.save(photo, f'{d}/given/0.heic', s['quality'])
    open(f'{d}/truth', 'wb').write(truth)
    return dict(facts, **{k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()})


def first(d, seed, size, screen, more):
    Z = module('zoom_trial', 'zoom', 'trial.py')
    D = Z.harsh_changed()['load'](seed)
    D['cellcode'] = module('codes', 'stronger', 'cellcode.py')
    D['USUAL'].update(colour=0.0, miss=0.0, crop=1.0)

    class Blurs(D['Blurs']):                                             # as in ../../realcolour/cameras.py: one colour at a time, for want of memory
        def __call__(self, b):
            return type('One', (), dict(__getitem__=lambda _, at: self.one(b, at[2])))()

        def one(self, b, c):
            whole, self.F = self.F, self.F[c:c + 1]
            try:
                return super().__call__(b)[:, :, 0]
            finally:
                self.F = whole
    D['Blurs'] = Blurs
    sys.argv = ['close.py', size, f'{d}/given/0.heic', f'{d}/truth', screen, 'wide_careful'] + FIRST + [f'{k}={v}' for k, v in more.items()]
    said = []
    D['print'] = lambda *a, **k: said.append(' '.join(map(str, a)).strip())
    D['main']()
    return dict(said=said, pixels_a_cell=float(re.search(r' m ([\d.]+),', ' '.join(said))[1]))


def make(d, way, seed, camera, screen, *more):
    size, more = dict(old='p100', new='z100')[way], dict(e.split('=') for e in more)
    notes = first(d, int(seed), size, screen, more) if camera == 'first' else near(d, int(seed), size, camera, screen, more)
    json.dump(notes, open(f'{d}/notes', 'w'))


def room():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(15)


def opened(trace):
    """What the reader and all that it starts opened: outside the system's own places and Python's."""
    out = set()
    for l in open(trace, errors='replace'):
        if 'ENOENT' in l or 'ENOTDIR' in l:
            continue
        if re.search(r'\b(connect|bind|sendto|listen)\(', l):
            out.add('NETWORK ' + l.strip()[:200])
        for p in re.findall(r'\b(?:open|openat|creat)\((?:AT_FDCWD, )?"([^"]*)"', l):
            if not re.match(r'/(usr|lib|lib64|etc|proc|sys|dev)/|/root/.local/lib/python', p):
                p = re.sub(r'/tmp/tmp\w+|(?<=/)tmp\w{8}|cc\w{6}(?=\.)', '<temp>', p)
                out.add(re.sub(r'/__pycache__/(\w+)\.cpython-\d+\.pyc', r'/\1.py', re.sub(r'(?<=^/tmp/)\w{8}$', '<temp>', p)))
    return sorted(out)


def one(out, way, seed, camera, screen, *more):
    W, name = os.environ['W'], '-'.join([way, seed, camera, screen, *more])
    said_at, own = f'{W}/said/{name}', f'{W}/photos/' + '-'.join([seed, camera, screen, *more, dict(old='p100', new='z100', same='p100', patient='', limit='p100')[way]])
    with tempfile.TemporaryDirectory(dir=f'{W}/tmp') as d:
        os.mkdir(f'{d}/given')
        if way in ('old', 'new'):
            room()
            r = subprocess.run([sys.executable, __file__, 'make', d, way, seed, camera, screen, *more], capture_output=True, text=True)
            if r.returncode:
                print(name, 'no photo, exit', r.returncode, r.stderr[-1500:], flush=True)
                return
            subprocess.run(['rm', '-rf', own])
            subprocess.run(['cp', '-r', d, own], check=True)
        else:
            if way == 'patient' or way == 'limit' and int(seed) < 9300:
                own, = [g for g in glob.glob(f'{THEIRS}/{seed}-p100-*')]
            for f in ('given/0.heic', 'truth', 'notes'):
                subprocess.run(['cp', f'{own}/{f}', f'{d}/{f}'], check=True)
        truth, notes = open(f'{d}/truth', 'rb').read(), json.load(open(f'{d}/notes'))
        notes = notes[0] if isinstance(notes, list) else notes           # ../trial.py keeps a list, one entry a photo
        os.remove(f'{d}/truth'), os.remove(f'{d}/notes')
        room()
        t, env = time.time(), dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', **(dict(LIMIT='4') if way == 'limit' else {}))
        with open(f'{d}/said', 'w') as f:
            try:
                q = subprocess.run(['strace', '-f', '--seccomp-bpf', '-qq', '-e', 'trace=open,openat,creat,connect,bind,listen,sendto', '-o', f'{d}/trace', sys.executable, READER[way], '0.heic', f'{d}/out.bin'],
                                   stdout=f, stderr=f, env=env, timeout=3000, cwd=f'{d}/given')
                stopped = f'by signal {q.returncode - 128 if q.returncode > 128 else -q.returncode}' if q.returncode < 0 or q.returncode > 128 else ''
            except subprocess.TimeoutExpired:
                stopped = 'after 3000 s'
        took, said = time.time() - t, open(f'{d}/said').read().replace(d, '')
        open(said_at, 'w').write(said)
        got = open(f'{d}/out.bin', 'rb').read() if os.path.exists(f'{d}/out.bin') else None
        files = [p.replace(d, '<here>').replace(STILL, 'still') for p in opened(f'{d}/trace')]
    numbers = lambda what: [float(x) for x in re.findall(what + r' ([\d.]+)', said)]
    asked = said.split('round 1:')[0]
    votes, looks = re.findall(r'the known cells carry ([\d.]+), before ([\d.]+): (kept|not kept)', asked), [float(x) for x in re.findall(r'carried: ([\d.]+) \(rate', asked)]
    line = dict(simulated=True, way=way, seed=int(seed), camera=camera, screen=screen, changed=more, read='no' if got is None else 'yes' if got == truth else 'WRONG', stopped=stopped,
                bytes_true=len(truth), bytes_given=None if got is None else len(got), size_found=re.findall(r'code (\w+), \d quarter', said)[-1:], first=numbers('first look: the known cells carry')[:1],
                asked=(float(votes[-1][0 if votes[-1][2] == 'kept' else 1]) if votes else looks[-1] if looks else None),
                in_rounds=[float(x) for x in re.findall(r'carried: ([\d.]+) \(rate [\d.]+\) in round', said)], told=[float(x) for x in re.findall(r'the code tells ([\d.]+)', said)],
                rounds=(re.findall(r"'rounds': (\d+)", said) or [None])[-1], seconds=round(took), most_mb=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss >> 10, opened=files, made=notes, last=said.strip().splitlines()[-2:])
    with open(out, 'a') as f:
        f.write(json.dumps(line) + '\n')
    print(name, '|', line['read'], 'asked', line['asked'], 'best', max(line['in_rounds'] or [0]), 'rounds', line['rounds'], line['seconds'], 's', stopped, '| px', notes['pixels_a_cell'], flush=True)


def whole(jobs, out):
    for _ in range(3):                                                   # a line that a signal ended is no result and comes up again
        for l in [l.split() for l in open(jobs) if l.strip() and not l.startswith('#')]:
            have = [json.loads(x) for x in open(out)] if os.path.exists(out) else []
            if any([x['way'], str(x['seed']), x['camera'], x['screen'], *x['changed']] == l and not x['stopped'].startswith('by') for x in have):
                continue
            subprocess.run([sys.executable, __file__, 'one', out] + l)   # a program of its own, so that the memory counted is of this line alone


if __name__ == '__main__':
    {'make': make, 'one': one}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1] in ('make', 'one') else whole(*sys.argv[1:3])
