#!/usr/bin/env python3
"""Counts the four lists of ../ again from the .jsonl files, without using ../table.py.   python3 recount.py > recount.txt"""
import json, os, re, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
rows, listed = [], 0
for n in ('count', 'count2', 'count3', 'count4'):
    jobs = [' '.join(l.split()) for l in open(f'{D}/{n}.jobs') if l.strip() and l[0] != '#']
    got = [json.loads(l) for l in open(f'{D}/{n}.jsonl')]
    name = lambda x: ' '.join([str(x['seed']), x['size'], x['screen'], x['way'], x['form'], x['lens'], str(x['photos'])] + x['changed'] + ([] if x['reader'] == 'read' else ['reader=' + x['reader']]))
    names = [name(x) for x in got]
    print(f'{n}: {len(jobs)} lines written down, {len(set(jobs))} different, {len(got)} results; written down and not run: {sorted(set(jobs) - set(names))}; run and not written down: {sorted(set(names) - set(jobs))}; twice: {[k for k, v in collections.Counter(names).items() if v > 1]}')
    print('   readers used:', dict(collections.Counter((x['reader'], x['version']) for x in got)), ' ends:', dict(collections.Counter(str(x['exit']) for x in got)), ' most memory', max(x['most_mb'] for x in got), 'MB')
    listed += len(jobs)
    rows += [dict(x, file=n) for x in got]
print(f'\nall: {listed} written down, {len(rows)} run, {sum(x["read"] == "yes" for x in rows)} read, {sum(x["read"] == "WRONG" for x in rows)} with wrong bytes')
def box(title, f):
    r = [x for x in rows if f(x)]
    print(f'{title:78s} {sum(x["read"] == "yes" for x in r)} of {len(r)}   ' + ' '.join(f"{x['seed']}{x['screen'][0]}{'+' if x['read'] == 'yes' else '-'}" for x in r))
raw0 = lambda x: x['form'] == 'raw' and 'dead=0' in x['changed'] and x['size'] == 'p100'
plain = lambda x: x['reader'] == 'read' and not any(e.startswith('bend') for e in x['changed'])
time = lambda x: ([e[5:] for e in x['changed'] if e.startswith('time=')] or ['1/120'])[0]
print('\nWithout the wrong photosites, p100, reader read.py, our guess of the bend.  Seed, first letter of the screen, + read, - not')
for way in ('close', 'main13p', 'main20', 'main12p'):
    for lens in ('likely', 'careful'):
        for photos in (1, 3):
            for t in ('1/120', '.0167', '.025'):
                f = lambda x: raw0(x) and plain(x) and x['way'] == way and x['lens'] == lens and x['photos'] == photos and time(x) == t
                if any(map(f, rows)):
                    box(f'raw {way} {lens} {photos} photo(s) {t}', f)
box('the same, reader read4 (from 20 cm)', lambda x: raw0(x) and x['reader'] == 'read4')
box('the same, the 15 Pro\'s bend, all readers', lambda x: raw0(x) and any(e.startswith('bend') for e in x['changed']))
print('\nOrdinary')
for way in ('close', 'main13p', 'main20'):
    for lens in ('likely', 'careful'):
        for photos in (1, 3):
            for c in ('', 'colour=2.5', 'colour=3.2'):
                f = lambda x: x['form'] == 'ordinary' and x['way'] == way and x['lens'] == lens and x['photos'] == photos and [e for e in x['changed'] if e[:4] != 'read'] == ([c] if c else [])
                if any(map(f, rows)):
                    box(f'ordinary {way} {lens} {photos} photo(s) {c or "colour=2.2"}', f)
print('\nSeconds for a read, raw: one photo', min(x['seconds'] for x in rows if x['form'] == 'raw' and x['photos'] == 1), 'to', max(x['seconds'] for x in rows if x['form'] == 'raw' and x['photos'] == 1 and x['exit'] != 'late'),
      '; three', min(x['seconds'] for x in rows if x['form'] == 'raw' and x['photos'] == 3), 'to', max(x['seconds'] for x in rows if x['form'] == 'raw' and x['photos'] == 3))
low = lambda n: sorted((min(x['first']), x['seed'], x['screen'], x['way'], x['rounds']) for x in rows if x['read'] == 'yes' and x['size'] == 'p100' and x['photos'] == n and x['first'])[:4]
print('lowest first looks that were read, one photo:', low(1), '; three:', low(3))
low = lambda n: sorted(((max(x['first']), x['seed'], x['screen'], x['way'], x['rounds']) for x in rows if x['read'] == 'no' and x['size'] == 'p100' and x['photos'] == n and x['first']), reverse=True)[:5]
print('highest first looks that were not read, one photo:', low(1), '; three:', low(3))
