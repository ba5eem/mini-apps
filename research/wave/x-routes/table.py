"""The routes table, from the ceilings that routes.py worked out (results/grid-*.json) and the ratio of calib.json.
COMPUTED: the "realistic" figures are a computed ceiling times a ratio taken from a simulation (E24).  Run by
`python3 routes.py table`.  Writes results/routes.txt and routes.json."""
import glob, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, 'results')
BLURS = (0.7, 1.0, 1.3, 1.5, 2.5, 3.5)

# name, cells, m_page, sensor, photos, noise, height factor, note
ROUTES = [
    ('REFERENCE: 12 MP raw, 20 cm, exact 2x setting, noise 2%, one photo', 375, 3.3, 'bayer', 1, 0.02, 1, ''),
    ('the usual display setting (2.9 camera pixels a page pixel)', 375, 2.9, 'bayer', 1, 0.02, 1, 'as if the Mac drew cells exactly; it does not (E16)'),
    ('noise 1%', 375, 3.3, 'bayer', 1, 0.01, 1, ''),
    ('2 photos', 375, 3.3, 'bayer', 2, 0.02, 1, ''),
    ('4 photos', 375, 3.3, 'bayer', 4, 0.02, 1, ''),
    ('8 photos', 375, 3.3, 'bayer', 8, 0.02, 1, ''),
    ('48 MP quad Bayer, unprocessed', 375, 3.3, 'quad', 1, 0.02, 1, 'iOS gives no such picture'),
    ('2x camera mode', 375, 3.3, 'quad', 1, 0.02, 1, 'it is the middle of the 48 MP sensor: the same row'),
    ('a code that loads brightness and colour for a quad sensor', 375, 3.3, 'quad', 1, 0.02, 1, 'same ceiling: see the second table'),
    ('pretend sensor: 4x the photosites, ordinary Bayer', 375, 3.3, 'bayer2x', 1, 0.02, 1, 'no such iPhone camera at 20 cm'),
    ('750 cells across (a cell to a real screen pixel)', 750, 3.3, 'bayer', 1, 0.02, 1, ''),
    ('750 cells, 48 MP quad unprocessed', 750, 3.3, 'quad', 1, 0.02, 1, 'iOS gives no such picture'),
    ('taller: 375 x 500', 375, 3.3, 'bayer', 1, 0.02, 500 / 375, 'comparison only'),
    ('taller: 375 x 667', 375, 3.3, 'bayer', 1, 0.02, 667 / 375, 'comparison only'),
    ('noise 1% + 4 photos', 375, 3.3, 'bayer', 4, 0.01, 1, ''),
    ('noise 1% + 8 photos', 375, 3.3, 'bayer', 8, 0.01, 1, ''),
    ('noise 1% + 48 MP quad', 375, 3.3, 'quad', 1, 0.01, 1, 'iOS gives no such picture'),
    ('noise 1% + 48 MP quad + 4 photos', 375, 3.3, 'quad', 4, 0.01, 1, 'iOS gives no such picture'),
    ('750 cells + noise 1%', 750, 3.3, 'bayer', 1, 0.01, 1, ''),
    ('750 cells + 4 photos', 750, 3.3, 'bayer', 4, 0.02, 1, ''),
    ('750 cells + noise 1% + 4 photos', 750, 3.3, 'bayer', 4, 0.01, 1, ''),
    ('750 cells + noise 1% + 8 photos', 750, 3.3, 'bayer', 8, 0.01, 1, ''),
    ('750 cells + noise 1% + 48 MP quad', 750, 3.3, 'quad', 1, 0.01, 1, 'iOS gives no such picture'),
    ('750 cells + noise 1% + 48 MP quad + 4 photos', 750, 3.3, 'quad', 4, 0.01, 1, 'iOS gives no such picture'),
    ('usual display setting + noise 1%', 375, 2.9, 'bayer', 1, 0.01, 1, 'as if the Mac drew cells exactly'),
]


def load():
    grid = {}
    for f in sorted(glob.glob(os.path.join(RESULTS, 'grid-*.json'))):
        for r in json.load(open(f)):
            grid[(r['cells'], r['m_page'], r['sensor'], r['blur'], r['photos'], r['noise'])] = r
    return grid


