#!/usr/bin/env python3
"""Pretend photos of show.html's own codes, with flaws that are set by hand, to test explain.py on.  SIMULATION ONLY.

    python3 pretend_page.py FOLDER [name ...]        makes the photos listed below (or those named), each with a .json of what was set
    python3 pretend_page.py --table FOLDER           set against measured, from the .json files and those that explain.py --json wrote as NAME.said.json

The bytes are the page's (seed 1), taken from the picture inside ../show.html.  "near" is the camera of ../nearer/close.py,
"other" the one of ../other-camera/camera.py.  About a minute a photo.
"""
import json, os, statistics, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, '..')

LIT = dict(nits=400, time=1 / 60, speed=4)
PHOTOS = {
    'good': ('near', 'tablet', 'wide', dict(LIT, m=5.9)),
    'soft': ('near', 'exact', 'wide', dict(LIT, m=5.9, mid=2.5, side=3.5)),
    'shaken': ('near', 'exact', 'wide', dict(LIT, m=5.9, speed=30, time=1 / 40)),
    'shaken-more': ('near', 'exact', 'wide', dict(LIT, m=5.9, speed=60, time=1 / 40)),
    'a-little-blown': ('near', 'exact', 'wide', dict(LIT, m=5.9, white=1.5)),
    'blown': ('near', 'exact', 'wide', dict(LIT, m=5.9, white=3.5)),
    'banded': ('near', 'tablet', 'wide', dict(LIT, m=5.9, hz=240, dip=.3, time=1 / 55)),
    'dark': ('near', 'exact', 'wide_careful', dict(LIT, m=5.9, nits=60, time=1 / 250)),
    'cut': ('near', 'exact', 'wide', dict(LIT, m=6.6, shiftx=8, shifty=-52)),
    'usual-mac': ('near', 'usual', 'wide_careful', dict(LIT, m=5.9, time=1 / 120)),
    'soft-edges': ('near', 'exact', 'wide', dict(LIT, m=5.9, mid=0.9, side=3.6)),
    'far': ('near', 'tablet', 'wide_careful', dict(LIT, m=2.6, time=1 / 120)),
    'repainted': ('near', 'tablet', 'wide', dict(LIT, m=5.9, repaint=1)),
    'k100': ('near', 'tablet', 'wide_careful', dict(LIT, m=5.9, rung='k100')),
    'other-blown': ('other', 'laptop', 'middle', dict(blend='cubic', peak=2.5)),
    'other-shaken': ('other', 'tablet', 'middle', dict(shake=22.0)),
}


def page_code(rung):
    sys.path.insert(0, HERE)
    import explain
    return explain.page_codes()[rung]['picture']


def repaint(v, far=8, alike=45.0):
    """What a phone's own program could do to detail it takes for noise: every camera pixel becomes the average of those within 8 of it
    that look like it.  Small differences between neighbouring cells go, big ones stay as sharp as they were.  An invention: nobody has measured this."""
    x = v.astype(np.float32)
    total, weight = np.zeros_like(x), np.zeros(x.shape[:2] + (1,), np.float32)
    for dy in range(-far, far + 1, 2):
        for dx in range(-far, far + 1, 2):
            if dx * dx + dy * dy <= far * far:
                other = np.roll(x, (dy, dx), (0, 1))
                w = np.exp(-((other - x) ** 2).sum(-1, keepdims=True) / (2 * alike ** 2))
                total += w * other; weight += w
    return np.clip(total / weight, 0, 255).astype(np.uint8)


