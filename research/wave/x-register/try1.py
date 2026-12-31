import sys, time, numpy as np
import reg, own
from reg import sim, wave
import trial, hashlib, ldpc
frame, marks, m, blur, rate, seed = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
own.set_marks(frame)
import run
geo = sys.argv[7] if len(sys.argv) > 7 else 'usual'
t = trial.design(m, blur, back_db=3.0)
plan = reg.RegPlan(reg.N, t, marks=bool(marks))
nbytes = int(plan.nbits * rate / 8) - 32
data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
pic, _ = wave.encode(data, plan, sim.LO, sim.HI, 2.5, reg.G)
pic = np.pad(pic, ((frame, frame), (frame, frame), (0, 0)), constant_values=sim.LO)
cam = reg.Camera(m, **run.GEOS[geo])
rgb, origin = run.shoot(pic, cam, blur, seed)
f0, m_est, facts = reg.find_frame(rgb, origin)
f0, seen = own.right_way_up(reg.read_planes(rgb, m_est), f0, origin, plan); print(geo, 'ways', np.round(seen, 3))
print('N', reg.N, 'bytes', nbytes, facts, 'frame only', {k: round(v, 4) for k, v in run.summary(reg.error(f0, cam)).items()}, flush=True)
log = []; t0 = time.time()
pl = own.settle(rgb, origin, f0, m_est, plan, log=log)
print('settle', round(time.time() - t0, 1), 's')
for r in log:
    q = own.Places(f0); q.coef = r['places']
    s = run.summary(reg.error(q, cam))
    print(r['look'], r['order'], 'moved %.4f sure to %.4f unknown %.3f' % (r['moved'], r['says_sure_to'], r['unknown']), 'true error rms %.4f worst %.4f' % (s['rms'], s['worst']), flush=True)
t0 = time.time()
print('true ', run.read(plan, data, rgb, origin, m_est, lambda u, v, p: cam.to_photo(u, v, p)), round(time.time() - t0, 1))
print('found', run.read(plan, data, rgb, origin, m_est, lambda u, v, p: pl.to_photo(u, v, p)))
