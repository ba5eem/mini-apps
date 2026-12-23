"""Shared by the scripts that use wave3.py: photographs, sizes, searches.  SIMULATION ONLY."""
import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wave3, cam
sys.path.insert(0, os.path.join(HERE, '..'))
import ldpc, sim
import trial as old

SIDE, G = 375, 6
N = SIDE - 2 * G
RES = os.path.join(HERE, 'results')
CASES = [(3.5, 1.5), (4.0, 1.5), (3.5, 3.5)]
E24 = {(3.5, 1.5): 89072, (4.0, 1.5): 101887, (3.5, 3.5): 36203}      # ../results/trial.txt, simulated
_designs = {}


def look(m, blur):
    """How far the reader's pattern reaches and its step, in cells, and which front.  Set by the photo the code is made for."""
    return dict(how='wide', reach=2.0, step=0.5) if blur / m < 0.6 else dict(how='wide1', reach=4.0, step=1.0)


def ring_bits(m, blur, back=3.0):
    """E24's ring by ring bits, as bits for each wave (nw, 3)."""
    key = (m, blur, back)
    if key not in _designs:
        _designs[key] = old.design(m, blur, back_db=back)
    t, w = np.asarray(_designs[key], int), wave3.Waves(N)
    return t[np.minimum((w.fr * 128).astype(int), len(t) - 1)]


def coded_for(plan, seed):
    """Random coded bits.  Any code's words can be laid over them by choosing the scramble, so one photo serves for
    trying many sizes.  The sizes reported at the end are read again with the scramble fixed (confirm.py)."""
    return np.random.default_rng(seed + 5000).integers(0, 2, plan.nbits).astype(np.uint8)


def shoot(plan, X, m, blur, seed, clip=2.5, peak='clip', noise=0.02, uneven=0.02, bayer=True, rounds=60, dark=None):
    w = wave3.shape(plan, X, clip, peak, rounds)
    pic = wave3.to_light(w, sim.LO, sim.HI, clip, G)
    rng = np.random.default_rng(seed + 100)
    shown = pic * (1 + rng.normal(0, uneven, pic.shape)) if uneven else pic
    return cam.photo(shown, m, blur, noise, rng, bayer=bayer)


def kbytes(plan, llr, coded):
    """What the soft guesses carry, in bytes (not a size that decoded)."""
    return wave3.carried(llr, coded) * plan.nbits / 8


def search(plan, coded, rd_args, seeds_data, clip, peak, redo, rates, kind='sum', log=None, peak_rounds=60, **kw):
    """Try rates from the highest down on ready-made (rd, Z, nz) for each seed; the first where all decode."""
    tried = []
    for rate in rates:
        k = int(plan.nbits * rate / 8) * 8
        code = ldpc.Code(k, plan.nbits)
        whole = 0
        info = []
        for (seed, c0, fresh) in seeds_data:
            body = np.random.default_rng(seed).integers(0, 2, k).astype(np.uint8)
            sgn = 1 - 2.0 * (code.encode(body) ^ c0)
            rd, Z, nz = fresh()
            good, bits, f = wave3.finish(rd, Z, nz, code, sgn, clip, peak, redo, kind=kind, check=lambda b: (b == body).all(), peak_rounds=peak_rounds, **kw)
            whole += good
            info.append((f['rounds'], f['passes']))
            if not good:
                break
        tried.append((rate, k // 8 - 32, whole, info))
        if log:
            log(f"      rate {rate:.3f} {k // 8 - 32:7d} bytes: {whole}/{len(seeds_data)} {info}")
        if whole == len(seeds_data):
            return tried
    return tried
