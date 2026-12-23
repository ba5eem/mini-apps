import numpy as np, rig, wave2, time
from rig import N
for m, blur in rig.CASES:
    plan = rig.e24_plan(m, blur)
    data, coded = rig.some_bytes(plan, 0.6, 1)
    print(m, blur, 'share of waves used', plan.used[plan.half].mean().round(3))
    for clip in (2.5, 2.0, 1.7, 1.4):
        r = [wave2.shape(plan, coded, clip, 'clip')[3]]
        t=time.time()
        for rounds in (10, 40, 160):
            r.append(wave2.shape(plan, coded, clip, 'free', rounds)[3])
        print('  clip', clip, 'cut %.4f' % r[0]['cut'], 'in-band error dB under signal: plain %.1f' % r[0]['err_db'], ' free 10/40/160 rounds:', ' '.join('%.1f' % x['err_db'] for x in r[1:]), 'at limit %.3f power %.3f' % (r[-1]['at_limit'], r[-1]['power']), '%.0fs' % (time.time()-t), flush=True)
