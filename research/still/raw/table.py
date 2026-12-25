#!/usr/bin/env python3
"""The tables of results.txt.  Every line of the lists is shown, read or not; a line that has not been run yet says so.  All of it SIMULATED.

    python3 table.py count.jobs count.jsonl [more.jobs more.jsonl ...] > results.txt
"""
import json, re, sys
NEED = dict(p100=.668, k100=.751)


def key(x):
    return ' '.join([str(x['seed']), x['size'], x['screen'], x['way'], x['form'], x['lens'], str(x['photos'])] + x['changed'] + ([] if x['reader'] == 'read' else ['reader=' + x['reader']]))


def show(jobs, results):
    done = {key(x): x for x in (json.loads(l) for l in open(results))}
    # smallest and biggest: camera pixels to a cell; both from the reader itself
    head = f"{'seed':5s} {'code':5s} {'screen':7s} {'camera':8s} {'photo':9s} {'lens':8s} {'photos':6s} {'put in':17s} {'read':5s} {'first look':23s} {'(red  green blue )':19s} {'best':5s} {'rounds':6s} {'pixels a cell':14s} {'white':6s} seconds"
    total = {}
    for l in open(jobs):
        l = l.rstrip()
        if re.match(r'# [A-Z][0-9]?\. ', l):
            print('\n' + l[2:])
            print(head)
        if not l or l.startswith('#'):
            continue
        x = done.get(' '.join(l.split()))
        if x is None:
            print(l, '   NOT RUN')
            continue
        c = x['colours'][0] if x['colours'] else None
        first = ' '.join(f'{v:.3f}' for v in x['first']) or ('not found' if x['photos'] == 1 else 'none found')
        white = re.search(r'white fills ([\d.]+)', ' '.join(x['made']))
        best = max(x['carried'] + x['first'] + [0])
        print(f"{x['seed']:<5d} {x['size']:5s} {x['screen']:7s} {x['way']:8s} {x['form']:9s} {x['lens']:8s} {x['photos']:<6d} {' '.join(x['changed'] + ([] if x['reader'] == 'read' else [x['reader']])) or '-':17s} {x['read']:5s} "
              f"{first:23s} {'(' + ' '.join(f'{v:.3f}' for v in c) + ')' if c else '':19s} {best:.3f} {x['rounds']:<6d} {' '.join(f'{m:.2f}' for m in x['cells']):14s} {white[1] if white else '-':6s} {x['seconds']}" + (f"   exit {x['exit']}" if x['exit'] not in (0, 1) else ''))
        t = total.setdefault((x['way'], x['form'], x['lens'], x['size'], x['photos'], ' '.join(x['changed'] + ([] if x['reader'] == 'read' else [x['reader']]))), [0, 0, 0])
        t[0] += x['read'] == 'yes'
        t[1] += 1
        t[2] += x['read'] == 'WRONG'
    return total


if __name__ == '__main__':
    print('SIMULATED, every number here: no phone, no screen.  Made by table.py from the .jsonl files.')
    print(f"read: yes means that all the bytes came back and are the right ones (p100 100,128 bytes, k100 100,146).  first look: the share of its bits that the known cells of the code carry\n"
          f"before any slow round, one number for each photo; p100 needs {NEED['p100']} of them, k100 {NEED['k100']}, and the slow rounds can start from less.  (red green blue): the same by colour, first photo.\n"
          "best: the most that was carried in any round.  pixels a cell: camera pixels, as the reader finds them.  white: how much of the sensor's range the page's white fills (raw) in the\n"
          "middle of the photo.  put in: what differs from the usual settings of camera.py.")
    whole = {}
    for jobs, results in zip(sys.argv[1::2], sys.argv[2::2]):
        print(f'\n==== {jobs} ====')
        for k, v in show(jobs, results).items():
            t = whole.setdefault(k, [0, 0, 0])
            for i in range(3):
                t[i] += v[i]
    print('\n==== Read, of tried ====')
    for (way, form, lens, size, photos, more), (yes, tried, wrong) in sorted(whole.items()):
        print(f'{way:8s} {form:9s} {lens:8s} {size} {photos} photo{"s" if photos > 1 else " "} {more:40s} {yes} of {tried}' + (f'   WRONG BYTES GIVEN {wrong} times' if wrong else ''))
