import sys, time, json, numpy as np
from h import *
POINT = sys.argv[1]; names = sys.argv[2:]
if POINT == 'sharp': m, blur, wc, Ms = 4.0, 1.5, WaveCase(4.0, 1.5, 0.8), (16,)
else: m, blur, wc, Ms = 3.5, 3.5, WaveCase(3.5, 3.5, 0.75), (2, 4)
cc = CellCase(Ms)
C = {
 'base': {}, 'q8': dict(ph=dict(q8=True)),
 'gam1.05': dict(ph=dict(gamma=1.05)), 'gam1.09': dict(ph=dict(gamma=1.0909)), 'gam0.92': dict(ph=dict(gamma=0.9167)),
 'clip.9': dict(ph=dict(clip=0.9)), 'clip.8': dict(ph=dict(clip=0.8)), 'clip.7': dict(ph=dict(clip=0.7)),
 'slip.05': dict(rd=dict(slip=slipf(.05))), 'slip.1': dict(rd=dict(slip=slipf(.1))), 'slip.2': dict(rd=dict(slip=slipf(.2))), 'slip.3': dict(rd=dict(slip=slipf(.3))),
 'shift.3': dict(rd=dict(slip=(np.full((N, N), .3), np.full((N, N), -.2)))),
 'scale.0005': dict(rd=dict(scale=.0005)), 'scale.001': dict(rd=dict(scale=.001)), 'scale.002': dict(rd=dict(scale=.002)),
 'vign.06': dict(ph=dict(vign=.06)), 'vign.12': dict(ph=dict(vign=.12)), 'vign.25': dict(ph=dict(vign=.25)),
 'vign.12flat': dict(ph=dict(vign=.12), flat=1), 'vign.25flat': dict(ph=dict(vign=.25), flat=1), 'baseflat': dict(flat=1),
 'blur+1edge': dict(ph=dict(blur2=blur + 1.0)), 'blur+.5edge': dict(ph=dict(blur2=blur + 0.5)),
 'mac': dict(ph=dict(rescale=0.8707)), 'maclin': dict(ph=dict(rescale=0.8707, lin_rescale=True)),
 'p8': dict(pr=dict()), 'heic95': dict(pr=dict(heic=95)), 'heic80': dict(pr=dict(heic=80)), 'heic50': dict(pr=dict(heic=50)),
 'sharp.6': dict(pr=dict(sharpen=.6)), 'con.25': dict(pr=dict(contrast=.25)), 'con.5': dict(pr=dict(contrast=.5)), 'con.5undo': dict(pr=dict(contrast=.5, undo_contrast=True)),
 'med3': dict(pr=dict(denoise=3)), 'phone': dict(pr=dict(sharpen=.6, contrast=.25, heic=80)), 'phone_med': dict(pr=dict(sharpen=.6, contrast=.25, heic=80, denoise=3)),
 'nolin': dict(pr=dict(nolin=True)), 'con1.5': dict(pr=dict(contrast=1.5)), 'heic80_444': dict(pr=dict(heic=80, chroma=444)), 'heic65': dict(pr=dict(heic=65)),
 'pfloat': dict(pr=dict(bits8=False)),
}
def one(pic, c, reader):
    raw, masks, geo = photo2(pic, m, blur, 0.02, np.random.default_rng(101), **c.get('ph', {}))
    rgb = sim.demosaic(raw, masks); size = None
    if 'pr' in c: rgb, size = process(rgb, **c['pr'])
    if c.get('flat'): rgb = flat(rgb, geo)
    return reader(rgb, geo), size
for nm in names:
    c = C[nm]; t0 = time.time()
    w, size = one(wc.pic, c, lambda rgb, geo: wc.read(rgb, geo, m, **c.get('rd', {})))
    cells = [one(cc.pics[M], c, lambda rgb, geo: cc.read(rgb, geo, M, **c.get('rd', {})))[0]['kb'] for M in Ms]
    print(f"{POINT:5s} {nm:12s} wave: info {w['kb']:6.1f} KB (per coded bit {w['carried']:.3f}, needs ~{w['need']/0.93:.3f}) {w['nbytes']} bytes whole: {w['ok']} | cell info KB {' '.join(f'M={M}:{k:6.1f}' for M, k in zip(Ms, cells))}" + (f" | heic bytes {size}" if size else '') + f"  [{time.time()-t0:.0f}s]", flush=True)
