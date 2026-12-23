"""Whole trials with rough.py's camera: a code of fresh random bytes, a photo (or several), a read by a program that is given nothing else.
SIMULATION ONLY.

    python3 trial.py RESULTS.jsonl FOLDER SCREEN CAMERA RUNG [photos=1] [kind=heic|dng] [name=value ...]

FOLDER: whose reader and whose codes, nearer or finer or final.  One line of RESULTS.jsonl for every trial, read or not.
"""
import json, os, re, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
results, folder, screen, camera, rung = sys.argv[1:6]
more = dict(e.split('=') for e in sys.argv[6:])
photos, kind = int(more.pop('photos', 1)), more.pop('kind', 'heic')
env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', CAMERA_OF='finer' if folder == 'finer' else 'nearer')
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    names, out, truth = [f'{d}/p{i}.{kind}' for i in range(photos)], f'{d}/out', f'{d}/truth'
    made = subprocess.run([sys.executable, f'{HERE}/rough.py', rung, ','.join(names), truth, screen, camera] + [f'{k}={v}' for k, v in more.items()], capture_output=True, text=True, env=env)
    if made.returncode:
        sys.exit(made.stderr[-1500:])
    t = time.time()
    try:
        ran = subprocess.run([sys.executable, f'{HERE}/../{folder}/read.py'] + names + [out], capture_output=True, text=True, env=env, timeout=1500)
        said = ran.stdout + ran.stderr
    except subprocess.TimeoutExpired as e:
        said = (e.stdout or b'').decode() + 'stopped after 1500 s'
    same = os.path.exists(out) and open(out, 'rb').read() == open(truth, 'rb').read()
    line = dict(reader=folder, screen=screen, camera=camera, rung=rung, bytes=os.path.getsize(truth), kind=kind, photos=photos, changed=more,
                read='yes' if same else 'WRONG' if os.path.exists(out) else 'no', known_wrong=re.findall(r'known cells wrong (\[[^\]]*\])', said)[-3:],
                carried=[float(x) for x in re.findall(r'(?:carried:|known cells carry|judged together:) ([\d.]+)', said)], seconds=round(time.time() - t),
                made=[l.strip() for l in made.stdout.splitlines() if l.startswith('  ')], end=said.strip().splitlines()[-1][:200] if said.strip() else '')
    open(results, 'a').write(json.dumps(line) + '\n')
    print(f"{folder} {screen} {camera} {rung} {kind} x{photos} {more} {line['read']} carried {line['carried']} wrong {line['known_wrong'][-1:]} {line['seconds']} s  {[m for m in line['made'] if m.startswith('bands')]} {line['end'] if not same else ''}", flush=True)