def near(out, code, screen, cam, more):
    sys.path.insert(0, os.path.join(STILL, 'nearer'))
    import close
    more = dict(more)
    again, hz, dip = more.pop('repaint', 0), more.pop('hz', 0), more.pop('dip', 0)
    if hz:                                                                     # a screen that goes dark many times a second: ../rough/rough.py
        sys.path.insert(0, os.path.join(STILL, 'rough'))
        import rough
        rough.MINE.update(hz=hz, dip=dip)
        close.camera = rough.camera
    s, a = close.settings(screen, cam, [f'{k}={v}' for k, v in more.items()])
    s['sub'] = int(s['sub'])
    seed = int.from_bytes(os.urandom(4), 'big')
    mid, corner = close.shoot(out, close.page(code, screen), s, a, np.random.default_rng(seed), seed + 1)
    if hz:
        close.camera = rough.plain
        g = rough.bands(dict(rough.MINE, readout=a['readout'], time=a['time']), 3024, np.random.default_rng(0))
        hz = dict(bands_dark_to_bright=float(g.max() - g.min()), px_a_band=3024 / (hz * a['readout']))
    set_ = dict(a, flicker=hz, screen=screen, camera=cam, lens_mid=mid, lens_photo_corner=corner, white_noise=close.noise_of(a['nits'], a['time'], a['stop'], a['site']) if a['nits'] else a['noise'])
    if a['speed']:                                                             # the smear, as camera() makes it
        move, t = close.hand(a, s, np.random.default_rng(seed)), a['readout'] / 2 + a['time'] / 2 + (np.arange(9) - 4) / 9 * a['time']
        P = np.stack(move(t), -1) * a['m']
        w, V = np.linalg.eigh(np.cov(P.T, bias=True))
        set_.update(smear_spread=float(np.sqrt(max(w[1], 0))), smear_way=float(np.degrees(np.arctan2(V[1, 1], V[0, 1])) % 180))
    if again:
        import pillow_heif
        from PIL import Image
        pillow_heif.register_heif_opener()
        Image.fromarray(repaint(np.asarray(Image.open(out).convert('RGB')))).save(out, quality=60)
        set_['repainted'] = True
    return set_


def other(out, code, screen, kind, more):
    sys.path.insert(0, os.path.join(STILL, 'other-camera'))
    import camera
    seed = int.from_bytes(os.urandom(4), 'big')
    rng = np.random.default_rng(seed)
    s = dict(camera.draw(rng, kind), **more)
    s['screen'] = screen
    photo, notes = camera.shoot(code, s, rng)
    camera.save(photo, out, s['quality'])
    return dict(s, notes=notes)


