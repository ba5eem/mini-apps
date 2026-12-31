#!/usr/bin/env python3
"""The lines of trial.py, one row a photo and the readers side by side.  SIMULATION ONLY.

    python3 table.py results.jsonl [more.jsonl ...]        the table
    python3 table.py opened results.jsonl [...]            every file that a reader opened and every program it started, counted over all lines
    python3 table.py moves results.jsonl [...]             the two times that guesses move the map: the vote, and what the true places say

A reader's four words: read or not, the share of all the code's bits that its guesses carried when the error-correcting code was first asked after the single
pixels (worked out afterwards with the true bytes; "at once" if the code was read before that), how often the code was asked, and the seconds.
"""
import json, re, sys
ORDER = ('reader', 'trust', 'nolimit', 'crooked')
KIND = dict(close='5 cm', other='5 cm, other camera', mixed='5 cm and 20 cm')


def rows(files):
    seen = {}
    for f in files:
        for x in map(json.loads, open(f)):
            key = (x['seed'], x['kind'], x['size'], x['screen'], x['photos'], x['ending'], ' '.join(x['changed']))
            seen.setdefault(key, {})[x['reader']] = x
    return seen


def word(x):
    if x is None:
        return '-'
    c = x['carried'] or {}
    asked = 'at once' if c.get('asked') is None else f"{c['asked']:.3f}"
    if x['late']:                                                   # stopped by the limit of time: neither read nor not read
        return f"stopped {asked} {x['seconds']}s*"
    return f"{'yes' if x['read'] == 'yes' else 'NO' if x['read'] == 'no' else x['read']} {asked} {x['rounds']}r {x['seconds']}s" + ('*' if x['late'] else '')


def table(files):
    seen = rows(files)
    who = [r for r in ORDER if any(r in v for v in seen.values())] + sorted({r for v in seen.values() for r in v} - set(ORDER))
    print(f"{'seed':<5} {'code':<5} {'screen':<8} {'taken':<26} {'put in':<38} " + ' '.join(f'{r:<24}' for r in who))
    for (seed, kind, size, screen, photos, ending, changed), v in seen.items():
        taken = KIND.get(kind, ('15 cm ' if screen.endswith('15') else '20 cm ') + kind.replace('_raw', '')) + ('' if ending == 'heic' else ', raw' if ending == 'dng' else ', ' + ending) + (f', {photos} photos' if photos > 1 and kind != 'mixed' else '')
        print(f"{seed:<5} {size:<5} {screen:<8} {taken:<26} {changed or 'nothing':<38} " + ' '.join(f'{word(v.get(r)):<24}' for r in who))
    print()
    for r in who:
        had = [v[r] for v in seen.values() if r in v]
        print(f"{r}: read {sum(x['read'] == 'yes' for x in had)} of {len(had)}" + ''.join(f", {n} {what}" for n, what in (
            (sum(x['read'] not in ('yes', 'no') for x in had), 'gave WRONG BYTES'), (sum(x['late'] for x in had), 'stopped for time'), (sum(x['exit'] not in (0, 1) or x['read'] == 'no' and not x['late'] and not x['end'].rstrip().endswith('not read') for x in had), 'ended another way than by its own "read" or "not read"')) if n))
    for a, b in (('trust', 'reader'), ('trust', 'crooked'), ('trust', 'nolimit')):
        both = [(v[a], v[b], k) for k, v in seen.items() if a in v and b in v]
        if both:
            lost, won = [k[0] for x, y, k in both if x['read'] != 'yes' and y['read'] == 'yes'], [k[0] for x, y, k in both if x['read'] == 'yes' and y['read'] != 'yes']
            print(f'{a} and {b} both got {len(both)} photos: {b} read and {a} did not on {lost or "none"}; {a} read and {b} did not on {won or "none"}')


def opened(files):
    files_, odd, lines = {}, {}, 0
    for f in files:
        for x in map(json.loads, open(f)):
            lines += 1
            name = '-'.join([x['kind'], str(x['seed']), x['size'], x['screen'], str(x['photos'])] + x['changed'])
            for o in {re.sub(r'/(reader|trust|crooked|nolimit)[\w-]*(\.tmp/.*|\.bin|/llr-\w+\.npy|/maps\.json)', lambda m: '/READER' + re.sub(r'\.tmp/.*', '.tmp/...', re.sub(r'llr-\w+', 'llr-N', m[2])),
                             o.replace('/' + name, '/PHOTO')) for o in x['opened']}:
                files_[o] = files_.get(o, 0) + 1
            for o in x['other']:
                odd[o] = odd.get(o, 0) + 1
    print(f'{lines} reads.  Opened, system files and the code itself left out (in how many reads):')
    for o, n in sorted(files_.items()):
        print(f'  {n:>4}  {o}')
    print('Started or connected to:')
    for o, n in sorted(odd.items()):
        print(f'  {n:>4}  {o}')


def moves(files, least=.005):
    """The two times that guesses move the map: what the vote in ../maps.py said, and what the true places say (close-ups only: there the true places are kept)."""
    print('seed  photo  reader/: off before, after the 1st move, after the 2nd     trust: the same                 its two votes (sigma, kept or not)')
    tally = dict(kept=[0, 0, 0], turned=[0, 0, 0])
    for key, v in rows(files).items():
        a, b = v.get('reader'), v.get('trust')
        if not a or not b or not b.get('map'):
            continue
        for n, (pa, pb) in enumerate(zip(a['map'], b['map'])):
            ga, gb = ([s['off'] for s in p if s.get('step') == 'guess'] for p in (pa, pb))
            votes = [(s['sigma'], s['kept']) for s in pb if 'vote' in s and 'guesses' in s['vote']]
            if len(ga) < 3 or len(gb) < 3 or len(votes) != 2:
                continue
            print(f"{key[0]:<5} {n:<6} {ga[0]:.3f}  {ga[1]:.3f}  {ga[2]:.3f}{'':<32} {gb[0]:.3f}  {gb[1]:.3f}  {gb[2]:.3f}{'':<11} " + '   '.join(f"{s:+5.1f} {'kept' if k else 'TURNED DOWN'}" for s, k in votes))
            for i, (s, k) in enumerate(votes):
                if k:
                    d = gb[i + 1] - gb[i]
                elif abs(ga[i] - gb[i]) < 1e-4:                         # the reader before made the same move from the same map, and kept it
                    d = ga[i + 1] - ga[i]
                else:
                    continue
                tally['kept' if k else 'turned'][0 if d < -least else 2 if d > least else 1] += 1
    print(f"\nMoves the vote kept: {tally['kept'][0]} brought the map nearer to the true places by more than {least} cells, {tally['kept'][2]} took it further away by more than that, {tally['kept'][1]} neither.")
    print(f"Moves it turned down, where ../../reader/ made the same move from the same map: {tally['turned'][2]} would have taken it further away, {tally['turned'][0]} nearer, {tally['turned'][1]} neither.")


if __name__ == '__main__':
    opened(sys.argv[2:]) if sys.argv[1] == 'opened' else moves(sys.argv[2:]) if sys.argv[1] == 'moves' else table(sys.argv[1:])
