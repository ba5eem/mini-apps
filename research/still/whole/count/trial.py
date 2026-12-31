#!/usr/bin/env python3
"""Runs the count: makes the photos of each hold and gives them to ../read.py.  SIMULATION ONLY.

    W=folder [STILL=copy of ../../] python3 trial.py HOLDS.jsonl OUT.jsonl [PART [LAST]]        (PART: main, harsher, numbers, nearer; LAST: no round after this one)  two of these may work side by side; each goes on where the count stopped

For each hold: the first photo alone; if it is not read, the first two; if they are not, all three.  Where the lot said so ("singles"), the second and the third photo are also read each by itself, whatever came before.
A photo hangs on the number of its hold and on nothing that was read before, so the second and the third are made only when it comes to them.  One line for each read, written when it ends.  The reader is a program of its own.  It is started in an empty folder that holds the photos of that read and nothing else, with nothing told about them.  When it has
ended, its bytes are laid beside the true ones.  A read or a photo that a signal ended (no memory) is no result: it is written down as such and done again.  W/stop, a file: no new hold is begun."""
import fcntl, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.environ.get('STILL') or os.path.abspath(os.path.join(HERE, '..', '..'))
W, READER = os.environ['W'], os.path.join(STILL, 'whole', 'read.py')
ENV = dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
MARK = hashlib.sha256(b''.join(open(os.path.join(STILL, 'whole', f), 'rb').read() for f in ('read.py', 'swift.py', 'fine.c', 'light.c'))).hexdigest()[:12]        # as ../lab/compare.py marks a version


def room(mb):
    while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < mb * 1024:
        time.sleep(10)


def run(what, limit, **more):
    """-> exit (a minus: the signal), seconds by the clock, seconds of the processor, most MB"""
    t, p, late = time.time(), subprocess.Popen(what, **more), False
    while True:
        pid, status, used = os.wait4(p.pid, os.WNOHANG)
        if pid:
            break
        if time.time() - t > limit and not late:
            p.kill()
            late = True
        time.sleep(.2)
    p.returncode = os.waitstatus_to_exitcode(status)
    return 'late' if late else p.returncode, round(time.time() - t), round(used.ru_utime + used.ru_stime), used.ru_maxrss >> 10


def write(out, line):
    with open(out, 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(line) + '\n')


def lines(out):
    return [json.loads(l) for l in open(out)] if os.path.exists(out) else []


def photo(holds, out, h, n):
    """The n-th photo of the hold, made if it is not there yet."""
    d = f'{W}/photos/{h["seed"]}'
    os.makedirs(d, exist_ok=True)
    for _ in range(8):
        if os.path.exists(f'{d}/notes-{n}'):
            return
        room(5500 if h['camera'] == 'first' else 4000)
        with open(f'{d}/making', 'w') as f:
            end, s, cpu, mb = run([sys.executable, os.path.join(HERE, 'camera.py'), holds, str(h['seed']), d, str(n)], 3000, stdout=f, stderr=f, env=dict(ENV, STILL=STILL))
        if end == 0:
            print(time.strftime('%H:%M'), h['seed'], f'photo {n + 1} made', s, 's', mb, 'MB', flush=True)
            continue
        print(time.strftime('%H:%M'), h['seed'], 'no photo, exit', end, open(f'{d}/making').read()[-600:], flush=True)
        write(out + '.stopped', dict(seed=h['seed'], what=f'photo {n + 1}', exit=end, when=time.strftime('%d %B %H:%M', time.gmtime())))
        time.sleep(30)
    sys.exit(f'{h["seed"]}: eight times no photo')


