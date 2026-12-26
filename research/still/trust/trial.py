#!/usr/bin/env python3
"""One fresh code, pretend photos of it, and whole reads by one reader after another on the same files.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl READER[,READER ...] SEED SIZE SCREEN CAMERA PHOTOS [name=value ...]
    python3 trial.py list LIST.jobs OUT.jsonl READER[,READER ...]         every line of a list (SEED SIZE ...), one after another; those that are in OUT already are left out
    python3 trial.py table OUT.jsonl

READER: a folder of ../ : reader, trust.  The other words are those of ../reader/trial.py, which makes the photos, and the same words make the same photos.
Each reader is a program of its own, started by ../reader/check/watch.py in a folder that holds the photos and nothing else; watch.py changes nothing in it, but
keeps the guesses it made.  A read is started when 5000 MB are free, and again if it ended by signal 9 (no memory: not a result).  LIMIT: seconds for a read (1800).
S: the folder for the photos.  They are kept there.

carried: the share of ALL the code's bits that the guesses carried, worked out afterwards with the true bytes: before the single pixels were looked at, when the
code was first asked after that, and at best.  p100 needs 0.668 and k100 0.751, but the rounds with the code can make up for some of it.
"""
import hashlib, json, os, re, shutil, subprocess, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..'))
ALL = 'nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4'.split()
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
FILES = dict(reader=('reader/read.py', 'reader/places.py', 'reader/lean.py'))
FILES['trust'] = ('trust/read.py', 'trust/judge.py', 'trust/maps.py') + FILES['reader']


def wait():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(20)


def share(size, truth, notes):
    """-> before the pixels, when first asked after them, at best."""
    sys.path.insert(0, f'{STILL}/final')
    import cellcode
    bits = cellcode.layout(size).coded(open(truth, 'rb').read())

    def one(n):
        l = np.load(f'{notes}/llr-{n}.npy').astype(np.float32) * (1 - 2.0 * bits)
        return round(float(1 - np.mean(np.logaddexp(0, -l)) / np.log(2)), 4)
    names = {f[4:-4] for f in os.listdir(notes) if f.startswith('llr-')}
    later = [one(n) for n in sorted((n for n in names if n != 'first'), key=int)]
    return [one('first') if 'first' in names else None, later[0] if later else None, max(later) if later else None]


def read(reader, d, photos, size):
    notes, out, said = f'{d}/{reader}', f'{d}/{reader}.bin', f'{d}/{reader}.said'
    for turn in range(5):
        shutil.rmtree(notes, ignore_errors=True)
        os.makedirs(notes)
        if os.path.exists(out):
            os.remove(out)
        wait()
        t, late = time.time(), False
        with open(said, 'w') as f:
            p = subprocess.Popen([sys.executable, f'{STILL}/reader/check/watch.py', reader, notes, out, *photos], stdout=f, stderr=f, env=ENV, cwd=f'{d}/given')
            while True:
                pid, status, used = os.wait4(p.pid, os.WNOHANG)
                if pid:
                    break
                if time.time() - t > float(os.environ.get('LIMIT', 1800)):
                    p.kill()
                    late, (_, status, used) = True, os.wait4(p.pid, 0)
                    break
                time.sleep(.5)
        end = p.returncode = os.waitstatus_to_exitcode(status)
        if end != -9 or late:
            break
        print(f'{reader}: ended by signal 9, not a result; again', flush=True)
    text = open(said).read()
    same = os.path.exists(out) and open(out, 'rb').read() == open(f'{d}/truth', 'rb').read()
    return dict(reader=reader, version=hashlib.sha256(b''.join(open(f'{STILL}/{f}', 'rb').read() for f in FILES.get(reader, (f'{reader}/read.py',)))).hexdigest()[:6],
                read='yes' if same else 'WRONG' if os.path.exists(out) else 'no', exit=end, late=late, carried=share(size, f'{d}/truth', notes),
                rounds=int((re.findall(r"'rounds': (\d+)", text) or [0])[-1]), seconds=round(time.time() - t), most_mb=used.ru_maxrss // 1024,
                own_word=[float(x) for x in re.findall(r'(?:s|MB)  carried: ([\d.]+)', text)], end='' if same else text.strip()[-200:])


def trial(results, readers, seed, size, screen, camera, count, *more):
    more = list(more)
    words = [x for e in more for x in (ALL if e == 'all' else [e])]
    d = os.path.join(os.path.abspath(os.environ['S']), '-'.join([seed, size, screen, camera, count] + more))
    if not os.path.exists(f'{d}/taken'):
        os.makedirs(f'{d}/given', exist_ok=True)
        wait()
        r = subprocess.run([sys.executable, f'{STILL}/reader/trial.py', 'photo', d, seed, size, screen, camera, count] + words, capture_output=True, text=True, env=ENV)
        if r.returncode:
            sys.exit(r.stderr[-1500:])
        open(f'{d}/taken', 'w').write(r.stdout)
    photos = sorted(os.listdir(f'{d}/given'))
    for reader in readers:
        line = dict(simulated=True, seed=int(seed), size=size, screen=screen, camera=camera, photos=int(count), changed=list(more), **read(reader, d, photos, size),
                    made=[l.strip() for l in open(f'{d}/taken') if 'simulation' in l])
        open(results, 'a').write(json.dumps(line) + '\n')
        print(seed, size, screen, camera, count, *more, reader, '|', line['read'], line['carried'], line['rounds'], 'rounds', line['seconds'], 's', line['most_mb'], 'MB', line['end'][-90:].replace('\n', ' / '), flush=True)


def table(results):
    print('seed  size  screen  camera   photos  put in                                reader  version  read   before  asked   best    rounds  seconds  most MB')
    for x in map(json.loads, open(results)):
        c = ' '.join(f'{v:.3f}  ' if v is not None else '-      ' for v in x['carried'])
        print(f"{x['seed']:<5} {x['size']:<5} {x['screen']:<7} {x['camera']:<8} {x['photos']:<7} {' '.join(x['changed']) or 'nothing':<37} {x['reader']:<7} {x['version']:<8} {x['read']:<6} {c} {x['rounds']:<7} {x['seconds']:<8} {x['most_mb']}")


if __name__ == '__main__':
    if sys.argv[1] == 'table':
        table(sys.argv[2])
    elif sys.argv[1] == 'list':
        jobs, results, readers = sys.argv[2:]
        for l in open(jobs):
            if l.strip() and not l.startswith('#'):
                job = l.split()
                done = [json.loads(x) for x in open(results)] if os.path.exists(results) else []
                left = [r for r in readers.split(',') if not any(x['reader'] == r and [str(x['seed']), x['size'], x['screen'], x['camera'], str(x['photos'])] + x['changed'] == job for x in done)]
                if left:
                    trial(results, left, *job)
    else:
        trial(sys.argv[1], sys.argv[2].split(','), *sys.argv[3:])
