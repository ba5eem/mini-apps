#!/usr/bin/env python3
"""Every whole read with this folder's reader beside today's reader (../trust/) on the same line of an older list -> results.txt.  SIMULATION ONLY.   python3 table.py > results.txt"""
import glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
lines = lambda *p: [json.loads(l) for f in sorted(glob.glob(os.path.join(HERE, *p))) for l in open(f)]
print('SIMULATED.  Old seeds, most picked for being hard: for finding out, no count.  Every line that was run to its end is here.\n')
print('old.jobs: whole trials.  The picture holds other bytes each time and the noise falls anew, so before and now are two photos of the same hold, not the same photo.\n'
      'first: share of the bits the known cells carry at the first look (of the first photo).  best: the most they carried later.  rounds: between the reader and the code.\n'
      'before: ../recount/ with ../trust/ as it is (limit 5.2 camera pixels to a cell); limit 4: the same with LIMIT=4, where it was run.\n')
print(f"{'':52}{'before':^26}{'before, limit 4':^26}{'now':^34}")
print(f"{'seed':<6}{'size':<6}{'screen':<8}{'camera':<8}{'photos':<8}{'put in':<16}" + f"{'read':<6}{'best':<7}{'rounds':<13}" * 2 + f"{'read':<6}{'first':<8}{'best':<7}{'rounds':<8}{'s':<5}")
key = lambda x: (x['seed'], x['rung'], x['screen'], x['camera'], x['photos'], tuple(x['changed']))
older = lines('..', 'recount', '*.jsonl')


def best(x):
    """The first numbers are of the patch in the middle alone; those of the whole picture start after the biggest fall."""
    c = x['carried']
    if len(c) < 2:
        return max(x['first'])
    i = min(range(1, len(c)), key=lambda i: c[i] - c[i - 1])
    return max(c[i:])


def short(x):
    if x is None:
        return f"{'-':<26}"
    return f"{x['read']:<6}{best(x):<7.3f}{(x['rounds'] or [0])[-1]:<13}"


def trials(file):
    for x in lines(file):
        was = {l: next((o for o in older if key(o) == key(x) and str(o.get('limit') or '') == l), None) for l in ('', '4')}
        print(f"{x['seed']:<6}{x['rung']:<6}{x['screen']:<8}{x['camera']:<8}{x['photos']:<8}{(x['changed'][1:] or ['colour=1.5'])[0]:<16}" + short(was['']) + short(was['4'])
              + f"{x['read']:<6}{x['first'][0]:<8.3f}{best(x):<7.3f}{(x['rounds'] or [0])[-1]:<8}{x['seconds']:<5}")


trials('old.jsonl')
if lines('old-vote.jsonl'):
    print('\nold-vote.jobs: some of them again with the reader as it is now; the vote about the colours of a pixel (README.md) was put in after the lines above.\n')
    trials('old-vote.jsonl')
print('\nresults/again.jsonl: the very same photo files that ../trust/ was tried on (lab/again.py).  Shares of ALL bits really carried: before the single pixels are looked at, when the code\n'
      'was first asked after that, at best.\n')
print(f"{'':74}{'before':^44}{'now':^44}")
print(f"{'photos':<74}" + f"{'read':<6}{'first':<7}{'asked':<7}{'best':<7}{'rounds':<8}{'s':<9}" * 2 + 'most MB')
three = lambda c: list(c.values()) if isinstance(c, dict) else c
trust = [x for x in lines('..', 'trust', 'results', 'count*.jsonl') if x['reader'] == 'trust']


def line(x):
    return f"{x['read']:<6}" + ''.join(f'{v:<7.3f}' if v is not None else f"{'-':<7}" for v in three(x['carried'])) + f"{x['rounds']:<8}{x['seconds']:<9}"


def files(*p):
    for x in lines(*p):
        was = next((o for o in trust if '-'.join([str(o['seed']), o['size'], o['screen']]) in x['photos'] and o.get('kind', o.get('camera')) in x['photos']), None)
        print(f"{x['photos'][:72]:<74}" + (line(was) if was else ' ' * 44) + line(x) + str(x['most_mb']))


files('results', 'again.jsonl')
print('\nresults/again-vote.jsonl: with the vote, that is with the reader as it is now.  A raw photo and a set with one from afar are never asked for the vote, so the lines above\nstand for those.  3504 and 3521 are here again, the others are new.\n')
files('results', 'again-vote.jsonl')
