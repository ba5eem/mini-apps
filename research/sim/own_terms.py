"""The proposal judged on its own assumptions: the code spans 2,355 camera pixels (its table for a 640 px code at 16 cm),
brightness blur sigma 0.55 screen px at 640 px, its 'well-framed' and 'nominal' noise.  SIMULATION ONLY - not a measurement.

    python3 own_terms.py      -> results/out_own.json, and prints the table kept in results/tables.txt
"""
import os
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
import json
from multiprocessing import Pool
import sim
SPAN = 2355
BLUR_CAM = 0.55 * SPAN / 640          # their blur, in camera pixels (it belongs to the camera, so it stays the same when cells shrink)
JOBS = []
for noise in (0.025, 0.035):
    for slip in (0.0, 0.1, 0.2):
        JOBS += [('dual Y4 C4 (their 12-bit cell)', 'dual', (4, 4, 0.1125), 640, noise, slip),
                 ('dual Y6 C4 (their 14-bit cell)', 'dual', (6, 4, 0.1125), 640, noise, slip),
                 ('8 colours', 'rgb', ((2, 2, 2), 1), 640, noise, slip),
                 ('8 colours', 'rgb', ((2, 2, 2), 1), 720, noise, slip),
                 ('8 colours', 'rgb', ((2, 2, 2), 1), 800, noise, slip),
                 ('16 colours (4 greens)', 'rgb', ((2, 4, 2), 1), 720, noise, slip)]
def job(j):
    name, kind, args, side, noise, slip = j
    m = SPAN / side
    # the slip is given in screen px of the 640 px code; as cells shrink the same camera-side error is a bigger part of a cell
    s = slip * side / 640
    r = sim.run_rgb(args[0], args[1], m, BLUR_CAM, noise, s) if kind == 'rgb' else sim.run_dual(args[0], args[1], args[2], m, BLUR_CAM, noise, s)
    return (name, side, noise, slip, r['total'], sim.kb(r['total'], side))
if __name__ == '__main__':
    with Pool(4) as p: res = p.map(job, JOBS, chunksize=1)
    json.dump(res, open(os.path.join(RESULTS, 'out_own.json'), 'w'))
    for noise in (0.025, 0.035):
        print(f'\nnoise {noise}; blur {BLUR_CAM:.2f} camera px; payload KB (bits per screen px) at alignment error 0 / 0.1 / 0.2 px')
        for name, side in dict.fromkeys((r[0], r[1]) for r in res):
            row = [r for r in res if r[0] == name and r[1] == side and r[2] == noise]
            print(f'  {name:32s} {side} px: ' + '   '.join(f'{r[5]:4.0f} ({r[4]:.2f})' for r in row))
