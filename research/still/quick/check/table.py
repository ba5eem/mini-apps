"""python3 table.py [count.jsonl]: both readers side by side, and how far the worth of their guesses is apart"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'count.jsonl'))]
by = {(r['photo'], r['reader']): r for r in rows}
off, off2, faster, less, lost, won, mb = [], [], [], [], [], [], []
print('| Photo | Old | Quick | Seconds old | quick | Times | MB old | quick | Worth, last look: old | quick | after the first round: old | quick |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
for p in dict.fromkeys(r['photo'] for r in rows):
    a, b = by.get((p, 'old')), by.get((p, 'quick'))
    if not a or not b:
        continue
    say = lambda r: f"{'read' if r['read'] == 'yes' else 'not read' if r['read'] == 'no' else 'WRONG BYTES'}, {r['rounds']}"
    # runs[0]: the first guesses, without the pixels; then one before each round, the first of them right after the last look
    w = [(r['runs'] + [None] * 3)[1:3] for r in (a, b)]
    f = lambda x: '' if x is None else f'{x:.4f}'
    print(f"| {p} | {say(a)} | {say(b)} | {a['cpu']:.0f} | {b['cpu']:.0f} | {a['cpu'] / b['cpu']:.1f} | {a['mb']} | {b['mb']} | {f(w[0][0])} | {f(w[1][0])} | {f(w[0][1])} | {f(w[1][1])} |")
    faster.append(a['cpu'] / b['cpu']), less.append(b['mb'] / a['mb'])
    if None not in (w[0][0], w[1][0]):
        off.append(w[1][0] - w[0][0])
    if None not in (w[0][1], w[1][1]):
        off2.append(w[1][1] - w[0][1])
    (lost if a['read'] == 'yes' != b['read'] else won if b['read'] == 'yes' != a['read'] else []).append(p)
    if ' 1 ' in p:
        mb.append(b['mb'])
print(f"\n{len(faster)} sets.  lost: {lost}  won: {won}  wrong bytes: {sum(r['read'] == 'WRONG' for r in rows)}")
print(f'times faster {min(faster):.1f} to {max(faster):.1f}, middle {np.median(faster):.1f}; memory {min(less):.2f} to {max(less):.2f} of it; single photos of p100 over 700 MB: {sum(m > 700 for m in mb)} of {len(mb)}, most {max(mb)}')
for name, o in (('last look', off), ('after the first round', off2)):
    print(f'worth of a coded bit, quick less old, {name}: mean {np.mean(o):+.4f}, worst {min(o):+.4f}, best {max(o):+.4f}, better in {sum(x > 0 for x in o)} of {len(o)}')
