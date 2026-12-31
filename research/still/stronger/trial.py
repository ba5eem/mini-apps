#!/usr/bin/env python3
"""The trials of ../zoom/check/trial.py, word for word, but with x100 among the sizes and the reader of this folder (read.py).  SIMULATION ONLY.

    python3 trial.py OUT.jsonl SEED RUNG SCREEN PHONE PHOTOS LENS [name=value ...]     one trial
    python3 trial.py list LIST.jobs OUT.jsonl [n/of]                                   every line of a list that OUT has not got yet (n/of: every of-th line, from the n-th)

What the words mean: ../zoom/check/trial.py, camera.py and near.py.  A seed gives the same hold, light and noise whatever the size, so x100 and p100 can be laid side by side.
LIMIT=4 in the environment is handed to the reader (../trust/other/read.py says what it does) and written down.  READER=file: another reader, for example one that joins this
one with something else; its name is written down too.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
THEIRS = os.path.abspath(os.path.join(HERE, '..', 'zoom', 'check', 'trial.py'))
READER = os.path.abspath(os.environ.get('READER', os.path.join(HERE, 'read.py')))
NAME = os.path.relpath(READER, os.path.join(HERE, '..'))
text = open(THEIRS).read()
for old, new in (("os.path.join(STILL, 'desk', 'read.py')", repr(READER)),
                 ("*(('final', 'cellcode.py') if rung == 'k100' else ('nearer', 'cellcode.py'))", "'stronger', 'cellcode.py'"),
                 ("os.path.abspath(__file__), 'make'", f"{os.path.abspath(__file__)!r}, 'make'"),
                 ("reader='desk'", f"reader={NAME!r}, limit=os.environ.get('LIMIT', '')"),
                 ("PYTHONDONTWRITEBYTECODE='1')", "PYTHONDONTWRITEBYTECODE='1', **({'LIMIT': os.environ['LIMIT']} if os.environ.get('LIMIT') else {}))"),
                 ("os.path.join(HERE, '..' if maker else '', 'trial.py')", repr(os.path.abspath(__file__))),
                 ("and not x['stopped'].startswith('by')", f"and x['limit'] == os.environ.get('LIMIT', '') and x['reader'] == {NAME!r} and not x['stopped'].startswith('by')")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, THEIRS, 'exec'), dict(__name__='__main__', __file__=THEIRS))
