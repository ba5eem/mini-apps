"""The check's own whole reads: both readers, one straight after the other, on the same files.  SIMULATED photos; seconds and memory are measured, on a shared computer.

    S=folder python3 run.py LIST.jobs OUT.jsonl [old quick quick:4 ...]

Each line of the list is made once, read by each reader named (quick:4 is the quick one with another draw of the pixels it learns from), written down, and deleted.  A line that OUT has already is left out.
The readers get the photos' names and the name of a file to write, and are started in a folder that holds only the photos.  cpu: seconds the processor worked for the reader, with all it started.
worth: what the guesses for the coded bits carry by the true bytes, a share of a bit, with the best scaling (as ../lab/worth.py): "looks" after each look at all the pixels, "runs" before each try of the code."""
import glob, importlib.util, json, os, re, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
spec = importlib.util.spec_from_file_location('trial', os.path.join(STILL, 'anylens', 'check', 'trial.py'))
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)
make = trial.T.make
sys.path.append(os.path.join(STILL, 'nearer'))
import cellcode
READER = dict(old=os.path.join(STILL, 'anylens', 'read.py'), quick=os.path.join(HERE, '..', 'read.py'))


def worth(name, z):
    l = np.load(name).astype(np.float64) * z
    return round(float(max(1 - np.mean(np.logaddexp(0, -l * s)) / np.log(2) for s in (.7, .8, .9, 1, 1.12, 1.25))), 5)


def others(mine):
    said = subprocess.run(['ps', '-eo', 'pid,pcpu,args', '--no-headers'], capture_output=True, text=True).stdout.splitlines()
    return [re.sub(r'\s+', ' ', re.sub(r'\S*/(still/\S+)', r'\1', l.split(None, 2)[2]))[:60] for l in said if float(l.split()[1]) > 40 and int(l.split()[0]) not in mine]


def one(words, who, d, names):
    reader, _, dice = who.partition(':')
    keep, got = f'{d}/keep', f'{d}/{reader}.bin'
    shutil.rmtree(keep, ignore_errors=True)
    os.makedirs(keep)
    if os.path.exists(got):
        os.remove(got)
    env = dict(trial.T.ENV, DUMP=keep, **({'KEEP': os.environ['KEEP']} if 'KEEP' in os.environ else {}), **({'DICE': dice} if dice else {}))
    before, t = os.getloadavg()[0], time.time()
    with open(f'{d}/said', 'w') as f:
        p = subprocess.Popen([sys.executable, os.path.join(HERE, 'keep.py'), READER[reader], *names, got], stdout=f, stderr=f, cwd=f'{d}/given', env=env)
        time.sleep(4)
        busy = others([p.pid])
        _, status, used = os.wait4(p.pid, 0)
    code, said, truth = os.waitstatus_to_exitcode(status), open(f'{d}/said').read(), open(f'{d}/truth', 'rb').read()
    data = open(got, 'rb').read() if os.path.exists(got) else None
    z = 1 - 2.0 * np.asarray(cellcode.layout(words[1]).coded(truth), float)
    kept = lambda kind: [worth(f, z) for f in sorted(glob.glob(f'{keep}/*-{kind}.npy'))]
    row = dict(simulated=True, photo=' '.join(words), reader=who, read='no' if data is None else 'yes' if data == truth else 'WRONG', exit=code, rounds=int((re.findall(r"'rounds': (\d+)", said) or [-1])[-1]),
               cpu=round(used.ru_utime + used.ru_stime, 1), seconds=round(time.time() - t, 1), mb=used.ru_maxrss // 1024, load=[round(before, 1), round(os.getloadavg()[0], 1)], others=busy,
               first=[float(x) for x in re.findall(r'first look: the known cells carry (-?[\d.]+)', said)], looks=kept('look'), runs=kept('run'), when=time.strftime('%d %B %H:%M', time.gmtime()),
               said=re.findall(r'\d+ functions are quick ones.*', said), end=said.strip()[-200:] if data is None else '')
    shutil.rmtree(keep)
    return code, row, said


def main(jobs, out, *readers):
    readers = readers or ('old', 'quick')
    for k, l in enumerate(l.split('|')[0].split() for l in open(jobs) if l.strip() and not l.startswith('#')):
        done = [(x['photo'], x['reader']) for x in map(json.loads, open(out))] if os.path.exists(out) else []
        todo = [r for r in (readers if k % 2 else readers[::-1]) if (' '.join(l), r) not in done]
        if not todo:
            continue
        d = os.path.join(os.path.abspath(os.environ['S']), '-'.join(l))
        names = make(d, l)
        if names is None:
            continue
        for who in todo:
            for _ in range(5):
                while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read())[1]) < 3500 * 1024:
                    time.sleep(10)
                code, row, said = one(l, who, d, names)
                if code != -9:
                    break
                print('signal 9: no result, again', flush=True)
            with open(out, 'a') as f:
                f.write(json.dumps(row) + '\n')
            if 'LOGS' in os.environ:
                open(os.path.join(os.environ['LOGS'], '-'.join(l) + '.' + who.replace(':', '-') + '.txt'), 'w').write(said)
            print(row['when'][-5:], row['photo'], who, '|', row['read'], row['rounds'], 'rounds', row['cpu'], 's cpu', row['seconds'], 's', row['mb'], 'MB, load', row['load'], 'first', row['first'], 'looks', row['looks'][-1:], 'runs', row['runs'][:2], row['runs'][-1:], flush=True)
        if not os.environ.get('LEAVE'):
            shutil.rmtree(d)


if __name__ == '__main__':
    main(*sys.argv[1:])
