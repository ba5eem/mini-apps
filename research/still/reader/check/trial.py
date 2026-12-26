#!/usr/bin/env python3
"""One attack on ../read.py: fresh pretend photos (take.py), then the reader before and the new one on the same files, each shut in.  SIMULATION ONLY.

    S=folder python3 trial.py OUT.jsonl READER[,READER] KIND SEED SIZE SCREEN COUNT ENDING [name=value ...]
    S=folder python3 trial.py OUT.jsonl READER[,READER] files SEED SIZE WORDS photo [photo ...]        photos that are there already, whose bytes are not known here

Each reader is a program of its own, run by watch.py in a file system of its own (needs root): an empty disk lies over this whole repository and over the
folder with the truth, so there is only a copy of the code and a folder with the photos in it.  Its environment is empty, its folder for temporary files is
new, and strace lists every file it opens and every connection.  PURE=1 leaves watch.py out and runs read.py itself.
It is started when 5000 MB are free, and again if it ended by signal 9.  LIMIT: seconds for a read (600).
Afterwards, with the truth in hand:
  carried   the share of ALL the code's bits that the guesses carried: before any pixels were judged ("first"), when the code was first asked after that, and at best
  map       how far the places looked at were from the true ones at each step, in cells: root mean square, and the worst of 25 x 25; green, a constant shift left out
"""
import hashlib, json, os, re, shutil, subprocess, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
REPO = os.path.abspath(os.path.join(STILL, '..', '..'))
S = os.path.abspath(os.environ['S'])
FOLDERS = 'reader final crooked nearer focus coding'.split()
code = f'{S}/code'


def lay_out():
    """A copy of the code of all three readers, as it lies in the repository, and watch.py beside it."""
    for f in FOLDERS:
        os.makedirs(f'{code}/still/{f}', exist_ok=True)
        for n in os.listdir(f'{STILL}/{f}'):
            if n.endswith(('.py', '.c')) and n not in ('trial.py', 'shoot.py'):
                shutil.copy(f'{STILL}/{f}/{n}', f'{code}/still/{f}/{n}')
    os.makedirs(f'{code}/wave', exist_ok=True)
    shutil.copy(f'{STILL}/../wave/ldpc.py', f'{code}/wave/ldpc.py')
    shutil.copy(f'{HERE}/watch.py', f'{code}/watch.py')


def room():
    return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) // 1024


def wait():
    while room() < 5000:
        time.sleep(50)


def opened(trace):
    """What was opened that is neither a system file nor code, and what was connected to or started."""
    files, odd = set(), set()
    for l in open(trace, errors='replace'):
        m = re.search(r'open(?:at)?\([^"]*"([^"]+)", ([A-Z_|]+)', l)
        if m and ' = -1' not in l:
            files.add(m[1])
        m = re.search(r'execve\("([^"]+)"', l)
        if m and ' = 0' in l:
            odd.add('runs ' + os.path.basename(m[1]))
        if 'connect(' in l:
            odd.add(l.strip()[-120:])
    seen = set()
    for f in files:
        f = re.sub(r'/tmp\w{8}/', '/tmp*/', f.replace(S, '')).replace('/code/still/../wave', '/code/wave')
        if re.match(r'(/usr/|/lib|/etc/(ld|nsswitch|passwd|localtime|ssl)|/proc/|/sys/|/dev/)', f) or f.startswith('/code/') and f.endswith(('.py', '.c')):
            continue
        seen.add(re.sub(r'cc\w{6}\.', 'cc*.', f))
    return sorted(seen), sorted(odd)