def table(folder):
    """What was set, and what explain.py measured.  A blur, smear or noise has the same meaning in both only after explain.py has worked it back."""
    sys.path.insert(0, HERE)
    import explain
    print(__doc__.splitlines()[0])
    print("""
set: what the pretend camera was given.  said: what explain.py made of the photo (blur and noise worked back to the pretend camera's own numbers).
blur: lens alone, camera pixels, in the middle / 35 degrees out ("other" camera: in the middle / 45 degrees out, and there said is for the code's corners).
smear: how far a point spreads because the hand moved, camera pixels, and which way (0 across, 90 down).  Under about 0.8 it can't be told from none.
noise: where the screen is white and seen straight on, as a share.  bits: judged cell by cell, and if the neighbours were known; p100 needs 0.67.
small differences kept: small steps between neighbouring cells against big ones; 1 is a camera that only blurs and adds grain.
blown: parts where the brightest cells came out alike.
read: what ../nearer/read.py did with the photo, where it was run.  verdict: explain.py's, then how near each cause is to its limit (1 is the limit).
""")
    for n in PHOTOS:
        a, b = (os.path.join(folder, n + e) for e in ('.json', '.said.json'))
        if not os.path.exists(b):
            continue
        s, o = json.load(open(a))['set'], json.load(open(b))
        got = os.path.join(folder, n + '.read')                                # "yes" or "no": what nearer/read.py did with it, run by itself
        o['verdict'] = explain.verdict(o, open(got).read().split()[0] == 'yes' if os.path.exists(got) else None)
        near_ = PHOTOS[n][0] == 'near'
        g, h, c, v = o.get('softness') or {}, o.get('held') or {}, o.get('close_py') or {}, o['verdict']
        w = c.get('settings', {})
        print(f"{n} ({PHOTOS[n][0]} camera, {s['screen']}{', ' + ', '.join(f'{k} {x:.4g}' if not isinstance(x, str) else f'{k} {x}' for k, x in PHOTOS[n][3].items() if k not in LIT or LIT[k] != x) if PHOTOS[n][3] else ''})")
        if near_:
            print(f"   set   cell {s['m']:.2f}  blur {s['mid']:.2f} / {s['side']:.2f}  smear {s.get('smear_spread', 0):.2f} at {s.get('smear_way', 0):.0f}  noise {s['white_noise']:.3f}  tipped {s['tiltx']:.1f} {s['tilty']:.1f}  turned {s['rotate']:.1f}  off {s['shiftx']:.1f} {s['shifty']:.1f}")
        else:
            m = 1586 / s['mm']
            sm = s['shake'] * s['open'] * m / 12 ** .5
            print(f"   set   cell {s['notes']['pixels_a_cell']:.2f}  blur {s['blur']:.2f} / {s['blur_corner']:.2f}  smear {sm:.2f} at {s['shake_way'] % 180:.0f}  noise {s['notes']['white_electrons'] ** -.5:.3f}  tipped {s['tip']:.1f} in all  turned {s['turn']:.1f}  full {100 * s['notes']['clipped']:.1f}%")
        if g and h:
            far = w['side'] if near_ else explain.as_set(g['lens_at_the_corners'])
            print(f"   said  cell {h['camera_pixels_to_a_cell']['middle']:.2f}  blur {w['mid']:.2f} / {far:.2f}  smear {g['shake_spread']:.2f} at {g['shake_way_degrees']}  noise {w['noise']:.3f}  tipped " + (f"{h['tiltx']} {h['tilty']}" if near_ else f"{h['tilt_degrees']} in all") + f"  turned {h['rotate']}  off {h['shiftx']} {h['shifty']}")
        if s.get('flicker'):
            print(f"   set   bands {s['flicker']['bands_dark_to_bright']:.3f} from dark to bright, one every {s['flicker']['px_a_band']:.0f} camera pixels")
        if o.get('found'):
            top = max(o.get('regions', {}).items(), key=lambda r: max(r[1]['top_of_scale']), default=None)
            print(f"   found {o['found_how']}, cut off: {', '.join(o['cut_off']['sides']) if o['cut_off'] else 'no'}; screen {'shrinks the page, ' + str(o['screen']['real_pixels_to_a_page_pixel']) if o['screen']['shrinks_the_page'] else 'exact'}; "
                  f"small differences kept {statistics.median(r['small_differences_kept'] for r in o['regions'].values()):.2f}; bands {', '.join(str(b['size']) + ' every ' + str(b['px_a_band']) for b in o['bands'].values() if b['sure']) or 'none'}; blown {', '.join(o.get('blown_parts') or []) or 'nothing'}" + (f" (most: {100 * max(top[1]['top_of_scale']):.1f}% in the {top[0]})" if top else ''))
        b = o.get('bits_carried')
        print(f"   bits  {b['cell_by_cell']:.2f} to {b['neighbours_known']:.2f}   " if b else '   ', end='')
        print(f"read: {'yes' if v['read'] else 'no' if v['read'] is False else 'not run'}   {'nearest to its limit' if v['read'] else 'verdict'}: {v['cause']} ({v['sure']})   {o['seconds']} s\n   limits  {', '.join(f'{k} {x:.2f}' for k, x in v['causes'].items() if x >= .1)}\n")


if __name__ == '__main__':
    if sys.argv[1] == '--table':
        table(sys.argv[2]); sys.exit()
    folder, names = sys.argv[1], sys.argv[2:] or list(PHOTOS)
    for n in names:
        which, screen, cam, more = PHOTOS[n]
        more = dict(more)
        code = page_code(more.pop('rung', 'p100'))
        out = os.path.join(folder, n + '.heic')
        told = (near if which == 'near' else other)(out, code, screen, cam, more)
        json.dump(dict(name=n, made_by=which, simulated=True, set=told), open(os.path.join(folder, n + '.json'), 'w'), default=float, indent=1)
        print(n, os.path.getsize(out), 'bytes (simulated)', flush=True)
