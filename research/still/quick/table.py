"""python3 table.py [results/before.jsonl results/after.jsonl]: the counts of two readers side by side, as a table"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
a, b = sys.argv[1:] or [os.path.join(HERE, 'results', f) for f in ('before.jsonl', 'after.jsonl')]
a, b = ({r['set']: r for r in map(json.loads, open(f))} for f in (a, b))
said = lambda r: ('read' if r['read'] else 'not read') + ('' if r['right'] is not False or not r['read'] else ', WRONG BYTES') + f", {r['rounds']} rounds"
print('| Photo | Before | Now | Seconds before | Seconds now | Times faster | MB before | MB now |\n|---|---|---|---|---|---|---|---|')
for s in a:
    if s in b:
        x, y = a[s], b[s]
        print(f"| {s} | {said(x)} | {said(y)} | {x['cpu']:.0f} | {y['cpu']:.0f} | {x['cpu'] / y['cpu']:.1f} | {x['mb']} | {y['mb']} |")
