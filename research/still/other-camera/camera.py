"""A second pretend camera for a still code on a screen, 5 cm from an ultra-wide lens.  Simulated: no real photo.

Written from physics and public facts, before its writer had read the other pretend cameras in this repository or
the reader's code.

    photo, notes = shoot(code, settings)      code: uint8 (375, 375, 3), sRGB numbers.  photo: uint8 (3024, 4032, 3)
    save(photo, name, quality)                HEIC, 4:2:0

The way a photo is made:
  1. the page (white, the code in the middle) is turned from sRGB into the panel's own Display P3 numbers, rounded
     to 8 bits, and laid on real screen pixels: 2 x 2 a cell, or 750 drawn pixels blended down to 653;
  2. each screen pixel is three upright stripes with dark gaps, dimmer when seen from the side;
  3. every photosite looks back through the lens at the screen, 3 x 3 looks a photosite.  Blur, colour fringes,
     shake and coma are applied as one transfer function for each 126-pixel patch and each primary;
  4. the light is counted in electrons, with shot noise, read noise, uneven photosites and 12 bits;
  5. a phone's processing, written for this file: shading, white balance, demosaic along the edge, noise reduction
     that keeps edges, colour matrix, a local lift of dark parts, a tone curve with a toe and a shoulder, sharpening.
"""
import numpy as np
from scipy import fft, ndimage as nd
from scipy.special import j1

W, H, FOCAL = 4032, 3024, 1586.0                # photo pixels
SS = 3                                          # looks a photosite, each way
TILE, EDGE = 126, 14

# sRGB numbers in light -> the light of a Display P3 panel's three primaries (both white points D65)
TO_P3 = np.array([[0.8225, 0.1774, 0.0000], [0.0332, 0.9669, 0.0000], [0.0171, 0.0724, 0.9108]])
# what a red, a green and a blue photosite make of the panel's red, green and blue light (green of white = 1)
SEES = np.array([[0.46, 0.09, 0.02], [0.09, 0.80, 0.11], [0.015, 0.13, 0.50]])


def to_light(v):
    v = np.asarray(v, np.float64)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def to_number(x):
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)


def draw(rng, kind):
    """settings at random.  kind: 'mild' or 'careful' (the hard end of what the claim names), or 'middle': always the
    same, the middle of the careful ranges, for changing one thing at a time"""
    u = rng.uniform if kind != 'middle' else lambda a, b: 35.0 if (a, b) == (0, 360) else (a + b) / 2
    m = kind == 'mild'
    lens = u(0.95, 1.05) if m else u(1.1, 1.2)
    return dict(
        kind=kind, screen='tablet', blend='area', nits=u(420, 500) if m else u(300, 400),
        photosite=1.4 if m else 1.0,              # micrometres (binned 48-megapixel sensor, or an older 12-megapixel one)
        open=1 / u(48, 60) if m else 1 / u(40, 60), fnumber=2.2,
        mm=u(49, 53), tip=u(0, 5) if m else u(5, 8), tip_way=u(0, 360), turn=u(-3, 3) if m else u(-5, 5), quarter=0,
        off_x=u(-20, 20), off_y=u(-20, 20),       # where the code's middle falls, photo pixels
        blur=lens, blur_corner=u(1.9, 2.3) if m else u(2.6, 3.0), disc=u(0.3, 0.6) if m else u(0.5, 0.8),
        stretch=u(0.05, 0.2), coma=u(0.2, 0.6), halo=u(0.02, 0.05), glare=u(0.005, 0.02), focus_off=u(-1, 1),
        fringe=u(0.4, 0.8) if m else u(0.8, 1.6),  # photo pixels between red and blue at the code's corner
        bend=u(0.3, 0.6) if m else u(0.6, 1.0),    # percent
        shake=u(2, 4) if m else u(3, 8), shake_way=u(0, 360), readout=0.016,
        half_angle=u(30, 34) if m else u(27, 30),  # degrees at which the screen is half as bright
        gamma_side=0.03 if m else 0.06, gap_x=0.25, gap_y=0.12, panel_x=u(0, 1), panel_y=u(0, 1),
        peak=u(0.80, 0.92), read=1.6 if m else 2.2, uneven=0.006,
        shading_left=u(0.0, 0.15), white_off=0.02 if m else 0.04, colour_left=u(0.0, 0.1),
        quiet=u(0.4, 0.7) if m else u(0.8, 1.2), quiet_colour=0.8 if m else 1.3,
        lift=u(0.05, 0.15) if m else u(0.15, 0.3), curve=u(0.06, 0.12) if m else u(0.12, 0.2),
        sharp=u(0.3, 0.6) if m else u(0.6, 1.0), sharp_radius=1.0, quality=60)


