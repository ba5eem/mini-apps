#!/usr/bin/env python3
"""Fetches drawn photos into an empty folder outside the repository, never runs them.

    python3 -I get.py results/draw.txt ../../real/fetch.py FOLDER first last

Files come out as SET_NAME_photo.jpg and SET_NAME_shown.jpg.  Only a plain User-Agent goes out.
"""
import importlib.util, os, sys, time, urllib.error, urllib.request, zipfile
draw, fetch, out, a, b = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
op = urllib.request.build_opener(); op.addheaders = [('User-Agent', 'Mozilla/5.0')]; urllib.request.install_opener(op)
spec = importlib.util.spec_from_file_location('fetch', fetch); F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)


def fetch_one(u):
    for t in range(12):
        try:
            time.sleep(1)
            return urllib.request.urlopen(u, timeout=60).read()
        except urllib.error.HTTPError as e:                     # the server asks us to slow down: do so
            if e.code != 429: raise
            time.sleep(int(e.headers.get('Retry-After') or 30))
    raise SystemExit('the server keeps refusing')


order = {l.split()[0]: l.split()[1:] for l in open(draw) if l[0] != '#'}
for n in order['dcid'][a:b]:
    d, k = n.rsplit('_', 1)
    for s, t in (('m', 'photo'), ('gt', 'shown')):
        o = f'{out}/dcid_{n}_{t}.jpg'
        if not os.path.exists(o):
            v = fetch_one(f'https://huggingface.co/datasets/Mrduckk/DCID/resolve/main/test/{d}/{k}_{s}.jpg')
            open(o, 'wb').write(v)
    print(n, flush=True)
z = zipfile.ZipFile(F.R('https://huggingface.co/datasets/leegwang/uhdm/resolve/main/uhdm.zip'))
for n in order['uhdm'][a:b]:
    d, k = n.rsplit('_', 1)
    for s, t in (('moire', 'photo'), ('gt', 'shown')):
        o = f'{out}/uhdm_{n}_{t}.jpg'
        if not os.path.exists(o):
            open(o, 'wb').write(z.read(f'train/train/{d}/{k}_{s}.jpg'))
    print(n, flush=True)
