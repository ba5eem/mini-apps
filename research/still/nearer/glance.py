#!/usr/bin/env python3
"""A quick look: the reader of this folder up to its first judged guesses, without the long rounds.  SIMULATION ONLY.

    python3 glance.py SCREEN CAMERA RUNG KIND [name=value ...]        KIND: heic, dng or png

Prints how many of the known cells it gets wrong in each colour, and the share of the known cells' bits its guesses carry before the
error-correcting code has helped.  The code's rate is what is needed in the end; the rounds usually add some.
"""
import os, re, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'focus')]
screen, camera, rung, kind, more = *sys.argv[1:5], sys.argv[5:]
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    p = f'{d}/p.{kind}'
    r = subprocess.run([sys.executable, f'{HERE}/close.py', rung, p, f'{d}/truth', screen, camera] + more, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    made = [l.strip() for l in r.stdout.splitlines() if 'simulation' in l][0]
    import read, talk
    t, said = time.time(), []
    rd = read.Reader(p, log=lambda s: (said.append(s), print(s, flush=True) if os.environ.get('LOUD') else None))
    f = rd.look()
    if 'why' in f:
        print(f'{screen} {camera} {rung} {kind} {more}: {f}  | {made}'); sys.exit()
    tk = talk.Talk([rd], rd.lay, rd.last, lambda s: said.append(s))
    alone, first = tk.score(getattr(tk, 'alone', tk.first)), tk.score(tk.first)
    print(f'{screen} {camera} {rung} {kind} {" ".join(more)}: m {f["m"]:.2f}, k1 {rd.pl.k1:.3f}, known cells wrong {[round(e, 2) for e in f["errs"]]}, carried alone {alone:.3f}, together {first:.3f} (needs {rd.lay.rate})  {time.time() - t:.0f} s | {made}', flush=True)
