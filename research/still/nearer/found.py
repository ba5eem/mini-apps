#!/usr/bin/env python3
"""Is the frame found?  Only the first steps of the reader: the frame, and which code it is.  SIMULATION ONLY.

    python3 found.py RESULTS.txt SCREEN CAMERA RUNG TILT [name=value ...]     a fresh photo, tipped by just TILT degrees in a direction at random

Prints one line a photo: found or not, how well the known cells agree (over 0.5 is sure), and what front.where() says of it.
"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
results, screen, camera, rung, tilt, more = *sys.argv[1:6], sys.argv[6:]
import numpy as np
rng = np.random.default_rng(int.from_bytes(os.urandom(4), 'big'))
way = rng.uniform(0, 2 * np.pi)
held = dict(tiltx=float(tilt) * np.cos(way), tilty=float(tilt) * np.sin(way), rotate=rng.uniform(-5, 5), shiftx=rng.uniform(-5, 5), shifty=rng.uniform(-5, 5))
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    p = f'{d}/p.png'
    r = subprocess.run([sys.executable, f'{HERE}/close.py', rung, p, f'{d}/truth', screen, camera] + [f'{k}={v:.2f}' for k, v in held.items()] + more, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    import read
    read, front = sys.modules['read'], sys.modules['front']
    rd = read.Reader(p)
    got = [(rd.__dict__.update(frame=f), rd.which([rung, 'g', 'e']), m, fit) for f, m, fit in read.find_frames(rd.img)[:2]]
    best = max(got, key=lambda g: g[1][0]) if got else None
    line = f'{screen:6s} {camera:12s} tilt {tilt:>2s} ({held["tiltx"]:5.1f} {held["tilty"]:5.1f}) turned {held["rotate"]:4.1f} off {held["shiftx"]:4.1f} {held["shifty"]:4.1f} {" ".join(more)}: ' + \
           (f'found, m {best[2]:.2f}, sides fit to {best[3]:.3f} cells, code {best[1][2]}, known cells agree {best[1][0]:.2f}' if best else 'NOT found') + f' | {front.where(p)}'
    print(line, flush=True)
    open(results, 'a').write(line + '\n')
