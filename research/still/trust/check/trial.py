#!/usr/bin/env python3
"""Attacks on ../read.py: fresh pretend photos (take.py), then ../../reader/, ../ and, where it can, ../../crooked/ on the same files, each shut in.  SIMULATION ONLY.

    S=folder python3 trial.py OUT.jsonl READER[,READER] KIND SEED SIZE SCREEN COUNT ENDING [name=value ...]
    S=folder python3 trial.py list LIST.jobs OUT.jsonl                every line of a list (READERS KIND SEED ...); what is in OUT already is left out
    python3 trial.py table OUT.jsonl

It leans on ../../reader/check/trial.py: each reader is a program of its own in a file system of its own (needs root), with an empty disk over this whole
repository and over the folder with the truth, an empty environment, a new folder for temporary files, and strace listing every file it opens and every connection.
It is started when 5000 MB are free, and again if it ended by signal 9.  LIMIT: seconds for a read (900).  PURE=1 runs read.py itself, without watch.py round it.
READER trust-word-word is ../read.py with OFF="word word" set: some of its steps left out.  READER nolimit is ../read.py with ../lab/judge-count.py, the version of the
maker's count: the new steps for every photo, also under 5.2 camera pixels to a cell.
"""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
os.environ.setdefault('S', '/tmp')
spec = importlib.util.spec_from_file_location('before', f'{STILL}/reader/check/trial.py')
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
B.FOLDERS = B.FOLDERS + ['trust']
ALL = 'nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4'.split()
OWN = dict(reader=('reader/read.py', 'reader/places.py', 'reader/lean.py'), crooked=('crooked/read.py',))
OWN['trust'] = ('trust/read.py', 'trust/judge.py', 'trust/maps.py') + OWN['reader']
OWN['nolimit'] = ('trust/read.py', 'trust/lab/judge-count.py', 'trust/maps.py') + OWN['reader']


def lay_out():
    B.lay_out()
    os.makedirs(f'{B.code}/still/nolimit', exist_ok=True)
    for f, to in (('read.py', 'read.py'), ('maps.py', 'maps.py'), ('lab/judge-count.py', 'judge.py')):
        shutil.copy(f'{STILL}/trust/{f}', f'{B.code}/still/nolimit/{to}')
    t = open(f'{STILL}/reader/check/watch.py').read()
    old = "if which == 'reader':\n    K = m.places.Known"
    assert t.count(old) == 1
    open(f'{B.code}/watch.py', 'w').write(t.replace(old, "if which in ('reader', 'trust', 'nolimit'):\n    K = sys.modules['places'].Known"))


