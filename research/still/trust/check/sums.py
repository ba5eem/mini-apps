#!/usr/bin/env python3
"""The sums that README.md and results.txt quote, straight from the result files.  SIMULATION ONLY.

    python3 sums.py            are the lists whole, who read what, what was carried, seconds, rounds, memory
    python3 sums.py md         the tables of README.md

Nothing is run and nothing is written.  A list is whole when each of its lines has exactly one result for each reader, and no read ended in another way
than by the reader's own "read" or "not read" (a read ended by a signal is no result).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LISTS = [('count.jobs', 'results.jsonl'), ('count2.jobs', 'results2.jsonl'), ('count3.jobs', 'results3.jsonl'), ('count4.jobs', 'results4.jsonl'), ('count5.jobs', 'results5.jsonl'),
         ('count6.jobs', 'results6.jsonl')]
LATER = ('results5.jsonl', 'results6.jsonl')                          # the fifth and sixth lists ask about pairs only, and the sixth repeats two reads of the fifth
LISTS = [(j, r) for j, r in LISTS if os.path.exists(f'{HERE}/{r}')]
MAIN = ('reader', 'trust', 'nolimit', 'crooked')
SCREEN = dict(usual='usual Mac', exact='exact Mac', usual15='usual Mac', laptop='laptop')
WORDS = {'all': 'everything', 'time=.0083': 'short exposure', 'fall=4': None, 'lcdscale=1.2': 'darker edges', 'turn=1': 'turned', 'quality=75': 'coarse JPEG', 'wave=10': 'a bend',
         'ripple=5': 'a strong ripple', 'softside=.4': 'one side soft', 'darkside=.6': 'one side dark', 'spot=.25': 'a lamp mirrored', 'spot=1.2': 'a lamp that washes out a part',
         'cover=35': 'something dark lies on a part', 'm=4.9': 'held a little further away', 'm=4.7': 'held a little further away', 'blur=1.35': 'softer', 'blur_corner=3.3': None,
         'blur=1.3': 'softer', 'nits=150': 'dimmer', 'nits=90': 'dim (90 nits)', 'p3=1': 'wider colours'}


def lines(name):
    return [json.loads(l) for l in open(f'{HERE}/{name}')]


def key(x):
    return x['seed'], x['kind'], x['size'], x['screen'], x['photos'], x['ending'], ' '.join(x['changed'])


def job_of(x):
    return [x['kind'], str(x['seed']), x['size'], x['screen'], str(x['photos']), x['ending']] + x['changed']


def odd(x):
    """A read that did not end by the reader's own word."""
    return x['exit'] not in (0, 1) or x['late'] or x['read'] not in ('yes', 'no') or x['read'] == 'no' and not x['end'].rstrip().endswith('not read')


def whole():
    for jobs, results in LISTS:
        done, want = lines(results), []
        for l in open(f'{HERE}/{jobs}'):
            if l.strip() and not l.startswith('#'):
                readers, *job = l.split()
                want += [(r, job) for r in readers.split(',')]
        hits = [sum(x['reader'] == r and job_of(x) == job for x in done) for r, job in want]
        asked = sum(any(x['reader'] == r and job_of(x) == job for r, job in want) for x in done)
        print(f"{jobs}: {len(want)} reads asked for, {len(done)} lines in {results}; with no result {sum(h == 0 for h in hits)}, with more than one {sum(h > 1 for h in hits)}, "
              f"lines the list did not ask for {len(done) - asked}; ended another way than by the reader's own word {sum(map(odd, done))}; wrong bytes {sum(x['read'] not in ('yes', 'no') for x in done)}; "
              f"most memory {max(x['most_mb'] for x in done)} MB, longest {max(x['seconds'] for x in done)} s")
        print('    versions: ' + ', '.join(sorted({f"{x['reader'].split('-')[0]} {x['version']}" for x in done})))


def rows(files):
    seen = {}
    for f in files:
        for x in lines(f):
            seen.setdefault(key(x), {})[x['reader']] = x
    return seen


def asked(x):
    c = x['carried'] or {}
    return c.get('asked')


SHOWN = {}


