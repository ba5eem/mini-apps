#!/usr/bin/env python3
"""Prints chart.txt from star.jsonl and chart-edges.jsonl.    python3 -I chart-table.py > chart.txt"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
S = {json.loads(l)['id']: json.loads(l) for l in open(os.path.join(HERE, 'star.jsonl'))}
E = [json.loads(l) for l in open(os.path.join(HERE, 'chart-edges.jsonl'))]
FULL = lambda r: 4032 if r['model'] in ('iPhone 13', 'iPhone 14') else 5712      # the 13 and 14 save 12 megapixels; the others 24 unless told otherwise (Apple)

print('MEASURED by us on photos that others published: one reviewer\'s photos of one printed test chart, one for each phone, taken with the 1x camera as the phone comes.')
print('Each was cut to the chart and saved again at the top JPEG quality by the reviewer.  None is kept here; sources.txt, part 7, says where they are.  One photo a phone: no rates.')
print('"light": how bright the scene was, as the exposure value at ISO 100, worked out from what each file says.  A white page of 200 nits is about 10.6.\n')
print('1. THE STAR OF SPOKES (star.py; star-test.txt says how right it is).  Cycles a pixel at which half and a tenth of the contrast is left.  0.5 is the most a file can hold.')
print(f"{'phone':18s} {'saved':>5s} {'light':>5s} {'chart is':>9s} | {'own pixels':^22s} | {'12-megapixel pixels':^19s} | {'48-megapixel pixels':^19s} | as a Gaussian blur, 48-MP pixels")
print(f"{'':18s} {'MP':>5s} {'':>5s} {'wide':>9s} | {'f50':>5s} {'f10':>5s} {'at .40':>7s} {'peak':>5s} | {'f50':>6s} {'f10':>6s}       | {'f50':>6s} {'f10':>6s}       | from f50  from f10")
for e in E:
    s, full = S[e['id']], FULL(e)
    ev = math.log2(e['fnumber'] ** 2 / e['time']) - math.log2(e['iso'] / 100)
    a, b = s['f50'], s['f10']
    k12, k48 = full / 4032, full / 8064
    print(f"{e['model']:18s} {12 if full == 4032 else 24:5d} {ev:5.1f} {e['size'][0]:5d}/{full:<4d}| {a:5.3f} {b:5.3f} {s['kept']['0.4']:7.2f} {s['peak']:5.2f} | {a * k12:6.3f} {b * k12:6.3f}       | {a * k48:6.3f} {b * k48:6.3f}       | {0.1874 / (a * k48):7.2f}   {0.3415 / (b * k48):7.2f}")
print('\n"at .40": the contrast left at 0.40 cycles a pixel of the file.  "peak": the most contrast at any fineness over that far out; above 1 the phone sharpened.')
print('A Gaussian blur of sigma s keeps half the contrast at 0.1874 / s cycles and a tenth at 0.3415 / s.  The photosite is in it, and so is the sharpening.')
print('12 megapixels can hold 0.5 cycles a pixel of their own.  In pixels of a 24-megapixel photo of the same view that is 0.353.\n')
print('2. THE EDGES (chart-edges.py, which uses ../real2x/edges.py).  Width of an edge in pixels of the file: the sharpest tenth, quarter and half of them.  n: edges found.')
print(f"{'phone':18s} {'saved':>5s} | {'brightness':^28s} | {'colour, blue minus brightness':^30s} | {'colour, red minus brightness':^30s}")
for e in E:
    full = FULL(e)
    def col(name):
        a = e[name].get('all')
        return f"{a['width'][0]:5.2f} {a['width'][1]:5.2f} {a['width'][2]:5.2f}  n {a['n']:<5d}" if a else f"{'too few':^17s}  n {e[name]['edges']:<5d}"
    print(f"{e['model']:18s} {12 if full == 4032 else 24:5d} |  {col('light'):26s} |  {col('blue'):28s} |  {col('red'):28s}")
print('\nA colour edge is 1.1 to 2.3 pixels wide in every file, 12 megapixels or 24, where a brightness edge is 0.3 to 0.6.  The colour edges are few: read them as "two to six times wider", no finer.')
