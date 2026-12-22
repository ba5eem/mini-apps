"""Prints the tables for the pretend-photo results kept in results/.  Nothing is simulated here.

    python3 tables.py > results/tables.txt
"""
import json, os
import sim, sim375
R_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
load = lambda name: json.load(open(os.path.join(R_, name)))

print('ALL OF THIS IS SIMULATION (pretend photos), NOT MEASUREMENT.')
print('Payload KB = pixels x (1 - overhead) x bits per pixel carried x 0.85 / 8000.')

R = load('out_blur.json')
blurs = sorted({r['blur'] for r in R})
for noise in sorted({r['noise'] for r in R}):
    print(f"\n=== sweep.py blur: noise {noise}, 3.75 camera px per screen px; bits per screen pixel carried ===")
    print('scheme'.ljust(18) + ''.join(f'{b:>8}' for b in blurs))
    for s in dict.fromkeys(r['scheme'] for r in R):
        row = [next(r for r in R if r['scheme'] == s and r['blur'] == b and r['noise'] == noise) for b in blurs]
        print(s.ljust(18) + ''.join(f"{r['bits']:8.2f}" for r in row))
    print('--- payload KB at 720 px across (6% overhead, code gets 85%) ---')
    for s in dict.fromkeys(r['scheme'] for r in R):
        row = [next(r for r in R if r['scheme'] == s and r['blur'] == b and r['noise'] == noise) for b in blurs]
        print(s.ljust(18) + ''.join(f"{sim.kb(r['bits'], 720):8.0f}" for r in row))

R = load('out_slip.json')
print("\n=== sweep.py slip: alignment error unknown to the receiver (rms, screen px); noise 0.02; bits per screen px ===")
for blur in sorted({r['blur'] for r in R}):
    print(f'-- blur {blur} camera px --')
    slips = sorted({r['slip'] for r in R})
    print('scheme'.ljust(18) + ''.join(f'{s:>8}' for s in slips))
    for s in dict.fromkeys(r['scheme'] for r in R):
        row = [next(r for r in R if r['scheme'] == s and r['blur'] == blur and r['slip'] == sl) for sl in slips]
        print(s.ljust(18) + ''.join(f"{r['bits']:8.2f}" for r in row) + '   KB@720 ' + ' '.join(f"{sim.kb(r['bits'], 720):.0f}" for r in row)
              + '   raw err% ' + ' '.join('/'.join(f"{e * 100:.0f}" for e in r['err']) for r in row))

R = load('out_size.json')
print("\n=== sweep.py size: same 2,700 camera px across, different numbers of cells; noise 0.02; payload KB ===")
blurs = sorted({r['blur'] for r in R})
for s in dict.fromkeys(r['scheme'] for r in R):
    print(f'-- {s} --')
    print('cells across (cam px/cell)'.ljust(28) + ''.join(f'{b:>7}' for b in blurs))
    for m in sorted({r['m'] for r in R}, reverse=True):
        side = round(2700 / m)
        row = [next(r for r in R if r['scheme'] == s and r['blur'] == b and r['m'] == m) for b in blurs]
        print(f'{side} ({m})'.ljust(28) + ''.join(f"{sim.kb(r['bits'], side):7.0f}" for r in row))

R = load('out_own.json')
print("\n=== own_terms.py: the proposal on its own assumptions (code spans 2,355 camera px, blur 2.02 camera px) ===")
for noise in sorted({r[2] for r in R}):
    print(f'noise {noise}; payload KB (bits per screen px) at alignment error 0 / 0.1 / 0.2 px')
    for name, side in dict.fromkeys((r[0], r[1]) for r in R):
        row = [r for r in R if r[0] == name and r[1] == side and r[2] == noise]
        print(f'  {name:32s} {side} px: ' + '   '.join(f'{r[5]:4.0f} ({r[4]:.2f})' for r in row))

R = load('out375_main.json')
print("\n=== sim375.py main: a 375 px code. Best number of levels per colour -> bits per pixel carried -> payload KB")
print("    (8% overhead, code gets 85%).  100 KB needs 7.27 bits per pixel. ===")
for (m, blur, noise, uneven, slip), out in R:
    b = max(out, key=lambda r: r['total'])
    per = '  '.join(f"M{r['M']}:{r['total']:.2f}" for r in out)
    print(f"m={m} blur={blur} uneven={uneven * 100:.0f}% slip={slip:<4}  best M={b['M']:<2} {b['total']:.2f} bits/px -> {sim375.kb(b['total']):4.0f} KB   sd {max(b['sd']) * 100:.1f}%   [{per}]")
