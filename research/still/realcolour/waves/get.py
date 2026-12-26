#!/usr/bin/env python3
"""../../real/fetch.py with more patience: takes named files out of a big zip on a web server, slowly, and goes on where it stopped.

    python3 -I get.py ZIP-ADDRESS folder index-file name [name ...]

The server answers "too many requests" when asked fast, so the list of what is in the zip is kept in index-file and each picture is taken in one request.
"""
import os, pickle, struct, sys, time, urllib.error, urllib.request, zlib, zipfile, io
UA = {'User-Agent': 'Mozilla/5.0'}


def get(u, a, b):
    for t in range(12):
        try:
            d = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, 'Range': f'bytes={a}-{b - 1}'}), timeout=120).read()
            if len(d) == b - a:
                return d
        except Exception as e:
            print('waiting:', e, file=sys.stderr, flush=True)
        time.sleep(15 + 10 * t)
    raise SystemExit('gave up')


class R(io.RawIOBase):
    """The end of the zip only: enough for its list."""
    def __init__(s, u):
        for t in range(12):
            try:
                r = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, 'Range': 'bytes=0-0'}), timeout=60)
                s.n = int(r.headers['Content-Range'].split('/')[1]); break
            except Exception as e:
                print('waiting:', e, file=sys.stderr, flush=True); time.sleep(15 + 10 * t)
        s.u, s.p, s.a = u, 0, max(0, s.n - (4 << 20))
        s.d = get(u, s.a, s.n)
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0):
        s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
    def read(s, n=-1):
        n = s.n - s.p if n < 0 else min(n, s.n - s.p)
        if s.p < s.a:
            s.d = get(s.u, s.p, s.a) + s.d; s.a = s.p
        d = s.d[s.p - s.a:s.p - s.a + n]; s.p += len(d); return d
    def readinto(s, b):
        d = s.read(len(b)); b[:len(d)] = d; return len(d)


if __name__ == '__main__':
    u, folder, index = sys.argv[1:4]
    if not os.path.exists(index):
        z = zipfile.ZipFile(R(u))
        open(index, 'w').write('\n'.join(f'{i.filename}\t{i.header_offset}\t{i.compress_size}\t{i.compress_type}\t{i.CRC}' for i in z.infolist()))
    L = {l.split('\t')[0]: list(map(int, l.rstrip('\n').split('\t')[1:])) for l in open(index)}
    for f in sys.argv[4:]:
        o = os.path.join(folder, f.replace('/', '_').replace('..', ''))
        if os.path.exists(o) and os.path.getsize(o):
            continue
        at, size, kind, crc = L[f]
        d = get(u, at, at + 30 + len(f.encode()) + 4096 + size)              # the local header may be longer than the name alone
        n, m = struct.unpack('<HH', d[26:30])
        d = d[30 + n + m:30 + n + m + size]
        d = zlib.decompress(d, -15) if kind == 8 else d
        if zlib.crc32(d) != crc:
            print('damaged', f, flush=True); continue
        open(o, 'wb').write(d)
        print(o.split('/')[-1], len(d), flush=True)
        time.sleep(1.5)
