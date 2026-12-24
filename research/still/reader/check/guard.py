#!/usr/bin/env python3
"""Is the guard of ../places.py fair?  Three questions put to it on a pretend photo that is there already.  SIMULATION ONLY.

    python3 guard.py PHOTO PLACES.npz|- [cuts]          cuts: how many other ways of cutting are tried (5)

PLACES is what the pretend camera wrote down of where its green pixels look; only the lines that say "off" use it, and the reader is not told.
1. leaks    The levels of one part of the known cells are swapped among each other, and the whole map is made again.  If a part really has no say in the map that
            it judges, that map must stay where it was.  Moved: how far the map that judges part 0 went, in cells, and beside it the map that all cells made.
2. another way of cutting the cells into four, five times: how the votes come out, and how far each map is from the truth.
3. net      For the net the map underneath was moved by all known cells, the judges among them.  Here the net is judged once as in ../places.py, and once with the
            map underneath fitted anew without the judges, for the old map and the new alike.
4. whole    The slow and certain way, which ../places.py gave up for being slow: four whole maps besides the real one, each moved from the four sides on by three
            of the parts only and judged by the fourth.  If the quick way is fair, the votes are about the same.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('one_reader', os.path.join(HERE, '..', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
P, terms, SIDE = m.places, m.places.frame.terms, m.SIDE
photo, places = sys.argv[1:3]
q = (np.arange(25) + .5) * 15
V, U = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
truth = None if places == '-' else np.load(places)


class Stop(Exception):
    pass


def alone(self, pl):
    Stop.at = self, pl
    raise Stop
real, P.Known.alone = P.Known.alone, alone
rd = m.Reader(photo)
rd.log = None
try:
    rd.look()
    sys.exit('no code found')
except Stop:
    K, start = Stop.at
P.Known.alone = real


def off(pl):
    if truth is None:
        return 'off -'
    x, y = pl(U, V, 1)
    x, y = x - pl.centre[0] + 4031 / 2, y - pl.centre[1] + 3023 / 2
    d = np.stack([ndi.map_coordinates(truth[k], [y / 8, (x - 1) / 8], order=3, mode='nearest') - z for k, z in (('U', U), ('V', V))])
    d -= np.median(d, 1, keepdims=True)
    o = np.hypot(*d)
    return f'off {np.sqrt((o ** 2).mean()):.4f} worst {o.max():.3f}'


def known(seed=8):
    k = P.Known(rd, K.lay)
    k.part = np.random.default_rng(seed).integers(0, P.FOLDS, len(k.i))
    k.votes, k.said, k.maps, k.nets = [], [], {}, {}
    k.say = k.said.append
    better, follow, without, search = k.better, k.follow, k.surfaces_without, k.search

    def new_better(what, old, new, *a, **z):
        r = better(what, old, new, *a, **z)
        k.votes.append((what.split(', moved')[0], (old - new).mean() / ((old - new).std() / np.sqrt(len(old)) + 1e-12), r, k.last))
        return r

    def new_follow(*a, **z):
        k.last = follow(*a, **z)
        return k.last

    def new_without(pl, order, apart=None):
        h, w = 0, k.part != 0                                          # the map that judges part 0, as surfaces_without() makes it
        res, G = k.slopes(pl, w)
        if apart is not None:
            res = res - np.einsum('ncpk,nk->nc', G, apart[h])
        n = pl.copy()
        n.coef = n.coef + k.surface(res, G, w, pl.order)
        k.maps[f'order {order}'] = n, pl
        return without(pl, order, apart)

    def new_search(pl, who, see, far, step, order, loose, way, *a, **z):
        r = search(pl, who, see, far, step, order, loose, way, *a, **z)
        name = f'search {way} {far}'
        if who.all():
            k.last = r
            k.maps[name] = k.maps.get(name, (None,))[0], r
        else:
            h = next(h for h in range(P.FOLDS) if not who[k.part == h].any())
            k.nets[h] = r.net if r.net is not None else k.nets.get(h)
            if h == 0:
                k.maps[name] = r, None
        return r
    k.better, k.follow, k.surfaces_without, k.search, k.last = new_better, new_follow, new_without, new_search, None
    return k


def apart(a, b):
    d = [np.stack(a(U, V, p)) - np.stack(b(U, V, p)) for p in range(3)]
    d = np.concatenate([x - x.mean(1, keepdims=True) for x in d], 1)                 # a constant shift does no harm: the weights take it up
    return np.sqrt((d ** 2).sum(0).mean()) / start_m


x0, y0 = start(np.array([SIDE / 2 - 20., SIDE / 2 + 20]), np.array([SIDE / 2] * 2), 1)
start_m = np.hypot(x0[1] - x0[0], y0[1] - y0[0]) / 40
print('the four sides:', off(start))
one = known()
final = one.alone(start)
print('votes as they are: ' + '  '.join(f'{w} {s:+.1f}{"*" if r else ""} ({off(pl)})' for w, s, r, pl in one.votes))
print('the map it keeps:', off(final))

print('1. leaks: part 0 has its levels swapped about')
two = known()
who = np.flatnonzero(two.part == 0)
two.t = two.t.copy()
two.t[who] = two.t[np.random.default_rng(1).permutation(who)]
two.alone(start)
for name in one.maps:
    if name in two.maps:
        a, b = one.maps[name], two.maps[name]
        print(f'   {name}: the map that judges part 0 moved by {apart(a[0], b[0]):.4f} cells, the map of all cells by {apart(a[1], b[1]):.4f}')

print('2. cut into four in other ways')
for seed in range(21, 21 + int((sys.argv[3:] or [5])[0])):
    k = known(seed)
    end = k.alone(start)
    print(f'   {seed}: ' + '  '.join(f'{w} {s:+.1f}{"*" if r else ""}' for w, s, r, _ in k.votes) + f'  | {off(end)}')

print('3. the net, asked its way and with the judges kept out of the map underneath')
pl, all_ = final, np.ones(len(one.u), bool)
A = terms(one.a, one.b, pl.order)
fair, his, base_ = {l: np.empty(len(one.u)) for l in P.LOOSE}, {l: np.empty(len(one.u)) for l in P.LOOSE}, np.empty(len(one.u))
his0 = np.empty(len(one.u))
for h in range(P.FOLDS):
    w = one.part != h
    z = ~w
    res, G = one.slopes(pl, w)
    AA, Ab = one.sums(res, G, w)
    other = res if pl.net is None else res - one.shifted(G, one.B, one.nets[h] - pl.net)          # the net that the search made without the judges
    d0 = one.surface(other, G, w, pl.order)
    res2 = other - np.einsum('ncpk,pkm,nm->nc', G, d0, A, optimize=True)
    BB, Bb = one.sums(res2, G, w)
    his0[z], base_[z] = one.size(res[z]), one.size(res2[z])
    for l in P.LOOSE:
        his[l][z] = one.size(res[z] - one.shifted(G[z], one.B[z], one.net(AA, Ab, l)))
        fair[l][z] = one.size(res2[z] - one.shifted(G[z], one.B[z], one.net(BB, Bb, l)))
res, G = one.slopes(pl, all_)
AA, Ab = one.sums(res, G, all_)
sig = lambda a, b: (a - b).mean() / ((a - b).std() / np.sqrt(len(a)) + 1e-12)
print(f'   what the judges leave over on the map underneath: {his0.mean():.5f} when they helped to make it, {base_.mean():.5f} when they did not')
for l in P.LOOSE:
    print(f'   loose {l}: its way {sig(his0, his[l]):+.1f} sigma, judges kept out {sig(base_, fair[l]):+.1f} sigma; with it the map is {off(pl.copy(one.net(AA, Ab, l)))} (without: {off(pl)})')


print('4. four whole maps, each made without its judges')
k = known()
best = [start] * 5
left = k.left_out(best)
for way in ('smooth', 'net'):
    new = [start] * 5
    for far, step, order, loose in ((4.0, .5, 4, 1.0), (1.0, .25, 6, .5)):
        new = [k.search(pl, k.part != h, k.see(pl, far, step), far, step, order, loose, way) for h, pl in enumerate(new)]
    gone = k.left_out(new)
    if type(k).better(k, f'search, {way}', left, gone):
        best, left = new, gone


def moved(pl, order, who, rounds=6):
    pl = pl.copy()
    pl.set(max(order, pl.order))
    for _ in range(rounds):
        d = k.surface(*k.slopes(pl, who), who, pl.order)
        pl = pl.copy()
        pl.coef += d
        e = terms(k.a, k.b, pl.order) @ d.reshape(6, -1).T
        if np.sqrt(np.mean((e - e.mean(0)) ** 2)) < .003:
            break
    return pl


now, said = best, []
for order in (4, 6, 7, 8):
    base_maps = [k.plainer(pl, 4) for pl in now] if order == 4 else now if order == 6 else tried
    if any(pl is None for pl in base_maps):
        continue
    tried = [moved(pl, order, k.part != h) for h, pl in enumerate(base_maps)]
    gone = k.left_out(tried)
    d = left - gone
    sigma = d.mean() / (d.std() / np.sqrt(len(d)))
    said.append(f'order {order}: {left.mean():.4f} before, {gone.mean():.4f} after, {sigma:+.1f}{"*" if sigma > 3 else ""} (the map of all cells {off(tried[-1])})')
    if sigma > 3:
        best, left = tried, gone
print('   ' + '\n   '.join(said))
