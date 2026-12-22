#!/usr/bin/env python3
"""Makes a pretend photo of the test picture, to test check.py before real photos exist.  SIMULATION ONLY.

The screen is drawn as real pixels made of red, green and blue stripes.  The camera looks at it from a slight
angle through a lens that blurs, bends straight lines a little, puts the colours in slightly different places
and darkens the corners, onto a sensor where each photosite sees one colour, with noise.  It is the same model as
research/sim/sim.py with the geometry of a real photo added.  It is not a real camera, and a real photo has the
last word.

    python3 pretend.py out.dng                       a raw photo of the square picture on a desk monitor
    python3 pretend.py out.jpg --tall --m 3.4        a processed photo of the tall picture from further back
    python3 pretend.py out.dng --cells 750           one cell to a real screen pixel on a 2x screen
    python3 pretend.py out.dng --sub 2 --rescale 0.8707 --m 4     a MacBook Air at its usual display setting
    python3 pretend.py out.dng --sub 4 --page 2 --m 7             cells two page pixels wide on a 2x screen
    python3 pretend.py out.dng --cells 250 --sub 6 --page 3 --m 10    cells three page pixels wide, as the page draws them

A file ending .dng is the raw sensor data, as an iPhone RAW app saves it.  A file ending .jpg or .heic has been
through a simple version of what a phone camera does: colours filled in and corrected, tone curve, sharpening,
lossy saving.  A file ending .json beside it records what was pretended.
"""
import argparse, json, os
import numpy as np
from scipy import ndimage as ndi
from check import truth, decode

HERE = os.path.dirname(os.path.abspath(__file__))
# What each colour of photosite sees of the screen's red, green and blue (rows: camera R, G, B), as in sim.py.
XT = np.array([[1.00, .25, .03], [.13, 1.00, .28], [.02, .22, 1.00]])
XT = XT / XT.sum(1, keepdims=True)
SENS = np.array([0.52, 1.0, 0.66])        # red and blue photosites collect less light than green ones
NOISE_GAIN = np.array([1.6, 1.0, 1.5])    # so they are noisier once white is balanced
LO, HI = 0.03, 0.95                       # darkest and brightest the screen gets (black glow and glare), as in sim.py
BLACK, WHITE = 528, 4095                  # raw numbers for no light and for the most the sensor can hold


def encode(light):
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055)


