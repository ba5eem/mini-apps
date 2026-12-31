"""The three photos of one hold, each made by the project's two pretend cameras.  SIMULATION ONLY: no phone, no screen, no real photo.

    python3 camera.py HOLDS.jsonl SEED FOLDER N        FOLDER/N.heic (N: 0, 1 or 2), truth (the bytes), notes-N (what came of the drawn numbers)

near-close, near-main15: ../../zoom/check/near.py and camera.py as they are, with these things put in at run time (no file is changed): a 27-inch monitor; light that is uneven from side to side on small
screens too; the bend of ../../anylens/lens.py before the one that is there.   first: ../../nearer/close.py with every flaw, loaded as ../../joint/check/trial.py does it.
Everything comes from the number of the hold, the bytes too, so that a photo can be made again to the last digit.  The reader is never told that number."""
import importlib.util, json, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.environ.get('STILL') or os.path.abspath(os.path.join(HERE, '..', '..'))                 # STILL=folder: a copy of ../../ that nobody works on meanwhile


def module(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STILL, *path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def spared(corners, W, H, cell):
    """How much room is left between the code and the edge of the photo, cells."""
    return min(corners[:, 0].min(), corners[:, 1].min(), W - corners[:, 0].max(), H - corners[:, 1].max()) / cell


# ------------------------------------------------------------------------------------------------ near.py

def near(h, code, d, n):
    sys.path[:0] = [os.path.join(STILL, 'zoom', 'check'), os.path.join(STILL, 'anylens')]
    import camera as cam, near as N
    from lens import lens_for
    phone = h['camera'][5:]
    cam.CELL['desk27'] = .31134
    m, p, drawn, screen = N.load(phone), cam.PHONES[phone], dict(h['drawn']), h['screen']
    theirs, plain_seat = cam.panel, m.Seat

    def panel(m, code, s):
        if screen.startswith('desk'):
            return cam.DESK.screen(m, code, s)
        light, ppmm, mid = theirs(m, code, s)
        y, x = np.mgrid[0:light.shape[0], 0:light.shape[1]]
        way = np.radians(s['slope_way'])
        light *= (1 + s['slope'] * ((x - mid[0]) * np.cos(way) + (y - mid[1]) * np.sin(way)) / (375 * cam.CELL[screen] * ppmm))[..., None].astype(np.float32)
        return light, ppmm, mid
    cam.panel = panel
    cell = cam.CELL[screen]
    half, at = np.hypot(4032, 3024) / 2, p['f'] * cell / h['photos'][0]['mm']
    lens = lens_for(drawn['bow'], drawn['mix'], at, half, drawn['mid_x'], drawn['mid_y'])
    assert lens, 'this bend would fold the picture'

    class Seat(plain_seat):
        def straight(self, x, y):
            x, y = lens.straight(x - m.W / 2, y - m.H / 2)
            return super().straight(x + m.W / 2, y + m.H / 2)

        def bent(self, c):
            x, y = lens.bent(c[:, 0] - m.W / 2, c[:, 1] - m.H / 2)
            return np.stack([x + m.W / 2, y + m.H / 2], -1)

        def corners(self, half):
            return self.bent(super().corners(half))

        def rim(self, half):
            """All along the four sides: only the bend of ../../anylens/, for the one of near.py is small there."""
            c, t = super().corners(half), np.linspace(0, 1, 21)
            A = np.linalg.solve(np.array([[a[0], a[1], 1, 0, 0, 0, -b[0] * a[0], -b[0] * a[1]] if k == 0 else [0, 0, 0, a[0], a[1], 1, -b[1] * a[0], -b[1] * a[1]] for a, b in zip(((0, 0), (1, 0), (1, 1), (0, 1)), c) for k in (0, 1)]), c.ravel())
            u, v = np.r_[t, t, t * 0, t * 0 + 1], np.r_[t * 0, t * 0 + 1, t, t]
            w = A[6] * u + A[7] * v + 1
            return self.bent(np.stack([(A[0] * u + A[1] * v + A[2]) / w, (A[3] * u + A[4] * v + A[5]) / w], -1))
    m.Seat = Seat
    s0 = dict(cam.common(), screen=screen, phone=phone, f=float(p['f']), wide=4032.0, high=3024.0, fnumber=p['fnumber'], photosite=p['photosite'], blend='area', bowl=0.0, sharp_radius=1.0)
    s0.update(drawn)
    if screen.startswith('desk'):
        s0.update(frc=1.0, srgb=0.0, wide_colours=0.0, evening=0.0, crush=0.0)
    m.W, m.H, m.FOCAL = 4032, 3024, float(p['f'])
    one = h['photos'][n]
    s = dict(s0, **{k: one[k] for k in ('mm', 'tip', 'tip_way', 'turn', 'focus_off', 'shake', 'shake_way')})
    while True:                                                       # stand back until the code and 10 cells round it are in the photo, and 4 cells round its bowed sides
        size = p['f'] / s['mm'] * cell
        s['off_x'], s['off_y'] = (o * size for o in one['off_cells'])
        seat, h_mm = m.Seat(s), m.half_mm(s)
        if spared(seat.corners(h_mm * (1 + 10 / 187.5)), m.W, m.H, size) > 0 and spared(seat.rim(h_mm * (1 + 4 / 187.5)), m.W, m.H, size) > 0:
            break
        s['mm'] *= 1.005
    rng = np.random.default_rng([h.get('like', h['seed']), 100 + n])
    photo, facts = cam.shoot(m, code, s, rng)
    m.save(photo, f'{d}/{n}.heic', s['quality'])
    del photo
    c = seat.corners(h_mm)
    return dict(pixels_a_cell=facts['pixels_a_cell'], fills=round(float(max(np.ptp(c[:, 0]), np.ptp(c[:, 1]))) / m.H, 3), mm=round(s['mm'], 2), asked_mm=one['mm'], electrons=facts['white_electrons'], full=facts['clipped'], corners=np.round(c, 1).tolist(),
                room=round(spared(seat.rim(h_mm), m.W, m.H, size), 1), bytes=os.path.getsize(f'{d}/{n}.heic'))


# ------------------------------------------------------------------------------------------------ the first camera, by other hands

def first(h, code, d, n):
    Z, screen, drawn = module('zoom_trial', 'zoom', 'trial.py'), h['screen'], h['drawn']
    D = Z.harsh_changed()['load'](h['seed'])
    D['USUAL'].update(colour=0.0, miss=0.0, crop=1.0)

    class Blurs(D['Blurs']):                                             # as in ../../joint/check/trial.py: one colour at a time, for want of memory
        def __call__(self, b):
            return type('One', (), dict(__getitem__=lambda _, at: self.one(b, at[2])))()

        def one(self, b, c):
            whole, self.F = self.F, self.F[c:c + 1]
            try:
                return super().__call__(b)[:, :, 0]
            finally:
                self.F = whole
    D['Blurs'] = Blurs
    s, a = dict(D['SCREENS'][screen]), dict(D['USUAL'], **D['CAMERAS']['wide_careful'])
    a.update(nits=drawn['nits'], time=drawn['open'], mid=drawn['blur'], side=drawn['blur_side'], red=1.2, blue=1.4, **{k: drawn[k] for k in ('colour', 'nr', 'local', 'wave', 'glare', 'sharpen', 'contrast', 'white', 'uneven', 'lcdscale')})
    page, f, one = D['page'](code, screen), a['f'], h['photos'][n]

    def place(b):
        """Where the code's corners lie in the photo, with `more` cells round it.  The camera's own bend is under 2 cells and left out."""
        rot, tx, ty = np.deg2rad([b['rotate'], b['tiltx'], b['tilty']])
        c, s = np.cos, np.sin
        R = np.array([[c(ty), 0, s(ty)], [0, 1, 0], [-s(ty), 0, c(ty)]]) @ np.array([[1, 0, 0], [0, c(tx), -s(tx)], [0, s(tx), c(tx)]]) @ np.array([[c(rot), -s(rot), 0], [s(rot), c(rot), 0], [0, 0, 1]])

        def at(more):
            e = 187.5 + more
            X = np.array([[x, y] for x, y in ((-e, -e), (e, -e), (e, e), (-e, e))]) @ R[:, :2].T + [b['shiftx'], b['shifty'], f / b['m']]
            return f * X[:, :2] / X[:, 2:] + [a['wide'] / 2, a['high'] / 2]
        return at
    b, way = dict(a, speed=one['shake'], miss=one['focus_off'], rotate=one['turn'], shiftx=one['off_cells'][0], shifty=one['off_cells'][1]), np.radians(one['tip_way'])
    b.update(tiltx=one['tip'] * np.cos(way), tilty=one['tip'] * np.sin(way), m=f / one['mm'] * s['cell'])
    while spared(place(b)(10), a['wide'], a['high'], b['m']) <= 0:
        b['m'] /= 1.005
    D['shoot'](f'{d}/{n}.heic', page, s, b, np.random.default_rng([h['seed'], 100 + n]), drawn['screen_seed'])
    c = place(b)(0)
    size = float(np.linalg.norm(c - np.roll(c, 1, 0), axis=1).mean() / 375)
    return dict(pixels_a_cell=round(size, 2), fills=round(float(max(np.ptp(c[:, 0]), np.ptp(c[:, 1]))) / a['high'], 3), mm=round(f / b['m'] * s['cell'], 2), asked_mm=one['mm'], noise=round(D['noise_of'](b['nits'], b['time'], b['stop'], b['site']), 4), corners=np.round(c, 1).tolist(),
                room=round(spared(c, a['wide'], a['high'], b['m']), 1), bytes=os.path.getsize(f'{d}/{n}.heic'))


def main(holds, seed, d, n):
    h, = [h for h in map(json.loads, open(holds)) if h['seed'] == int(seed)]
    codes = module('codes', 'stronger', 'cellcode.py')
    truth = np.random.default_rng([h.get('like', h['seed']), 5]).bytes(codes.layout(h['code']).nbytes)
    open(f'{d}/truth', 'wb').write(truth)
    notes = (first if h['camera'] == 'first' else near)(h, codes.make(h['code'], truth), d, int(n))
    json.dump(notes, open(f'{d}/notes-{n}', 'w'))


if __name__ == '__main__':
    main(*sys.argv[1:5])
