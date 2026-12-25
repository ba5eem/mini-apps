#!/usr/bin/env python3
"""The one reader, ../reader/read.py, with mends.  EXPERIMENT, tried on pretend photos only.

    python3 read.py photo [photo ...] [out.bin]        .heic .jpg .png, or a raw .dng

It is given the photo files and nothing else.  The file to write is the last word, and only if it ends in .bin.  No other file is ever written or deleted:
a last word with another ending is taken for a photo, and the reader says so.  Everything goes as in ../reader/, but for:

  judge.py   the step on single pixels: how far each pixel and each answer is to be trusted now goes by its place, the weights are learnt from more pixels,
             and the known cells say what is wrong with the answers.
  maps.py    the votes on whether a finer map of the places, or one moved by guesses, is worth having: now by cells that had no part in it.
  cut off    if no whole code is found, but a part of one that runs out of the photo, it says so and at which side.
  out.bin    is deleted before anything is read.  So whoever finds one there knows that it comes from this read.  (Until 25 December the last word was
             deleted whatever its ending, if it was not a photo's: "read.py 1.jpg 2.tif" deleted 2.tif.  Found by the check, check/results.txt part 11.)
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
PHOTOS = ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng')


def words(args):
    """The words after the program's name -> the photos, the file to write or None, and what is to be said about them.
    Only a last word that ends in .bin is a file to write.  Every other word is a photo, whatever its ending: it is opened and never written or deleted."""
    args = list(args)
    out = args.pop() if args and args[-1].lower().endswith('.bin') else None
    said = [f'{a}: the name does not end in {" ".join(PHOTOS)}, so it is taken for a photo and only opened.  This reader deletes and writes one file only, '
            'the last word if it ends in .bin' for a in args if not a.lower().endswith(PHOTOS)]
    return args, out, said


def main(args):
    photos, out, said = words(args)
    for s in said:
        print(s, flush=True)
    if not photos:
        sys.exit('python3 read.py photo [photo ...] [out.bin]: no photo was named.  Nothing was deleted or written')
    gone = [p for p in photos if not os.path.isfile(p)]
    if gone:
        sys.exit(f'{", ".join(gone)}: no such file.  Nothing was read, and nothing was deleted or written')
    if out and os.path.isdir(out):
        sys.exit(f'{out} is a folder.  Nothing was read, and nothing was deleted or written')
    if out and os.path.lexists(out):                                  # so whoever finds one there knows that it comes from this read
        os.remove(out)
        print(f'{out} was there already and is deleted', flush=True)
    try:
        data, facts = read_photos(photos, log=lambda s: print(s, flush=True))
    except Exception as e:                                            # a file that is no picture.  Unknown endings only: a known one failing is the reader's own fault
        if not said or not isinstance(e, (OSError, ValueError, SyntaxError)):
            raise
        sys.exit(f'not read: {e}.  No file was written' + ('' if out else ', and none was deleted'))
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        with open(out, 'wb') as f:
            f.write(data)


if __name__ == '__main__':
    main(sys.argv[1:])
