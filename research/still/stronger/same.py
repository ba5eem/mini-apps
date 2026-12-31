#!/usr/bin/env python3
"""Does the reader of this folder read a picture of an older size just as ../trust/other/read.py does?  One pretend photo, both readers.  SIMULATION ONLY.

    python3 same.py [SEED RUNG SCREEN PHONE PHOTOS LENS ...]          as trial.py takes them; 9005 p100 exact close 1 near-close if nothing is said
"""
import os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
what = sys.argv[1:] or '9005 p100 exact close 1 near-close'.split()
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    os.mkdir(d + '/given')
    subprocess.run([sys.executable, os.path.join(HERE, 'trial.py'), 'make', d, *what], check=True)
    truth, said = open(d + '/truth', 'rb').read(), []
    for path in ('../trust/other/read.py', 'read.py'):
        out = d + '/out.bin'
        r = subprocess.run([sys.executable, os.path.join(HERE, path), *sorted(os.listdir(d + '/given')), out], cwd=d + '/given', capture_output=True, text=True)
        text = (r.stdout + r.stderr).replace(d, '')
        said.append([re.sub(r"^ *[\d.]+ s  |, 'seconds': [\d.]+", '', l) for l in text.splitlines()])
        right = os.path.exists(out) and open(out, 'rb').read() == truth
        print(*what, '|', path, 'the right bytes' if right else 'NOT READ OR WRONG', f'{len(said[-1])} lines of notes, exit {r.returncode}', flush=True)
        if os.path.exists(out):
            os.remove(out)
    print('the notes are the same but for the times' if said[0] == said[1] else 'the notes differ:')
    for a, b in zip(*said):
        if a != b:
            print('  old:', a, '\n  new:', b)