# ---------------------------------------------------------------- the screen

def cubic(t, a=-0.5):
    t = np.abs(t)
    return np.where(t < 1, (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1,
                    np.where(t < 2, a * t ** 3 - 5 * a * t ** 2 + 8 * a * t - 4 * a, 0))


def shrink(n_in, n_out, scale, phase, rule):
    """weights (n_out, n_in): one line of real pixels from a line of drawn ones"""
    left = (np.arange(n_out) - phase) / scale                     # a real pixel covers left .. left + 1/scale
    w = np.zeros((n_out, n_in))
    k = np.arange(n_in)
    if rule == 'area':
        lo = np.maximum(left[:, None], k[None]); hi = np.minimum(left[:, None] + 1 / scale, k[None] + 1)
        w = np.clip(hi - lo, 0, None)
    else:
        mid = left + 0.5 / scale - 0.5
        t = mid[:, None] - k[None]
        w = np.clip(1 - np.abs(t), 0, None) if rule == 'linear' else cubic(t * scale)
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def panel(code, s):
    """-> light of each stripe of each real pixel (rows, columns, 3), pixels a millimetre, the code's middle"""
    light = to_light(code / 255.0) @ TO_P3.T
    num = np.round(255 * np.clip(to_number(light), 0, 1))
    drawn = np.repeat(np.repeat(num, 2, 0), 2, 1)
    pad = 24
    big = np.full((750 + 2 * pad,) * 2 + (3,), 255.0)
    big[pad:-pad, pad:-pad] = drawn
    if s['screen'] == 'tablet':
        real, ppmm, mid = big, 264 / 25.4, (pad + 375.0, pad + 375.0)
    else:
        scale = 653 / 750
        n = int(big.shape[0] * scale) - 1
        wx = shrink(big.shape[1], n, scale, s['panel_x'], s['blend'])
        wy = shrink(big.shape[0], n, scale, s['panel_y'], s['blend'])
        real = np.clip(np.round(np.einsum('yi,ijc,xj->yxc', wy, big, wx, optimize=True)), 0, 255)
        ppmm, mid = 224 / 25.4, ((pad + 375) * scale + s['panel_x'], (pad + 375) * scale + s['panel_y'])
    return to_light(real / 255).astype(np.float32), ppmm, mid


# ---------------------------------------------------------------- where the camera is

def turned(s):
    a, b = np.radians(s['tip']), np.radians(s['tip_way'])
    c = np.radians(s['turn'] + 90 * s['quarter'])
    axis = np.array([np.cos(b), np.sin(b), 0])
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    tip = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    roll = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return roll @ tip                                             # camera axes -> screen axes (x right, y down, z in)


class Seat:
    """the camera's place.  look(x, y) says which point of the screen (mm from the code's middle) a photo point sees"""

    def __init__(self, s):
        self.s, self.R = s, turned(s)
        ray = self.R @ np.array([s['off_x'] / FOCAL, s['off_y'] / FOCAL, 1.0])
        self.high = s['mm']                                       # height above the screen
        self.at = -self.high * ray[:2] / ray[2]                   # so that the code's middle lands at off_x, off_y
        self.k = s['bend'] / 100

    def straight(self, x, y):
        """photo pixels -> the direction seen, with what is left of the lens's bend (in, then out, towards the edge)"""
        x, y = (x - W / 2) / FOCAL, (y - H / 2) / FOCAL
        q = (x * x + y * y)
        g = 1 + self.k * (2.2 * q - 1.2 * q * q)                  # largest at 0.96 focal lengths, near the code's corner
        return x * g, y * g

    def look(self, x, y):
        dx, dy = self.straight(x, y)
        R = self.R
        gx = R[0, 0] * dx + R[0, 1] * dy + R[0, 2]
        gy = R[1, 0] * dx + R[1, 1] * dy + R[1, 2]
        gz = R[2, 0] * dx + R[2, 1] * dy + R[2, 2]
        t = self.high / gz
        side = gz / np.sqrt(gx * gx + gy * gy + gz * gz)          # cosine of the angle to the screen's face
        return self.at[0] + gx * t, self.at[1] + gy * t, t, side  # t: depth along the camera's axis, mm

    def corners(self, half):
        """photo pixels of the code's four corners"""
        out = []
        for cx, cy in ((-half, -half), (half, -half), (half, half), (-half, half)):
            v = self.R.T @ np.array([cx - self.at[0], cy - self.at[1], self.high])
            p = np.array([v[0] / v[2], v[1] / v[2]]); q = p.copy()
            for _ in range(30):
                r2 = q @ q
                q = p / (1 + self.k * (2.2 * r2 - 1.2 * r2 * r2))
            out.append((q[0] * FOCAL + W / 2, q[1] * FOCAL + H / 2))
        return np.array(out)


# ---------------------------------------------------------------- the lens

def shading(r):
    """the lens's own light, r focal lengths off the axis (about 0.41 at 45 degrees)"""
    return 0.35 / (1 + r * r) ** 2 + 0.65 / (1 + r * r) ** 1.05


def transfer(s, fx, fy, r, ux, uy, disc_extra, zpx, p):
    """the lens and the shake as a transfer function.  fx, fy in cycles a photo pixel"""
    rc = min(r, 1.25)
    sig = s['blur'] + (s['blur_corner'] - s['blur']) * rc ** 2     # rc = 1 near the code's corners
    sig *= (1.03, 1.0, 1.08)[p]
    fr, ft = fx * ux + fy * uy, -fx * uy + fy * ux                 # outwards, and across
    w = s['disc']
    e = s['stretch'] * min(rc, 1)
    g = sig * np.sqrt(1 - w)
    otf = np.exp(-2 * np.pi ** 2 * g * g * (((1 + e) * fr) ** 2 + ((1 - e) * ft) ** 2))
    R = np.sqrt((2 * sig) ** 2 * w + disc_extra ** 2)
    a = 2 * np.pi * R * np.sqrt(((1 + e) * fr) ** 2 + ((1 - e) * ft) ** 2) + 1e-6
    otf = otf * 2 * j1(a) / a
    otf = (1 - s['halo']) * otf + s['halo'] * np.exp(-2 * np.pi ** 2 * 16 * (fx * fx + fy * fy))
    phase = s['coma'] * min(rc, 1) * (2 * np.pi * sig * fr) ** 3 / 6
    phase = phase - 2 * np.pi * fr * s['fringe'] * r * (0.5, 0.0, -0.5)[p]
    way = np.radians(s['shake_way'])
    far = s['shake'] * s['open'] * zpx                             # photo pixels moved while the shutter is open
    otf = otf * np.sinc(far * (fx * np.cos(way) + fy * np.sin(way)))
    return (otf * np.exp(1j * phase)).astype(np.complex64)


def half_mm(s):
    """half the code's width on the screen"""
    return 375 / 264 * 25.4 if s['screen'] == 'tablet' else 653 / 2 / 224 * 25.4


def seen(code, s):
    """light that reaches every photosite (H, W, 3), one layer a primary, white straight ahead = 1"""
    real, ppmm, (mx, my) = panel(code, s)
    seat = Seat(s)
    n = TILE + 2 * EDGE
    sub = (np.arange(n * SS) + 0.5) / SS - EDGE
    fx = fft.rfftfreq(n * SS, 1 / SS)[None, :]; fy = fft.fftfreq(n * SS, 1 / SS)[:, None]
    out = np.empty((H, W, 3), np.float32)
    wide = FOCAL * s['photosite'] / 1000 / s['fnumber']     # the lens opening, mm
    way = np.radians(s['shake_way'])
    lim = np.array([real.shape[1] - 1, real.shape[0] - 1])
    box = seat.corners(half_mm(s))
    lo, hi = box.min(0) - 1.5 * TILE, box.max(0) + 1.5 * TILE      # farther out only the page's mean light is worked out
    for y0 in range(0, H, TILE):
        for x0 in range(0, W, TILE):
            if x0 + TILE < lo[0] or y0 + TILE < lo[1] or x0 > hi[0] or y0 > hi[1]:
                X, Y = np.arange(x0, x0 + TILE) + 0.5, np.arange(y0, y0 + TILE) + 0.5
                side = seat.look(X[None], Y[:, None])[3]
                ang = np.degrees(np.arccos(np.clip(side, -1, 1)))
                out[y0:y0 + TILE, x0:x0 + TILE] = (1 / (1 + (ang / s['half_angle']) ** 2.7))[..., None]
                continue
            # the shutter rolls down the photo while the hand moves
            late = (y0 + sub) / H * s['readout'] * s['shake'] * FOCAL / s['mm']
            X = (x0 + sub)[None, :] + (late * np.cos(way))[:, None]
            Y = (y0 + sub + late * np.sin(way))[:, None]
            sx, sy, deep, side = seat.look(X, Y)
            px = sx * ppmm + mx; py = sy * ppmm + my
            foot = ppmm * s['mm'] / FOCAL / SS
            ix = np.floor(px); iy = np.floor(py)
            ux = (px - ix).astype(np.float32); uy = (py - iy).astype(np.float32)
            jx = np.clip(ix, 0, lim[0]).astype(np.int32); jy = np.clip(iy, 0, lim[1]).astype(np.int32)
            flat = jy * real.shape[1] + jx
            ang = np.degrees(np.arccos(np.clip(side, -1, 1)))
            fall = (1 / (1 + (ang / s['half_angle']) ** 2.7)).astype(np.float32)
            power = (1 - s['gamma_side'] * (ang / 45) ** 2).astype(np.float32)
            g = s['gap_y'] / 2
            up = np.clip((uy - g) / foot + 0.5, 0, 1) * np.clip((1 - g - uy) / foot + 0.5, 0, 1)
            cx, cy = (x0 + TILE / 2 - W / 2) / FOCAL, (y0 + TILE / 2 - H / 2) / FOCAL
            r = np.hypot(cx, cy)
            dirx, diry = (cx / r, cy / r) if r > 1e-6 else (1.0, 0.0)
            z = float(deep[n * SS // 2, n * SS // 2])
            extra = 0.5 * wide * FOCAL * abs(1 / z - 1 / (s['mm'] + s['focus_off']))
            for p in range(3):
                a = p / 3 + s['gap_x'] / 6; b = (p + 1) / 3 - s['gap_x'] / 6
                lit = np.clip((ux - a) / foot + 0.5, 0, 1) * np.clip((b - ux) / foot + 0.5, 0, 1) * up
                lit = lit / ((1 - s['gap_x']) / 3 * (1 - s['gap_y']))
                v = real[:, :, p].ravel()[flat]
                v = np.power(np.maximum(v, 1e-6), power) * fall * lit
                F = fft.rfft2(v.astype(np.float32))
                F *= transfer(s, fx, fy, r, dirx, diry, extra, FOCAL / z, p)
                t = fft.irfft2(F, s=v.shape)[EDGE * SS:-EDGE * SS, EDGE * SS:-EDGE * SS]
                t = t.reshape(TILE, SS, TILE, SS).mean((1, 3))
                out[y0:y0 + TILE, x0:x0 + TILE, p] = t[:H - y0, :W - x0]
    np.maximum(out, 0, out=out)
    # light thrown about inside the lens
    small = out.reshape(H // 24, 24, W // 24, 24, 3).mean((1, 3))
    haze = np.stack([nd.zoom(nd.gaussian_filter(small[:, :, p], 25), 24, order=1, mode='nearest') for p in range(3)], -1)
    out = (1 - s['glare']) * out + s['glare'] * (haze.astype(np.float32) + 0.05)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.hypot((xx - W / 2) / FOCAL, (yy - H / 2) / FOCAL)
    shade = shading(rr)
    return out * shade[..., None], shade, seat


# ---------------------------------------------------------------- the sensor

def electrons(s):
    """what a green photosite collects from white, straight ahead"""
    lux = np.pi * s['nits'] * 0.85 / (4 * s['fnumber'] ** 2)       # lens passes 85%
    return 2600 * s['photosite'] ** 2 * lux * s['open']            # 2,600 electrons a square micrometre a lux second


def sense(light, s, rng):
    """-> raw numbers 0..4095 in a red-green / green-blue pattern"""
    cfa = np.zeros((H, W), np.int8); cfa[0::2, 1::2] = 1; cfa[1::2, 0::2] = 1; cfa[1::2, 1::2] = 2
    white = electrons(s)
    e = np.zeros((H, W), np.float32)
    for c in range(3):
        m = cfa == c
        e[m] = (light[m] @ SEES[c].astype(np.float32))
    e *= white * (1 + s['uneven'] * rng.standard_normal((H, W), dtype=np.float32))
    e = rng.poisson(np.maximum(e, 0)).astype(np.float32) + s['read'] * rng.standard_normal((H, W), dtype=np.float32)
    full = white / s['peak']                                       # the gain: white straight ahead is `peak` of the top
    raw = np.clip(np.round(256 + e / full * (4095 - 256)), 0, 4095)
    clipped = float((raw >= 4095).mean())
    return raw, cfa, white, clipped


# ---------------------------------------------------------------- the phone's processing

def demosaic(m, cfa):
    """green along whichever way changes less, then red and blue as differences from green"""
    f = lambda k, ax: nd.correlate1d(m, k, axis=ax, mode='mirror')
    gh = f([-.25, .5, .5, .5, -.25], 1); gv = f([-.25, .5, .5, .5, -.25], 0)
    dh = np.abs(f([-1, 0, 2, 0, -1], 1)) + np.abs(f([0, -1, 0, 1, 0], 1))
    dv = np.abs(f([-1, 0, 2, 0, -1], 0)) + np.abs(f([0, -1, 0, 1, 0], 0))
    dh = nd.uniform_filter(dh, 3); dv = nd.uniform_filter(dv, 3)
    w = (dv + 1e-4) ** 2 / ((dh + 1e-4) ** 2 + (dv + 1e-4) ** 2)
    green = np.where(cfa == 1, m, w * gh + (1 - w) * gv)
    out = np.empty((H, W, 3), np.float32); out[..., 1] = green
    k = np.array([.25, .5, .25]) * 2
    for c in (0, 2):
        d = np.where(cfa == c, m - green, 0).astype(np.float32)
        d = nd.correlate1d(nd.correlate1d(d, k, axis=0, mode='mirror'), k, axis=1, mode='mirror')
        out[..., c] = green + d
    return out


def quieten(rgb, sig, s):
    """noise reduction that keeps edges: a weighted mean over 5 x 5, less weight to those that differ"""
    y = rgb @ np.array([.25, .6, .15], np.float32)
    c0, c2 = rgb[..., 0] - y, rgb[..., 2] - y
    ky, kc = s['quiet'], s['quiet_colour']
    sy = 1 / (2 * (1.2 * ky * sig + 1e-6) ** 2); sc = 1 / (2 * (3 * kc * sig + 1e-6) ** 2)
    ty = np.ones_like(y); ay = y.copy(); tc = np.ones_like(y); a0 = c0.copy(); a2 = c2.copy()
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dx == dy == 0:
                continue
            sh = lambda a: np.roll(a, (dy, dx), (0, 1))
            d = (sh(y) - y) ** 2
            far = np.exp(-(dx * dx + dy * dy) / 3.0)
            w = far * np.exp(-d * sy); ty += w; ay += w * sh(y)
            b0, b2 = sh(c0), sh(c2)
            w = far * np.exp(-(d + (b0 - c0) ** 2 + (b2 - c2) ** 2) * sc * 0.5); tc += w; a0 += w * b0; a2 += w * b2
    y = ay / ty; c0 = a0 / tc; c2 = a2 / tc
    g = -(0.25 * c0 + 0.15 * c2) / 0.6
    return np.stack([y + c0, y + g, y + c2], -1).astype(np.float32)


def develop(raw, cfa, shade, white, s, rng):
    m = (raw - 256) / (4095 - 256)
    fix = shade ** (-(1 - s['shading_left']))                      # the phone knows its lens, nearly
    bal = 1 / SEES.sum(1) * (1 + s['white_off'] * rng.uniform(-1, 1, 3)); bal /= bal[1]
    noise = np.sqrt(np.maximum(m, 0) * s['peak'] / white + (s['read'] / white * s['peak']) ** 2)
    m = m * fix * bal[cfa]
    noise = (noise * fix).astype(np.float32)
    rgb = demosaic(m.astype(np.float32), cfa)
    noise = nd.gaussian_filter(noise, 2)
    if s['quiet'] > 0:
        rgb = quieten(rgb, noise, s)
    ccm = np.linalg.inv(SEES / SEES.sum(1, keepdims=True)); ccm /= ccm.sum(1, keepdims=True)
    grey = np.array([.25, .6, .15])
    ccm = (1 - s['colour_left']) * ccm + s['colour_left'] * grey[None]
    rgb = np.maximum(rgb @ ccm.T.astype(np.float32), 0) / s['peak']
    # lift the dark parts of the picture and hold the bright ones
    y = rgb @ grey.astype(np.float32)
    small = y.reshape(H // 12, 12, W // 12, 12).mean((1, 3))
    base = np.exp(nd.gaussian_filter(np.log(small + 0.01), 14))
    gain = (base / 0.35) ** (-s['lift'])
    rgb *= nd.zoom(gain, 12, order=1, mode='nearest').astype(np.float32)[..., None]
    # a tone curve with a toe and a shoulder, not the sRGB one
    x = np.clip(rgb * 0.92, 0, None)
    x = x * (1 + x / 4) / (1 + x * 0.33)
    v = to_number(np.clip(x, 0, 1.2)).astype(np.float32)
    v = np.clip(v, 0, 1); v = v - s['curve'] * np.sin(2 * np.pi * v) / (2 * np.pi)
    # sharpening of the brightness, held back where it would leave a halo
    y = v @ grey.astype(np.float32)
    d = y - nd.gaussian_filter(y, s['sharp_radius'])
    d = np.clip(s['sharp'] * d, -0.12, 0.12)
    v = np.clip(v + d[..., None], 0, 1)
    return np.round(v * 255).astype(np.uint8)


def shoot(code, s, rng):
    light, shade, seat = seen(code, s)
    c = seat.corners(half_mm(s))
    raw, cfa, white, clipped = sense(light, s, rng)
    del light
    photo = develop(raw, cfa, shade, white, s, rng)
    cell = np.linalg.norm(c - np.roll(c, 1, 0), axis=1).mean() / 375
    notes = dict(white_electrons=round(float(white)), clipped=round(clipped, 4), pixels_a_cell=round(float(cell), 2),
                 corners=np.round(c).astype(int).tolist(),
                 inside=bool(c.min() > 8 and c[:, 0].max() < W - 8 and c[:, 1].max() < H - 8))
    return photo, notes


def fits(s):
    c = Seat(s).corners(half_mm(s))
    return c.min() > 15 and c[:, 0].max() < W - 15 and c[:, 1].max() < H - 15


def save(photo, name, quality=60):
    import pillow_heif
    from PIL import Image
    pillow_heif.register_heif_opener()
    Image.fromarray(photo).save(name, quality=quality, chroma=420)
