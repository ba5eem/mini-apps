"""../coding/replay.py with the joined reader (joined/chaintalk.py) in place of ../coding's, on photos kept by ../coding/state.py.  SIMULATION.

    S=folder python3 join_replay.py NAME RATE[:options as in ../coding/replay.py] [RATE...]      PLAIN=1: only the better first guesses
"""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
C, F = os.path.join(HERE, '..', 'coding'), os.path.join(HERE, '..', 'focus')
with tempfile.TemporaryDirectory() as d:
    for src, to in [(C + '/read.py', 0), (C + '/cellcode.py', 0), (C + '/chaincode.py', 0), (C + '/replay.py', 0), (C + '/chaintalk.py', 'chaintalk_base.py'),
                    (F + '/talk.py', 0), (F + '/field.py', 0), (F + '/fast.c', 0), (HERE + '/joined/chaintalk.py', 0), (HERE + '/../../wave/ldpc.py', 0)]:
        shutil.copy(src, os.path.join(d, to or os.path.basename(src)))
    sys.exit(subprocess.call([sys.executable, '-u', d + '/replay.py'] + sys.argv[1:]))
