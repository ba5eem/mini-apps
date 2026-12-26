#!/usr/bin/env python3
"""../raw/camera.py word for word, which can also draw the sizes of ../stronger/cellcode.py (z100).  SIMULATION ONLY.  It takes the same words."""
import os
THEIRS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw', 'camera.py'))
text = open(THEIRS).read()
for a, b in (("    if size == 'k100':\n        D['cellcode'] = module('codes', 'final', 'cellcode.py')\n", "    if size != 'p100':\n        D['cellcode'] = module('codes', 'stronger', 'cellcode.py')\n"),):
    assert text.count(a) == 1, a
    text = text.replace(a, b)
exec(compile(text, THEIRS, 'exec'), dict(__name__='__main__', __file__=THEIRS))
