#!/usr/bin/env python3
"""One fresh code, pretend photos of it, and whole reads by one reader after another on the same photos.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED SIZE SCREEN CAMERA PHOTOS READER[,READER ...] [name=value ...]
    python3 trial.py table OUT.jsonl ...

SIZE    p100 (100,128 bytes) or k100 (100,146)
SCREEN  exact, usual (a Mac that shrinks the page), tablet, phone
CAMERA  close: the 0.5x camera from about 5 cm, by ../nearer/close.py as changed by ../nearer/verify/harsh.py, held as in ../nearer/count40.jobs.
          Its names may be given (wave=12, time=.0083 ...), "all" for what the checker put together there, and the bends of ../crooked/check/trial.py
          (one, ripple, kink, tear, slip).
        typical, careful, typical_raw ...: the main camera from 20 cm, as ../final/trial.py takes it.
READER  a folder of ../ : crooked, final, reader

The same SEED and words give the same bytes, hold, light and noise.  Each reader is a program of its own, started in a folder that holds the photos and
nothing else.  It is started only when 5000 MB are free, and its exit is looked at: one that ended by signal 9 ran out of memory, which is not a result, and is
started again.  After it the bytes are compared.  "carried" is the share of the known cells' bits that the guesses carry, when the error-correcting code is first
asked and at best; p100 needs 0.668 and k100 0.751.  For close-ups the pretend camera also writes down where every green camera pixel looks (places-0.npz ...), outside that
folder.  KEEP=folder leaves everything there, and a second start with the same words uses the photos that are there.  LIMIT: seconds for a read (1500).
"""
import hashlib, io, json, os, re, subprocess, sys, tempfile, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
HELD = 'hold=10 m=5.9 nits=400 time=.025 speed=5 vary=1'.split()
ALL = 'nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4'.split()
OWN = ('one', 'ripple', 'kink', 'tear', 'slip')


def module(name, *path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def close(d, seed, size, screen, photos, more):
    sys.path.insert(0, os.path.join(STILL, 'nearer', 'verify'))
    import harsh
    bent = module('bends', 'crooked', 'check', 'trial.py').bent
    own = {k: float(v) for k, v in (e.split('=') for e in more) if k in OWN}
    line, mark = 'd = np.stack([x * k, y * k, np.full(x.shape, f)], -1)', '    # The screen as seen through each of a ladder'

    def opened(path, *a, **k):                                              # harsh.py changes a few lines of close.py as it loads it; this changes two more
        t = open(path, *a, **k).read()
        assert t.count(line) == t.count(mark) == 1
        t = t.replace(line, 'g_ = BENT(x, y); d = np.stack([x * k + g_[0], y * k + g_[1], np.full(x.shape, f)], -1)') if own else t
        return io.StringIO(t.replace(mark, '    PLACES(U, V)\n' + mark))
    harsh.open, no = opened, iter(range(99))
    D = harsh.load(seed)
    D['BENT'] = lambda x, y: bent(x, y, **own)
    D['PLACES'] = lambda U, V: np.savez(f'{d}/places-{next(no)}.npz', U=U[0::8, 1::8], V=V[0::8, 1::8])
    sys.argv = ['close.py', size, ','.join(photos), d + '/truth', screen, 'wide_careful'] + HELD + [e for e in more if e.split('=')[0] not in OWN]
    D['main']()


def far(d, seed, size, screen, camera, photos, more):
    chance = np.random.default_rng(seed)
    os.urandom = chance.bytes                                               # this program only takes the photo
    sys.path.insert(0, os.path.join(STILL, 'realcam'))
    from trial import CAMERAS, SCREENS
    t = module('final_trial', 'final', 'trial.py')
    words = (SCREENS[screen] + ' ' + CAMERAS[camera]).split() + more
    effects = [w for w in words if re.match(r'[a-z]+=', w)]
    t.make([size, ','.join(photos), d + '/truth'] + effects + ['--'] + [w for w in words if w not in effects] + t.held())


def kind(camera):
    return 'dng' if camera.endswith('raw') else 'heic'


def room():
    return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) // 1024


