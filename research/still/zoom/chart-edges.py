#!/usr/bin/env python3
"""How steep are the edges of real photos of one printed test chart, in brightness and in colour?  MEASURED on photos others published.

    python3 -I chart-edges.py OUT.jsonl photo.jpg [photo.jpg ...]

It uses ../real2x/edges.py unchanged (the edge finder and the fit of E39), three times on each photo:
  light   the brightness of the picture with the sRGB curve undone, as E38 and E39 measured it
  blue    the stored colour difference blue minus brightness (Cb), as the file holds it
  red     the stored colour difference red minus brightness (Cr)
Two things are done differently from ../real2x/survey.py, because a chart is not a street:
  - a chart's steepest edges are black on white, and both are cut off in these photos (white at the top, black at nothing).  edges.py
    rightly refuses those.  So 6,000 places are tried and not 400, to reach the edges between black, grey and the colour patches.
  - black print comes out below the smallest light edges.py accepts (0.002).  0.002 is added to all light first.  That moves no edge.
"width" is the distance from a quarter to three quarters of the way up an edge, divided by 1.349 (the sigma of a Gaussian blur that
would give it), in pixels of the file, with whatever sharpening the phone did.  "sigma" is the blur if the photo was sharpened with
an unsharp mask of radius 1.2, as ../../chart/pretend.py does.  Each is given for the sharpest tenth, quarter and half of the edges.
The photos were cut to the chart and saved again by the reviewer, at the top JPEG quality; FULL says how wide the whole photo was
(4032 at 12 megapixels, 5712 at 24), so that "in 12-megapixel pixels" = width x 4032 / FULL compares photos of the same view.
"""
import hashlib, json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'real2x'))
import numpy as np
from PIL import Image
import edges                                        # noqa: E402
Image.MAX_IMAGE_PIXELS = None
KEEP = 6000


def planes(path):
    v = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    y = v @ np.array([.299, .587, .114], np.float32)
    cb, cr = (v[:, :, 2] - y) * .564, (v[:, :, 0] - y) * .713           # -0.5 .. 0.5, as JPEG stores them
    return dict(light=lin @ np.array([.2126, .7152, .0722], np.float32) + 0.002, blue=0.5 + 0.8 * cb, red=0.5 + 0.8 * cr)


def measure(plane, clip):
    ys, xs, an = edges.candidates(plane, KEEP, False)
    E = [e for e in (edges.one(plane, None, y, x, a, clip) for y, x, a in zip(ys, xs, an)) if e and np.isfinite(e['width'])]
    H, W = plane.shape
    out = dict(tried=len(ys), edges=len(E))
    mid = [e for e in E if np.hypot(e['x'] - W / 2, e['y'] - H / 2) < 0.3 * max(W, H)]
    for name, es in (('all', E), ('middle', mid)):
        if len(es) >= 5:
            out[name] = {k: [round(float(q), 3) for q in np.percentile([e[k] for e in es], [10, 25, 50])] for k in ('width', 'sigma', 'over', 'k', 'step')}
            out[name]['n'] = len(es)
    return out


def main():
    out, photos = sys.argv[1], sys.argv[2:]
    for p in photos:
        raw = open(p, 'rb').read()
        im = Image.open(p)
        sub = im.getexif().get_ifd(0x8769)
        P = planes(p)
        line = dict(id=hashlib.sha256(raw).hexdigest()[:12], model=im.getexif().get(272), size=list(im.size), focal=float(sub.get(37386, 0)), mm35=sub.get(41989), iso=sub.get(34855),
                    time=float(sub.get(33434, 0)), fnumber=float(sub.get(33437, 0)))
        for name, pl in P.items():
            line[name] = measure(pl, 0.95 + 0.002 * (name == 'light'))
        open(out, 'a').write(json.dumps(line) + '\n')
        a = line['light'].get('all', {})
        print(line['model'], line['size'], 'light', line['light']['edges'], a.get('width'), '| blue', line['blue']['edges'], line['blue'].get('all', {}).get('width'),
              '| red', line['red']['edges'], line['red'].get('all', {}).get('width'), flush=True)


if __name__ == '__main__':
    main()
