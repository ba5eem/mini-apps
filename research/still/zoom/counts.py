#!/usr/bin/env python3
"""The count added up for README.md, part by part and screen by screen:   python3 counts.py [LIST.jobs ...]   (count.jobs and count-three.jobs if none is named)

One row for the lines of a list that share part, screen, camera, number of photos and words.  A part starts at a remark that begins with a capital letter and a full
stop ("# A. ...").  Each row: how many were read, what the first look carried, how many slow rounds the read ones took, how many camera pixels a cell had.
Lines that were stopped by a signal are no results and are left out; a line of the list without a result is counted as "not run"."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))


def span(v, fmt):
    v = [x for x in v if x is not None]
    if not v:
        return '-'
    lo, hi = fmt % min(v), fmt % max(v)
    return lo if lo == hi else f'{lo} to {hi}'


for jobs in sys.argv[1:] or ['count.jobs', 'count-three.jobs']:
    path = os.path.join(HERE, jobs)
    if not os.path.exists(path):
        continue
    got = {}
    out = path.replace('.jobs', '.jsonl')
    for l in open(out) if os.path.exists(out) else ():
        d = json.loads(l)
        if not d['stopped'].startswith('by'):
            got.setdefault(' '.join([str(d['seed']), d['rung'], d['screen'], d['camera'], str(d['photos'])] + d['changed']), d)
    rows, part = {}, '-'
    for l in open(path):
        m = re.match(r'#\s+([A-Z])\. ', l)
        if m:
            part = m[1]
        l = ' '.join(l.split('#')[0].split())
        if l:
            seed, rung, screen, camera, photos, *words = l.split()
            rows.setdefault((part, rung, screen, camera, photos, ' '.join(words)), []).append(got.get(l))
    print(f'\n{jobs}\n')
    print('| Part | Code | Screen | Camera | Photos | Put in | Read | First look | Slow rounds of those read | Camera pixels to a cell |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for (part, rung, screen, camera, photos, words), ds in rows.items():
        run = [d for d in ds if d]
        px = []
        for d in run:
            m = re.search(r'from (\d+) mm, m ([\d.]+)', ' '.join(d['made']))
            px.append(float(m[2]) if m else None)
        yes = [d for d in run if d['read'] == 'yes']
        wrong = sum(d['read'] == 'WRONG' for d in run)
        print(f"| {part} | {rung} | {screen} | {camera} | {photos} | {words} | {len(yes)} of {len(run)}" + (f', {wrong} WRONG' if wrong else '') + (f', {len(ds) - len(run)} not run' if len(run) < len(ds) else '')
              + f" | {span([d['first'][-1] if d['first'] else None for d in run], '%.2f')} | {span([d['rounds'][0] if d['rounds'] else None for d in yes], '%d')} | {span(px, '%.1f')} |")