def screen(rgb, per, sub, uneven, rng, rescale=1.0, margin=16):
    """The light leaving the screen, with white all round.  The page draws each cell as `sub` x `sub` pixels.
    If `rescale` is not 1 the screen has that many real pixels for each pixel the page drew, as a Mac does at
    its usual display setting, and each real pixel is a blend of the drawn ones around it.  Each real pixel is
    three stripes, drawn `per` samples across.  Returns the light, the margin in cells, and samples to a cell."""
    H, W, _ = rgb.shape
    drawn = np.full((H + 2 * margin, W + 2 * margin, 3), 255, np.float32)
    drawn[margin:-margin, margin:-margin] = rgb
    drawn = np.repeat(np.repeat(drawn, sub, 0), sub, 1)
    if rescale != 1:
        # Two web searches found nothing that says how a Mac blends (../prior-art.md, "Screens").  This is the
        # plainest guess: each real pixel takes
        # a straight-line blend of the two drawn pixels nearest its middle, each way, of the numbers the page wrote
        # (not of the light they stand for).
        rows, cols = [(np.arange(int(round(n * rescale))) + 0.5) / rescale - 0.5 for n in drawn.shape[:2]]
        at = np.meshgrid(rows, cols, indexing='ij')
        drawn = np.stack([ndi.map_coordinates(drawn[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1)
    light = (LO + (HI - LO) * decode(drawn)).astype(np.float32)
    if uneven:                                        # each coloured light of each real pixel is a little off
        light = light * (1 + rng.normal(0, uneven, light.shape).astype(np.float32))
    fine = np.repeat(np.repeat(light, per, 0), per, 1)
    if per >= 3 and per % 3 == 0:
        mask = np.zeros((per, per, 3), np.float32)
        for k in range(3):
            mask[0:max(1, per * 8 // 9), k * per // 3:k * per // 3 + max(1, per * 2 // 9), k] = 1
        mask /= mask[:, :, 0].mean()
        fine *= np.tile(mask, (fine.shape[0] // per, fine.shape[1] // per, 1))
    return fine, margin, per * sub * rescale


def pretend(args, rgb=None):
    """Makes the pretend photo and saves it.  `rgb`: cells to show in place of the test picture, as the numbers a
    page writes (rows, columns, 3), which is how dense-photo.py photographs a dense code."""
    rng = np.random.default_rng(args.seed)
    W = args.cells
    H = round(W * 667 / 375) if args.tall else W
    if rgb is not None:
        H, W = rgb.shape[:2]
    # What the page would have said about the screen in the corner marks.  A browser cannot tell that a Mac is
    # re-scaling, so there it says what it says on a Mac at its usual setting: 1470 x 956, two to a page pixel.
    ratio = args.sub / args.page * (W / 375 if W > 375 else 1)
    about = dict(ratio=ratio, cell=args.sub, screen=[1470, 956] if args.rescale != 1 else [1280, 832] if ratio == 2 else [2560, 1440], flags=4)
    T = truth(W, H, about) if rgb is None else dict(rgb=rgb)
    # Samples across a real screen pixel: at least three, one for each coloured stripe.
    per = (args.ss // args.sub) if args.ss else 3 if args.sub > 2 else 6 if args.sub > 1 or W * H > 300000 else 9
    fine, margin, ss = screen(T['rgb'], per, args.sub, args.uneven, rng, args.rescale)
    sig = np.sqrt(args.blur ** 2 + 1 / 12.0) * ss / args.m                 # lens blur plus the photosite's own width
    for c in range(3):
        fine[:, :, c] = ndi.gaussian_filter(fine[:, :, c], sig, mode='reflect')

    # The camera.  Units are cells.  The picture sits in front of the lens, turned and tipped a little.
    SH, SW = (args.sensor[1], args.sensor[0])
    f = 2900.0 * SW / 4032 if SW >= SH else 2900.0 * SH / 4032
    dist = f / args.m
    rot, tx, ty = np.deg2rad(args.rotate), np.deg2rad(args.tilt[0]), np.deg2rad(args.tilt[1])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    R = Ry @ Rx @ Rz
    eu, ev, normal = R[:, 0], R[:, 1], R[:, 2]
    P0 = np.array([args.shift[0], args.shift[1], dist])
    half = np.hypot(SW, SH) / 2
    cfa = np.zeros((SH, SW), np.int8)                                      # which colour each photosite sees: RGGB
    cfa[0::2, 0::2], cfa[0::2, 1::2], cfa[1::2, 0::2], cfa[1::2, 1::2] = 0, 1, 1, 2
    raw = np.zeros((SH, SW), np.float32)
    band = 1 + args.bands * np.sin(2 * np.pi * np.arange(SH) / 173.0 + 1.0) if args.bands else np.ones(SH)
    for y0 in range(0, SH, 256):
        ys, xs = np.mgrid[y0:min(SH, y0 + 256), 0:SW].astype(np.float64)
        part = cfa[y0:y0 + 256]
        seen = np.zeros(xs.shape, np.float32)
        for p in range(3):
            mine = part == p
            # Each colour lands at a slightly different size (colour fringes), and the lens bends lines.
            s = 1 + args.fringe * (p - 1)
            xp, yp = (xs[mine] - (SW - 1) / 2) * s, (ys[mine] - (SH - 1) / 2) * s
            r2 = (xp ** 2 + yp ** 2) / half ** 2
            d = np.stack([xp * (1 + args.bend * r2), yp * (1 + args.bend * r2), np.full_like(xp, f)], -1)
            X = d * ((P0 @ normal) / (d @ normal))[:, None] - P0
            u, v = X @ eu + W / 2, X @ ev + H / 2
            at = np.stack([(v + margin) * ss - 0.5, (u + margin) * ss - 0.5])
            val = sum(XT[p, c] * ndi.map_coordinates(fine[:, :, c], at, order=1, mode='constant', cval=HI) for c in range(3))   # white beyond
            seen[mine] = val * SENS[p] * (1 - args.corners * r2)
        raw[y0:y0 + 256] = seen * band[y0:y0 + 256, None]
    # Noise, exactly as in sim.py: `noise` is the spread on a green photosite looking at light 1 (screen white is 0.95).
    n, unit = args.noise, SENS[cfa]
    raw = raw + rng.normal(0, 1, raw.shape).astype(np.float32) * NOISE_GAIN[cfa] * unit * np.sqrt((0.2 * n) ** 2 + (n ** 2 - (0.2 * n) ** 2) * np.clip(raw / unit, 0, None))
    raw *= args.white / (HI * SENS[1])                                     # how bright white lands on a green photosite
    dn = np.clip(np.round(BLACK + raw * (WHITE - BLACK)), 0, WHITE).astype(np.uint16)

    facts = dict(vars(args), W=W, H=H, samples_to_a_cell=ss, page_said=about, clipped=float((dn >= WHITE).mean()), simulation=True)
    ext = os.path.splitext(args.out)[1].lower()
    if ext == '.dng':
        write_dng(args.out, dn)
    else:
        write_processed(args.out, dn, cfa, args)
    json.dump(facts, open(os.path.splitext(args.out)[0] + '.json', 'w'), indent=1)
    return facts


def write_dng(path, dn):
    """A minimal DNG: the raw sensor numbers and the few facts a raw reader needs."""
    import tifffile
    ratio = lambda vals: [n for v in vals for n in (int(round(v * 10000)), 10000)]
    matrix = [0.9, -0.3, -0.1, -0.4, 1.2, 0.2, -0.05, 0.15, 0.6]      # a plausible colour matrix; check.py does not use it
    tags = [(33421, 'H', 2, (2, 2), True), (33422, 'B', 4, bytes([0, 1, 1, 2]), True), (50706, 'B', 4, bytes([1, 4, 0, 0]), True),
            (50707, 'B', 4, bytes([1, 1, 0, 0]), True), (50708, 's', 0, 'Bitzy Pretend Camera', True), (50710, 'B', 3, bytes([0, 1, 2]), True),
            (50711, 'H', 1, 1, True), (50714, 'H', 1, BLACK, True), (50717, 'H', 1, WHITE, True), (50721, '2i', 9, ratio(matrix), True),
            (50778, 'H', 1, 21, True), (50728, '2I', 3, ratio(SENS), True)]
    tifffile.imwrite(path, dn, photometric=32803, compression=None, extratags=tags, metadata=None, software='Bitzy pretend.py (simulation)')


def write_processed(path, dn, cfa, args):
    """Roughly what a phone does to make a picture: fill in the colours, balance white, undo the colour mixing,
    apply the sRGB curve, sharpen a little, and save with loss."""
    from PIL import Image
    lin = (dn.astype(np.float32) - BLACK) / (WHITE - BLACK)
    rgb = np.empty(lin.shape + (3,), np.float32)
    kRB, kG = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
    for c, k in ((0, kRB), (1, kG), (2, kRB)):
        m = (cfa == c).astype(np.float32)
        rgb[:, :, c] = ndi.convolve(lin * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror') / SENS[c]
    rgb = np.clip(rgb @ np.linalg.inv(XT).T, 0, None) / args.white * 0.9
    if args.sharpen:
        for c in range(3):
            rgb[:, :, c] += args.sharpen * (rgb[:, :, c] - ndi.gaussian_filter(rgb[:, :, c], 1.2))
    v = encode(rgb)
    if args.contrast:                                                      # the extra punch a phone gives its pictures
        v = 0.5 + 0.5 * np.tanh(args.contrast * (2 * v - 1)) / np.tanh(args.contrast)
    img = Image.fromarray((np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8))
    if path.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
        img.save(path, quality=args.quality)
    elif path.lower().endswith('.png'):
        img.save(path)
    else:
        img.save(path, quality=args.quality)


def arguments():
    ap = argparse.ArgumentParser(description='Makes a pretend photo of the Bitzy test picture. Simulation only.')
    ap.add_argument('out', help='where to save it: .dng for raw, .jpg, .heic or .png for a processed photo')
    ap.add_argument('--tall', action='store_true', help='the 375 by 667 picture instead of the square one')
    ap.add_argument('--cells', type=int, default=375, help='cells across: 375, more for one cell to a real screen pixel, or 250 with --page 3')
    ap.add_argument('--sub', type=int, default=1, help='pixels the page draws to the side of a cell')
    ap.add_argument('--page', type=int, default=1, help='page pixels to the side of a cell: 2 or 3 for the bigger cells the page offers (with --sub 4 or 6 on a 2x screen)')
    ap.add_argument('--rescale', type=float, default=1.0, help='real screen pixels for each pixel the page drew: 1 for exact, 0.8707 for a 13-inch MacBook Air at its usual setting')
    ap.add_argument('--m', type=float, default=5.5, help='camera pixels to a cell at the middle of the picture')
    ap.add_argument('--blur', type=float, default=1.5, help='lens blur, sigma in camera pixels')
    ap.add_argument('--noise', type=float, default=0.02, help='sensor noise at white, as a share of white')
    ap.add_argument('--uneven', type=float, default=0.02, help="how much each coloured light's brightness is off")
    ap.add_argument('--rotate', type=float, default=1.5, help='degrees the phone is turned')
    ap.add_argument('--tilt', type=float, nargs=2, default=[4.0, -3.0], help='degrees the phone is tipped, two ways')
    ap.add_argument('--shift', type=float, nargs=2, default=[6.0, -4.0], help='how far off-centre the picture is, in cells')
    ap.add_argument('--bend', type=float, default=-0.03, help='how much the lens bends straight lines at the corners')
    ap.add_argument('--fringe', type=float, default=0.0006, help='how much bigger blue lands than red (colour fringes)')
    ap.add_argument('--corners', type=float, default=0.35, help='how much darker the corners of the photo are')
    ap.add_argument('--bands', type=float, default=0.0, help='flicker bands across the photo, as a share of brightness')
    ap.add_argument('--white', type=float, default=0.6, help='how much of the sensor range white uses')
    ap.add_argument('--sensor', type=int, nargs=2, default=[4032, 3024], help='photosites across and down')
    ap.add_argument('--sharpen', type=float, default=0.6, help='sharpening in a processed photo')
    ap.add_argument('--contrast', type=float, default=0.0, help='extra contrast in a processed photo (0: none; a phone is about 0.8)')
    ap.add_argument('--quality', type=int, default=92, help='saving quality of a processed photo')
    ap.add_argument('--ss', type=int, default=0, help='samples to a cell when drawing the screen')
    ap.add_argument('--seed', type=int, default=1)
    return ap


if __name__ == '__main__':
    facts = pretend(arguments().parse_args())
    print(f"{facts['out']}: {facts['W']} x {facts['H']} cells at {facts['m']} camera pixels each, blur {facts['blur']}, noise {facts['noise']}, clipped {facts['clipped'] * 100:.2f}%  (simulation)")
