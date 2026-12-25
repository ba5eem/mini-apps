#!/usr/bin/env python3
"""read4.py with one more trial mend, by the checker: a code whose sides bow INWARDS is found too.  EXPERIMENT, tried on pretend photos only.

    python3 read5.py photo [photo ...] [out.bin]

Why: check/check2.jobs.  A raw photo is not straightened.  The step that finds the code's sides (sides() in ../final/frame.py) looks for them from the straight line between two corners up to 12
cells outwards but only 5 cells inwards.  A lens that pulls the picture's corners out makes the sides bow in: by 10 cells with the shape of bend tried there, and none of four codes was found.
If nothing is found the usual way, this one looks again, 16 cells inwards.
"""
import inspect, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location('raw_read4', os.path.join(HERE, 'read4.py'))
four = importlib.util.module_from_spec(spec)
spec.loader.exec_module(four)
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
frame, places, trust = four.frame, four.places, four.trust
text = inspect.getsource(frame.sides)
old = 's = np.arange(reach * m0, -5 * m0, -0.25)'
assert text.count(old) == 1
frame.INWARDS = 5
exec(text.replace(old, 's = np.arange(reach * m0, -(INWARDS if pl is None else 5) * m0, -0.25)'), frame.__dict__)
before = places.find_frames


def find_frames(img):
    for frame.INWARDS in (5, 16):
        found = before(img)
        if found:
            break
    frame.INWARDS = 5
    return found


places.find_frames = find_frames
if __name__ == '__main__':
    trust.main(sys.argv[1:])
    print('photosites filled in:', four.three.found, 'cells whose sums were no numbers, each time it happened:', four.three.lost)
