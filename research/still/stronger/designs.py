"""The codes that are tried, by name.  designs.json: name ->
  mix    {number of sums: share of the data bits}, made by lightcode.py, strewn over the places as p100's bits are; or
  Q, x (len(Q), K), y (K), group (9 kinds of bit by 8 rings)    design.py's, where the number of sums may go by the place, drawn by lot by mixcode.py
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, '..', 'final'))
import cellcode, lightcode, mixcode                                                  # noqa: E402
FILE = os.environ.get('DESIGNS', os.path.join(HERE, 'designs.json'))


def rings():
    lay = cellcode.layout('p100')
    i, j = np.nonzero(lay.data)
    return np.minimum((np.hypot(i - 187, j - 187) / (187 * 2 ** .5) * 8).astype(int), 7)


def kinds(group):
    """which kind every place is, in the order of ../final/cellcode.py before the shuffle: colour, cell, bit of the level"""
    r, g = rings(), np.asarray(group)
    return np.stack([np.stack([g[c * 3 + b][r] for b in range(3)], 1) for c in range(3)]).ravel()


def all_of_them():
    return json.load(open(FILE)) if os.path.exists(FILE) else {}


def add_mix(name, mix, **notes):
    d = all_of_them()
    d[name] = dict(mix=mix, **notes)
    json.dump(d, open(FILE, 'w'), indent=None)


def add(name, mix, group, **notes):
    d = all_of_them()
    d[name] = dict(Q=[int(q) for q in mix.Q], x=np.round(mix.x, 6).tolist(), y=np.round(mix.y, 6).tolist(), group=np.asarray(group).tolist(), **notes)
    json.dump(d, open(FILE, 'w'), indent=None)


def get(name):
    lay = cellcode.layout('p100')
    if name == 'p100':
        return lay.code, lay.perm
    d = all_of_them()[name]
    if 'mix' in d:
        code = lightcode.Light(lay.code.k, lay.code.n, {int(q): v for q, v in d['mix'].items()}, d.get('Z', 314), d.get('seed', 1))
        return code, lay.perm
    code = mixcode.Mixed(lay.code.k, lay.code.n, d['Q'], np.array(d['x']), np.array(d['y']), kinds(d['group']))
    return code, code.place
