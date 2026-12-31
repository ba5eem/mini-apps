"""Review harness (scratch).  SIMULATION ONLY.  Copies sim.photo with extra impairments; reads with the wave reader and a cell reader."""
import sys, os, json, time, hashlib, io
import numpy as np
from scipy import ndimage as ndi
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, R + '/sim'); sys.path.insert(0, R + '/wave')
import sim, waves, wave, ldpc
LO, HI = sim.LO, sim.HI
G = 6; N = 375 - 2 * G
TJ = json.load(open(R + '/wave/results/trial.json'))

def table(m, blur, back=3.0):
    for r in TJ:
        if (r['m'], r['blur'], r['back']) == (m, blur, back):
            return np.array(r['table'])
    raise KeyError

def enc(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
def dec(v):
    v = np.clip(v, 0, 1); return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)

def photo2(levels, m, blur, noise, rng, uneven=0.02, q8=False, gamma=1.0, rescale=None, clip=None, vign=0.0, blur2=None,
           theta=1.7, off=(0.31, 0.17), lin_rescale=False):
    Nn = levels.shape[0]
    want = (levels - LO) / (HI - LO)
    per, ss = 9, 9.0
    if q8 or rescale or gamma != 1.0:
        code = enc(want)
        if q8 or rescale:
            code = np.round(code * 255) / 255
        if rescale:
            if lin_rescale: code = dec(code)
            d = np.repeat(np.repeat(code, 2, 0), 2, 1)
            n2 = int(round(d.shape[0] * rescale))
            p = (np.arange(n2) + 0.5) / rescale - 0.5
            at = np.meshgrid(p, p, indexing='ij')
            code = np.stack([ndi.map_coordinates(d[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1)
            if lin_rescale: code = enc(code)
            code = np.round(code * 255) / 255
            per, ss = 6, 2 * rescale * 6
        light = LO + (HI - LO) * dec(code) ** gamma
    else:
        light = levels
    light = light.astype(np.float32)
    if uneven:
        light = light * (1 + rng.normal(0, uneven, light.shape).astype(np.float32))
    mask = np.zeros((per, per, 3), np.float32)
    for k in range(3):
        mask[0:per * 8 // 9, k * per // 3:k * per // 3 + per * 2 // 9, k] = 1
    mask /= mask[:, :, 0].mean()
    fine = np.kron(light, np.ones((per, per, 1), np.float32)) * np.tile(mask, (light.shape[0], light.shape[1], 1))
    def blurred(b):
        sig = np.sqrt(b ** 2 + 1 / 12.0) * ss / m
        return np.stack([ndi.gaussian_filter(fine[:, :, c], sig, mode='nearest') for c in range(3)], -1)
    W = int(np.ceil(Nn * m * 1.06)) + 8; W += W % 2
    geo = dict(m=m, th=np.deg2rad(theta), c0=(W - 1) / 2.0, N=Nn, off=off)
    ii, jj = np.mgrid[0:W, 0:W].astype(np.float64)
    x, y = (jj - geo['c0']) / m, (ii - geo['c0']) / m
    u = np.cos(geo['th']) * x - np.sin(geo['th']) * y + Nn / 2.0 + off[0]
    v = np.sin(geo['th']) * x + np.cos(geo['th']) * y + Nn / 2.0 + off[1]
    at = np.stack([v * ss - 0.5, u * ss - 0.5])
    f1 = blurred(blur)
    seen = np.stack([ndi.map_coordinates(f1[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1)
    del f1
    # r2: 1 at the corner of the code, centre of the falloff 30% of the half-width off the code's centre
    half = Nn / 2.0
    r2 = ((x - 0.3 * half) ** 2 + (y + 0.2 * half) ** 2) / (2 * half ** 2)
    if blur2 is not None:
        f2 = blurred(blur2)
        s2 = np.stack([ndi.map_coordinates(f2[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1)
        del f2
        w = np.clip((x ** 2 + y ** 2) / (2 * half ** 2), 0, 1)[:, :, None]
        seen = (1 - w) * seen + w * s2
    seen = seen @ sim.XT.T
    if vign:
        seen = seen * (1 - vign * r2)[:, :, None]
    masks = np.zeros((W, W, 3), bool)
    masks[0::2, 0::2, 0] = masks[0::2, 1::2, 1] = masks[1::2, 0::2, 1] = masks[1::2, 1::2, 2] = True
    raw = (seen * masks).sum(-1)
    gain = (sim.NOISE_GAIN[None, None, :] * masks).sum(-1)
    sd = gain * np.sqrt((0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * np.clip(raw, 0, None))
    raw = raw + rng.normal(0, 1, raw.shape) * sd
    if clip is not None:
        raw = np.minimum(raw, clip)
    return raw, masks, geo

def flat(rgb, geo):
    """blind flat-field: divide each colour by a quadratic surface fitted to the photo (coarse blocks)."""
    W = rgb.shape[0]; b = 32
    n = W // b
    out = rgb.copy()
    yy, xx = np.mgrid[0:n, 0:n]
    cy, cx = (yy + 0.5) * b, (xx + 0.5) * b
    inside = (np.abs(cx - geo['c0']) < 0.44 * geo['N'] * geo['m']) & (np.abs(cy - geo['c0']) < 0.44 * geo['N'] * geo['m'])
    def basis(x, y):
        x, y = x / W - .5, y / W - .5
        return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1)
    Y, X = np.mgrid[0:W, 0:W].astype(float)
    B = basis(X, Y)
    for c in range(3):
        blk = rgb[:n * b, :n * b, c].reshape(n, b, n, b).mean((1, 3))
        co = np.linalg.lstsq(basis(cx[inside], cy[inside]), blk[inside], rcond=None)[0]
        s = B @ co
        out[:, :, c] = rgb[:, :, c] / s * s[int(geo['c0']), int(geo['c0'])]
    return out

def process(rgb, sharpen=0.0, contrast=0.0, heic=None, bits8=True, denoise=0, white=0.9, undo_contrast=False, nolin=False, chroma=None):
    """A simple 'ordinary photo': undo colour mixing, sRGB curve, sharpen, optional denoise, 8 bits, HEIC; then the reader linearises it."""
    x = np.clip(rgb @ np.linalg.inv(sim.XT).T, 0, None) * white / HI
    if denoise:
        for c in range(3):
            x[:, :, c] = ndi.median_filter(x[:, :, c], denoise)
    if sharpen:
        for c in range(3):
            x[:, :, c] += sharpen * (x[:, :, c] - ndi.gaussian_filter(x[:, :, c], 1.2))
    v = enc(x)
    if contrast:
        v = 0.5 + 0.5 * np.tanh(contrast * (2 * v - 1)) / np.tanh(contrast)
    size = None
    if bits8:
        v8 = (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)
        if heic:
            from PIL import Image
            import pillow_heif
            pillow_heif.register_heif_opener()
            bio = io.BytesIO(); Image.fromarray(v8).save(bio, format='HEIF', quality=heic, **({'chroma': chroma} if chroma else {}))
            size = bio.tell(); bio.seek(0)
            v8 = np.asarray(Image.open(bio).convert('RGB'))
        v = v8 / 255.0
    if contrast and undo_contrast:
        v = 0.5 + 0.5 * np.arctanh(np.clip((2 * v - 1) * np.tanh(contrast), -0.999999, 0.999999)) / contrast
    if nolin:
        return v @ sim.XT.T, size
    return dec(v) * HI / white @ sim.XT.T, size      # back to the camera's own colours, linear, as the reader expects

def slipf(rms, seed=5):
    return sim.slip_field(N, rms, np.random.default_rng(seed)) if rms else None

def cells_seen(rgb, geo, m, slip=None, scale=0.0):
    box = max(1, int(round(m)))
    sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
    ci, cj = np.mgrid[0:N, 0:N]
    cu, cv = cj + G + 0.5, ci + G + 0.5
    if slip is not None:
        cu, cv = cu + slip[0], cv + slip[1]
    g = dict(geo, m=geo['m'] * (1 + scale))
    r, c = sim.to_camera(g, cu, cv)
    return np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=1, mode='nearest') for p in range(3)], -1)

class WaveCase:
    def __init__(self, m0, b0, rate, seed=1, clipk=2.5):
        self.plan = wave.Plan(N, table(m0, b0))
        self.nbytes = int(self.plan.nbits * rate / 8) - 32
        self.data = np.random.default_rng(seed).integers(0, 256, self.nbytes, dtype=np.uint8).tobytes()
        body = np.unpackbits(np.frombuffer(hashlib.sha256(self.data).digest() + self.data, np.uint8))
        self.coded = ldpc.Code(len(body), self.plan.nbits).encode(body)
        self.pic, _ = wave.encode(self.data, self.plan, LO, HI, clipk, G)
    def read(self, rgb, geo, m, slip=None, scale=0.0, do_decode=True):
        y = cells_seen(rgb, geo, m, slip, scale)
        if not do_decode:
            Y = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
            H, noise = wave.learn(self.plan, Y); Z, nv = wave.estimate(self.plan, Y, H, noise)
            llr = self.plan.soft(Z, nv)
            scr = np.random.default_rng(self.plan.scramble_seed).integers(0, 2, self.plan.nbits)
            llr = np.clip(llr * (1 - 2.0 * scr), -10, 10); ok = None
        else:
            out, f = wave.decode(y, self.plan, self.nbytes); llr = f['llr']; ok = out == self.data
        l = llr * (1 - 2.0 * self.coded)
        carried = 1 - np.mean(np.log2(1 + np.exp(-np.clip(l, -50, 50))))
        return dict(kb=self.plan.nbits * carried / 8000, carried=carried, need=8 * (self.nbytes + 32) / self.plan.nbits, ok=ok, nbytes=self.nbytes)

class CellCase:
    def __init__(self, Ms, seed=1):
        self.Ms = Ms; rng = np.random.default_rng(seed)
        n = N + 2 * G
        self.sym = {M: rng.integers(0, M, (n, n, 3)) for M in Ms}
        self.pics = {M: LO + (HI - LO) * self.sym[M] / (M - 1) for M in Ms}
    def read(self, rgb, geo, M, slip=None, scale=0.0, seed=3):
        rng = np.random.default_rng(seed)
        ci, cj = np.mgrid[0:N, 0:N]
        cu, cv = (cj + G + 0.5).ravel(), (ci + G + 0.5).ravel()
        sl = None if slip is None else (slip[0].ravel(), slip[1].ravel())
        g = dict(geo, m=geo['m'] * (1 + scale))
        X = sim.features(rgb, g, cu, cv, reach=2.0, K=9, slip=sl)
        S = self.sym[M][G:-G, G:-G].reshape(-1, 3)
        tr = rng.random(len(X)) < 0.4
        bits = []
        for c in range(3):
            t = S[:, c] / (M - 1) * 2 - 1
            pred = sim.fit(X[tr], t[tr])
            mi, er = sim.info(pred(X[tr]), S[tr, c], pred(X[~tr]), S[~tr, c], M)
            bits.append(mi)
        return dict(kb=N * N * sum(bits) / 8000, bits=sum(bits))
