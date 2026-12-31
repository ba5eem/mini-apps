#!/usr/bin/env python3
"""A bench: opens a kept state and then runs whatever is put into the file it watches, so that the minutes of opening are paid once.  SIMULATION ONLY.

    [LIMIT=4] python3 bench.py SEED FILE       runs FILE.py each time it appears, takes it away, and writes what it says to FILE.log.  FILE.py with the word quit ends it
"""
from lab import *
import traceback, contextlib

lab, FILE = Lab(ARGS[0]), ARGS[1]
jt = lab.begin(talk=True)
kept0 = lab.state(jt)
say('ready')
G = dict(globals())
while True:
    if not os.path.exists(FILE + '.py'):
        time.sleep(.5)
        continue
    time.sleep(.2)
    text = open(FILE + '.py').read()
    os.rename(FILE + '.py', FILE + '.ran')
    if text.strip() == 'quit':
        break
    with open(FILE + '.log', 'a', buffering=1) as f, contextlib.redirect_stdout(f):
        try:
            exec(compile(text, FILE, 'exec'), G)
        except Exception:
            traceback.print_exc(file=f)
        say('---- done')
