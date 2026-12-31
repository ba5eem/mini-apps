"""If the 375-pixel picture is passed along as a FILE (not photographed), how much of it survives?
PNG and screenshots keep every pixel.  Chat apps often re-save pictures as JPEG; this measures what is left.
The reading is the simplest possible: each pixel on its own, no error correction.  Not a photo test.

    pip install pillow numpy
    python3 picture_as_file.py > results/picture_as_file.txt
"""
import io, numpy as np
from PIL import Image
rng = np.random.default_rng(1)
N = 375
def mi_bits(sym, val, M):
    """exact mutual information between the level sent and the 0..255 value read back, per colour"""
    joint = np.zeros((M, 256)); np.add.at(joint, (sym.ravel(), val.ravel()), 1); joint /= joint.sum()
    ps, pv = joint.sum(1, keepdims=True), joint.sum(0, keepdims=True)
    nz = joint > 0
    return float((joint[nz] * np.log2(joint[nz] / (ps @ pv)[nz])).sum())
for M in (2, 4, 8, 16):
    sym = rng.integers(0, M, (N, N, 3))
    img = Image.fromarray(np.round(sym * 255 / (M - 1)).astype(np.uint8), 'RGB')
    b = io.BytesIO(); img.save(b, 'PNG'); back = np.array(Image.open(io.BytesIO(b.getvalue())))
    line = f'{M:2d} levels per colour: PNG {sum(mi_bits(sym[..., c], back[..., c], M) for c in range(3)) * N * N / 8000:6.1f} KB'
    for q, sub, name in ((90, 0, 'JPEG 90 full colour'), (85, 2, 'JPEG 85'), (75, 2, 'JPEG 75'), (60, 2, 'JPEG 60')):
        b = io.BytesIO(); img.save(b, 'JPEG', quality=q, subsampling=sub); back = np.array(Image.open(io.BytesIO(b.getvalue())).convert('RGB'))
        line += f' | {name} {sum(mi_bits(sym[..., c], back[..., c], M) for c in range(3)) * N * N / 8000:6.1f} KB'
    print(line)
# same idea with bigger cells for the JPEG case: 2x2 and 3x3 pixel cells
for cell in (2, 3, 4):
    n = N // cell
    for M in (2, 4, 8):
        sym = rng.integers(0, M, (n, n, 3))
        img = Image.fromarray(np.kron(np.round(sym * 255 / (M - 1)), np.ones((cell, cell, 1))).astype(np.uint8), 'RGB')
        out = []
        for q in (85, 75):
            b = io.BytesIO(); img.save(b, 'JPEG', quality=q, subsampling=2)
            back = np.array(Image.open(io.BytesIO(b.getvalue())).convert('RGB')).reshape(n, cell, n, cell, 3).mean((1, 3)).round().astype(int).clip(0, 255)
            out.append(f'JPEG {q}: {sum(mi_bits(sym[..., c], back[..., c], M) for c in range(3)) * n * n / 8000:5.1f} KB')
        print(f'  cells of {cell}x{cell} pixels, {M} levels: ' + ' | '.join(out))
