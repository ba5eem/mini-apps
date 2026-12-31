#!/usr/bin/env python3
"""../trial.py with the bends of check/bends.py, and ../../trust/read.py itself as a third reader (reader=trust).  SIMULATION ONLY.    S=folder python3 trial.py LIST.jobs OUT.jsonl"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('their_trial', os.path.join(HERE, '..', 'trial.py'))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
T.HERE = HERE                                                          # only the raw camera is looked for there: ../bends.py becomes bends.py
T.READERS['trust'] = os.path.join(HERE, '..', '..', 'trust', 'read.py')
if __name__ == '__main__':
    T.main(*sys.argv[1:])
