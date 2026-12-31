#!/usr/bin/env python3
"""python3 table.py > results.txt      every line of the .jsonl files here, read or not, and the count.  SIMULATION ONLY"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))


def lines(name):
    path = os.path.join(HERE, name)
    L = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    return [x for x in L if not str(x.get('stopped', '')).startswith('by')], sum(str(x.get('stopped', '')).startswith('by') for x in L)


def jobs(name):
    path = os.path.join(HERE, name)
    return [l.split() for l in open(path) if l.strip() and not l.startswith('#')] if os.path.exists(path) else []


def best(x):
    """The first numbers are of the patch in the middle alone; those of the whole picture start after the biggest fall."""
    c = x['carried']
    if len(c) < 2:
        return max(x['first'] or [0])
    if x.get('way') == 'raw':
        return max(c)
    i = min(range(1, len(c)), key=lambda i: c[i] - c[i - 1])
    return max(c[i:])


hold = lambda x: (x['seed'], x['screen'], x['camera'], x['photos'], tuple(x['changed']))
WHAT = dict(usual='usual Mac', exact='exact Mac', phone='phone', tablet='tablet', desk24='monitor')
put = lambda x: ' '.join(c for c in x['changed'] if not c.startswith('near-')) or 'colour=1.5'
rounds = lambda x: (x['rounds'] or [0])[-1] if isinstance(x['rounds'], list) else x['rounds']
one = lambda x: f"{'not run':<34}" if x is None else f"{x['read']:<6}{max(x['first'] or [0]):<7.3f}{best(x):<7.3f}{rounds(x):<7}{x['seconds']:<7}"
HEAD = f"{'read':<6}{'first':<7}{'best':<7}{'rounds':<7}{'s':<7}"

print('''SIMULATED, every number here: pretend photos and pretend screens.  The reader got nothing but the photo files.  Made by table.py from the .jsonl files.

old      p100 with today's reader (../recount/trial.py, ../trust/other/read.py)
new      z100 with the joint reader (read.py: ../stronger/ and ../weights/ together).  Both sizes hold 100,128 bytes in 375 x 375 cells
same     the very photo files of the old line (p100), read with the joint reader: what the better reader does without the new code
colour   how far the pretend phone smooths the colour differences.  1.5 is the middle of real photos, 2.2 about where the softest tenth begins.   nits=50: a quarter of the light
first    the share of the known cells' bits that the first look carries, the best of the photos.  best: the most they carried later, over the whole picture.  Both codes need 0.668 at the very least
rounds   between the reader and the code.   s: seconds the reader took, on a computer that did other work at the same time.   px: camera pixels to a cell''')

L, ended = lines('count.jsonl')
way = {w: {hold(x): x for x in L if (x.get('way') or 'old') == w} for w in ('old', 'new', 'same')}
order = []
for w in jobs('count.jobs'):
    k = (int(w[1]), w[3], w[4], int(w[5]), tuple(w[6:]))
    if k not in order:
        order.append(k)
print(f"\n\nTHE COUNT (count.jobs, written before any line of it was run; same.jobs, written with it): every line.  {ended} lines were ended for want of memory and run again\n")
print(f"{'':52}{'old':<34}{'new':<34}{'same':<34}")
print(f"{'seed':<6}{'screen':<11}{'camera':<8}{'photos':<8}{'put in':<12}{'px':<7}{HEAD}{HEAD}{HEAD}")
for k in order:
    a, b, c = (way[w].get(k) for w in ('old', 'new', 'same'))
    x = a or b
    if x is None:
        print(k, 'not run')
        continue
    print(f"{k[0]:<6}{WHAT[k[1]]:<11}{k[2]:<8}{k[3]:<8}{put(x):<12}{x['made'][0]['pixels_a_cell']:<7}{one(a)}{one(b)}{one(c)}")


def count(ks, w):
    r = [way[w][k]['read'] for k in ks if k in way[w]]
    return f"{r.count('yes')} of {len(r)}" if r else '-'


print(f"\n{'':44}{'old':<12}{'new':<12}{'same':<12}")
boxes = []
for k in order:
    b = (WHAT[k[1]], k[3], ' '.join(c for c in k[4] if not c.startswith('near-')) or 'colour=1.5')
    if b not in boxes:
        boxes.append(b)
for b in boxes:
    ks = [k for k in order if (WHAT[k[1]], k[3], ' '.join(c for c in k[4] if not c.startswith('near-')) or 'colour=1.5') == b]
    print(f"{b[0]:<12}{b[1]} photo{'s' if b[1] > 1 else ' '}   {b[2]:<20}" + ''.join(f'{count(ks, w):<12}' for w in ('old', 'new', 'same')))
for name, ks in (('one photo, all', [k for k in order if k[3] == 1]), ('three photos, all', [k for k in order if k[3] == 3]), ('ALL', order)):
    print(f"{name:<44}" + ''.join(f'{count(ks, w):<12}' for w in ('old', 'new', 'same')))
wrong = sum(x['read'] == 'WRONG' for x in L)
both = [k for k in order if k in way['old'] and k in way['new']]
yes = lambda w, k: way[w][k]['read'] == 'yes'
print(f"\nwrong bytes: {wrong}.   read by the new way only: {[k[0] for k in both if yes('new', k) and not yes('old', k)]}.   read by the old way only: {[k[0] for k in both if yes('old', k) and not yes('new', k)]}")
print('the new reader, to the letter (a sum over all its files):', ', '.join(sorted({x['version'] for x in L if 'version' in x})) or '-')

M, _ = lines('second.jsonl')
if M:
    size = {s: {hold(x): x for x in M if x['rung'] == s} for s in ('p100', 'z100')}
    print("\n\nTHE SECOND LIST (second.jobs, written before any line of it was run): the old code and the new one, both with the joint reader, on fresh holds of the hard kinds\n")
    print(f"{'':52}{'p100':<34}{'z100':<34}\n{'seed':<6}{'screen':<11}{'camera':<8}{'photos':<8}{'put in':<12}{'px':<7}{HEAD}{HEAD}")
    for k in sorted(set(size['p100']) | set(size['z100'])):
        a, b = size['p100'].get(k), size['z100'].get(k)
        x = a or b
        print(f"{k[0]:<6}{WHAT[k[1]]:<11}{k[2]:<8}{k[3]:<8}{put(x):<12}{x['made'][0]['pixels_a_cell']:<7}{one(a)}{one(b)}")
    said = {s: [x['read'] for x in size[s].values()] for s in size}
    print('\nread: ' + ', '.join(f"{s} {said[s].count('yes')} of {len(said[s])}" for s in said) + f".   wrong bytes: {sum(x['read'] == 'WRONG' for x in M)}")

R, _ = lines('raw.jsonl')
if R:
    print("\n\nRAW (raw.jobs, written before any line of it was run): one raw close-up at 1/120 s, the careful lens.  old: p100 and ../raw/read4.py.  new: z100 and raw-read.py\n")
    print(f"{'seed':<6}{'screen':<11}{'photos':<8}{'way':<6}{HEAD}cells in camera pixels")
    for x in sorted(R, key=lambda x: (x['seed'], x['size'])):
        x['way'] = 'raw'
        print(f"{x['seed']:<6}{WHAT[x['screen']]:<11}{x['photos']:<8}{'old' if x['size'] == 'p100' else 'new':<6}{one(x)}{round(x['cells'][0], 2) if x['cells'] else '-'}")

for name, title in (('rerun', "ONE LINE OF EACH PART, RUN AGAIN BEFORE THEY WERE JOINED.  Old seeds, no count"), ('check', 'THE JOINT READER ON OLD SEEDS (check.jobs).  No count: these holds were used to make the parts')):
    X, _ = lines(name + '.jsonl')
    if X:
        print(f"\n\n{title}\n\n{'seed':<6}{'size':<6}{'screen':<11}{'camera':<8}{'photos':<8}{'put in':<12}{'reader':<18}{HEAD}")
        for x in X:
            print(f"{x['seed']:<6}{x['rung']:<6}{WHAT[x['screen']]:<11}{x['camera']:<8}{x['photos']:<8}{put(x):<12}{x['reader'] + (' ' + x['way'] if x.get('way') == 'same' else ''):<18}{one(x)}")
