#!/usr/bin/env python3
"""The lines of desk.jsonl beside what ../../reader/ did on the same photos (../../desk/count.jsonl), and the lines with another limit (limit.jsonl).  python3 table.py > results.txt"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))


def lines(name):
    path = os.path.join(HERE, name)
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def ok(d):
    return d['read'] == 'yes'


def key(d):
    return d['seed'], d['rung'], d['screen'], d['camera'], d['photos'], tuple(d['changed'])


def first(d):
    f = d.get('first')
    f = max(f) if isinstance(f, list) and f else f
    return f'{f:.3f}' if isinstance(f, (int, float)) else '-'


def last(d):
    r = d.get('rounds')
    return r[-1] if isinstance(r, list) and r else 0 if ok(d) else '-'


def say(d):
    if d is None:
        return f"{'not tried':28}"
    return f"{d['read']:4}{first(d):7}{last(d)!s:>6}{d['seconds']:8.0f} s "


mine = lines('desk.jsonl')
old = {key(d): d for d in lines('../../desk/count.jsonl')}
old.update({key(d): d for d in mine if d['reader'] == 'desk'})
trust = [d for d in mine if d['reader'] != 'desk']
print('SIMULATED photos, all of them.  By table.py from desk.jsonl and ../../desk/count.jsonl.  The same photo, byte for byte, for both readers.')
print('first: the share of the known cells\' bits at the first look (p100 needs 0.668, k100 0.751).  rounds: slow rounds until it was read, or until the reader gave up.')
print('m: camera pixels to a cell.  Seconds were taken on a computer that did other work at the same time, so they say little.\n')
print(f"{'seed':5}{'code':5}{'screen':8}{'camera':8}{'photos':7}{'put in':12}{'m':5} | {'reader/':28}| {'trust/':28}")
for d in trust:
    made = ' '.join(d['made'])
    m = made.split(', m ')[1].split(',')[0] if ', m ' in made else '?'
    print(f"{d['seed']:<5}{d['rung']:5}{d['screen']:8}{d['camera']:8}{d['photos']:<7}{' '.join(d['changed']):12}{m:5} | {say(old.get(key(d)))}| {say(d)}")
both = [(old[key(d)], d) for d in trust if key(d) in old]
print(f"\n{len(trust)} lines.  reader/ read {sum(ok(a) for a, _ in both)} of {len(both)}, trust/ {sum(ok(b) for _, b in both)} of {len(both)}."
      f"  Lost: {[b['seed'] for a, b in both if ok(a) and not ok(b)] or 'none'}.  Won: {[b['seed'] for a, b in both if ok(b) and not ok(a)] or 'none'}.")
new = lines('limit.jsonl')
if new:
    print('\nTHE LIMIT MOVED (LIMIT=3.4 in the environment: the new steps also for cells of 3.4 to 5.2 camera pixels).  Monitors, trial lines and no count')
    have = {key(d): d for d in trust}
    for d in new:
        a = have.get(key(d))
        print(f"{d['seed']:<5}{d['rung']:5}{d['screen']:8}{d['camera']:8} | 5.2 (as it is): {say(a)} | 3.4: {say(d)}")
