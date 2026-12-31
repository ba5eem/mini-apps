#!/usr/bin/env python3
"""The trials of ../recount/trial.py, word for word, but with the reader of this folder.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN PHONE PHOTOS LENS [name=value ...]     one trial
    python3 trial.py list LIST.jobs OUT.jsonl [n/of]                                   every line of a list that OUT has not got yet (n/of: every of-th line, from the n-th)

What the words mean: ../zoom/check/trial.py, camera.py and near.py.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
THEIRS = os.path.abspath(os.path.join(HERE, '..', 'zoom', 'check', 'trial.py'))
text = open(THEIRS).read()
for old, new in (("os.path.join(STILL, 'desk', 'read.py')", "os.path.join(STILL, 'weights', 'read.py')"),
                 ("reader='desk'", "reader='weights'"),
                 ("os.path.join(HERE, '..' if maker else '', 'trial.py')", repr(os.path.abspath(__file__)))):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, THEIRS, 'exec'), dict(__name__='__main__', __file__=THEIRS))
