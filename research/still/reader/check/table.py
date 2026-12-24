#!/usr/bin/env python3
"""results.jsonl as the table in results.txt.      python3 table.py results.jsonl"""
import json, re, sys
seen = lambda f: re.sub(r'^.*?/(crooked|reader|final)(\.tmp|\.bin|/)', r'\1\2', f)
print('seed       size  screen  taken                photos  put in                                  reader   read  first  asked  best   rounds  seconds  most MB  map: before a guess  at the end')
for x in map(json.loads, open(sys.argv[1])):
    c = x['carried'] or {}
    n = lambda k: f'{c[k]:.3f}' if c.get(k) is not None else '-'
    m = [[s for s in p if s.get('step') == 'guess'] for p in x['map'] or []]
    m = [f"{p[0]['off']:.3f} {p[0]['worst']:.2f}{'':<10}{p[-1]['off']:.3f} {p[-1]['worst']:.2f}" for p in m if p]
    kind = {'close': 'close', 'other': 'close, other camera', 'files': 'see below'}.get(x['kind'], '20 cm ' + x['kind'])
    put = ' '.join(x['changed']) or 'nothing'
    all_ = 'nr=1 red=1.2 blue=1.4 local=.2 glare=.03 wave=4'
    row = (f"{x['seed']:<10} {x['size']:<5} {x['screen']:<7} {kind:<20} {x['photos']:<7} {put.replace(all_, 'all'):<39} {x['reader']:<8} {x['read'] + (' (time was up)' if x['late'] else ''):<5} "
          f"{n('first'):<6} {n('asked'):<6} {n('best'):<6} {x['rounds']:<7} {x['seconds']:<8} {x['most_mb']:<8} ")
    print(row + f"{m[0] if m else '-'}{'  (plain read.py)' if x['pure'] else ''}")
    for p in m[1:]:
        print(' ' * len(row) + p)
