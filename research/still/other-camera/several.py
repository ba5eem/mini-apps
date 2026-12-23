"""Like trial.py, for several photos of the same code that are not alike, read together.  Simulated.

    python3 several.py results.jsonl NOTE mild|careful|middle tablet|laptop "setting=value ..." "setting=value ..." ...

One photo for each group of settings, each held a little differently.
"""
import json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'nearer')]
import numpy as np
import camera, cellcode                                                                  # noqa: E402

results, note, kind, screen, *groups = sys.argv[1:]
seed = int.from_bytes(os.urandom(6), 'big')
rng = np.random.default_rng(seed)
truth = os.urandom(cellcode.layout('p100').nbytes)
code, facts, used, t0 = cellcode.make('p100', truth), [], [], time.time()
with tempfile.TemporaryDirectory(dir=os.environ.get('PHOTOS')) as d:
    names, out = [], os.path.join(d, 'out.bin')
    for g in groups:
        while True:
            hold, s = camera.draw(rng, 'careful'), camera.draw(rng, kind)
            if kind == 'middle':                                                          # held differently, all else the same
                s.update({k: hold[k] for k in s if k in ('tip', 'tip_way', 'turn', 'off_x', 'off_y', 'panel_x', 'panel_y', 'shake_way')})
            s['screen'] = screen
            for a in g.split():
                k, v = a.split('=')
                s[k] = v if k in ('blend', 'screen') else type(s[k])(float(v))
            if camera.fits(s):
                break
        photo, f = camera.shoot(code, s, rng)
        names.append(os.path.join(d, f'photo{len(names)}.heic'))
        camera.save(photo, names[-1], s['quality'])
        facts.append(f)
        used.append({k: round(v, 5) if isinstance(v, float) else v for k, v in s.items()})
        del photo
    t1 = time.time()
    p = subprocess.run([sys.executable, os.path.join(HERE, '..', 'nearer', 'read.py'), *names, out], cwd=d, capture_output=True, text=True,
                       env=dict(PATH=os.environ['PATH'], OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1'))
    said = (p.stdout + p.stderr).replace(d, '').strip().splitlines()
    got = open(out, 'rb').read() if os.path.exists(out) else b''
line = dict(note=note, reader='../nearer/read.py', simulated=True, read=got == truth, bytes_wrong=0 if got == truth else None, screen=screen, kind=kind,
            photos=len(groups), changed=groups, facts=facts, make_s=round(t1 - t0), read_s=round(time.time() - t1), said=said[-16:], settings=used, seed=seed)
with open(results, 'a') as f:
    f.write(json.dumps(line) + '\n')
print(note, screen, kind, groups, 'READ' if line['read'] else 'NOT READ', said[-2:])
