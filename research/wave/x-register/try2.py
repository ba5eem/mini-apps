import sys, numpy as np
import reg, own, run
from reg import sim, wave
import trial
frame, marks, m, blur, rate, seed = 0, 0, 4.0, 1.5, 0.8, 1
own.set_marks(frame)
t = trial.design(m, blur, back_db=3.0)
plan = reg.RegPlan(reg.N, t, marks=bool(marks))
data = np.random.default_rng(seed).integers(0, 256, int(plan.nbits * rate / 8) - 32, dtype=np.uint8).tobytes()
pic, _ = wave.encode(data, plan, sim.LO, sim.HI, 2.5, reg.G)
def field(places, cam):
    u, v = reg.cell_centres(); out = []
    for p in range(3):
        x, y = places.to_photo(u, v, p); tx, ty = cam.to_photo(u, v, p)
        # photo -> cells
        a, b = cam.to_screen(x, y, p)
        out.append([a - u, b - v])
    return np.array(out)
for name, g in (('usual', {}), ('no dark corners', dict(corners=0.0)), ('no fringe', dict(fringe=0.0))):
    cam = reg.Camera(m, **g)
    rgb, origin = run.shoot(pic, cam, blur, seed)
    f0, m_est, facts = reg.find_frame(rgb, origin)
    log = []
    pl = own.settle(rgb, origin, f0, m_est, plan, looks=own.LOOKS + [('guess', 7)] * 6, log=log)
    print(name)
    for r in log:
        q = own.Places(f0); q.coef = r['places']
        s = run.summary(reg.error(q, cam)); print('  ', r['look'], r['order'], 'moved %.4f' % r['moved'], 'rms %.4f worst %.4f' % (s['rms'], s['worst']))
    e = field(pl, cam)
    T, which = own.legendre(reg.N, 9)
    c = np.einsum('cahw,khw->cak', e, T) / reg.N ** 2
    print('  mean', np.round(e.mean((2, 3)), 3).tolist())
    order = np.array([a + b for a, b in which])
    for o in range(1, 10):
        print('   order', o, 'rms by colour, across/down', np.round(np.sqrt((c[:, :, order == o] ** 2).sum(-1)), 4).tolist())
    c1 = c[:, :, :2]; print('   linear terms (down, across) per colour/axis x1000', np.round(c1 * 1000, 1).tolist())
