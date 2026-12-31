#!/usr/bin/env python3
"""Draws the holds of the count by lot, as ranges.txt says.  Nothing here looks at a photo or a result.

    python3 draw.py > holds.jsonl
    python3 draw.py more > more.jsonl          rounds 3 to 6 of the list "numbers" in extra.jsonl, added later (plan.txt, at its end)
    python3 draw.py extra > extra.jsonl        old holds with one thing changed, see count.txt; "like" is the hold they are taken from

One line a hold: its number (the seed), which camera and screen, whether its later photos are also read singly, and every drawn number.  "photos" holds what is drawn anew for each of the three photos."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.abspath(os.path.join(HERE, '..', '..'))
CELL = dict(exact=.2268, usual=.1975, tablet=.1924, phone=.1657, desk24=.27445, desk27=.31134)            # mm, ../../zoom/check/camera.py and ../../desk/check/camera.py
MAIN, HARSH, ROUNDS, PAIRS = ('usual', 'exact', 'tablet', 'phone', 'desk24', 'desk27'), ('usual', 'phone'), 16, 12
START, START_HARSH = 9401, 9501


def times():
    """ISO x seconds that each real close-up needed, put to f/2.2, and the time it chose (../../rough/exposure.py picks the same photos)."""
    out = []
    for l in open(os.path.join(STILL, 'nearer', 'edges.jsonl')):
        r = json.loads(l)
        if r.get('iso') and r.get('exposure') and r['focal'] < 2.6 and r['kind'] == 'processed':
            out.append((r['iso'] * r['exposure'] * (2.2 / (1.8 if r['focal'] < 2 else 2.2)) ** 2, r['exposure'], r['id']))
    return sorted(out)


TIMES = times()


def bell(rng, a, b, lo=-np.inf, hi=np.inf):
    while True:
        x = rng.normal(a, b)
        if lo <= x <= hi:
            return x


def by_size(rng, lo, hi):
    return float(np.exp(rng.uniform(np.log(lo), np.log(hi))))


def hold(seed, screen, first):
    rng = np.random.default_rng([seed, 9400])
    u, desk = rng.uniform, screen.startswith('desk')
    stop = 1.6 if desk else 2.2
    nits = by_size(rng, 100, 300 if desk else 500)
    need = 350 / nits * (stop / 2.2) ** 2
    near = sorted(TIMES, key=lambda t: abs(np.log(t[0] / need)))[:15]
    s = dict(nits=nits, open=near[int(rng.integers(15))][1], glare=u(.02, .04) if first else u(.01, .03))
    middle = 1.2 if desk or first else 1.15
    s['blur'] = float(np.exp(bell(rng, np.log(middle), .23, np.log(.8), np.log(2.2))))
    s['screen_seed'] = int(rng.integers(2 ** 31))
    if first:
        s.update(colour=bell(rng, 2.5, .6, .5, 4), blur_side=s['blur'] * u(1.3, 2.0), nr=u(.7, 1.3), local=u(.1, .3), wave=u(0, 8), sharpen=u(.3, .9), contrast=u(.6, 1.0), white=u(.5, .7), uneven=u(.015, .03),
                 lcdscale=u(.9, 1.3))
    else:
        s.update(colour=bell(rng, 1.5, .55, 0, 3.2), peak=u(.75, 1.0), quiet_colour=u(.8, 1.3), quiet=u(.4, 1.0), sharp=u(.3, .9), lift=u(.05, .3), curve=u(.06, .2), shading_left=u(0, .15), colour_left=u(0, .1),
                 disc=u(.4, .8), coma=u(.2, .6), halo=u(.02, .06), stretch=u(.05, .4), fringe=u(.5, 1.5), bend=u(.2, 1.0), blur_corner=s['blur'] * (u(1.1, 1.6) if desk else u(1.9, 2.95)), bowl=u(.1, .5) if desk else 0.0,
                 bow=u(-2, 2) if desk else u(-5, 5), mix=u(-.3, .3), mid_x=u(-40, 40), mid_y=u(-40, 40), gamma_side=u(.03, .06), uneven_screen=u(.015, .03),
                 half_angle=u(27, 38) if desk else u(28, 38) if screen == 'phone' else u(26, 33), room=(u(.01, .04) if desk else u(0, .02)) * 200 / nits)
        if desk:                                                       # a cheap monitor, as in ../../zoom/check/camera.py
            s.update(sparkle=u(.025, .045), matt_share=u(.15, .3), polarity=u(.01, .02), gamma=u(2.0, 2.5), slope=u(.03, .1), dark=u(.001, .004), panel_x=0.0, panel_y=0.0)
        else:
            s.update(slope=u(0, .08), slope_way=u(0, 360), panel_x=u(0, 1), panel_y=u(0, 1), blend=str(rng.choice(['area', 'linear', 'cubic'])))
    mm, tip, way, turn = (u(150, 200) if desk else u(50, 60)), 10 * np.sqrt(u(0, 1)), u(0, 360), u(-5, 5)
    reach, photos = 30 if desk else 5, []
    off = u(-reach, reach, 2)
    lean = tip * np.array([np.cos(np.radians(way)), np.sin(np.radians(way))])
    for n in range(3):
        a, t, d, o = lean, turn, mm, off
        if n:
            a, t, d, o = lean + rng.normal(0, 2, 2), turn + rng.normal(0, 1.5), mm * (1 + rng.normal(0, .02)), off + rng.normal(0, 3, 2)
        photos.append(dict(mm=float(d), tip=float(np.hypot(*a)), tip_way=float(np.degrees(np.arctan2(a[1], a[0])) % 360), turn=float(t), off_cells=[float(o[0]), float(o[1])], focus_off=u(-5, 5) if desk else u(-1, 1),
                           shake=u(2.5, 10), shake_way=u(0, 360)))
    r = lambda v: round(v, 5) if isinstance(v, float) else [r(x) for x in v] if isinstance(v, list) else v
    return {k: r(float(v) if isinstance(v, np.floating) else v) for k, v in s.items()}, [{k: r(v) for k, v in p.items()} for p in photos]


def main():
    lot = np.random.default_rng(9400)
    lines, seed = [], START
    for n in range(ROUNDS):                                            # in each round one hold of each kind, and of two of the six the later photos are read singly as well
        single = set(lot.choice(6, 2, replace=False).tolist())
        for i, screen in enumerate(MAIN):
            lines.append((seed, 'main', n + 1, screen, 'near-main15' if screen.startswith('desk') else 'near-close', i in single))
            seed += 1
    single = {(a, int(b)) for a in HARSH for b in lot.choice(PAIRS, PAIRS // 3, replace=False)}
    seed = START_HARSH
    for n in range(PAIRS):
        for screen in HARSH:
            lines.append((seed, 'harsher', n + 1, screen, 'first', (screen, n) in single))
            seed += 1
    for seed, part, n, screen, camera, single in lines:
        s, photos = hold(seed, screen, camera == 'first')
        print(json.dumps(dict(simulated=True, seed=seed, part=part, round=n, screen=screen, camera=camera, code='z100', singles=single, drawn=s, photos=photos)))


def extra():
    H, seed = [json.loads(l) for l in open(os.path.join(HERE, 'holds.jsonl'))], 9601
    for h in H:                                                        # the first two rounds, the colour smoothed on the numbers of the file and not in light
        if h['part'] == 'main' and h['round'] <= 2:
            print(json.dumps(dict(h, seed=seed, like=h['seed'], part='numbers', singles=False, drawn=dict(h['drawn'], coded=1.0))))
            seed += 1
    seed = 9621
    for h in H:                                                        # a phone's screen from nearer, so that the code fills two thirds to three quarters of the photo's short side, as ../../show.html says
        if h['part'] == 'main' and h['screen'] == 'phone' and h['round'] <= 12:
            fill = np.random.default_rng([h['seed'], 9402]).uniform(2 / 3, 3 / 4)
            by = 1586 * CELL['phone'] * 375 / (fill * 3024) / h['photos'][0]['mm']
            print(json.dumps(dict(h, seed=seed, like=h['seed'], part='nearer', singles=False, fill=round(fill, 3), photos=[dict(p, mm=round(p['mm'] * by, 5)) for p in h['photos']])))
            seed += 1


def more():
    seed = 9641
    for h in map(json.loads, open(os.path.join(HERE, 'holds.jsonl'))):
        if h['part'] == 'main' and 3 <= h['round'] <= 6:
            print(json.dumps(dict(h, seed=seed, like=h['seed'], part='numbers', singles=False, drawn=dict(h['drawn'], coded=1.0))))
            seed += 1


if __name__ == '__main__':
    {'extra': extra, 'more': more}.get((sys.argv[1:] or [''])[0], main)()
