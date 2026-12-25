#!/usr/bin/env python3
"""../trial.py with the cameras of this folder: second.py for the way "second", harsher.py for all others.  Same readers, same rules.  SIMULATION ONLY.

    S=folder python3 trial.py list LIST.jobs OUT.jsonl        or one line, as in ../trial.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(HERE, '..', 'trial.py')
text = open(path).read()
old = "f'{HERE}/camera.py'"
assert text.count(old) == 1
text = text.replace(old, "f'{HERE}/check/' + ('second.py' if way == 'second' else 'harsher.py')")
for old in ("[sys.executable, f'{HERE}/{reader}.py', *names, out]", "for f in (f'{reader}.py',"):                       # reader=inwards is the one in this folder
    assert text.count(old) == 1
    text = text.replace(old, old.replace("{reader}.py", "{'check/' * (reader == 'inwards')}{reader}.py"))
exec(compile(text, 'trial.py, changed by check/trial.py', 'exec'), dict(__name__='__main__', __file__=path))
