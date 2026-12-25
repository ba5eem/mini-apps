#!/usr/bin/env python3
"""Whole reads of the pretend photos of camera.py, bare raw ones and ordinary ones of the same moment.  SIMULATION ONLY.

    S=folder python3 trial.py list LIST.jobs OUT.jsonl        every line of a list, one after another.  Two such programs may work on one list: a line belongs to the one that takes it first
    S=folder python3 trial.py OUT.jsonl SEED SIZE SCREEN WAY FORMAT LENS PHOTOS [name=value ...]       one line.  camera.py says what the words mean
    python3 trial.py table OUT.jsonl ...

reader=read2 after the words takes another reader of this folder (read2.py) in place of read.py.  Lines that differ in nothing but the reader get the same files.

The reader is a program of its own.  It is started in a folder that holds the photos and nothing else, with the names of the photos and of the file to write, and nothing else.  The true bytes
lie in another folder and are compared here after it has ended.  A photo or a read is started when 5000 MB are free.  One that is ended by signal 9 (no memory) is not a result: it is
written to nothing and run again.  LIMIT: seconds for a read (1800).  KEEP=1 leaves the photos in S.
"""
import fcntl, hashlib, json, os, re, shutil, subprocess, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict({k: v for k, v in os.environ.items() if k not in ('S', 'PLACES')}, PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')


def wait():
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
        time.sleep(20)


def run(what, extra={}, **more):
    """-> exit, seconds, most MB.  Run again if it ended by signal 9."""
    for _ in range(6):
        wait()
        t = time.time()
        p = subprocess.Popen(what, env=ENV | extra, **more)
        late = False
        while True:
            pid, status, used = os.wait4(p.pid, os.WNOHANG)
            if pid:
                break
            if time.time() - t > float(os.environ.get('LIMIT', 1800)):
                p.kill()
                late, (_, status, used) = True, os.wait4(p.pid, 0)
                break
            time.sleep(.3)
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode != -9 or late:
            break
        print('ended by signal 9 (no memory): not a result; again', flush=True)
        time.sleep(30)
    return ('late' if late else p.returncode), round(time.time() - t), used.ru_maxrss // 1024


def trial(results, seed, size, screen, way, form, lens, count, *rest):
    reader = ([e[7:] for e in rest if e.startswith('reader=')] or ['read'])[0]
    more = [e for e in rest if not e.startswith('reader=')]
    d = os.path.join(os.path.abspath(os.environ['S']), '-'.join([seed, size, screen, way, form, lens, count] + more))
    names = [f'{i}.{"dng" if form == "raw" else "heic"}' for i in range(int(count))]
    lock = open(d + '.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)                                            # two lines that need the same photos: the second waits
    if not os.path.exists(f'{d}/taken'):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(f'{d}/given')
        with open(f'{d}/taking', 'w') as f:
            end, _, _ = run([sys.executable, f'{HERE}/camera.py', seed, size, screen, way, form, lens, ','.join(f'{d}/given/{n}' for n in names), f'{d}/truth'] + more, stdout=f, stderr=f, extra=dict(PLACES=d))
        if end:
            fcntl.flock(lock, fcntl.LOCK_UN)
            print('no photo:', open(f'{d}/taking').read()[-1500:], flush=True)
            return
        os.rename(f'{d}/taking', f'{d}/taken')
    fcntl.flock(lock, fcntl.LOCK_UN)
    out, notes = f'{d}/{reader}.bin', f'{d}/{reader}.said'
    if os.path.exists(out):
        os.remove(out)
    with open(notes, 'w') as f:
        end, seconds, most = run([sys.executable, f'{HERE}/{reader}.py', *names, out], stdout=f, stderr=f, cwd=f'{d}/given')
    said, made = open(notes).read(), [l.strip() for l in open(f'{d}/taken') if 'simulation' in l]
    same = os.path.exists(out) and open(out, 'rb').read() == open(f'{d}/truth', 'rb').read()
    looks = re.findall(r'first look: the known cells carry ([\d.]+) of their bits; red, green, blue (\[.*?\])', said)
    carried = [float(x) for x in re.findall(r'(?:s|MB)  carried: ([\d.]+)', said)]
    line = dict(simulated=True, seed=int(seed), size=size, screen=screen, way=way, form=form, lens=lens, photos=int(count), changed=more, reader=reader,
                version=hashlib.sha256(b''.join(open(os.path.join(HERE, f), 'rb').read() for f in (f'{reader}.py', '../trust/read.py', '../trust/judge.py', '../trust/maps.py', '../reader/read.py', '../reader/places.py', '../reader/lean.py'))).hexdigest()[:6],
                read='yes' if same else 'WRONG' if os.path.exists(out) else 'no', exit=end, first=[float(x) for x, _ in looks], colours=[json.loads(c) for _, c in looks],
                carried=carried, rounds=int((re.findall(r"'rounds': (\d+)", said) or [0])[-1]), cells=[float(x) for x in re.findall(r"'m': (?:np\.float64\()?([\d.]+)", said)],
                seconds=seconds, most_mb=most, made=made, end='' if same else said.strip()[-300:])
    with open(results, 'a') as f:
        f.write(json.dumps(line) + '\n')
    if os.environ.get('SAID'):
        os.makedirs(os.environ['SAID'], exist_ok=True)
        shutil.copy(notes, os.path.join(os.environ['SAID'], os.path.basename(d) + ('' if reader == 'read' else '-' + reader) + '.txt'))
    if not os.environ.get('KEEP'):
        for n in names:
            os.remove(f'{d}/given/{n}')
        os.remove(f'{d}/taken')
    print(seed, size, screen, way, form, lens, count, *rest, '|', line['read'], 'first', line['first'], line['colours'][:1], 'then', carried[-2:], line['rounds'], 'rounds', seconds, 's', most, 'MB', line['end'][-80:].replace('\n', ' / '), flush=True)


def key(x):
    return ' '.join([str(x['seed']), x['size'], x['screen'], x['way'], x['form'], x['lens'], str(x['photos'])] + x['changed'] + ([] if x['reader'] == 'read' else ['reader=' + x['reader']]))


def table(files):
    print('seed  size  screen  way      form      lens     photos  put in            reader  read   pixels a cell      first look          red    green  blue   best   rounds  seconds')
    for x in (json.loads(l) for f in files for l in open(f)):
        c = x['colours'][0] if x['colours'] else ['-'] * 3
        print(f"{x['seed']:<5} {x['size']:<5} {x['screen']:<7} {x['way']:<8} {x['form']:<9} {x['lens']:<8} {x['photos']:<7} {' '.join(x['changed']) or 'nothing':<17} {x['reader']:<7} {x['read']:<6} "
              f"{' '.join(f'{m:.2f}' for m in x['cells']):<18} {' '.join(f'{m:.3f}' for m in x['first']):<19} {'  '.join(str(v).ljust(5) for v in c)}  {max(x['carried'] + x['first'] or [0]):.3f}  {x['rounds']:<7} {x['seconds']}")


if __name__ == '__main__':
    if sys.argv[1] == 'table':
        table(sys.argv[2:])
    elif sys.argv[1] == 'list':
        jobs, results = sys.argv[2:]
        for l in open(jobs):
            if l.strip() and not l.startswith('#'):
                job = l.split()
                if os.path.exists(results) and any(key(json.loads(x)) == ' '.join(job) for x in open(results)):
                    continue
                claims = os.path.join(os.environ['S'], 'claims-' + os.path.basename(jobs))
                os.makedirs(claims, exist_ok=True)
                try:
                    os.mkdir(os.path.join(claims, hashlib.sha256(' '.join(job).encode()).hexdigest()[:16]))
                except FileExistsError:
                    continue
                trial(results, *job)
    else:
        trial(*sys.argv[1:])
