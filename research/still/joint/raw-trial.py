#!/usr/bin/env python3
"""../raw/trial.py word for word, with the maker and the joint reader of this folder where the size is z100 or the reader is named raw-read.  SIMULATION ONLY.

    S=folder python3 raw-trial.py list LIST.jobs OUT.jsonl        the lines and their words are those of ../raw/trial.py

reader=read4 is ../raw/'s last reader, reader=raw-read the one of this folder.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
THEIRS = os.path.abspath(os.path.join(HERE, '..', 'raw', 'trial.py'))
text = open(THEIRS).read()
for a, b in (("f'{HERE}/camera.py'", repr(os.path.join(HERE, 'raw-camera.py'))),
             ("f'{HERE}/{reader}.py'", f"(f'{{HERE}}/{{reader}}.py' if reader != 'raw-read' else {os.path.join(HERE, 'raw-read.py')!r})"),
             ("for f in (f'{reader}.py',", f"for f in ((f'{{reader}}.py',) if reader != 'raw-read' else ({os.path.join(HERE, 'raw-read.py')!r}, '../joint/read.py', '../weights/finer.py', '../stronger/read.py', '../stronger/x100.py', 'read4.py')) + (")):
    assert text.count(a) == 1, a
    text = text.replace(a, b)
exec(compile(text, THEIRS, 'exec'), dict(__name__='__main__', __file__=THEIRS))