def needs(kbs, target=100.0):
    """The softest blur at which the route still gives `target` KB (KB falls as blur grows; straight lines between
    the blurs worked out, on a log scale of KB)."""
    if kbs[0] < target:
        return None
    if kbs[-1] >= target:
        return BLURS[-1]
    for i in range(len(BLURS) - 1):
        if kbs[i] >= target > kbs[i + 1]:
            t = (np.log(kbs[i]) - np.log(target)) / (np.log(kbs[i]) - np.log(kbs[i + 1]))
            return BLURS[i] + t * (BLURS[i + 1] - BLURS[i])


def main():
    grid = load()
    cal = json.load(open(os.path.join(RESULTS, 'calib.json')))
    ratio, rlo, rhi = cal['ratio_mid'], cal['ratio_low'], cal['ratio_high']
    rows = []
    for name, cells, mp, sensor, photos, noise, tall, note in ROUTES:
        got = [grid.get((str(cells), mp, sensor, b, photos, noise)) for b in BLURS]
        if any(g is None for g in got):
            print('not worked out yet:', name)
            continue
        whole = [int(cells) ** 2 * tall * g['shaped'] / 8000 for g in got]
        hard = [int(cells) ** 2 * tall * g['hard'] / 8000 for g in got]
        real = [w * ratio for w in whole]
        rows.append(dict(name=name, note=note, cells=cells, m_page=mp, sensor=sensor, photos=photos, noise=noise, tall=tall,
                         shaped_bits=[g['shaped'] for g in got], even_bits=[g['even'] for g in got], ceiling_kb=whole, hard_kb=hard, realistic_kb=real,
                         needs_blur=needs(real), needs_blur_low=needs([w * rlo for w in whole]), needs_blur_high=needs([w * rhi for w in whole])))
    L = []
    L += ['Every remaining route to 100 KB in one still picture 375 page pixels wide.  COMPUTED from a model; no photo, no phone.',
          '',
          'ceiling    the most the modelled screen and camera could carry whatever the reader (shaped ceiling of routes.py), for the',
          '           whole picture with nothing taken off.  COMPUTED.',
          f'realistic  ceiling x {ratio:.3f}: the share of that ceiling a wave code really returned from pretend raw photos in E24',
          f'           (twelve photos; lowest {rlo:.3f}, highest {rhi:.3f}; results/calib.txt).  COMPUTED from a SIMULATED ratio.',
          '           It stands for today\'s wave code and reader, told where the cells are.  It is not a measurement.',
          'blur       of the lens, in 12 MP camera pixels.  Specs suggest 0.5 to 0.9 in focus, 1.3 with slight tilt (prior-art.md); E24',
          '           assumed 1.5; what a phone really did with dense codes looked like 3.5 (E19).  Nobody has measured it.',
          'The camera: 3.3 twelve-megapixel camera pixels to a page pixel (a Pro iPhone at its nearest focus, 20 cm, from a 13-inch',
          'MacBook Air at its exact 2x setting), screen unevenness 2% of each real pixel, colours mixed as in sim.py.',
          'A cell is one page pixel = 2 x 2 real pixels, except in the 750 rows where it is one real pixel.',
          '',
          'TABLE 1.  Realistic KB at each blur, ranked by the column for blur 1.0.  "needs" is the softest photo that still gives',
          '100 KB (in brackets: with the lowest and the highest ratio).  never = not even at blur 0.7.', '']
    head = f"{'rank':>4}  {'route':<60} | " + ' '.join(f"{b:>5.1f}" for b in BLURS) + f" | {'needs blur under':<22} | {'rank at 3.5':>11} | note"
    L += [head, '-' * len(head)]
    order = sorted(range(len(rows)), key=lambda i: -rows[i]['realistic_kb'][1])
    soft = sorted(range(len(rows)), key=lambda i: -rows[i]['realistic_kb'][-1])
    fmt = lambda x: 'never' if x is None else ('3.5+' if x >= 3.5 else f"{x:.1f}")
    for rank, i in enumerate(order, 1):
        r = rows[i]
        r['rank_at_1.0'], r['rank_at_3.5'] = rank, soft.index(i) + 1
        nd = f"{fmt(r['needs_blur'])} ({fmt(r['needs_blur_low'])} to {fmt(r['needs_blur_high'])})"
        L.append(f"{rank:>4}  {r['name']:<60} | " + ' '.join(f"{k:5.0f}" for k in r['realistic_kb']) + f" | {nd:<22} | {r['rank_at_3.5']:>11} | {r['note']}")
    L += ['', 'TABLE 1b.  The same routes: the ceiling itself, KB for the whole picture (COMPUTED), and in brackets the hard ceiling',
          '(what nothing held between black and white can beat).', '']
    for i in order:
        r = rows[i]
        L.append(f"      {r['name']:<60} | " + ' '.join(f"{k:5.0f}" for k in r['ceiling_kb']) + ' | hard: ' + ' '.join(f"{k:5.0f}" for k in r['hard_kb']))

    # where the information lives: brightness and colour, 12 MP against 48 MP
    L += ['', 'TABLE 2.  Brightness and colour, bits a cell (COMPUTED).  375 cells, one photo, noise 2%.  "even" spends the same on',
          'every light of every cell; "shaped" spends where it pays, which is the most a code that treats brightness and colour',
          'differently could get.  "brightness only" moves the three lights of a cell together; "colour only" moves them apart.', '',
          f"{'sensor':<10} {'blur':>5} | {'even':>6} {'shaped':>6} {'shaped adds':>11} | {'brightness only':>15} {'colour only':>11}"]
    split = []
    for sensor in ('bayer', 'quad', 'bayer2x'):
        for b in BLURS:
            g = grid.get(('375', 3.3, sensor, b, 1, 0.02))
            if g and 'bright_only' in g:
                split.append(dict(sensor=sensor, blur=b, even=g['even'], shaped=g['shaped'], bright_only=g['bright_only'], colour_only=g['colour_only']))
                L.append(f"{sensor:<10} {b:5.1f} | {g['even']:6.2f} {g['shaped']:6.2f} {100 * (g['shaped'] / g['even'] - 1):10.1f}% | {g['bright_only']:15.2f} {g['colour_only']:11.2f}")

    # which unknown moves the figure most
    ref = rows[[r['name'] for r in rows].index(ROUTES[0][0])]
    k = ref['realistic_kb']
    L += ['', 'TABLE 3.  What each unknown is worth to the reference route (realistic KB, COMPUTED).', '',
          f"blur of the photo, 0.7 against 3.5:                 {k[0]:.0f} against {k[-1]:.0f} KB   (x {k[0] / k[-1]:.1f})",
          f"blur inside what the specs suggest, 0.7 against 1.3: {k[0]:.0f} against {k[2]:.0f} KB   (x {k[0] / k[2]:.2f})"]
    def by(name):
        return rows[[r['name'] for r in rows].index(name)]['realistic_kb']
    for label, name in (('noise 1% against 2%', 'noise 1%'), ('camera pixels a page pixel, 2.9 against 3.3', 'the usual display setting (2.9 camera pixels a page pixel)'),
                        ('4 photos against 1', '4 photos'), ('750 cells against 375', '750 cells across (a cell to a real screen pixel)'),
                        ('48 MP quad against 12 MP', '48 MP quad Bayer, unprocessed')):
        try:
            o = by(name)
        except ValueError:
            continue
        L.append(f"{label + ':':<52} at blur 1.0  x {o[1] / k[1]:.2f},  at 1.5  x {o[3] / k[3]:.2f},  at 3.5  x {o[5] / k[5]:.2f}")
    L.append(f"the ratio itself (today's code and reader), {rlo:.3f} to {rhi:.3f}:  x {rhi / rlo:.2f}")

    # the checks
    chk = []
    for f in sorted(glob.glob(os.path.join(RESULTS, 'check-*.json'))):
        c = json.load(open(f))
        chk.append(dict(name=os.path.basename(f)[6:-5], what=c['case']['what'], ceiling_kb=c['predicted']['ceiling_kb'],
                        realistic_kb=c['predicted']['realistic_kb'], decoded=c['best_bytes']))
    if chk:
        L += ['', 'TABLE 4.  Rows checked by a wave code that had to return its bytes from a matching pretend photo (SIMULATED;',
              'check.py, results/check-*.txt).  "decoded" is the most bytes that came back whole twice, sizes about 5% apart.', '',
              f"{'check':<5} {'ceiling KB':>10} {'realistic KB':>12} {'decoded bytes':>13} {'decoded / ceiling':>17}  what"]
        for c in chk:
            L.append(f"{c['name']:<5} {c['ceiling_kb']:10.1f} {c['realistic_kb']:12.1f} {c['decoded']:13d} {c['decoded'] / 1000 / c['ceiling_kb']:17.3f}  {c['what']}")
    text = '\n'.join(L)
    print(text)
    open(os.path.join(RESULTS, 'routes.txt'), 'w').write(text + '\n')
    json.dump(dict(blurs=BLURS, ratio=ratio, ratio_low=rlo, ratio_high=rhi, routes=rows, brightness_and_colour=split, checks=chk),
              open(os.path.join(RESULTS, 'routes.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