def read(reader, d, photos):
    notes, out, tmp, trace = f'{d}/{reader}', f'{d}/{reader}.bin', f'{d}/{reader}.tmp', f'{d}/{reader}.trace'
    for n in (notes, tmp):
        shutil.rmtree(n, ignore_errors=True)
        os.makedirs(n)
    if os.path.exists(out):
        os.remove(out)
    what = f"'{code}/still/{reader}/read.py' {' '.join(photos)} '{out}'" if os.environ.get('PURE') else f"'{code}/watch.py' {reader} '{notes}' '{out}' {' '.join(photos)}"
    shut = f"mount -t tmpfs none '{REPO}' && mount -t tmpfs none '{S}/truth' && cd '{d}/given' && exec env -i PATH=\"$PATH\" HOME='{tmp}' TMPDIR='{tmp}' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 " \
           f"PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 timeout -s KILL {os.environ.get('LIMIT', 600)} strace -f --seccomp-bpf -qq -e trace=open,openat,connect,execve -o '{trace}' python3 {what}"
    for turn in range(4):
        wait()
        t = time.time()
        with open(f'{d}/{reader}.said', 'w') as f:
            p = subprocess.Popen(['unshare', '-m', 'bash', '-c', shut], stdout=f, stderr=f)
            _, status, used = os.wait4(p.pid, 0)
        took, end = time.time() - t, os.waitstatus_to_exitcode(status)
        late = took > float(os.environ.get('LIMIT', 600)) - 1
        if end not in (-9, 137) or late:
            break
        print(reader, 'ended by signal 9, not a result; again', flush=True)
    return dict(exit=end, seconds=round(took), most_mb=used.ru_maxrss // 1024, late=late)


def bits_of(size, truth):
    sys.path.insert(0, f'{STILL}/final')
    import cellcode
    return cellcode.layout(size).coded(open(truth, 'rb').read())


def carried(notes, bits):
    """-> before the pixels, when first asked after them, at best: with the true bits."""
    def share(n):
        l = np.load(f'{notes}/llr-{n}.npy').astype(np.float32) * (1 - 2.0 * bits)
        return round(float(1 - np.mean(np.logaddexp(0, -l)) / np.log(2)), 4)
    names = {f[4:-4] for f in os.listdir(notes) if f.startswith('llr-')}
    later = [share(n) for n in sorted((n for n in names if n != 'first'), key=int)]
    return dict(first=share('first') if 'first' in names else None, asked=later[0] if later else None, best=max(later) if later else None)


def slips(notes, places, turn=0):
    """How far each map was off, photo by photo, step by step."""
    from scipy import ndimage as ndi
    q, res = (np.arange(25) + .5) * 15, []
    v, u = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
    for n, steps in enumerate(json.load(open(f'{notes}/maps.json')) if os.path.exists(f'{notes}/maps.json') else []):
        if not os.path.exists(f'{places}-{n}.npz'):
            break
        t, out = np.load(f'{places}-{n}.npz'), []
        H, W = 3024, 4032
        for s in steps:
            if 'vote' in s:
                out.append({k: round(x, 5) if isinstance(x, float) else x for k, x in s.items()})
                continue
            x, y = np.array(s['at'])
            h, w = (H, W) if turn % 2 == 0 else (W, H)
            x, y = x - s['centre'][0], y - s['centre'][1]                             # from the middle of the photo
            for _ in range(turn):                                                     # back to how the camera held it: np.rot90 undone
                x, y = -y, x
            x, y = x + (W - 1) / 2, y + (H - 1) / 2
            d = np.stack([ndi.map_coordinates(t[k], [y / 8, (x - 1) / 8], order=3, mode='nearest') - z for k, z in (('U', u), ('V', v))])
            d -= np.median(d, 1, keepdims=True)
            off = np.hypot(*d)
            out.append(dict(step=s['name'], off=round(float(np.sqrt((off ** 2).mean())), 4), worst=round(float(off.max()), 3)))
        res.append(out)
    return res


def main():
    results, readers, kind, seed, size, screen, *rest = sys.argv[1:]
    lay_out()
    os.makedirs(f'{S}/truth', exist_ok=True)
    if kind == 'files':
        words, d, truth, places, made = rest, f'{S}/{seed}', None, None, []
        os.makedirs(f'{d}/given', exist_ok=True)
        names = []
        for p in rest:
            names.append(os.path.basename(p))
            if not os.path.exists(f'{d}/given/{names[-1]}'):
                shutil.copy(p, f'{d}/given/')
        count, more = len(rest), names
    else:
        count, ending, *more = rest
        d = f'{S}/' + '-'.join([kind, seed, size, screen, count] + more)
        name = os.path.basename(d)
        truth, places = f'{S}/truth/{name}', f'{S}/truth/{name}.places'
        names = [f'{i}.{ending}' for i in range(int(count))]
        if not os.path.exists(f'{d}/taken'):
            os.makedirs(f'{d}/given', exist_ok=True)
            wait()
            r = subprocess.run([sys.executable, f'{HERE}/take.py', kind, seed, size, screen, count, ending, f'{d}/given', truth, places] + more, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            if r.returncode:
                sys.exit(r.stderr[-2500:])
            open(f'{d}/taken', 'w').write(r.stdout)
        made = [l.strip() for l in open(f'{d}/taken') if 'simulation' in l]
    for reader in filter(None, readers.split(',')):
        ran = read(reader, d, names)
        said, out, notes = open(f'{d}/{reader}.said').read(), f'{d}/{reader}.bin', f'{d}/{reader}'
        wrote = os.path.exists(out)
        if truth:
            verdict = 'yes' if wrote and open(out, 'rb').read() == open(truth, 'rb').read() else 'WRONG BYTES' if wrote else 'no'
        else:
            verdict = 'GAVE BYTES ' + hashlib.sha256(open(out, 'rb').read()).hexdigest()[:12] if wrote else 'no'
        seen, odd = opened(f'{d}/{reader}.trace')
        turn = int(float(dict(e.split('=') for e in more if '=' in e).get('turn', 0)))
        own = [f'{STILL}/{reader.split("+")[0]}/{f}' for f in (('read.py', 'places.py', 'lean.py') if reader.startswith('reader') else ('read.py',))]
        line = dict(simulated=True, kind=kind, seed=int(seed) if seed.isdigit() else seed, size=size, screen=screen, photos=int(count), changed=more, reader=reader,
                    version=hashlib.sha256(b''.join(open(f, 'rb').read() for f in own)).hexdigest()[:6], pure=bool(os.environ.get('PURE')), read=verdict, **ran,
                    carried=carried(notes, bits_of(size, truth)) if truth and not os.environ.get('PURE') else None, own_word=[float(x) for x in re.findall(r'(?:(?:s|MB)  carried:|known cells carry|judged together:) ([\d.]+)', said)],
                    rounds=len(set(re.findall(r'round (\d+):', said))) if reader == 'crooked' else int((re.findall(r"'rounds': (\d+)", said) or [0])[-1]),
                    map=slips(notes, places, turn) if places else None, opened=seen, other=odd, end=said.strip().replace(S, '')[-300:], made=made)
        open(results, 'a').write(json.dumps(line) + '\n')
        m = [[s for s in p if s.get('step') == 'guess'] for p in line['map'] or []]
        print(name if truth else seed, '|', reader, verdict, line['carried'], line['rounds'], 'rounds', ran, 'map', [(p[0]['off'], p[0]['worst'], p[-1]['off']) for p in m if p], 'opened', len(seen), odd, '' if verdict == 'yes' else line['end'][-160:].replace('\n', ' / '), flush=True)
        shutil.rmtree(f'{d}/{reader}.tmp', ignore_errors=True)


if __name__ == '__main__':
    main()
