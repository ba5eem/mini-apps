#!/usr/bin/env python3
"""read3.py with one more mend: a code on a small bright screen in a dark photo is found.  EXPERIMENT, tried on pretend photos only.

    python3 read4.py photo [photo ...] [out.bin]

Why: another phone's screen seen from 20 cm fills so little of the photo that the step which looks for the code (patches() in ../final/frame.py) had the wrong idea of white.  It takes the
level that 97 of 100 pixels lie below, and here that was the code itself, not the white round it (seed 8017).  If nothing is found that way, it now looks again with 99 and 99.7 of 100.
"""
import inspect, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location('raw_read3', os.path.join(HERE, 'read3.py'))
three = importlib.util.module_from_spec(spec)
spec.loader.exec_module(three)
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
trust = three.trust
frame, places = sys.modules['frame'], sys.modules['places']
text = inspect.getsource(frame.patches)
assert text.count('np.percentile(sm, 97)') == 1
frame.WHITE = 97
exec(text.replace('np.percentile(sm, 97)', 'np.percentile(sm, WHITE)'), frame.__dict__)
before = places.find_frames


def find_frames(img):
    for frame.WHITE in (97, 99, 99.7):
        found = before(img)
        if found:
            break
    frame.WHITE = 97
    return found


places.find_frames = find_frames
if __name__ == '__main__':
    trust.main(sys.argv[1:])
    print('photosites filled in:', three.found, 'cells whose sums were no numbers, each time it happened:', three.lost)
