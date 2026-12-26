#!/usr/bin/env python3
"""The trials of ../zoom/check/trial.py, word for word, but with the one reader (../trust/read.py) in place of the older one.  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN PHONE PHOTOS LENS [name=value ...]     one trial
    python3 trial.py list LIST.jobs OUT.jsonl [n/of]                                   every line of a list that OUT has not got yet (n/of: every of-th line, from the n-th)

What the words mean: ../zoom/check/trial.py, camera.py and near.py.  LIMIT=4 in the environment is handed to the reader (../trust/other/read.py says what it does) and written down.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
THEIRS = os.path.abspath(os.path.join(HERE, '..', 'zoom', 'check', 'trial.py'))
text = open(THEIRS).read()
for old, new in (("os.path.join(STILL, 'desk', 'read.py')", "os.path.join(STILL, 'trust', 'other', 'read.py')"),
                 ("reader='desk'", "reader='trust', limit=os.environ.get('LIMIT', '')"),
                 ("PYTHONDONTWRITEBYTECODE='1')", "PYTHONDONTWRITEBYTECODE='1', **({'LIMIT': os.environ['LIMIT']} if os.environ.get('LIMIT') else {}))"),
                 ("os.path.join(HERE, '..' if maker else '', 'trial.py')", repr(os.path.abspath(__file__))),
                 ("and not x['stopped'].startswith('by')", "and x['limit'] == os.environ.get('LIMIT', '') and not x['stopped'].startswith('by')")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, THEIRS, 'exec'), dict(__name__='__main__', __file__=THEIRS))
