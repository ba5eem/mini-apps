"""Whole trials: a code of fresh random bytes, a pretend close-up photo (or several), a read in a program that is given the files and
nothing else.  SIMULATION ONLY.

    python3 trial.py RESULTS.jsonl SCREEN CAMERA RUNG [photos=1] [kind=heic|dng] [cells=750] [name=value ...]      the names are close.py's
"""
import json, os, re, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
results, screen, camera, rung = sys.argv[1:5]
more = dict(e.split('=') for e in sys.argv[5:])
photos, kind, cells = int(more.pop('photos', 1)), more.pop('kind', 'heic'), more.pop('cells', '750')
env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', CELLS=cells)
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    names, out, truth = [f'{d}/p{i}.{kind}' for i in range(photos)], f'{d}/out', f'{d}/truth'
    made = subprocess.run([sys.executable, f'{HERE}/close.py', rung, ','.join(names), truth, screen, camera] + [f'{k}={v}' for k, v in more.items()], capture_output=True, text=True, env=env)
    if made.returncode:
        sys.exit(made.stderr[-1500:])
    t = time.time()
    try:
        ran = subprocess.run([sys.executable, f'{HERE}/read.py'] + names + [out], capture_output=True, text=True, env=env, timeout=2400)
        said = ran.stdout + ran.stderr
    except subprocess.TimeoutExpired as e:
        said = (e.stdout or b'').decode() + 'stopped after 2400 s'
    same = os.path.exists(out) and open(out, 'rb').read() == open(truth, 'rb').read()
    line = dict(screen=screen, camera=camera, rung=rung, cells=int(cells), bytes=os.path.getsize(truth), kind=kind, photos=photos, changed=more, read='yes' if same else 'WRONG' if os.path.exists(out) else 'no',
                looks=[l.split('s  ', 1)[1] for l in said.splitlines() if 'holds after' in l], known_wrong=re.findall(r'(?:guesses|again): known cells wrong (\[.*?\])', said),
                carried=[float(x) for x in re.findall(r'known cells carry ([\d.]+)', said)], seconds=round(time.time() - t),
                made=[l.strip() for l in made.stdout.splitlines() if '(simulation)' in l], end=said.strip().splitlines()[-1][:300] if not same else '')
    open(results, 'a').write(json.dumps(line) + '\n')
    print(json.dumps(line), flush=True)
