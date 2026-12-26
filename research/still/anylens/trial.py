#!/usr/bin/env python3
"""Whole reads of pretend photos by the reader of this folder, or by the ones before it.  SIMULATION ONLY.

    S=folder python3 trial.py LIST.jobs OUT.jsonl        every line of a list, one after another, that OUT has not got yet

A line of a list, with one or more readers at its end (reader=new is the one of this folder, reader=old is ../trust/read.py, by way of ../raw/read.py which only says more):
  SEED SIZE SCREEN WAY raw|ordinary LENS PHOTOS [name=value ...] reader=..        a photo of ../raw/check/harsher.py (../raw/camera.py with two limits taken off), as ../raw/check/trial.py makes them.
                                                                                  barrel=0 bow=-10 mix=.3 of bends.py stands here for the bend with these words
  SEED SIZE SCREEN PHONE PHOTOS LENS [name=value ...] reader=..                   an ordinary photo of ../zoom/check/, as ../recount/trial.py makes them
All readers of a line get the same files.  The rules are those of the two older programs: the reader is started in a folder that holds the photos and nothing else, the true bytes lie elsewhere
and are compared after it has ended, 5000 MB must be free, one that is ended by signal 9 is no result and is run again.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')
ENV = dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
READERS = dict(new=os.path.join(HERE, 'read.py'), old=os.path.join(STILL, 'raw', 'read.py'), inwards=os.path.join(STILL, 'raw', 'check', 'inwards.py'))


def run(what, **more):
    """-> exit, seconds, most MB.  Run again if it was ended by signal 9."""
    for _ in range(6):
        while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 5000 * 1024:
            time.sleep(15)
        t = time.time()
        p = subprocess.Popen(what, **more)
        late = False
        while True:
            pid, status, used = os.wait4(p.pid, os.WNOHANG)
            if pid:
                break
            if time.time() - t > float(os.environ.get('LIMIT', 3600)):
                p.kill()
                late, (_, status, used) = True, os.wait4(p.pid, 0)
                break
            time.sleep(.3)
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode != -9 or late:
            return ('late' if late else p.returncode), round(time.time() - t), used.ru_maxrss // 1024
        print('ended by signal 9 (no memory): not a result; again', flush=True)
        time.sleep(30)
    sys.exit('six times no memory')


def make(d, words):
    """The photos of a line -> their names.  They lie in d/given, the true bytes in d/truth."""
    names = []
    if not os.path.exists(f'{d}/taken'):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(f'{d}/given')
        if words[4] in ('raw', 'ordinary'):
            seed, size, screen, way, form, lens, count, *more = words
            names = [f'{d}/given/{i}.{"dng" if form == "raw" else "heic"}' for i in range(int(count))]
            what = [sys.executable, os.path.join(HERE, 'bends.py'), seed, size, screen, way, form, lens, ','.join(names), f'{d}/truth', *more]
        else:
            seed, size, screen, phone, count, lens, *more = words
            what = [sys.executable, os.path.join(STILL, 'zoom', 'check', 'trial.py'), 'make', d, seed, size, screen, phone, count, lens, *more]
        with open(f'{d}/taking', 'w') as f:
            end, _, _ = run(what, stdout=f, stderr=f, env=dict(ENV, PLACES=d))
        if end:
            print('no photo:', ' '.join(words), open(f'{d}/taking').read()[-800:], flush=True)
            return None
        os.rename(f'{d}/taking', f'{d}/taken')
    return sorted(os.listdir(f'{d}/given'))


def main(jobs, out):
    for l in open(jobs):
        if not l.strip() or l.startswith('#'):
            continue
        words = [w for w in l.split() if not w.startswith('reader=')]
        d = os.path.join(os.path.abspath(os.environ['S']), '-'.join(words))
        for reader in [w[7:] for w in l.split() if w.startswith('reader=')]:
            name = ' '.join(words)
            if os.path.exists(out) and any((x['photo'], x['reader']) == (name, reader) for x in map(json.loads, open(out))):
                continue
            names = make(d, words)
            if names is None:
                break
            result, notes = f'{d}/{reader}.bin', f'{d}/{reader}.said'
            if os.path.exists(result):
                os.remove(result)
            with open(notes, 'w') as f:
                end, seconds, most = run([sys.executable, READERS[reader], *names, result], stdout=f, stderr=f, cwd=f'{d}/given', env=ENV)
            said = open(notes).read()
            got = open(result, 'rb').read() if os.path.exists(result) else None
            numbers = lambda what: [float(x) for x in re.findall(what, said)]
            line = dict(simulated=True, photo=name, reader=reader, read='no' if got is None else 'yes' if got == open(f'{d}/truth', 'rb').read() else 'WRONG', exit=end,
                        first=numbers(r'first look: the known cells carry (-?[\d.]+)'), carried=numbers(r'(?:s|MB)  carried: ([\d.]+)'), rounds=int((re.findall(r"'rounds': (\d+)", said) or [0])[-1]),
                        frames=re.findall(r'frame: (.*)', said), found_by='find.py' if 'looking for bent sides' in said else 'usual', cells=numbers(r"'m': (?:np\.float64\()?([\d.]+)"),
                        seconds=seconds, most_mb=most, end=said.strip()[-300:])
            with open(out, 'a') as f:
                f.write(json.dumps(line) + '\n')
            print(time.strftime('%H:%M'), name, reader, '|', line['read'], 'first', line['first'], 'then', line['carried'][-2:], line['rounds'], 'rounds', seconds, 's', most, 'MB', '' if got else line['end'][-160:].replace('\n', ' / '), flush=True)
        if not os.environ.get('KEEP') and os.path.exists(f'{d}/given'):
            shutil.rmtree(f'{d}/given')
            os.path.exists(f'{d}/taken') and os.remove(f'{d}/taken')


if __name__ == '__main__':
    main(*sys.argv[1:])
