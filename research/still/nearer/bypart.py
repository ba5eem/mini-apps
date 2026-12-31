#!/usr/bin/env python3
"""How soft real close-up photos are, in the middle and towards the corners.  MEASURED from other people's published photos.

    python3 -I bypart.py OUT.jsonl GROUP photo [photo ...]     measure each photo with ../real2x/edges.py, keep every clean edge
    python3 -I bypart.py --table OUT.jsonl                     how soft the sharpest edges are, by distance from the middle

A photo is named by the first 12 letters of its SHA-256.  Distance from the middle is given as the angle at which the lens saw
that part, worked out from the 35 mm figure in the file.  "width" is a quarter to three quarters of the way up an edge, over 1.349,
in pixels of the file, the photosite and any sharpening by the phone included; "sigma" allows for sharpening.
"""
import hashlib, json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'real2x'))
import numpy as np                                                 # noqa: E402
import edges                                                       # noqa: E402
from facts import facts                                            # noqa: E402


def run(out, group, photos, keep=1500):
    done = {json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set()
    for p in photos:
        raw = open(p, 'rb').read()
        name = hashlib.sha256(raw).hexdigest()[:12]
        if name in done:
            continue
        f = facts(raw[:4_000_000])
        try:
            r, E = edges.measure(p, keep)
        except Exception as e:
            print(name, 'failed', repr(e)[:100], flush=True); continue
        W, H = r['size']
        eq = f.get('focal35') or 0
        fpx = eq / 34.615 * max(W, H) if eq else None
        rows = [[round(float(np.hypot(e['x'] - W / 2, e['y'] - H / 2)), 0), round(e['width'], 2), round(e['sigma'], 2), round(e['plain'], 2), round(e['step'], 2)] for e in E]
        line = dict(id=name, group=group, model=f.get('model'), focal=f.get('focal') and round(f['focal'], 2), mm35=eq, zoom=f.get('zoom') and round(f['zoom'], 2), iso=f.get('iso'),
                    exposure=f.get('exposure') and round(f['exposure'], 5), size=[W, H], focal_px=fpx and round(fpx), kind=r['kind'], edges=rows)
        open(out, 'a').write(json.dumps(line) + '\n')
        w = [e[1] for e in rows]
        print(group, name, line['model'], line['focal'], eq, [W, H], len(rows), 'sharpest tenth', round(float(np.percentile(w, 10)), 2) if len(w) > 7 else '-', flush=True)


def table(out):
    G = {}
    for l in open(out):
        r = json.loads(l)
        G.setdefault((r['group'], r['model'], r['mm35'], tuple(sorted(r['size']))), []).append(r)
    print('MEASURED from real photos.  Width of the clean edges, in pixels of the file, by the angle from the middle of the photo.')
    print('For each ring: the sharpest tenth and quarter of all the edges there, how many edges, from how many photos.')
    print('Then the middle photo of the group: the sharpest tenth of the edges of each photo that has 8 or more in that ring.\n')
    for (g, m, eq, size), v in sorted(G.items(), key=lambda t: str(t[0])):
        print(f'{g}: {m}, {eq} mm in 35 mm film terms, {size[1]} x {size[0]}, {len(v)} photos, {sum(len(r["edges"]) for r in v)} clean edges')
        if not v[0]['focal_px']:
            continue
        for a, b in ((0, 10), (10, 20), (20, 28), (28, 36), (36, 42), (42, 48), (48, 60)):
            each, all_ = [], []
            for r in v:
                e = np.array(r['edges']).reshape(-1, 5)
                ang = np.degrees(np.arctan(e[:, 0] / r['focal_px']))
                w = e[(ang >= a) & (ang < b), 1]
                all_ += w.tolist()
                if len(w) >= 8:
                    each.append(np.percentile(w, 10))
            if len(all_) >= 8:
                print(f'   {a:2d} to {b:2d} degrees: tenth {np.percentile(all_, 10):.2f}  quarter {np.percentile(all_, 25):.2f}  half {np.median(all_):.2f}  ({len(all_)} edges)'
                      + (f'   | by photo: middle one {np.median(each):.2f}, best {min(each):.2f}, worst {max(each):.2f} ({len(each)} photos)' if each else ''))


if __name__ == '__main__':
    table(sys.argv[2]) if sys.argv[1] == '--table' else run(sys.argv[1], sys.argv[2], sys.argv[3:])
