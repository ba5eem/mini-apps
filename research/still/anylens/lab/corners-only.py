#!/usr/bin/env python3
"""../read.py with the single pixels cut out by the box round the four corners, as in ../../trust/: does it matter that ../read.py cuts them out round the bowed sides?  SIMULATION ONLY.    python3 corners-only.py photo ... [out.bin]"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, '..', 'read.py'))
new = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new)
box = new.np.array([[-1.5, -1.5], [new.SIDE + 1.5, -1.5], [new.SIDE + 1.5, new.SIDE + 1.5], [-1.5, new.SIDE + 1.5]])
new.pixels.edges = lambda pl: box
new.trust.main(sys.argv[1:])
