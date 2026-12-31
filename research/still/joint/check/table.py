#!/usr/bin/env python3
"""python3 table.py > results.txt      every line of check.jsonl, extra.jsonl, same.jsonl, patient.jsonl and limit.jsonl, read or not.  SIMULATION ONLY"""
import json, os, re
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
WHAT = dict(usual='usual Mac', exact='exact Mac', phone='phone', tablet='tablet', desk24='monitor')
CAM = dict(close='0.5x, 5 cm', main15='1x, 15 cm', first='first camera')


def lines(name):
    path = os.path.join(HERE, name)
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def jobs(name):
    path = os.path.join(HERE, name)
    return [l.split() for l in open(path) if l.strip() and not l.startswith('#')] if os.path.exists(path) else []


HEAD = f"{'read':<6}{'asked':<8}{'best':<8}{'rounds':<8}{'s':<6}{'MB':<6}"
one = lambda x: f"{'not run':<42}" if x is None else (f"{x['read']:<6}{x['asked'] if x['asked'] is not None else 0:<8.4f}{max(x['in_rounds'] or [x['asked'] or 0]):<8.4f}{x['rounds'] or '-':<8}{x['seconds']:<6}{x['most_mb']:<6}" + (x['stopped'] and f"({x['stopped']})"))
say = lambda x: ' '.join(x['changed']) or 'nothing'

print('''SIMULATED, every number here: pretend photos and pretend screens.  Made by table.py from the .jsonl files of the check.  One photo a line, one try a line.

old      p100 with today's reader (../../trust/other/read.py)
new      z100 with the joint reader (../read.py)
same     the very photo file of the old line (p100), read with the joint reader
patient  a p100 photo file of ../ once more, read with the joint reader, but p100 gets the decoder and the rounds that z100 has there (patient.py)
limit    a p100 photo file of ../count.jobs or of the old lines here once more, read with today's reader and LIMIT=4, which lets its newest steps work under 5.2 camera pixels to a cell too
asked    share of the known cells' bits that are carried when the code is first asked.  best: the most in the rounds.   s: seconds, on a computer that did other work.   MB: the most memory of any one program of the line; for old and new that can be the one that made the photo
px       camera pixels to a cell.   first camera: ../../nearer/close.py with every flaw and colour=2.5, written by others than the camera of the count''')
ALL = lines('check.jsonl') + lines('extra.jsonl') + lines('same.jsonl')
ended, good = [x for x in ALL if x['stopped'].startswith('by')], [x for x in ALL if not x['stopped'].startswith('by')]
key = lambda x: (x['way'], str(x['seed']), x['camera'], x['screen'], *x['changed'])
L = {key(x): x for x in good}
for name, ways, what in (('check', ('old', 'new', 'same'), 'the check\'s own list, written down before any line of it was run.  The "same" lines are from same.jobs, a later list: the six holds that only the new way read'),
                         ('extra', ('old', 'new'), 'a second list, written down while check.jobs was running and before any line of it was run')):
    order = []
    for j in jobs(name + '.jobs'):
        if j[1:] not in order:
            order.append(j[1:])
    print(f"\n\n{name.upper()}.JOBS, {what}.  Every line is here\n\n{'':64}" + ''.join(f'{w:<42}' for w in ways))
    print(f"{'seed':<6}{'camera':<14}{'screen':<11}{'put in':<27}{'px':<6}" + HEAD * len(ways))
    for k in order:
        xs = [L.get((w, *k)) for w in ways]
        x = next((x for x in xs if x), None)
        print(f"{k[0]:<6}{CAM[k[1]]:<14}{WHAT[k[2]]:<11}{' '.join(k[3:]) or '-':<27}{x['made']['pixels_a_cell'] if x else '-':<6}" + ''.join(map(one, xs)))
    got = {w: {k[0] for k in order if (x := L.get((w, *k))) and x['read'] == 'yes'} for w in ways}
    print('\nread: ' + ', '.join(f"{w} {len(got[w])} of {sum((w, *k) in L for k in order)}" for w in ways) + f".   by the new way only: {sorted(got['new'] - got['old'])}.   by the old way only: {sorted(got['old'] - got['new'])}")
P = lines('patient.jsonl')
if P:
    print(f"\n\nPATIENT.JOBS: the four p100 photos that made the difference between the codes, with as much patience as z100 has\n\n{'seed':<6}{'screen':<11}{'put in':<15}" + HEAD)
    for x in P:
        print(f"{x['seed']:<6}{WHAT[x['screen']]:<11}{say(x):<15}" + one(x))
Q = lines('limit.jsonl')
if Q:
    print(f"\n\nLIMIT.JOBS: p100 photos of phones and a monitor that today's reader did not read and the joint reader did, with today's reader and LIMIT=4\n\n{'seed':<6}{'screen':<11}{'put in':<15}{'px':<6}" + HEAD)
    for x in Q:
        print(f"{x['seed']:<6}{WHAT[x['screen']]:<11}{say(x):<15}{x['made']['pixels_a_cell']:<6}" + one(x))
    print(f"\nread: {sum(x['read'] == 'yes' for x in Q)} of {len(Q)}")
E_ = ALL + P + Q
asked_for = [j for n in ('check', 'extra', 'same') for j in jobs(n + '.jobs')]
print(f"\n\nLines on the lists without a result: {sum(tuple(j) not in L for j in asked_for) + len(jobs('patient.jobs')) - len(P) + len(jobs('limit.jobs')) - len(Q)}.   Results that are on no list: {sum(list(k) not in asked_for for k in L)}.   Lines run twice: {len(good) - len(L)}")
print(f"Wrong bytes given out as right: {sum(x['read'] == 'WRONG' for x in E_)}.   Lines ended by a signal and run again: {len(ended)}.   Stopped for time: {sum(x['stopped'].startswith('after') for x in E_)}")
print(f"Bytes in the pictures: {dict(Counter((x['way'], x['bytes_true']) for x in E_))}.   The reader found the right size: {all(x['size_found'] == ['z100' if x['way'] == 'new' else 'p100'] for x in E_ if x['size_found'])}, no size found: {sum(not x['size_found'] for x in E_)}")
opened = Counter(f for x in E_ for f in {re.sub(r'^/tmp/claude.*<temp>', '<here>', re.sub(r'^/tmp/\w{8}$', '/tmp/<temp>', re.sub(r'__pycache__/(\w+)\.cpython-\d+\.pyc', r'\1.py', f))) for f in x['opened'] if not f.startswith('/root/.local/lib/python')})
print(f"\nWhat the readers opened besides Python and the system (strace, {len(E_)} reads; how many of them)\n" + '\n'.join(f'  {n:3d}  {f}' for f, n in sorted(opened.items(), key=lambda q: q[0])))
