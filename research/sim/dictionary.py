"""Would a nano app need fewer bytes if the reader carried a shared dictionary?  Measured on this repository's
own apps.  Not a photo test.

    pip install zstandard brotli pyppmd
    python3 dictionary.py > results/dictionary.txt

Method: shuffle the library (seed 1), keep 150 apps aside, learn a dictionary from the rest, and pack the 150
with and without it.  The Plus games are packed with a dictionary learnt from the library without the game each
one grew from.  There is no real 100 KB app here, so different apps are glued together as a stand-in to see how
the gain fades as an app gets bigger.  Brotli at quality 11 is what tools/pack.js uses today.
"""
import json, os, random, zlib, lzma, statistics
import brotli, zstandard as zstd
try:
    import pyppmd
except Exception:
    pyppmd = None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
cat = json.load(open(os.path.join(ROOT, 'apps', 'catalog.json')))
apps = {a['file']: open(os.path.join(ROOT, 'apps', a['file']), 'rb').read().strip() for a in cat}
plus_dir = os.path.join(ROOT, 'apps', 'color')
plus = {f: open(os.path.join(plus_dir, f), 'rb').read().strip() for f in sorted(os.listdir(plus_dir)) if f.endswith('-plus.html')}
print('library apps', len(apps), 'bytes of source', sum(map(len, apps.values())), '| plus games', len(plus))

def br(b): return len(brotli.compress(b, quality=11, lgwin=22))
names = sorted(apps); random.Random(1).shuffle(names)
test, train = names[:150], names[150:]

def trained(samples, size):
    return zstd.train_dictionary(size, samples)

def zs(b, d=None, level=22):
    return len(zstd.ZstdCompressor(level=level, dict_data=d, write_content_size=False, write_checksum=False, write_dict_id=False).compress(b))

def deflate_dict(b, raw_dict):
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9, zlib.Z_DEFAULT_STRATEGY, raw_dict[-32768:])
    return len(c.compress(b) + c.flush())

for size in (32 * 1024, 110 * 1024, 512 * 1024):
    d = trained([apps[n] for n in train], size)
    raw = d.as_bytes()
    b0 = [br(apps[n]) for n in test]; z0 = [zs(apps[n]) for n in test]; z1 = [zs(apps[n], d) for n in test]
    print(f'dictionary {size//1024:4d} KB | held-out library apps: Brotli-11 {statistics.mean(b0):6.0f} B   zstd-22 {statistics.mean(z0):6.0f}   zstd-22 + dictionary {statistics.mean(z1):6.0f}  => {statistics.mean(b0)/statistics.mean(z1):.2f}x smaller than Brotli')
    if size == 32 * 1024:
        dd = [deflate_dict(apps[n], raw) for n in test]
        print(f'                   deflate + 32 KB dictionary {statistics.mean(dd):6.0f}')
d = trained([apps[n] for n in names if n.replace('.html', '-plus.html') not in plus], 110 * 1024)
tb = tz = 0
for f, b in plus.items():
    tb += br(b); tz += zs(b, d)
print(f'Plus games (5-6 KB of source each): Brotli-11 total {tb} B, zstd-22 + 110 KB dictionary {tz} B => {tb/tz:.2f}x')
for k in (1, 4, 16, 64):
    big = b'\n'.join(apps[n] for n in test[:k])
    line = f'{k:3d} apps glued, {len(big):7d} B of source: Brotli-11 {br(big):6d}  zstd+dictionary {zs(big, d):6d}  => {br(big)/zs(big, d):.2f}x'
    if pyppmd:
        line += f'   PPMd order 6: {len(pyppmd.compress(big, max_order=6, mem_size=64 << 20)):6d}'
    line += f'   xz: {len(lzma.compress(big, preset=9 | lzma.PRESET_EXTREME)):6d}'
    print(line)