def read(holds, out, h, which):
    d = f'{W}/photos/{h["seed"]}'
    for n in which:
        photo(holds, out, h, n)
    name = f'{h["seed"]}-' + ''.join(str(n + 1) for n in which)
    for _ in range(8):
        room(3000)
        with tempfile.TemporaryDirectory(dir=f'{W}/tmp') as t:
            os.mkdir(f'{t}/given')
            for k, n in enumerate(which):
                shutil.copy(f'{d}/{n}.heic', f'{t}/given/{k}.heic')
            before = os.getloadavg()[0]
            with open(f'{t}/said', 'w') as f:
                end, s, cpu, mb = run([sys.executable, READER, *(f'{k}.heic' for k in range(len(which))), f'{t}/out.bin'], 3000, stdout=f, stderr=f, cwd=f'{t}/given', env=dict(ENV, KEEP=f'{W}/kept'))
            said = open(f'{t}/said').read().replace(t, '')
            got = open(f'{t}/out.bin', 'rb').read() if os.path.exists(f'{t}/out.bin') else None
        if isinstance(end, int) and end < 0:
            write(out + '.stopped', dict(seed=h['seed'], what=name, exit=end, when=time.strftime('%d %B %H:%M', time.gmtime())))
            print(name, 'ended by signal', -end, flush=True)
            time.sleep(30)
            continue
        break
    else:
        sys.exit(f'{name}: eight times ended by a signal')
    open(f'{W}/said/{name}.txt', 'w').write(said)
    truth, notes = open(f'{d}/truth', 'rb').read(), {n: json.load(open(f'{d}/notes-{n}')) for n in which}
    asked = said.split('round 1:')[0]
    votes, looks = re.findall(r'the known cells carry ([\d.]+), before ([\d.]+): (kept|not kept)', asked), [float(x) for x in re.findall(r'carried: ([\d.]+) \(rate', asked)]
    line = dict(simulated=True, seed=h['seed'], part=h['part'], screen=h['screen'], camera=h['camera'], photos=[n + 1 for n in which], read='no' if got is None else 'yes' if got == truth else 'WRONG', exit=end,
                size_found=re.findall(r'code (\w+), \d quarter', said)[-1:], first=[float(x) for x in re.findall(r'first look: the known cells carry (-?[\d.]+)', said)],
                asked=float(votes[-1][0 if votes[-1][2] == 'kept' else 1]) if votes else looks[-1] if looks else None, best=max([float(x) for x in re.findall(r'carried: ([\d.]+) \(rate [\d.]+\) in round', said)] or [0]) or None,
                rounds=int((re.findall(r"'rounds': (\d+)", said) or re.findall(r'round (\d+):', said) or [-1])[-1]), again='that vote was narrow' in said, bent='looking for bent sides' in said, seconds=s, cpu=cpu, mb=mb,
                load=[round(before, 1), round(os.getloadavg()[0], 1)], pixels_a_cell=[notes[n]['pixels_a_cell'] for n in which], mark=MARK, when=time.strftime('%d %B %H:%M', time.gmtime()), end='' if got else said.strip()[-160:], made=[notes[n] for n in which])
    write(out, line)
    print(time.strftime('%H:%M'), name, h['part'], h['screen'], '|', line['read'], 'first', line['first'], 'asked', line['asked'], 'best', line['best'], line['rounds'], 'rounds', s, 's', mb, 'MB, load', line['load'][1], 'px', line['pixels_a_cell'], flush=True)
    return line


def mine(seed):
    """One hold, one worker.  A claim whose worker is gone is taken over."""
    at = f'{W}/claims/{seed}'
    try:
        f = os.open(at, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        who = open(at).read().strip()
        if not who or os.path.exists(f'/proc/{who}') and b'trial.py' in open(f'/proc/{who}/cmdline', 'rb').read():
            return False
        os.remove(at)
        return mine(seed)
    os.write(f, str(os.getpid()).encode())
    os.close(f)
    return True


def main(holds, out, part='', last=99):
    for k in ('photos', 'said', 'tmp', 'claims', 'kept'):
        os.makedirs(f'{W}/{k}', exist_ok=True)
    for h in map(json.loads, open(holds)):
        if part and h['part'] != part or h['round'] > int(last):
            continue
        if os.path.exists(f'{W}/stop'):
            print('told to stop', flush=True)
            return
        have = lambda which: next((x for x in lines(out) if x['seed'] == h['seed'] and x['photos'] == [n + 1 for n in which]), None)
        if os.path.exists(f'{W}/done/{h["seed"]}') or not mine(h['seed']):
            continue
        for which in ((0,), (0, 1), (0, 1, 2)):
            if (have(which) or read(holds, out, h, which))['read'] == 'yes':
                break
        for which in ((1,), (2,)) if h['singles'] else ():
            have(which) or read(holds, out, h, which)
        os.makedirs(f'{W}/done', exist_ok=True)
        open(f'{W}/done/{h["seed"]}', 'w').close()


if __name__ == '__main__':
    main(*sys.argv[1:])
