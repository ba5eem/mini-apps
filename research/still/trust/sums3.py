#!/usr/bin/env python3
"""The count after the check, added up: is every line of the list there once, and what does each read say beside the check's own lines?  COMPUTED from result files.

    python3 sums3.py [md]        count3.jobs and results/count3.jsonl here, and check/results*.jsonl and check/steps.jsonl for what the check had found

A line: read or not, the share of all the code's bits that the guesses carried when the code was first asked after the single pixels (worked out afterwards with
the true bytes), how often the code was asked, the seconds.  "at once": read before the single pixels.  A read stopped for time is no result and is shown as stopped.
"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCREEN = dict(tablet='tablet', usual='usual Mac', exact='exact Mac', phone='phone', laptop='laptop', usual15='usual Mac')
KIND = dict(mixed='one from 5 cm, one from 20 cm', three='two from 5 cm, one from 20 cm', rawnear='a raw one from 5 cm, one from 20 cm', close='5 cm', careful='20 cm',
            careful_raw='20 cm, raw', typical='20 cm', typical_raw='20 cm, raw')


def job(x):
    return ' '.join([x['kind'], str(x['seed']), x['size'], x['screen'], str(x['photos']), x['ending']] + x['changed'])


def lines(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def said(x, md=False):
    if x is None:
        return '–' if md else '-'
    if x['late']:
        return f"stopped at {x['seconds']} s"
    c = x['carried'] or {}
    how = 'at once' if c.get('asked') is None else f"{c['asked']:.3f}"
    word = {'yes': 'yes', 'no': '**no**' if md else 'NO'}.get(x['read'], x['read'])
    rounds = '' if c.get('asked') is None else f", {x['rounds']} round{'s' if x['rounds'] != 1 else ''}"
    return f"{word}, {how}{rounds}, {x['seconds']} s"


def put_in(x):
    words = ' '.join(x['changed'])
    for a, b in (('all time=.0083 fall=4 lcdscale=1.2', 'everything, short exposure, darker edges'), ('all time=.0083', 'everything, short exposure')):
        words = words.replace(a, b)
    return words or 'nothing'


def main():
    md = 'md' in sys.argv[1:]
    asked = [l.split() for l in open(f'{HERE}/count3.jobs') if l.strip() and not l.startswith('#')]
    got = lines(f'{HERE}/results/count3.jsonl')
    before = [x for f in sorted(glob.glob(f'{HERE}/check/results*.jsonl')) + [f'{HERE}/check/steps.jsonl'] for x in lines(f)]
    wanted = [(r, ' '.join(j)) for readers, *j in asked for r in readers.split(',')]
    have = [(x['reader'], job(x)) for x in got]
    print(f'count3.jobs: {len(wanted)} reads asked for, {len(got)} lines in results/count3.jsonl; with no result {sum(w not in have for w in wanted)}, '
          f'with more than one {sum(have.count(w) > 1 for w in set(have))}, lines the list did not ask for {sum(h not in wanted for h in have)}; '
          f"stopped for time {sum(x['late'] for x in got)}; ended another way than by the reader's own word {sum(x['exit'] not in (0, 1) or x['late'] for x in got)}; "
          f"wrong bytes {sum(x['read'] not in ('yes', 'no') for x in got)}; most memory {max([x['most_mb'] for x in got] or [0])} MB, longest {max([x['seconds'] for x in got] or [0])} s")
    print('    versions: ' + ', '.join(sorted({f"{x['reader']} {x['version']}" for x in got})))
    print()
    one = lambda rows, reader, j: next((x for x in rows[::-1] if x['reader'] == reader and job(x) == j), None)      # of a read run twice, the one that was not stopped comes last
    head = ['Seed', 'Code, taken from', 'Screen', 'Put in', '`../reader/` now', 'trust now', 'the check: `../reader/`', 'the check: trust', 'the check: trust, "band" left out']
    table, lost, won = [], [], []
    for readers, *j in asked:
        j = ' '.join(j)
        x = next((x for x in got if job(x) == j), None) or dict(kind=j.split()[0], seed=j.split()[1], size=j.split()[2], screen=j.split()[3], photos=j.split()[4], ending=j.split()[5], changed=j.split()[6:])
        now = {r: one(got, r, j) for r in ('reader', 'trust')}
        old = {r: one(before, r, j) for r in ('reader', 'trust', 'trust-band')}
        code = f"{x['size']}, {KIND.get(x['kind'], x['kind'])}" + (', raw' if x['ending'] == 'dng' and 'raw' not in x['kind'] else '') + (f", {x['photos']} photos" if x['kind'] == 'close' and int(x['photos']) > 1 else '')
        table.append([str(x['seed']), code, SCREEN.get(x['screen'], x['screen']), put_in(x)] + [said(now[r], md) for r in ('reader', 'trust')] + [said(old[r], md) for r in ('reader', 'trust', 'trust-band')])
        both = [now['trust'], now['reader'] or old['reader']]
        if all(both) and not any(b['late'] for b in both) and both[0]['read'] != both[1]['read']:
            (won if both[0]['read'] == 'yes' else lost).append(int(x['seed']))
    if md:
        print('| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head))
        for row in table:
            print('| ' + ' | '.join(row) + ' |')
    else:
        wide = [max(len(r[i]) for r in table + [head]) for i in range(len(head))]
        for row in [head] + table:
            print('  '.join(c.ljust(w) for c, w in zip(row, wide)).rstrip())
    print()
    trust = [x for x in got if x['reader'] == 'trust']
    print(f"trust now: read {sum(x['read'] == 'yes' for x in trust)} of {len(trust)}; ../reader/ now: read {sum(x['read'] == 'yes' for x in got if x['reader'] == 'reader')} of {sum(x['reader'] == 'reader' for x in got)}")
    print(f'read by ../reader/ (now, or in the check) and not by trust now: {lost or "none"}; read by trust now and not by ../reader/: {won or "none"}')
    same = []
    for x in trust:
        o = one(before, 'trust', job(x))
        if o and not o['late']:
            a, b = (x['carried'] or {}).get('asked'), (o['carried'] or {}).get('asked')
            same.append((x['seed'], x['read'], o['read'], None if a is None or b is None else round(a - b, 4), x['rounds'], o['rounds']))
    print('trust now against trust in the check, the same files (seed, read now, read then, carried at the first asking now minus then, rounds now, rounds then):')
    for s in same:
        print('   ', *s)


if __name__ == '__main__':
    main()