def read(reader, d, photos):
    which, *off = reader.split('-')
    notes, out, tmp, trace = (f'{d}/{reader}{e}' for e in ('', '.bin', '.tmp', '.trace'))
    for n in (notes, tmp):
        shutil.rmtree(n, ignore_errors=True)
        os.makedirs(n)
    if os.path.exists(out):
        os.remove(out)
    what = f"'{B.code}/still/{which}/read.py' {' '.join(photos)} '{out}'" if os.environ.get('PURE') else f"'{B.code}/watch.py' {which} '{notes}' '{out}' {' '.join(photos)}"
    limit = float(os.environ.get('LIMIT', 900))
    shut = f"mount -t tmpfs none '{B.REPO}' && mount -t tmpfs none '{B.S}/truth' && cd '{d}/given' && exec env -i PATH=\"$PATH\" HOME='{tmp}' TMPDIR='{tmp}' OFF='{' '.join(off)}' OPENBLAS_NUM_THREADS=1 " \
           f"OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 timeout -s KILL {limit} strace -f --seccomp-bpf -qq -e trace=open,openat,connect,execve -o '{trace}' python3 {what}"
    for turn in range(4):
        B.wait()
        t = time.time()
        with open(f'{d}/{reader}.said', 'w') as f:
            p = subprocess.Popen(['unshare', '-m', 'bash', '-c', shut], stdout=f, stderr=f)
            _, status, used = os.wait4(p.pid, 0)
        took, end = time.time() - t, os.waitstatus_to_exitcode(status)
        p.returncode, late = end, took > limit - 1
        if end not in (-9, 137) or late:
            break
        print(reader, 'ended by signal 9, not a result; again', flush=True)
    return dict(exit=end, seconds=round(took), most_mb=used.ru_maxrss // 1024, late=late)


def trial(results, readers, kind, seed, size, screen, count, ending, *more):
    lay_out()
    os.makedirs(f'{B.S}/truth', exist_ok=True)
    name = '-'.join([kind, seed, size, screen, count] + list(more))
    d, truth, places, names = f'{B.S}/{name}', f'{B.S}/truth/{name}', f'{B.S}/truth/{name}.places', [f'{i}.{ending}' for i in range(int(count))]
    words = [x for e in more for x in (ALL if e == 'all' else [e])]
    if not os.path.exists(f'{d}/taken'):
        os.makedirs(f'{d}/given', exist_ok=True)
        B.wait()
        r = subprocess.run([sys.executable, f'{HERE}/take.py', kind, seed, size, screen, count, ending, f'{d}/given', truth, places] + words, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        if r.returncode:
            print(name, 'NO PHOTO', r.stderr[-1500:], flush=True)
            return
        open(f'{d}/taken', 'w').write(r.stdout)
    turn = int(float(dict(e.split('=') for e in words if '=' in e).get('turn', 0)))
    for reader in readers:
        ran = read(reader, d, names)
        said, out, notes, which = open(f'{d}/{reader}.said').read(), f'{d}/{reader}.bin', f'{d}/{reader}', reader.split('-')[0]
        verdict = 'no' if not os.path.exists(out) else 'yes' if open(out, 'rb').read() == open(truth, 'rb').read() else 'WRONG BYTES'
        seen, odd = B.opened(f'{d}/{reader}.trace')
        line = dict(simulated=True, kind=kind, seed=int(seed), size=size, screen=screen, photos=int(count), ending=ending, changed=list(more), reader=reader,
                    version=hashlib.sha256(b''.join(open(f'{STILL}/{f}', 'rb').read() for f in OWN[which])).hexdigest()[:6], pure=bool(os.environ.get('PURE')), read=verdict, **ran,
                    carried=None if os.environ.get('PURE') else B.carried(notes, B.bits_of(size, truth)),
                    rounds=len(set(re.findall(r'round (\d+):', said))) if which == 'crooked' else int((re.findall(r"'rounds': (\d+)", said) or [0])[-1]),
                    map=B.slips(notes, places, turn), votes=re.findall(r'    (.*?): the cells held back .*?\((.*?) sigma\): (.*)', said), opened=seen, other=odd,
                    end=said.strip().replace(B.S, '')[-300:], made=[l.strip() for l in open(f'{d}/taken') if 'simulation' in l])
        open(results, 'a').write(json.dumps(line) + '\n')
        print(name, '|', reader, verdict, line['carried'], line['rounds'], 'rounds', ran, 'opened', len(seen), odd, '' if verdict == 'yes' else line['end'][-160:].replace('\n', ' / '), flush=True)
        shutil.rmtree(f'{d}/{reader}.tmp', ignore_errors=True)


def table(results):
    print('seed  size  screen  taken          photos  put in                               reader    version  read  before  asked  best   rounds  seconds  most MB  map: before a guess  at the end')
    for x in map(json.loads, open(results)):
        c, m = x['carried'] or {}, [[s for s in p if s.get('step') == 'guess'] for p in x['map'] or []]
        n = lambda k: f'{c[k]:.3f}' if c.get(k) is not None else '-'
        m = [f"{p[0]['off']:.3f} {p[0]['worst']:.2f}{'':<11}{p[-1]['off']:.3f} {p[-1]['worst']:.2f}" for p in m if p]
        kind = {'close': 'close', 'other': 'other camera', 'mixed': 'near and far'}.get(x['kind'], '20 cm ' + x['kind']) + ('' if x['ending'] == 'heic' or 'raw' in x['kind'] else ' ' + {'dng': 'raw'}.get(x['ending'], x['ending']))
        row = (f"{x['seed']:<5} {x['size']:<5} {x['screen']:<7} {kind:<14} {x['photos']:<7} {' '.join(x['changed']) or 'nothing':<36} {x['reader']:<9} {x['version']:<8} {x['read']:<5} {n('first'):<7} {n('asked'):<6} {n('best'):<6} "
               f"{x['rounds']:<7} {str(x['seconds']) + ('*' if x['late'] else ''):<8} {x['most_mb']:<8} ")
        print(row + (m[0] if m else '-'))
        for p in m[1:]:
            print(' ' * len(row) + p)


if __name__ == '__main__':
    if sys.argv[1] == 'table':
        table(sys.argv[2])
    elif sys.argv[1] == 'list':
        jobs, results = sys.argv[2:]
        for l in open(jobs):
            if l.strip() and not l.startswith('#'):
                readers, *job = l.split()
                done = [json.loads(x) for x in open(results)] if os.path.exists(results) else []
                same = lambda x: [x['kind'], str(x['seed']), x['size'], x['screen'], str(x['photos']), x['ending']] + x['changed'] == job
                left = [r for r in readers.split(',') if not any(x['reader'] == r and same(x) for x in done)]
                if left:
                    trial(results, left, *job)
    else:
        trial(sys.argv[1], sys.argv[2].split(','), *sys.argv[3:])
