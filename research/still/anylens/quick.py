"""Quick pretend photos for trying the finding alone: brightness only, one or two seconds each.  SIMULATION ONLY.

shot(seed, **words) -> the photo's light (rows, columns), where the camera sees any place of the picture, and what was drawn by lot.
Real readings use the slow cameras of ../raw/ and ../zoom/check/.  This one has what matters for finding: the screen and what lies round it, the view, the bend, light and dark, blur, noise.

  kind     tablet   a white page, as wide as 1.15 to 1.6 codes, in a dark frame, in a room
           phone    7 cells of white to the left and right, more above and below, black all round
           mac      a white page as wide as 1.5 to 3 codes, a grey window round it
           monitor  a white page that fills the photo, with a window and a lamp mirrored in it
  way      near     the 0.5x camera from 5 cm: 5.5 to 6.2 camera pixels to a cell, corners with a third of the middle's light
           far      the 1x camera from 20 cm: 2.2 to 2.9        desk  the 1x camera from 15 cm: 4.8 to 5.4
  bow      how far the middle of a side lies outside (+) or inside (-) the straight line between its corners, in cells, with the code straight in the middle.  Reached by r^2 and r^4 together
  tip      how far the phone is tipped, degrees       turn    how far it is turned      apart   how far the middle of the bend is from the photo's middle, camera pixels
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, '..', 'final'))
import cellcode                                                        # noqa: E402
from cellcode import SIDE                                              # noqa: E402
from lens import flatly, lens_for                                      # noqa: E402
H, W = 3024, 4032
HALF = np.hypot(W, H) / 2
DARK = [3.3654, 4.7727, 11.3054, -27.3820, 14.3737]                    # ../raw/camera.py: what a 15 Pro writes down for its 0.5x camera


def code(rng):
    """The brightness of a p100 with chance contents."""
    lay = cellcode.layout('p100')
    sym = np.stack([rng.integers(0, k, (SIDE, SIDE)) for k in lay.M], -1)
    sym[lay.known] = lay.known_sym[lay.known]
    light = np.stack([lay.level[c][sym[:, :, c]] for c in range(3)], -1)
    light[lay.frame] = 0
    return (cellcode.LO + (cellcode.HI - cellcode.LO) * light).mean(-1)


def shot(seed, kind='tablet', way='near', bow=0., tip=None, turn=None, apart=None, blur=None, noise=None, wave=None, share=None):
    rng = np.random.default_rng([seed, 4])
    lot = lambda v, a, b: rng.uniform(a, b) if v is None else (rng.random(), v)[1]
    m = rng.uniform(*dict(near=(5.5, 6.2), far=(2.2, 2.9), desk=(4.8, 5.4))[way])
    tip, turn, apart = lot(tip, 0, 10), lot(turn, -8, 8), lot(apart, 0, 60)
    blur, noise, wave = lot(blur, .8, 2.2), lot(noise, .02, .06), lot(wave, 0, 4)
    go = rng.uniform(0, 2 * np.pi)
    ox, oy = apart * np.cos(go), apart * np.sin(go)
    lens = None
    for _ in range(200):                                               # share: how much of r^4 there is
        lens = lens_for(bow, rng.uniform(-.7, .7) if share is None else share, m, HALF, ox, oy)
        if lens:
            break
    if lens is None:
        raise ValueError('no such bend')
    f = dict(near=1586, far=2797, desk=3028)[way]
    a, k = np.deg2rad(tip), rng.uniform(0, 2 * np.pi)                   # tipped about an axis in the picture that points anywhere
    axis = np.array([np.cos(k), np.sin(k), 0])
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    t = np.deg2rad(turn)
    R = R @ np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    side = rng.uniform(-1, 1, 2)
    for _ in range(400):                                               # stand back, and nearer the middle, until the code and 5 cells round it are in the photo
        far = f / m
        M = np.array([[1., 0, 0], [0, 1, 0], [0, 0, 1 / f]]) @ np.concatenate([R[:, :2] @ [[1, 0], [0, 1]], [[side[0] * 60 / m], [side[1] * 60 / m], [far]]], 1) @ np.array([[1, 0, -SIDE / 2], [0, 1, -SIDE / 2], [0, 0, 1]])

        def see(u, v, M=M):
            """Picture place, cells -> photo place, camera pixels."""
            x, y = flatly(M, u, v)
            x, y = lens.bent(x, y)
            x, y = x + (W - 1) / 2, y + (H - 1) / 2
            return x + wave * np.sin(y / 300 + go) * .5, y + wave * np.sin(x / 260 + 2 * go) * .5
        e = np.linspace(-5, SIDE + 5, 60)
        x, y = see(np.r_[e, e, e * 0 - 5, e * 0 + SIDE + 5], np.r_[e * 0 - 5, e * 0 + SIDE + 5, e, e])
        if x.min() > 2 and y.min() > 2 and x.max() < W - 3 and y.max() < H - 3:
            break
        side, m = side * .97, m * .997
    # the whole photo back to the picture: straight lines between every 8th pixel, the small wave by going round twice
    xs, ys = np.arange(0, W + 8, 8.), np.arange(0, H + 8, 8.)
    X, Y = np.meshgrid(xs, ys)
    x, y = X, Y
    for _ in range(3):
        x, y = X - wave * np.sin(y / 300 + go) * .5, Y - wave * np.sin(x / 260 + 2 * go) * .5
    x, y = lens.straight(x - (W - 1) / 2, y - (H - 1) / 2)
    U, V = flatly(np.linalg.inv(M), x, y)
    at = np.meshgrid(np.arange(H) / 8, np.arange(W) / 8, indexing='ij')
    U, V = (ndi.map_coordinates(q, at, order=1).astype(np.float32) for q in (U, V))
    # the screen, 4 dots to a cell in the code, and what lies round it by rule
    room = rng.uniform(.002, .15) if kind != 'phone' else rng.uniform(.0005, .02)
    white = cellcode.HI
    away = lambda l, r, u, d: np.maximum(np.maximum(-l - U, U - SIDE - r), np.maximum(-u - V, V - SIDE - d))       # cells outside a box
    if kind == 'phone':
        page = 7, 7, rng.uniform(20, 160), rng.uniform(20, 160)
        light = np.where(away(*page) < 0, white, np.where(away(page[0] + 12, page[1] + 12, page[2] + 30, page[3] + 30) < 0, .002, room))
    elif kind == 'monitor':
        light = np.full((H, W), white, np.float32)
    else:
        wide = rng.uniform(1.15, 1.6) if kind == 'tablet' else rng.uniform(1.5, 3)
        page = (wide - 1) * SIDE * rng.uniform(.3, .7, 4)
        edge = page + (rng.uniform(8, 25) if kind == 'tablet' else rng.uniform(40, 200))
        light = np.where(away(*page) < 0, white, np.where(away(*edge) < 0, .01 if kind == 'tablet' else rng.uniform(.05, .6), room))
    if kind != 'monitor':                                              # things that lie about in the room
        g = ndi.gaussian_filter(rng.normal(size=(H // 32 + 2, W // 32 + 2)), 5)
        g = ndi.zoom(g / g.std(), 32, order=1)[:H, :W]
        light = np.where(light == np.float32(room), room * np.exp(.8 * g), light) if light.dtype == np.float32 else np.where(light == room, room * np.exp(.8 * g), light)
    P = code(rng)
    fine = np.repeat(np.repeat(P, 4, 0), 4, 1)
    fine = ndi.gaussian_filter(fine, 1.2)
    inside = (U >= 0) & (V >= 0) & (U < SIDE) & (V < SIDE)
    light = light.astype(np.float32)
    light[inside] = ndi.map_coordinates(fine, [V[inside] * 4 - .5, U[inside] * 4 - .5], order=1, mode='nearest')
    if kind == 'monitor':                                              # mirrored: a window with sharp edges, a lamp without
        a, b, c, d = rng.uniform(-300, 400), rng.uniform(-300, 400), rng.uniform(60, 250), rng.uniform(60, 250)
        light += rng.uniform(.03, .15) * ndi.gaussian_filter(((np.abs(U - a) < c) & (np.abs(V - b) < d)).astype(np.float32), 12)
        light += rng.uniform(.05, .3) * np.exp(-((U - rng.uniform(-100, 475)) ** 2 + (V - rng.uniform(-100, 475)) ** 2) / rng.uniform(20, 90) ** 2)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = x - (W - 1) / 2, y - (H - 1) / 2
    r2 = (x * x + y * y) / HALF ** 2
    if way == 'near':
        light /= 1 + sum(k * r2 ** (i + 1) for i, k in enumerate(DARK))
    else:
        light *= np.cos(np.arctan(np.sqrt(r2) * HALF / f)) ** 4
    k = rng.uniform(0, 2 * np.pi)
    light *= 1 + rng.uniform(0, .15) * (np.cos(k) * x + np.sin(k) * y) / HALF
    light = ndi.gaussian_filter(light, blur) + .03 * light.mean()
    light += rng.normal(size=light.shape).astype(np.float32) * noise * np.sqrt(.002 + np.clip(light, 0, None))
    return light.astype(np.float32), see, dict(m=m, tip=tip, turn=turn, apart=apart, a=lens.a, b=lens.b, blur=blur, noise=noise, wave=wave)
