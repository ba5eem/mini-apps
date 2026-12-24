#!/usr/bin/env python3
"""Every trial of this check as text:   python3 table.py > results.txt"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
print("""Every trial of the check, read or not.  All SIMULATED: pretend photos of fresh random bytes, and the reader got nothing but the photo file.  Made by table.py from the .jsonl files.

camera   other: the other pretend camera (camera.py here).  maker: ../trial.py as it is, with its own flaws
first    the share of the known cells' bits that the first look carries (../read.py).  The code needs 0.668
then     the same when the single pixels are first judged, and at its best.  Nothing there: the first look was enough
rounds   slow rounds with the error-correcting code.   s: seconds the reader took on a busy computer
px       camera pixels to a cell, and from how many mm the photo was taken
soft     blur (sigma, camera pixels) in the middle / 24 degrees out, focus off by mm, bowl (1: the lens focuses on a ball round itself), tipped by degrees.  Only for "other\"""")
for name, title in (('count', 'THE COUNT (count.jobs, written before it was run)'), ('more', 'THE SECOND LIST (more.jobs, written before it was run)'), ('third', 'THE THIRD LIST (third.jobs, written before it was run, after the first two were known)'), ('fourth', 'THE FOURTH LIST (fourth.jobs, written before it was run)'), ('fifth', 'THE FIFTH LIST (fifth.jobs, written before it was run)'), ('dev', 'TRIED FIRST, to see that the camera works; not counted')):
    path, jobs = (os.path.join(HERE, name + e) for e in ('.jsonl', '.jobs'))
    if not os.path.exists(path):
        continue
    lines, order = [json.loads(l) for l in open(path)], {}
    if os.path.exists(jobs):
        for n, l in enumerate(open(jobs)):
            order.setdefault(' '.join(e for e in l.split() if e != 'maker' and not e.startswith('reader=')), n)
    key = lambda d: ' '.join([str(d['seed'])] + ([d['rung'], d['screen'], d['camera']] if 'camera' in d else [d['screen'], d['phone'], d['kind']]) + [str(d['photos'])] + d['changed'])
    lines.sort(key=lambda d: order.get(key(d), 1e9))
    print(f'\n{title}: {len(lines)} lines, {sum(d["read"] == "yes" for d in lines)} read, {sum(d["read"] == "WRONG" for d in lines)} with wrong bytes\n')
    print(f'{"seed":>5s} {"camera":6s} {"screen":9s} {"phone":8s} {"kind":7s}{"n":2s} {"put in":78s} {"read":5s} {"first":>5s}  {"then":>11s} {"rounds":>6s} {"s":>4s}  {"px":>4s}, from     soft')
    for d in lines:
        maker, c, first = 'camera' in d, d['carried'], d['first'][-1:]
        if maker:
            m = re.search(r'from (\d+) mm, m ([\d.]+)', ' '.join(d['made']))
            mm, px, soft = m[1], m[2], ''
        else:
            q = d['made'][0]
            mm, px, soft = round(q['mm']), q['pixels_a_cell'], f"{q['blur']:.2f} / {q['blur_corner']:.2f}, {q['focus_off']:+.1f} mm, bowl {q['bowl']:.2f}, {q['tip']:.0f} deg"
        put = ' '.join(d['changed'] + ([f"reader={d['reader']}"] if d['reader'] != 'desk' else [])) or '-'
        print(f"{d['seed']:5d} {'maker' if maker else 'other':6s} {d['screen']:9s} {d['camera'] if maker else d['phone']:8s} {'' if maker else d['kind']:7s}{d['photos']:<2d} {put:78s} {d['read']:5s} {f'{first[0]:.3f}' if first else '-':>5s}  {f'{c[0]:.3f} {max(c):.3f}' if c else '-':>11s} {d['rounds'][0] if d['rounds'] else '-':>6} {d['seconds']:4d}  {px}, {mm} mm  {soft}" + (f"  STOPPED {d['stopped']}" if d['stopped'] else ''))
