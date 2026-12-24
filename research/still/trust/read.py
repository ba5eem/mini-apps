#!/usr/bin/env python3
"""The one reader, ../reader/read.py, with mends.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else.  Everything goes as in ../reader/, but for:

  judge.py   the step on single pixels: how far each pixel and each answer is to be trusted now goes by its place, the weights are learnt from more pixels,
             and the known cells say what is wrong with the answers.
  maps.py    the votes on whether a finer map of the places, or one moved by guesses, is worth having: now by cells that had no part in it.
  cut off    if no whole code is found, but a part of one that runs out of the photo, it says so and at which side.
  out.bin    is deleted before anything is read.  So whoever finds one there knows that it comes from this read.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                    # noqa: E402
from scipy import ndimage as ndi                                      # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


one = load('one_reader', '..', 'reader', 'read.py')
judge, maps = load('judge', 'judge.py'), load('maps', 'maps.py')
sys.modules['places'].Known = maps.Known
frame, where = sys.modules['frame'], one.where


class Reader(one.Reader):
    def settle(self, lay, T, sure, *more, **names):
        old = self.pl.copy()
        moved = super().settle(lay, T, sure, *more, **names)
        if not self.known.settled(old, self.pl, T, sure):
            self.pl = old
        return moved


one.base.Reader = Reader


def cut_off(img, full=.95):
    """At which sides of the photo the code runs out of it, or None.  ../final/frame.py's where() asks which sides the biggest dark patch touches, and that
    may be the dark round the page.  A code with a corner missing has no hollow in its outline, and is nearly as wide as it is high."""
    lum = img if img.ndim == 2 else img.mean(-1)
    H, W = lum.shape
    step = max(1, min(H, W) // 375)
    small = ndi.uniform_filter(lum, 2 * step + 1)[::step, ::step]
    yy, xx = np.mgrid[0:small.shape[0], 0:small.shape[1]] * float(step)
    x, y, best = (xx - W / 2) / max(H, W), (yy - H / 2) / max(H, W), None
    from scipy.spatial import ConvexHull
    for f, soft in frame.TRIES:
        sm = ndi.gaussian_filter(small if not f else small / frame.page_light(small, x, y, f), soft / 2)
        for share in (.75, .65, .85, .55):
            lab, n = ndi.label(sm < share * np.percentile(sm, 97))
            for k, sl in enumerate(ndi.find_objects(lab), 1):
                h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if min(h, w) < .25 * min(sm.shape) or min(h, w) < .6 * max(h, w):
                    continue
                ends = dict(left=sl[1].start == 0, right=sl[1].stop == sm.shape[1], top=sl[0].start == 0, bottom=sl[0].stop == sm.shape[0])
                over = [e for e, q in ends.items() if q]
                if not over or ends['left'] and ends['right'] or ends['top'] and ends['bottom']:
                    continue
                part = ndi.binary_fill_holes(lab[sl] == k)
                whole = part.sum() / ConvexHull(np.argwhere(part ^ ndi.binary_erosion(part))).volume
                if whole > full:
                    full, best = whole, over
    return best


def say_where(photo, margin=3):
    said = where(photo, margin)
    cut = None if said['ok'] else cut_off(photo)
    return dict(said, say='cut off at the ' + ', '.join(cut)) if cut else said


one.where = say_where
base, read_photos = one.base, one.read_photos
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    if out and os.path.exists(out):
        os.remove(out)
    data, facts = read_photos(sys.argv[1:], log=lambda s: print(s, flush=True))
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
