"""Shared by the scripts here: make a wave code, photograph it with cam.py, measure or read it.  SIMULATION ONLY."""
import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import sim, cam, wave2
import trial as old                     # ../trial.py: the designs of E24

SIDE, G = 375, 6
N = SIDE - 2 * G
RES = os.path.join(HERE, 'results')
CASES = [(3.5, 1.5), (4.0, 1.5), (3.5, 3.5)]
E24 = {(3.5, 1.5): 89072, (4.0, 1.5): 101887, (3.5, 3.5): 36203}      # ../results/trial.txt, simulated

_designs = {}


def e24_plan(m, blur, back=3.0, **kw):
    """The code E24 designed for this photo (ring by ring, `back` dB of safety)."""
    key = (m, blur, back)
    if key not in _designs:
        _designs[key] = old.design(m, blur, back_db=back)
    return wave2.Plan(N, wave2.table_bits(N, _designs[key]), **kw)


def shoot(plan, coded, m, blur, seed, noise=0.02, uneven=0.02, clip=2.5, peak='clip', rounds=40, bayer=True, how='box', os_=3):
    """Make the picture, photograph it, take the photo apart into waves.  Returns Y and facts about the picture."""
    w, Xt, k, info = wave2.shape(plan, coded, clip, peak, rounds)
    pic = wave2.to_light(w, sim.LO, sim.HI, clip, G)
    rng = np.random.default_rng(seed + 100)
    shown = pic * (1 + rng.normal(0, uneven, pic.shape)) if uneven else pic
    rgb, geo = cam.photo(shown, m, blur, noise, rng, bayer=bayer)
    return cam.front(rgb, geo, N, G, m, how, os_), info


def some_bytes(plan, rate, seed):
    nbytes = int(plan.nbits * rate / 8) - 32
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    return data, wave2.code_bits(data, plan)


def attempt(plan, nbytes, m, blur, seed, shoot_kw=None, read_kw=None):
    """One code of nbytes made, photographed and read.  True if the bytes came back and passed their SHA-256."""
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    coded = wave2.code_bits(data, plan)
    Y, info = shoot(plan, coded, m, blur, seed, **(shoot_kw or {}))
    out, facts = wave2.decode(Y, plan, nbytes, **(read_kw or {}))
    return out == data, facts, info


def biggest(plan, m, blur, shoot_kw=None, read_kw=None, seeds=(1, 2), lo=0.30, hi=0.96, step=0.01, log=None):
    """The biggest code (in steps of `step` of the coded bits) that came back whole for every seed.  Searched by
    halving, then the size above the answer is tried too, so that 'the next size up failed' is true."""
    tried = {}
    def whole(rate):
        r = round(rate, 4)
        if r not in tried:
            nbytes = int(plan.nbits * r / 8) - 32
            n = 0
            for s in seeds:
                ok = attempt(plan, nbytes, m, blur, s, shoot_kw, read_kw)[0]
                n += ok
                if not ok:
                    break
            tried[r] = (nbytes, n)
            if log:
                log(f"      rate {r:.3f} {nbytes:7d} bytes: {n}/{len(seeds)}")
        return tried[r][1] == len(seeds)
    a, b = lo, hi
    if not whole(a):
        return dict(bytes=0, rate=0.0, tried=tried)
    if whole(b):
        return dict(bytes=tried[round(b, 4)][0], rate=b, tried=tried)
    while b - a > step * 1.5:
        c = round((a + b) / 2 / step) * step
        a, b = (c, b) if whole(c) else (a, c)
    return dict(bytes=tried[round(a, 4)][0], rate=round(a, 4), next_up=tried[round(b, 4)], tried={str(k): v for k, v in tried.items()})
