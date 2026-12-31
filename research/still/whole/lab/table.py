"""Prints compare.jsonl, or another file of compare.py, as a table: every photo, every reader, every draw.  python3 table.py [final.jsonl]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'compare.jsonl'))]
print('SIMULATED photos.  cpu: seconds one core worked, and MB: the most memory, both MEASURED on a shared computer.  look: what the guesses are worth by the true bytes after the last look at all the pixels;')
print('first try, best try: before the first try of the code and at best (a share of a bit; the code needs .6677, k100 less).\n')
print(f'{"photo":76} {"reader":10} {"read":5} {"rounds":>6} {"look":>7} {"first":>7} {"best":>7} {"cpu s":>7} {"MB":>5}')
last, order = None, list(dict.fromkeys(r['photo'] for r in rows))
for r in sorted(rows, key=lambda r: order.index(r['photo'])):
    name = r['photo'].replace('/photos', '')
    f = lambda l: f'{l:.4f}' if l is not None else '-'
    print(f'{name[:75] if name != last else "":76} {r["reader"]:10} {r["read"]:5} {r["rounds"]:6} {f((r["looks"] or [None])[-1]):>7} {f((r["runs"] or [None])[0]):>7} {f(max(r["runs"], default=None)):>7} {r["cpu"]:7.1f} {r["mb"]:5}')
    last = name
old = {r['photo']: r for r in reversed(rows) if ':' not in r['reader'] and r['reader'] != 'whole'}
first = {}
for r in rows:
    if ':' not in r['reader'] and r['reader'] != 'whole':
        first.setdefault(r['photo'], r)
new = {r['photo']: r for r in rows if r['reader'] == 'whole'}
both = [p for p in first if p in new]
lost = [p for p in both if first[p]['read'] == 'yes' and new[p]['read'] != 'yes']
won = [p for p in both if first[p]['read'] != 'yes' and new[p]['read'] == 'yes']
print(f'\n{len(both)} photos or sets with the older reader named first and with whole, both with their own draw: read by the older {sum(first[p]["read"] == "yes" for p in both)}, by whole {sum(new[p]["read"] == "yes" for p in both)}.')
print('read by the older one only:', lost or 'none', '  by whole only:', won or 'none', '  wrong bytes:', [r['photo'] for r in rows if r['read'] == 'WRONG'] or 'none')
if both:
    t = sorted(first[p]['cpu'] / new[p]['cpu'] for p in both)
    m = sorted(first[p]['mb'] / new[p]['mb'] for p in both)
    d = sorted(new[p]['looks'][-1] - first[p]['looks'][-1] for p in both if new[p]['looks'] and first[p]['looks'])
    print(f'times faster: {t[0]:.1f} to {t[-1]:.1f}, middle {t[len(t) // 2]:.1f}.   times less memory: {m[0]:.1f} to {m[-1]:.1f}, middle {m[len(m) // 2]:.1f}.')
    if d:
        print(f'what the guesses are worth after the last look, whole less the older one: {d[0]:+.4f} to {d[-1]:+.4f}, middle {d[len(d) // 2]:+.4f}')
