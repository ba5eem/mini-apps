#!/usr/bin/env python3
"""Runs edges.py over groups of real photos and writes one line for each: how soft it is, and what the file says
about phone, lens, zoom and size.  A photo is named by the first 12 letters of its SHA-256, never by its file name.

    python3 -I survey.py OUT.jsonl GROUP photo [photo ...]         measure (adds to OUT.jsonl, skips what is in it)
    python3 -I survey.py --table OUT.jsonl                         print the summary
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import edges
from facts import facts


def run(out, group, photos, keep=300):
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
            print(name, 'failed', repr(e)[:120], flush=True); continue
        W, H = r['size']
        r.pop('photo'); r.pop('tried')
        mid = [e for e in E if np.hypot(e['x'] - W / 2, e['y'] - H / 2) < 0.3 * max(W, H)]
        line = dict(id=name, group=group, model=f.get('model'), focal=f.get('focal'), fnumber=f.get('f'), mm35=f.get('focal35'), zoom=round(f['zoom'], 3) if f.get('zoom') else None,
                    iso=f.get('iso'), exposure=round(f['exposure'], 5) if f.get('exposure') else None, **r,
                    all_width=[round(e['width'], 2) for e in E], all_plain=[round(e['plain'], 2) for e in E], middle_edges=len(mid),
                    middle_width=[round(float(v), 3) for v in np.percentile([e['width'] for e in mid], [10, 25, 50])] if len(mid) > 4 else None)
        open(out, 'a').write(json.dumps(line) + '\n')
        print(group, name, line['model'], line['mm35'], r['size'], r['edges'], r.get('width'), r.get('plain'), flush=True)


def table(out):
    G = {}
    for l in open(out):
        r = json.loads(l); G.setdefault((r['group'], r['model'], r['kind']), []).append(r)
    print('MEASURED from real photos.  Softness in pixels of the file, photosite included.  Only photos with 8 clean edges or more.')
    print('"sharpest tenth": the 10th percentile of the edges in a photo.  Then the middle photo of the group, and the range from the 10th to the 90th percentile of its photos.')
    print('"all edges": the 10th percentile of every clean edge of the group, put together, and how many there are.\n')
    print(f"{'group':26s} {'phone':18s} {'kind':10s} {'pixels':>11s} photos used | sharpest tenth: middle photo (range) | best photo | all edges 10% (n)  middle edge | overshoot | sharpest tenth in 12-megapixel pixels of the same view")
    for (g, m, k), v in sorted(G.items(), key=lambda t: str(t[0])):
        key = 'plain' if k == 'raw' else 'width'
        u = [r for r in v if r['edges'] >= 8]
        if not u:
            print(f'{g:26s} {m or "?":18s} {k:10s} {len(v):4d} photos, none with 8 clean edges'); continue
        t = np.array([r[key][0] for r in u]); every = np.concatenate([r['all_' + key] for r in u])
        size = 'x'.join(map(str, sorted(u[0]['size'], reverse=True)))
        print(f"{g:26s} {(m or '?')[:18]:18s} {k:10s} {size:>11s} {len(v):4d} {len(u):4d}  |        {np.median(t):.2f} ({np.percentile(t, 10):.2f} to {np.percentile(t, 90):.2f})          |    {t.min():.2f}    |   {np.percentile(every, 10):.2f} ({len(every)})  {np.median(every):.2f}         | {np.median([r['over'][2] for r in u]):.2f}      | {np.median(t) * 4032 / max(u[0]['size']):.2f}")


if __name__ == '__main__':
    if sys.argv[1] == '--table':
        table(sys.argv[2])
    else:
        run(sys.argv[1], sys.argv[2], sys.argv[3:])
