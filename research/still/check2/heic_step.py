"""How coarsely is a HEIC photo saved?  Reads the quantiser number (QP) that each tile of the picture starts with, the colour
layout and the bit depth out of the file's own headers.  Needs ffmpeg.  A step in the saved numbers is about 2^((QP-4)/6)
of 255 times a constant: every 6 more is twice as coarse.

    python3 -I heic_step.py photo.heic [more]

Prints the camera model if the file says it, and nothing else about where the photo comes from.
"""
import collections, re, struct, subprocess, sys


def boxes(b, at, end):
    while at + 8 <= end:
        n, kind = struct.unpack('>I4s', b[at:at + 8])
        head = 8
        if n == 1:
            n, head = struct.unpack('>Q', b[at + 8:at + 16])[0], 16
        n = n or end - at
        yield kind.decode('latin1'), at + head, at + n
        at += n


def model_of(b):
    m = re.search(rb'(iPhone [ -~]{1,14})\0', b)
    return m[1].decode() if m else 'camera not named'


def look(path, sizes_only=False):
    b = open(path, 'rb').read()
    meta = next((s, e) for k, s, e in boxes(b, 0, len(b)) if k == 'meta')
    inner = {k: (s, e) for k, s, e in boxes(b, meta[0] + 4, meta[1])}
    s, e = inner['iinf']
    ver = b[s]
    kinds = {}
    for k, a, z in boxes(b, s + (6 if ver == 0 else 8), e):
        v = b[a]
        i, a = (struct.unpack('>H', b[a + 4:a + 6])[0], a + 8) if v == 2 else (struct.unpack('>I', b[a + 4:a + 8])[0], a + 10)
        kinds[i] = b[a:a + 4].decode('latin1')
    s, e = inner['pitm']
    main = struct.unpack('>H', b[s + 4:s + 6])[0]
    s, e = inner['iloc']
    ver, x, y = b[s], b[s + 4], b[s + 5]
    so, sl, sb, si = x >> 4, x & 15, y >> 4, y & 15
    num = lambda a, n: int.from_bytes(b[a:a + n], 'big')
    a = s + 6
    count, a = (num(a, 2), a + 2) if ver < 2 else (num(a, 4), a + 4)
    where = {}
    for _ in range(count):
        i, a = (num(a, 2), a + 2) if ver < 2 else (num(a, 4), a + 4)
        how = 0
        if ver in (1, 2):
            how, a = num(a, 2) & 15, a + 2
        a += 2
        base, a = num(a, sb), a + sb
        n, a = num(a, 2), a + 2
        parts = []
        for _ in range(n):
            if ver in (1, 2):
                a += si
            parts.append((base + num(a, so), num(a + so, sl)))
            a += so + sl
        where[i] = (how, parts)
    tiles = [main]
    if 'iref' in inner:
        s, e = inner['iref']
        wide = 4 if b[s] else 2
        for k, a, z in boxes(b, s + 4, e):
            if k == 'dimg' and num(a, wide) == main:
                n = num(a + wide, 2)
                tiles = [num(a + wide + 2 + q * wide, wide) for q in range(n)]
    props, linked = [], collections.defaultdict(list)
    s, e = inner['iprp']
    for k, a, z in boxes(b, s, e):
        if k == 'ipco':
            props = list(boxes(b, a, z))
        if k == 'ipma':
            v, flags, n = b[a], b[a + 3], num(a + 4, 4)
            a += 8
            for _ in range(n):
                i, a = (num(a, 2), a + 2) if v < 1 else (num(a, 4), a + 4)
                m, a = b[a], a + 1
                for _ in range(m):
                    p, a = (num(a, 2) & 0x7fff, a + 2) if flags & 1 else (b[a] & 127, a + 1)
                    linked[i].append(p - 1)
    size = [struct.unpack('>II', b[props[p][1] + 4:props[p][1] + 12]) for p in linked[main] if props[p][0] == 'ispe'][0]
    hv = next(props[p] for p in linked[tiles[0]] if props[p][0] == 'hvcC')
    a, stream, nal = hv[1] + 22, b'', (b[hv[1] + 21] & 3) + 1
    n, a = b[a], a + 1
    for _ in range(n):
        m, a = num(a + 1, 2), a + 3
        for _ in range(m):
            l = num(a, 2)
            stream += b'\0\0\0\1' + b[a + 2:a + 2 + l]
            a += 2 + l
    total, each = 0, []
    for t in tiles:
        raw = b''.join(b[o:o + l] for o, l in where[t][1])
        total += len(raw)
        each.append(len(raw))
        q = 0
        while q < len(raw):
            l = int.from_bytes(raw[q:q + nal], 'big')
            stream += b'\0\0\0\1' + raw[q + nal:q + nal + l]
            q += nal + l
    if sizes_only:
        return each, size, model_of(b)
    tile = [w * h for w, h in [struct.unpack('>II', b[props[p][1] + 4:props[p][1] + 12]) for p in linked[tiles[0]] if props[p][0] == 'ispe']][0]
    said = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'hevc', '-i', '-', '-c', 'copy', '-bsf:v', 'trace_headers', '-f', 'null', '-'],
                          input=stream, capture_output=True).stderr.decode('latin1')
    get = lambda name: [int(v) for v in re.findall(name + r'\s+[01]+ = (-?\d+)', said)]
    base = 26 + get('init_qp_minus26')[0]
    qp = [base + d for d in get('slice_qp_delta')]
    print(f"{model_of(b):<18} {size[0]}x{size[1]}  {total / 1e6:.2f} million bytes in {len(tiles)} tiles, {8 * total / size[0] / size[1]:.2f} bits a pixel (busiest tile {8 * max(each) / tile:.2f}),  "
          f"QP {min(qp)} to {max(qp)}, middle {sorted(qp)[len(qp) // 2]},  QP changes inside a tile: {'yes' if get('cu_qp_delta_enabled_flag')[0] else 'no'},  "
          f"colour QP {get('pps_cb_qp_offset')[0]:+d} {get('pps_cr_qp_offset')[0]:+d},  colour layout {({1: '4:2:0', 2: '4:2:2', 3: '4:4:4'}).get(get('chroma_format_idc')[0])}, {8 + get('bit_depth_luma_minus8')[0]} bits")


if __name__ == '__main__':
    for p in sys.argv[1:]:
        try:
            look(p)
        except Exception as e:
            print('not understood:', repr(e))
