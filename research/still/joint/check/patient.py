#!/usr/bin/env python3
"""The joint reader (../read.py) with one thing made alike: p100 gets the decoder and the rounds that z100 gets there.  EXPERIMENT, for the check only.

    python3 patient.py photo [photo ...] [out.bin]

In ../read.py the two codes are not treated alike.  z100 has 80 rounds, 50 quick passes in each, stops when five rounds brought less than 0.003, and looks at the pixels anew only when
there is news.  p100 has 60 rounds, 25 of the old passes, stops when three brought less than 0.005, and looks anew every third round.  So "the same reader for both codes" is not quite so."""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('joint_read', os.path.join(HERE, '..', 'read.py'))
joint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(joint)
if __name__ == '__main__':
    stronger, _ = joint.join()
    assert stronger.decoder.LIB is not None
    stronger.base.Correct = lambda code: stronger.Patient(code)
    sys.modules['rounds'].plain = stronger.plain
    stronger.trust.main(sys.argv[1:])
