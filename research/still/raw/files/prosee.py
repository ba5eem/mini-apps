#!/usr/bin/env python3
"""ProRAW (three numbers at each place, filled in and cleaned by the phone): the same edges, colour by colour.

    python3 -I prosee.py OUT.jsonl photo.dng [...]        needs tifffile and imagecodecs
    python3 -I prosee.py report OUT.jsonl > results/proraw.txt

Every place carries red, green and blue, so edge3.py is given the photo three times over: a pretend pattern picks red, green or blue place by place.  The colours are the file's own
light numbers, before any colour table.  A 48-megapixel photo has pixels half as wide as a 12-megapixel one: halve its blurs to compare.
"""
import json, os, sys
import numpy as np
import tifffile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3


def linear(path):
    with tifffile.TiffFile(path) as t:
        best, tags = None, {}

        def walk(ps):
            nonlocal best
            for p in ps:
                T = {x.name: x.value for x in p.tags.values()}
                for k in ('Model', 'NoiseReductionApplied', 'BaselineSharpness', 'ISOSpeedRatings'):
                    if k in T:
                        tags[k] = str(T[k])
                if T.get('PhotometricInterpretation') == 34892 and (best is None or p.shape[0] > best[0].shape[0]):
                    best = (p, T)
                if p.pages:
                    walk(p.pages)
        walk(t.pages)
        p, T = best
        v = p.asarray().astype(np.float32)
    if np.size(T.get('LinearizationTable', ())):
        t = np.asarray(T['LinearizationTable'], np.float32)
        print('   numbers up to', v.max(), 'through a table of', len(t))
        v = t[np.minimum(v, len(t) - 1).astype(int)]
    white = np.atleast_1d(T.get('WhiteLevel', 65535)).astype(np.float32).max()
    b = np.array(T.get('BlackLevel', 0)).ravel().astype(np.float32)
    black = b[0] / b[1] if len(b) == 6 else b[0]
    return (v - black) / (white - black), tags


def report(path):
    print('MEASURED on ProRAW files: filled in and cleaned by the phone, so NOT what the sensor saw.  Blur in photosites of a 12-megapixel photo (48-megapixel photos: halved): red, green, blue.')
    print('Filling in borrows the green detail for red and blue, so on black and white edges the three must come out alike.  That says nothing about edges between two colours, which is what a code has.')
    seen = set()
    for l in open(path):
        d = json.loads(l)
        if d['file'] in seen:
            continue
        seen.add(d['file'])
        e = d['edges']
        line = f"{d['file']:<14} {d['tags'].get('Model')}, {d['shape'][1]} x {d['shape'][0]}, {len(e)} edges"
        if len(e) >= 8:
            b = np.sqrt(np.maximum(0, np.array([q['sig'] for q in e]) ** 2 - 1 / 12)) / (2 if d['shape'][1] > 5000 else 1)
            f = lambda k: ', '.join('%.2f' % z for z in np.percentile(b, k, axis=0))
            line += f': sharpest tenth {f(10)}; typical {f(50)}'
        print(line)


def main():
    if sys.argv[1] == 'report':
        return report(sys.argv[2])
    for p in sys.argv[2:]:
        v, tags = linear(p)
        H, W = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
        c = np.empty((H, W), np.int8)
        c[0::2, 0::2], c[0::2, 1::2], c[1::2, 0::2], c[1::2, 1::2] = 0, 1, 1, 2
        m = np.take_along_axis(v[:H, :W], c[..., None].astype(np.int64), 2)[..., 0]
        e = edge3.measure(m, c, step=24 if W < 5000 else 48, most=400)
        with open(sys.argv[1], 'a') as f:
            f.write(json.dumps(dict(file=os.path.basename(p), camera=os.path.basename(p), tags=tags, shape=[H, W], edges=[{k: ([round(z, 4) for z in x] if isinstance(x, list) else round(x, 5)) for k, x in r.items()} for r in e])) + '\n')
        print(os.path.basename(p), tags, len(e), 'clean edges', flush=True)


if __name__ == '__main__':
    main()
