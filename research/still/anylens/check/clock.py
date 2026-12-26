#!/usr/bin/env python3
"""Does the clock of ../read.py stop once a photo is done?  A program that loads the reader (as wrappers do) reads a small black picture and then goes on with something else for 12 seconds.  The clock is set
from half an hour to 5 seconds for this.  MEASURED.      python3 clock.py black.png [stop]        stop: with faulthandler.cancel_dump_traceback_later() after the reading"""
import faulthandler, importlib.util, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, '..', 'read.py'))
new = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new)
new.QUIET = 5
print(new.read_photos([sys.argv[1]], log=lambda s: None), flush=True)
if 'stop' in sys.argv:
    faulthandler.cancel_dump_traceback_later()
time.sleep(12)
print('the program that loaded the reader got to its end', flush=True)