def against(seen, a, b, pick=lambda k: True, name='all'):
    both = [(k, v[a], v[b]) for k, v in seen.items() if a in v and b in v and pick(k)]
    same = frozenset(k for k, _, _ in both)
    if not both or same in SHOWN.setdefault((a, b), []):            # the same photos as a line above: not said twice
        return
    SHOWN[a, b].append(same)
    print(f"  {name}: {len(both)} photos or sets; {a} read {sum(x['read'] == 'yes' for _, x, _ in both)}, {b} read {sum(y['read'] == 'yes' for _, _, y in both)}; "
          f"only {b}: {[k[0] for k, x, y in both if x['read'] != 'yes' and y['read'] == 'yes'] or 'none'}; only {a}: {[k[0] for k, x, y in both if x['read'] == 'yes' and y['read'] != 'yes'] or 'none'}")
    d = sorted((round(asked(x) - asked(y), 3), k[0]) for k, x, y in both if asked(x) is not None and asked(y) is not None)
    if d:
        print(f"      carried at the first asking, {a} minus {b}, where both went to the single pixels ({len(d)}): least {d[0][0]:+.3f} ({d[0][1]}), middle {d[len(d) // 2][0]:+.3f}, most {d[-1][0]:+.3f} ({d[-1][1]}); "
              f"{a} carried less on {[(s, f'{t:+.3f}') for t, s in d if t < -.0005] or 'none'}")
    yes = [(k, x, y) for k, x, y in both if x['read'] == 'yes' and y['read'] == 'yes']
    if yes:
        print(f"      where both read ({len(yes)}): seconds {sum(x['seconds'] for _, x, _ in yes)} against {sum(y['seconds'] for _, _, y in yes)}, rounds {sum(x['rounds'] for _, x, _ in yes)} against {sum(y['rounds'] for _, _, y in yes)}; "
              f"read before the single pixels by both: {[(k[0], x['seconds'], y['seconds']) for k, x, y in yes if not x['rounds'] and not y['rounds']]}; "
              f"{a} slower by more than 10 s: {[(k[0], x['seconds'], y['seconds']) for k, x, y in yes if x['seconds'] > y['seconds'] + 10] or 'none'}")
    print(f"      most memory: {max(x['most_mb'] for _, x, _ in both)} MB against {max(y['most_mb'] for _, _, y in both)} MB")


def pairs():
    """Every pair of a near and a far photo, in all lists and steps.jsonl.  A read stopped for time is no result; if it was run again, the later line counts."""
    seen = {}
    for f in [r for _, r in LISTS] + ['steps.jsonl']:
        for x in lines(f):
            if x['kind'] == 'mixed':
                seen.setdefault(x['seed'], {}).setdefault(x['reader'], []).append(x)
    print(f"\nPairs of a photo from near and one from 20 cm, all lists and steps.jsonl: {len(seen)} pairs")
    for r in ('reader', 'trust', 'trust-band'):
        got = {s: v[r] for s, v in sorted(seen.items()) if r in v}
        last = {s: v[-1] for s, v in got.items()}
        print(f"  {r}: {len(got)} pairs; read {[s for s, x in last.items() if x['read'] == 'yes' and not odd(x)] or 'none'}; said not read {[s for s, x in last.items() if x['read'] == 'no' and not odd(x)] or 'none'}; "
              f"no result (stopped for time or by a signal) {[s for s, x in last.items() if odd(x)] or 'none'}; stopped for time once and run again {[s for s, v in got.items() if len(v) > 1] or 'none'}")
        print('      ' + '; '.join(f"{s}: " + (f"stopped after {x['seconds']} s ({asked(x):.3f} when the code was first asked)" if odd(x) else
                                                  f"{'at once' if asked(x) is None else format(asked(x), '.3f')}, {x['rounds']} rounds, {x['seconds']} s") for s, x in last.items()))


