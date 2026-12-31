"""The readers side by side on the very same photo files.  SIMULATED photos; seconds and memory are measured, on a shared computer.

    S=/folder/of/the/photos python3 compare.py LIST.jobs OUT.jsonl

A line of the list:  folder with given/ and truth | readers, each with :draw if another draw of the pixels is wanted, and :draw:9 or :draw:-9 if keep.py's BETTER is | what I expect.   A line that OUT has already is left out, so it goes on where it
stopped.  A reader gets the photos' names and the name of a file to write, and is started in given/.  cpu: seconds the processor worked for the reader.  worth: what the guesses for the coded bits carry
by the true bytes, a share of a bit, with the best scaling: "looks" after each look at all the pixels, "runs" before each try of the code.  ask: the share that size needs to be read."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.append(os.path.join(STILL, 'final'))
READER = {n: os.path.join(STILL, *p.split('/')) for n, p in dict(whole='whole/read.py', joint='joint/read.py', rawjoint='joint/raw-read.py', anylens='anylens/read.py', stronger='stronger/read.py').items()}
S, ENV = os.environ['S'], dict({k: v for k, v in os.environ.items() if k not in ('S', 'LOGS')}, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
Z = {}


def bits(size, truth):
    if size == 'z100':                                                    # ../../stronger/ knows it; asked in a program of its own, so that nothing here depends on the order of loading
        t = ("import sys; sys.argv=['x']; sys.path.insert(0, %r); import importlib.util as u, numpy as np; s=u.spec_from_file_location('x', %r); m=u.module_from_spec(s); sys.modules['x']=m; s.loader.exec_module(m);"
             "import cellcode; np.save(%r, np.asarray(cellcode.layout('z100').coded(open(%r,'rb').read()), np.int8))")
        out = os.path.join(WORK, 'z.npy')
        subprocess.check_call([sys.executable, '-c', t % (os.path.join(STILL, 'final'), READER['stronger'], out, truth)], env=ENV, stdout=subprocess.DEVNULL)
        return 1 - 2.0 * np.load(out)
    import cellcode
    return 1 - 2.0 * np.asarray(cellcode.layout(size).coded(open(truth, 'rb').read()), float)


def worth(name, z):
    l = np.load(name).astype(np.float64) * z
    return round(float(max(1 - np.mean(np.logaddexp(0, -l * s)) / np.log(2) for s in (.7, .8, .9, 1, 1.12, 1.25))), 5)


def others(mine):
    said = subprocess.run(['ps', '-eo', 'pid,pcpu,args', '--no-headers'], capture_output=True, text=True).stdout.splitlines()
    return [re.sub(r'\s+', ' ', re.sub(r'(?<![\w.])/(?:[\w.@=+-]+/)+', '', l.split(None, 2)[2]))[:60] for l in said if float(l.split()[1]) > 40 and int(l.split()[0]) not in mine]      # names only, no paths


def one(d, who):
    reader, dice, better = (who.split(':') + ['', ''])[:3]
    keep, got = os.path.join(WORK, 'keep'), os.path.join(WORK, 'out.bin')
    shutil.rmtree(keep, ignore_errors=True)
    os.makedirs(keep)
    if os.path.exists(got):
        os.remove(got)
    names, before, t = sorted(os.listdir(f'{d}/given')), os.getloadavg()[0], time.time()
    with open(f'{WORK}/said', 'w') as f:
        p = subprocess.Popen([sys.executable, os.path.join(HERE, 'keep.py'), READER[reader], *names, got], stdout=f, stderr=f, cwd=f'{d}/given', env=dict(ENV, DUMP=keep, **({'DICE': dice} if dice else {}), **({'BETTER': better} if better else {})))
        time.sleep(4)
        busy = others([p.pid])
        _, status, used = os.wait4(p.pid, 0)
    code, said = os.waitstatus_to_exitcode(status), open(f'{WORK}/said').read()
    truth, size = f'{d}/truth', re.search('p100|k100|z100', os.path.basename(d)).group(0)
    data = open(got, 'rb').read() if os.path.exists(got) else None
    z = Z.setdefault(d, bits(size, truth)) if glob.glob(f'{keep}/*.npy') else None
    kept = lambda kind: [worth(f, z) for f in sorted(glob.glob(f'{keep}/*-{kind}.npy'))]
    row = dict(simulated=True, mark=MARK if reader == 'whole' else '', photo=os.path.relpath(d, S), size=size, photos=len(names), reader=who, read='no' if data is None else 'yes' if data == open(truth, 'rb').read() else 'WRONG', exit=code,
               rounds=int((re.findall(r"'rounds': (\d+)", said) or re.findall(r'round (\d+):', said) or [-1])[-1]), cpu=round(used.ru_utime + used.ru_stime, 1), seconds=round(time.time() - t, 1), mb=used.ru_maxrss // 1024,
               load=[round(before, 1), round(os.getloadavg()[0], 1)], others=busy, first=[float(x) for x in re.findall(r'first look: the known cells carry (-?[\d.]+)', said)], looks=kept('look'), runs=kept('run'),
               when=time.strftime('%d %B %H:%M', time.gmtime()), end=re.sub(r'\S*/still/', '', said.strip()[-200:]) if data is None else '')
    return code, row, said


jobs, out = sys.argv[1:]
part, parts = map(int, os.environ.get('PART', '0/1').split('/'))           # PART=1/2: every second line, for two of these side by side
WORK = os.path.join(S, 'whole', f'compare-{os.path.basename(out).split(".")[0]}-{part}')
MARK = hashlib.sha256(b''.join(open(os.path.join(HERE, '..', f), 'rb').read() for f in ('read.py', 'swift.py', 'fine.c', 'light.c'))).hexdigest()[:12]      # which version of ../read.py it was
os.makedirs(WORK, exist_ok=True)
for k, line in enumerate(l for l in open(jobs) if l.strip() and not l.startswith('#')):
    if k % parts != part:
        continue
    name, readers = [w.strip() for w in line.split('|')[:2]]
    for who in readers.split():
        done = [(x['photo'], x['reader']) for x in map(json.loads, open(out))] if os.path.exists(out) else []
        if (name, who) in done:
            continue
        for _ in range(5):
            while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 3500 * 1024:
                time.sleep(10)
            code, row, said = one(os.path.join(S, name), who)
            if code != -9:
                break
            print('signal 9: no result, again', flush=True)
        with open(out, 'a') as f:
            f.write(json.dumps(row) + '\n')
        if 'LOGS' in os.environ:
            open(os.path.join(os.environ['LOGS'], name.replace('/', '-') + '.' + who.replace(':', '-') + '.txt'), 'w').write(said)
        print(row['when'][-5:], name, who, '|', row['read'], row['rounds'], 'rounds', row['cpu'], 's cpu', row['mb'], 'MB, load', row['load'], 'looks', row['looks'][-1:], 'runs', row['runs'][:2], row['runs'][-1:], flush=True)