def read(reader, d, photos, env):
    out, said = f'{d}/{reader}.bin', f'{d}/{reader}.said'
    for turn in range(4):
        while room() < 5000:
            time.sleep(50)
        t, trouble = time.time(), ''
        with open(said, 'w') as f:
            p = subprocess.Popen([sys.executable, os.path.abspath(os.path.join(STILL, reader, 'read.py')), *map(os.path.basename, photos), os.path.abspath(out)], stdout=f, stderr=f, env=env, cwd=f'{d}/given')
            while True:
                pid, status, used = os.wait4(p.pid, os.WNOHANG)
                if pid:
                    break
                if time.time() - t > float(os.environ.get('LIMIT', 1500)):
                    p.kill()
                    trouble = 'stopped for time'
                    _, status, used = os.wait4(p.pid, 0)
                    break
                time.sleep(.5)
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode != -9 or trouble:
            break
        print(f'{reader}: ended by signal 9 after {time.time() - t:.0f} s, not a result; again', flush=True)
    text = open(said).read()
    same = os.path.exists(out) and open(out, 'rb').read() == open(f'{d}/truth', 'rb').read()
    carried = [float(x) for x in re.findall(r'(?:(?:s|MB)  carried:|known cells carry|judged together:) ([\d.]+)', text)]
    looks = re.findall(r'carried: ([\d.]+) \(rate [\d.]+\) after look', text)                 # ../final/'s way: the last look before the code is asked is the first number
    first = float(looks[-1]) if looks else carried[0] if carried else None
    own = [os.path.join(HERE, f) for f in ('read.py', 'places.py', 'lean.py')] if reader == 'reader' else [os.path.join(STILL, reader, 'read.py')]
    return dict(reader=reader, version=hashlib.sha256(b''.join(open(f, 'rb').read() for f in own)).hexdigest()[:6], read='yes' if same else 'WRONG' if os.path.exists(out) else 'no', exit=p.returncode, carried=[first, max(carried)] if carried else None,
                rounds=len(set(re.findall(r'round (\d+):', text))) if reader == 'crooked' else int((re.findall(r"'rounds': (\d+)", text) or [0])[-1]),
                wrong=[json.loads(w) for w in re.findall(r'(?:first guesses|again): known cells wrong (\[.*?\])', text)][-1:], seconds=round(time.time() - t), most_mb=used.ru_maxrss // 1024,
                trouble=trouble or ('' if same else text.strip()[-160:]))


def table(files):
    print('seed  size  screen  taken        photos  put in             reader   read  carried      rounds  seconds  most MB  wrong at first')
    for x in (json.loads(l) for f in files for l in open(f)):
        c = '{:.3f} {:.3f}'.format(*x['carried']) if x['carried'] else 'at once' if x['read'] == 'yes' else '-'
        print(f"{x['seed']:<5} {x['size']:<5} {x['screen']:<7} {'close' if x['camera'] == 'close' else '20 cm ' + x['camera']:<14} {x['photos']:<5} {' '.join(x['changed']) or 'nothing':<18} {x['reader']:<8} {x['read']:<5} {c:<12} {x['rounds']:<7} "
              f"{x['seconds']:<8} {x['most_mb']:<8} {' '.join(f'{w:.2f}' for w in x['wrong'][0]) if x['wrong'] else '-'}{' ' + x['trouble'] if x['trouble'].startswith('stopped') else ''}")


def main():
    if sys.argv[1] == 'table':
        return table(sys.argv[2:])
    if sys.argv[1] == 'photo':
        d, seed, size, screen, camera, count, more = sys.argv[2], int(sys.argv[3]), *sys.argv[4:7], int(sys.argv[7]), sys.argv[8:]
        photos = [f'{d}/given/{i}.{kind(camera)}' for i in range(count)]
        return close(d, seed, size, screen, photos, more) if camera == 'close' else far(d, seed, size, screen, camera, photos, more)
    results, seed, size, screen, camera, count, readers, *more = sys.argv[1:]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
    words = [x for e in more for x in (ALL if e == 'all' else [e])]
    with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
        if os.environ.get('KEEP'):
            d = os.path.join(os.path.abspath(os.environ['KEEP']), '-'.join([seed, size, screen, camera, count] + more))
        if not os.path.exists(f'{d}/taken'):
            os.makedirs(f'{d}/given', exist_ok=True)
            while room() < 5000:
                time.sleep(50)
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'photo', d, seed, size, screen, camera, count] + words, capture_output=True, text=True, env=env)
            if r.returncode:
                sys.exit(r.stderr[-1500:])
            open(f'{d}/taken', 'w').write(r.stdout)
        made = [l.strip() for l in open(f'{d}/taken') if 'simulation' in l]
        photos = [f'{d}/given/{i}.{kind(camera)}' for i in range(int(count))]
        for reader in filter(None, readers.split(',')):
            line = dict(simulated=True, seed=int(seed), size=size, screen=screen, camera=camera, photos=int(count), changed=more, **read(reader, d, photos, env), made=made)
            open(results, 'a').write(json.dumps(line) + '\n')
            print(' '.join(sys.argv[2:7]), reader, *more, '|', line['read'], line['carried'], line['rounds'], 'rounds', line['seconds'], 's', line['most_mb'], 'MB', 'exit', line['exit'], line['trouble'][-100:].replace('\n', ' / '), flush=True)


if __name__ == '__main__':
    main()