def sums():
    whole()
    seen = rows([r for _, r in LISTS if r not in LATER])
    print(f"\nThe first four lists: {len(seen)} photos or sets of photos, {sum(len(v) for v in seen.values())} reads")
    near, pair = lambda k: k[1] in ('close', 'other'), lambda k: k[1] == 'mixed'
    for a, b in (('trust', 'reader'), ('trust', 'crooked'), ('nolimit', 'trust'), ('nolimit', 'crooked')):
        if any(a in v and b in v for v in seen.values()):
            print(f'\n{a} against {b}')
            for name, pick in (('all', lambda k: True), ('one photo, or several from the same distance', lambda k: not pair(k)), ('a photo from near and one from 20 cm together', pair),
                               ('from near', near), ('from 15 or 20 cm', lambda k: not near(k) and not pair(k)), ('p100', lambda k: k[2] == 'p100'), ('k100', lambda k: k[2] == 'k100')):
                against(seen, a, b, pick, name)
    pairs()
    for f in ('results5.jsonl', 'results6.jsonl', 'steps.jsonl', 'dev.jsonl', 'pure.jsonl'):
        if os.path.exists(f'{HERE}/{f}'):
            print(f'\n{f}')
            for x in lines(f):
                c = x['carried'] or {}
                print(f"  {x['seed']} {x['size']} {x['screen']} {x['kind']} {x['photos']} {x['ending']} {' '.join(x['changed'])} | {x['reader']} {x['version']}{' by read.py itself' if x['pure'] else ''}: {x['read']}, "
                      f"before the pixels {c.get('first')}, first asked {c.get('asked')}, best {c.get('best')}, {x['rounds']} rounds, {x['seconds']} s, {x['most_mb']} MB, exit {x['exit']}{', LATE' if x['late'] else ''}")


def word(x):
    if x is None:
        return '–'
    a, r = asked(x), f"{x['rounds']} round{'' if x['rounds'] == 1 else 's'}"
    if x['late']:                                                   # stopped by the limit: the reader had said neither "read" nor "not read"
        return f"**stopped for time** after {x['seconds']} s, not ended ({a:.3f})"
    return f"{'yes' if x['read'] == 'yes' else '**no**' if x['read'] == 'no' else '**' + x['read'] + '**'}, " + ('at once' if a is None and not x['rounds'] else f'{a:.3f}, {r}' if a is not None else r) + f", {x['seconds']} s"


def md():
    def table(seen, who, title):
        print(f'\n{title}\n\n| Seed | Code, taken from | Screen | Put in | ' + ' | '.join(NAMES.get(r, r) for r in who) + ' |\n|' + '---|' * (4 + len(who)))
        for k, v in sorted(seen.items()):
            seed, kind, size, screen, photos, ending, _ = k
            t = {'close': '5 cm', 'other': '5 cm, the other camera', 'mixed': 'one from 5 cm and one from 20 cm'}.get(kind, '15 cm' if screen.endswith('15') else '20 cm')
            t += {'dng': ', raw', 'jpg': ', JPEG'}.get(ending, '') + (f', {photos} photos' if photos > 1 and kind != 'mixed' else '')
            x = next(iter(v.values()))
            put = ', '.join(dict.fromkeys(w for w in (WORDS.get(e, e) for e in x['changed']) if w)) or 'nothing'
            print(f"| {seed} | {size}, {t} | {SCREEN.get(screen, screen)} | {put} | " + ' | '.join(word(v.get(r)) for r in who) + ' |')
    files = [r for _, r in LISTS] + ['steps.jsonl']
    seen = rows(files)
    table({k: v for k, v in rows([r for _, r in LISTS if r not in LATER]).items() if k[1] != 'mixed'}, ('reader', 'trust', 'crooked'), 'One photo, or several from the same distance (the first four lists)')
    table({k: v for k, v in seen.items() if k[1] == 'mixed'}, ('reader', 'trust', 'trust-band'), 'A photo from near and one from 20 cm together (all six lists and steps.jsonl; of a read that was stopped for time and run again, the second)')
    table({k: v for k, v in seen.items() if 'nolimit' in v}, ('reader', 'trust', 'nolimit', 'crooked'), 'Close-ups held a little further away: under 5.2 camera pixels to a cell')


NAMES = {'reader': '`reader/`', 'trust': 'trust', 'crooked': '`crooked/`', 'nolimit': "the count's version", 'trust-band': 'trust, "band" left out'}


if __name__ == '__main__':
    md() if sys.argv[1:] == ['md'] else sums()
