#!/usr/bin/env python3
"""Reads a photo of the Bitzy test picture and works out how much data a picture like it could carry.

    python3 check.py photo.dng [more photos ...] [--out folder]
    python3 check.py --facts photos...        only what each file says about itself, and whether it says where
                                              it was taken: run this before photos go anywhere public

The test picture (chart.html) is noise made on purpose, and pattern.js knows what every cell of it showed.
Given a photo of it, this script

  1. finds the four corner marks, which are small QR codes that say which picture it is;
  2. works out where every cell landed in the photo, to a fraction of a camera pixel, by sliding the cells it
     knows over the photo in small windows (a lens bends straight lines, so the corners alone are not enough);
  3. learns from the cells it knows how this screen and this camera turn a cell's colour into camera pixels;
  4. reads cells it was NOT told about, and measures how much of what they showed can be told apart.

It does this twice, as two readers.  One knows half of the cells: that is close to the most any reader could get
from the photo.  The other knows 6% of them, spread about, as a real code could afford to print: that is closer to
what a reader would get on its first try.  Neither reader is ever tested on a cell it was told about.

The answer is in bits per cell, for each number of colours the picture tried and each way of spacing them.  It is
how much a well-made reader could get out of this photo, not what any reader does today.  Payload in KB is worked
out the same way as in research/sim: cells x 92% (the rest would be frame and known cells) x bits x 85% (what
error correction keeps) / 8000.  The KB are always for a picture 375 page pixels wide, whatever size of cell was
photographed: with cells two page pixels wide that picture has a quarter as many cells, and the corner marks say
which size it was.

Needs Node (for pattern.js) and:  pip install -r requirements.txt
A photo may be RAW (.dng), which is best, or an ordinary .heic, .jpg or .png.  A photo of 12 million pixels takes
about a minute; one of 48 million about a minute and a half and 2 GB of memory.  If part of the picture is
outside the photo, only the cells well inside it are used, and the answer says how much of the picture that was.
A whole folder may be given (photos/*): anything in it that is not a photo is left alone.

So far this has only read pretend photos (selftest.py).  The readers are simple, so a low answer means "these
readers could not", not "no reader could".
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np
from scipy import ndimage as ndi
from scipy.special import logsumexp, erf

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 2                           # the version of the test picture this reads (pattern.js)
BASE = 375                            # page pixels across: the width the goal is set in
BLOCK = 32                            # cells to the side of the blocks the readers correct brightness in, and of the map of how well each part read
OVERHEAD, CODE = 0.08, 0.85           # the same two assumptions as research/sim/sim375.py
# A browser on a Mac cannot tell that the Mac re-scales everything it draws, which it does at these usual display
# settings (what the screen says it is, at 2 screen pixels to a page pixel).  The same list is in chart.src.html.
MAC_RESCALES = {(1470, 956): 'a 13-inch MacBook Air', (1710, 1107): 'a 15-inch MacBook Air', (1710, 1112): 'a 13-inch MacBook Air', (1440, 900): 'a 13-inch MacBook', (1680, 1050): 'a MacBook'}
FEW = 0.06                            # the share of cells the second reader knows
TAPS = {False: 6, True: 5}            # how far the first rule looks, in thirds of a cell: the reader that knows
                                      # half the cells looks 2 cells each way, the one that knows few looks 1 2/3
RAW_FILES = ('.dng', '.nef', '.cr2', '.cr3', '.arw', '.raf', '.rw2')
PHOTO_FILES = RAW_FILES + ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.tif', '.tiff')
COLOURS = ('red', 'green', 'blue')


# ---------------------------------------------------------------------------------------------------------------
# The answer sheet and the photo

def truth(W, H, about=None):
    """What every cell of a W x H test picture shows, from pattern.js."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'truth.bin')
        subprocess.run(['node', os.path.join(HERE, 'pattern.js'), 'truth', str(W), str(H), out] + ([json.dumps(about)] if about else []), check=True, stdout=subprocess.DEVNULL)
        raw = open(out, 'rb').read()
    cut = raw.index(b'\n')
    head, body, n = json.loads(raw[:cut]), np.frombuffer(raw[cut + 1:], np.uint8), W * H
    head.update(rgb=body[:3 * n].reshape(H, W, 3), kind=body[3 * n:4 * n].reshape(H, W), level=body[4 * n:7 * n].reshape(H, W, 3), scored=body[7 * n:8 * n].reshape(H, W).astype(bool))
    return head


def decode(code):
    """The number a web page writes (0 to 255) to light (0 to 1), by the sRGB rule."""
    c = np.asarray(code, np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def tiff_position(path):
    """Whether a TIFF-like file (a DNG is one) has a place on Earth written in it.  None if it cannot be told."""
    import struct
    try:
        with open(path, 'rb') as f:
            head = f.read(8)
            order = {b'II': '<', b'MM': '>'}.get(head[:2])
            if not order or struct.unpack(order + 'H', head[2:4])[0] != 42:
                return None
            def entries(at):
                f.seek(at)
                return {tag: value for tag, _, _, value in (struct.unpack(order + 'HHI4s', f.read(12)) for _ in range(struct.unpack(order + 'H', f.read(2))[0]))}
            first = entries(struct.unpack(order + 'I', head[4:8])[0])
            if 34853 not in first:
                return False
            gps = entries(struct.unpack(order + 'I', first[34853])[0])
            return 2 in gps or 4 in gps
    except Exception:
        return None


def details(path):
    """What the file says about itself apart from its pixels: the camera, the exposure, the zoom, and whether
    it says where it was taken.  The place itself is never read or kept."""
    ext = os.path.splitext(path)[1].lower()
    facts, im = dict(file=os.path.basename(path), bytes=os.path.getsize(path), says_where_it_was_taken=None), None
    try:
        from PIL import Image
        if ext in ('.heic', '.heif'):
            import pillow_heif
            pillow_heif.register_heif_opener()
        im = Image.open(path)
        if ext not in RAW_FILES:                      # (in a RAW file the first picture is only a small preview)
            facts['size'] = [int(im.size[0]), int(im.size[1])]
        exif = im.getexif()
        more = exif.get_ifd(0x8769)
        for tag, name in ((271, 'make'), (272, 'model'), (305, 'software')):
            if exif.get(tag): facts[name] = str(exif[tag]).strip('\x00 ')
        for tag, name in ((33434, 'exposure_seconds'), (34855, 'iso'), (33437, 'f_number'), (37386, 'focal_length_mm'), (41989, 'focal_length_as_35mm'),
                          (41988, 'digital_zoom'), (42036, 'lens'), (36867, 'taken')):
            if more.get(tag) is not None: facts[name] = str(more[tag]).strip('\x00 ') if name in ('lens', 'taken') else float(more[tag])
        place = exif.get_ifd(0x8825)
        facts['says_where_it_was_taken'] = bool(2 in place or 4 in place)
    except Exception:
        pass
    if facts['says_where_it_was_taken'] is None or ext in RAW_FILES:
        found = tiff_position(path)
        if found is not None:
            facts['says_where_it_was_taken'] = bool(found or facts['says_where_it_was_taken'])
    return facts, im, ext


def load(path):
    """A photo as an array (rows, columns, 3).  From a RAW file the numbers are proportional to light.  From an
    ordinary photo they are the phone's idea of light, with its tone curve still in (see `straighten_tones`)."""
    facts, im, ext = details(path)
    if ext in RAW_FILES:
        import rawpy
        with rawpy.imread(path) as raw:
            mosaic = raw.raw_type == rawpy.RawType.Flat
            img = raw.postprocess(gamma=(1, 1), no_auto_bright=True, adjust_maximum_thr=0.0, output_bps=16, use_camera_wb=False, use_auto_wb=False, user_wb=[1, 1, 1, 1],
                                  output_color=rawpy.ColorSpace.raw, demosaic_algorithm=rawpy.DemosaicAlgorithm.LINEAR, user_flip=0)
            facts.update(kind='raw' if mosaic else 'raw, with colours already filled in by the phone', linear=True, black=[int(v) for v in raw.black_level_per_channel], white=int(raw.white_level))
        img = img.astype(np.float32) / 65535
    else:
        if im is None:
            raise ValueError('it is not a kind of picture this script knows')
        facts.update(kind='processed', linear=False, format=im.format)
        img = decode(np.asarray(im.convert('RGB')))
    facts.update(size=[int(img.shape[1]), int(img.shape[0])])
    return img, facts


# ---------------------------------------------------------------------------------------------------------------
# Finding the picture

LABEL = re.compile(r'^BZ(\d+) (\d+)X(\d+) (TL|TR|BL|BR) D(\d+) S(\d+) (\d+)X(\d+) F(\d+)$')


def find_marks(img):
    """The corner marks a QR reader can find: for each, what it says and where its four corners are in the photo."""
    import zxingcpp
    from PIL import Image
    g = img.sum(-1)
    g = np.clip(g / max(float(np.percentile(g[::4, ::4], 99.5)), 1e-6), 0, 1) ** (1 / 2.2)
    g = Image.fromarray((g * 255).astype(np.uint8))
    base = max(1, int(np.ceil(max(g.size) / 4100)))
    found = {}
    for scale in dict.fromkeys([base, 2 * base, 3 * base, 1, 4 * base, 6 * base, 2, 3]):
        im = g if scale == 1 else g.resize((g.width // scale, g.height // scale), Image.BOX)
        for r in zxingcpp.read_barcodes(im, formats=zxingcpp.BarcodeFormat.QRCode):
            m = LABEL.match(r.text or '')
            if not m or m.group(4) in found:
                continue
            p = r.position
            pts = np.array([[q.x, q.y] for q in (p.top_left, p.top_right, p.bottom_right, p.bottom_left)], float)
            found[m.group(4)] = dict(text=r.text, version=int(m.group(1)), W=int(m.group(2)), H=int(m.group(3)), ratio=int(m.group(5)) / 1000, cell=int(m.group(6)),
                                     screen=[int(m.group(7)), int(m.group(8))], flags=int(m.group(9)), points=(pts + 0.5) * scale - 0.5, scale=scale)
        if len(found) == 4:
            break
    return found


def fit_homography(src, dst):
    """The flat-picture-seen-at-an-angle rule that best takes points src to points dst."""
    def norm(p):
        c, s = p.mean(0), np.sqrt(2) / max(p.std(0).mean(), 1e-9)
        return (p - c) * s, np.array([[s, 0, -s * c[0]], [0, s, -s * c[1]], [0, 0, 1]])
    a, Ta = norm(np.asarray(src, float)); b, Tb = norm(np.asarray(dst, float))
    rows = []
    for (u, v), (x, y) in zip(a, b):
        rows += [[-u, -v, -1, 0, 0, 0, x * u, x * v, x], [0, 0, 0, -u, -v, -1, y * u, y * v, y]]
    h = np.linalg.svd(np.array(rows))[2][-1].reshape(3, 3)
    h = np.linalg.inv(Tb) @ h @ Ta
    return h / h[2, 2]


class Where:
    """Where a place in the picture (u, v in cells) lands in the photo (x, y in camera pixels), for each of the
    camera's three colours: a flat-picture rule plus a small correction that changes smoothly across the picture,
    kept on a grid of nodes `step` cells apart."""
    def __init__(self, h, W, H, step=16):
        self.h, self.W, self.H, self.step = h, W, H, step
        self.nu, self.nv = int(np.ceil(W / step)) + 1, int(np.ceil(H / step)) + 1
        self.shift = np.zeros((3, self.nv, self.nu, 2))

    def flat(self, u, v):
        h = self.h
        w = h[2, 0] * u + h[2, 1] * v + h[2, 2]
        return (h[0, 0] * u + h[0, 1] * v + h[0, 2]) / w, (h[1, 0] * u + h[1, 1] * v + h[1, 2]) / w

    def shift_at(self, u, v, colour):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        at = np.stack([v.reshape(-1) / self.step, u.reshape(-1) / self.step])
        return np.stack([ndi.map_coordinates(self.shift[colour, :, :, k], at, order=1, mode='nearest').reshape(u.shape) for k in range(2)], -1)

    def __call__(self, u, v, colour):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        x, y = self.flat(u, v)
        s = self.shift_at(u, v, colour)
        return x + s[..., 0], y + s[..., 1]

    def nodes(self):
        return np.meshgrid(np.arange(self.nu) * float(self.step), np.arange(self.nv) * float(self.step))

    def scale(self, u, v):
        """Camera pixels to a cell at (u, v), and the 2 x 2 rule that turns a small step in cells into camera pixels."""
        x0, y0 = self(u - 0.5, v, 1); x1, y1 = self(u + 0.5, v, 1); x2, y2 = self(u, v - 0.5, 1); x3, y3 = self(u, v + 0.5, 1)
        J = np.array([[x1 - x0, x3 - x2], [y1 - y0, y3 - y2]], float)
        return float(np.sqrt(abs(J[0, 0] * J[1, 1] - J[0, 1] * J[1, 0]))), J


def sample(plane, x, y):
    x, y = np.asarray(x), np.asarray(y)
    return ndi.map_coordinates(plane, np.stack([y.reshape(-1), x.reshape(-1)]), order=1, mode='nearest').reshape(x.shape)


def slide(plane, where, colour, light, known, reach, step, window, stride=1):
    """Slides the known cells over the photo.  Around every node of the correction grid, tries shifts of up to
    `reach` cells in steps of `step`, and finds the one where the photo best matches what the known cells in a
    `window` of cells should show.  Returns, per node: the best shift (du, dv, in cells), how good the match was,
    whether to believe it, and the place (pu, pv) in the picture that the match speaks for."""
    H, W = light.shape
    cv, cu = np.mgrid[0:H:stride, 0:W:stride] + 0.5
    T, ok = light[::stride, ::stride].astype(np.float64), known[::stride, ::stride].astype(np.float64)
    size = max(3, int(round(window / stride)) | 1)
    box = lambda a: ndi.uniform_filter(a, size, mode='constant')
    n = np.maximum(box(ok), 1e-9)
    mT = box(T * ok) / n
    vT = np.maximum(box(T * T * ok) / n - mT ** 2, 0)
    # The match is decided by the cells that differ from their surroundings, so it speaks for where those are.
    weight = np.maximum(box(ok * T * T) - 2 * mT * box(ok * T) + mT * mT * box(ok), 1e-12)
    pu = (box(cu * ok * T * T) - 2 * mT * box(cu * ok * T) + mT * mT * box(cu * ok)) / weight
    pv = (box(cv * ok * T * T) - 2 * mT * box(cv * ok * T) + mT * mT * box(cv * ok)) / weight
    gu, gv = where.nodes()
    iy = np.clip(np.floor(gv / stride).astype(int), 0, T.shape[0] - 1)
    ix = np.clip(np.floor(gu / stride).astype(int), 0, T.shape[1] - 1)
    offs = np.arange(-reach, reach + 1e-9, step)
    C, match = np.zeros((len(offs), len(offs)) + gu.shape), np.zeros((len(offs), len(offs)) + gu.shape)
    for i, dv in enumerate(offs):
        for j, du in enumerate(offs):
            O = sample(plane, *where(cu + du, cv + dv, colour)).astype(np.float64)
            mO = box(O * ok) / n
            vO = np.maximum(box(O * O * ok) / n - mO ** 2, 0)
            together = box(O * T * ok) / n - mO * mT
            # The place is decided by how the photo and the cells vary together.  Dividing that by how much the
            # photo varies gives a score between -1 and 1 for how good the match is, but its top leans towards the
            # neighbouring colours' lights, so it is not used for the place.
            C[i, j], match[i, j] = together[iy, ix], (together / np.sqrt(vO * vT + 1e-12))[iy, ix]
    flat = C.reshape(-1, *gu.shape)
    best = flat.argmax(0)
    bi, bj = np.unravel_index(best, C.shape[:2])
    peak = np.take_along_axis(match.reshape(-1, *gu.shape), best[None], 0)[0]
    top = np.take_along_axis(flat, best[None], 0)[0]
    rest = np.median(flat, 0)
    spread = 1.4826 * np.median(np.abs(flat - rest), 0) + 1e-12

    def between(below, at, above):                      # the top of the curve through three neighbouring tries
        d = below - 2 * at + above
        return np.where(d < -1e-9, np.clip(0.5 * (below - above) / np.where(d < -1e-9, d, 1), -0.5, 0.5), 0.0)
    inside = (bi > 0) & (bi < len(offs) - 1) & (bj > 0) & (bj < len(offs) - 1)
    bi_, bj_ = np.clip(bi, 1, len(offs) - 2), np.clip(bj, 1, len(offs) - 2)
    yy, xx = np.indices(gu.shape)
    dv = offs[bi_] + step * between(C[bi_ - 1, bj_, yy, xx], C[bi_, bj_, yy, xx], C[bi_ + 1, bj_, yy, xx])
    du = offs[bj_] + step * between(C[bi_, bj_ - 1, yy, xx], C[bi_, bj_, yy, xx], C[bi_, bj_ + 1, yy, xx])
    enough = (box(ok)[iy, ix] * size * size > 40) & (vT[iy, ix] > 1e-4)
    good = enough & inside & (peak > 0.2)
    if reach >= 3:
        # A wide search must also stand out from the wrong answers around it.  (A narrow one is all one peak.)
        good &= (top - rest) / spread > 6
    return du, dv, peak, good, pu[iy, ix], pv[iy, ix]


def terms(u, v, W, H, degree):
    """1, x, y, x*x, x*y ... up to `degree`, for fitting a smooth surface over the picture."""
    x, y = 2 * np.asarray(u, float) / W - 1, 2 * np.asarray(v, float) / H - 1
    return np.stack([x ** i * y ** j for i in range(degree + 1) for j in range(degree + 1 - i)], -1)


def smooth_field(pu, pv, values, good, where, local):
    """Turns the matches at the nodes into a correction for the whole picture: a smooth surface through the
    matches that agree with each other, plus (when there are plenty of known cells) what is left over locally."""
    good = good.copy()
    for _ in range(5):
        n, share = int(good.sum()), float(good.mean())
        if n < 6:
            return None, good
        degree = 5 if n >= 200 and share > 0.8 else 3 if n >= 40 and share > 0.4 else 1
        coef = np.linalg.lstsq(terms(pu[good], pv[good], where.W, where.H, degree), values[good], rcond=None)[0]
        fitted = terms(pu, pv, where.W, where.H, degree) @ coef
        off = np.hypot(values[..., 0] - fitted[..., 0], values[..., 1] - fitted[..., 1])
        limit = max(0.5, 4 * float(np.median(off[good])))
        if not (good & (off > limit)).any():
            break
        good &= off <= limit
    gu, gv = where.nodes()
    out = terms(gu, gv, where.W, where.H, degree) @ coef
    if local:
        w = ndi.gaussian_filter(good.astype(float), 1.0, mode='nearest')
        for k in range(2):
            left = np.where(good, values[..., k] - fitted[..., k], 0.0)
            out[..., k] += np.where(w > 0.3, ndi.gaussian_filter(left, 1.0, mode='nearest') / np.maximum(w, 1e-9), 0.0)
    return out, good


def register(img, where, light, known, sparse, say, who, rough=False):
    """Works out exactly where every cell is in the photo, using only the cells in `known`.  Coarse first (a lens
    bends the picture by a cell or two between the corner marks), then fine, then separately for the camera's red
    and blue, which a screen and a lens put in slightly different places from green."""
    W, H = where.W, where.H
    m = where.scale(W / 2, H / 2)[0]
    width = 2 * int(round((m * 0.6 - 1) / 2)) + 1                # an odd number of pixels, so the average stays centred
    smooth = [ndi.uniform_filter(img[:, :, c], width) if width > 1 else img[:, :, c] for c in range(3)]
    stride = max(1, W // 375)
    big, small = (96, 64) if sparse else (48, 32)
    plan = ([('rough', 1, 12.0, 1.0, 96, True)] if rough else []) + [('coarse', 1, 4.0, 0.5, big, True), ('coarse', 1, 2.0, 0.5, big, True), ('fine', 1, 1.0, 0.25, small, True),
            ('fine', 0, 1.0, 0.25, small, False), ('fine', 2, 1.0, 0.25, small, False),
            ('last', 1, 0.5, 0.125, small, False), ('last', 0, 0.5, 0.125, small, False), ('last', 2, 0.5, 0.125, small, False)]
    # (rough: when the corners were given by hand, or one corner mark was missing, the first guess can be far off.)
    notes = []
    for name, colour, reach, step, window, everyone in plan:
        du, dv, peak, good, pu, pv = slide(smooth[colour], where, colour, light[:, :, colour], known, reach, step, window, stride)
        x0, y0 = where(pu, pv, colour); x1, y1 = where(pu + du, pv + dv, colour)
        move = np.stack([x1 - x0, y1 - y0], -1)                  # a shift in cells, as a move in camera pixels
        kept = good
        for c in (range(3) if everyone else [colour]):
            field, kept = smooth_field(pu, pv, where.shift_at(pu, pv, c) + move, good, where, local=not sparse)
            if field is not None:
                where.shift[c] = field
        size = np.hypot(du, dv)[kept]
        note = dict(step=name, colour=COLOURS[colour], places=int(good.size), matched=int(kept.sum()),
                    typical_move_cells=float(np.median(size)) if kept.any() else None, largest_move_cells=float(size.max()) if kept.any() else None,
                    match=float(np.median(peak[kept])) if kept.any() else None)
        notes.append(note)
        say(f"   {who}: {name:6s} {note['colour']:5s} matched {note['matched']:4d} of {note['places']} places, typical move {note['typical_move_cells'] or 0:.3f} cells, match {note['match'] or 0:.2f}")
    return notes


def straighten(img, where, box):
    """The photo redrawn so that every cell is 3 x 3 samples a third of a cell apart: sample (3i + 1, 3j + 1) is
    the middle of cell (i, j).  Each of the camera's colours is taken from where that colour landed.  Each sample
    is the average of a box x box block of camera pixels, so that no pixel's light is wasted."""
    W, H = where.W, where.H
    planes = [ndi.uniform_filter(img[:, :, c], box) if box > 1 else img[:, :, c] for c in range(3)]
    half = 0.5 if box % 2 == 0 else 0.0                          # a block of an even size sits half a pixel off
    out = np.empty((3 * H, 3 * W, 3), np.float32)
    for r0 in range(0, 3 * H, 384):
        vv, uu = np.mgrid[r0:min(3 * H, r0 + 384), 0:3 * W]
        for c in range(3):
            x, y = where((uu + 0.5) / 3, (vv + 0.5) / 3, c)
            out[r0:r0 + 384, :, c] = sample(planes[c], x + half, y + half)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Reading the cells

def fit(X, t, lam=1e-3):
    """The straight-line rule that best turns samples X into targets t, held back a little so it does not chase
    noise.  The same as fit() in research/sim/sim.py."""
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.c_[(X - mu) / sd, np.ones(len(X))]
    w = np.linalg.solve(Z.T @ Z + lam * len(X) * np.eye(Z.shape[1]), Z.T @ t)
    return lambda Xn: np.c_[(Xn - mu) / sd, np.ones(len(Xn))] @ w


def read_cells(rect, T, light, known, xy, sparse, taps=None):
    """The reader.  rect: the photo straightened (see `straighten`).  known: the cells the reader has been told.
    xy: where each cell's middle is in the photo.  Returns what it makes of every cell, in the units of `light`,
    and notes on what it found.  Nothing here looks at the value of a cell outside `known`."""
    H, W = T['H'], T['W']
    kind, scored = T['kind'], T['scored']
    data = kind != 255
    kd, tr = known & data, known & scored
    rng = np.random.default_rng(5)
    notes = {}
    taps = taps or TAPS[sparse]

    # 1. How bright the photo is across the picture (lenses darken the corners; screens are not even).
    #    Two sorts of cell say: data cells the reader knows, and plain areas (the white frame, the patches), which
    #    reach the very edge.  A cell among others looks different from the same colour in a plain area, because
    #    its neighbours' light spills into it, so each sort gets its own rule for what the camera should see.
    centre = rect[1::3, 1::3]
    code = np.pad(T['rgb'].astype(np.int16), ((1, 1), (1, 1), (0, 0)), constant_values=255)
    plain = ~data & known & np.all([np.all(code[1 + i:H + 1 + i, 1 + j:W + 1 + j] == code[1:-1, 1:-1], -1) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)
    cv, cu = np.mgrid[0:H, 0:W] + 0.5
    ones = lambda sort: np.c_[light[sort], np.ones(sort.sum())]

    def surface(sorts, expect, degree):                      # brightness as a smooth surface: seen = surface x expected
        P = terms(cu, cv, W, H, degree).astype(np.float32)
        some = np.flatnonzero(sorts.ravel())
        if len(some) > 200000:
            some = rng.choice(some, 200000, replace=False)
        out = np.empty((H, W, 3), np.float32)
        for c in range(3):
            coef = np.linalg.lstsq(P.reshape(H * W, -1)[some] * expect[:, :, c].ravel()[some, None], centre[:, :, c].ravel()[some], rcond=None)[0]
            out[:, :, c] = np.clip(P @ coef.astype(np.float32), 0.2, 5)
        return out
    expect = np.zeros((H, W, 3))
    expect[kd] = ones(kd) @ np.linalg.lstsq(ones(kd), centre[kd], rcond=None)[0]
    gain = surface(kd, expect, 2)                            # first from the data cells alone, as a gentle surface
    for _ in range(2):                                       # then with the plain areas, on the same footing
        expect[plain] = ones(plain) @ np.linalg.lstsq(ones(plain), centre[plain] / gain[plain], rcond=None)[0]
        gain = surface(kd | plain, expect, 3 if sparse else 4)
    notes['brightness_across_the_picture'] = dict(least=[float(gain[:, :, c].min()) for c in range(3)], most=[float(gain[:, :, c].max()) for c in range(3)])
    rect = rect / np.repeat(np.repeat(gain, 3, 0), 3, 1)

    # 2. One rule for the whole picture: each cell from the samples around it, in all three colours.
    pad = np.pad(rect, ((taps, taps), (taps, taps), (0, 0)), mode='edge')
    reach = range(-taps, taps + 1)
    gather = lambda ii, jj: np.concatenate([pad[3 * ii + 1 + taps + a, 3 * jj + 1 + taps + b] for a in reach for b in reach], 1).astype(np.float64)
    # It is learnt from every known noise cell that has only noise cells within reach: the borders between
    # tiles of different kinds count, the edges beside the frame, the marks and the plain patches do not.
    among = ndi.minimum_filter(data.astype(np.uint8), size=5, mode='constant', cval=0).astype(bool)
    ti, tj = np.nonzero(known & among)
    if len(ti) > 60000:
        pick = rng.choice(len(ti), 60000, replace=False)
        ti, tj = ti[pick], tj[pick]
    rule = fit(gather(ti, tj), light[ti, tj].astype(np.float64))
    y = np.zeros((H, W, 3), np.float32)
    di, dj = np.nonzero(data)
    for s in range(0, len(di), 30000):
        y[di[s:s + 30000], dj[s:s + 30000]] = rule(gather(di[s:s + 30000], dj[s:s + 30000]))

    # 3. Flicker bands: brightness that changes from one row (or column) of the photo to the next, because the
    #    camera reads its sensor a row at a time while the screen's light pulses.
    notes['flicker_bands'] = {}
    for axis, name in ((1, 'rows'), (0, 'columns')):
        pos = np.clip(np.round(xy[axis]).astype(int), 0, None)
        use = tr & (light.sum(-1) > 0.75)
        bins = int(pos.max()) + 2
        num = ndi.gaussian_filter1d(np.bincount(pos[use], y[use].sum(-1), minlength=bins), 10, mode='constant')
        den = ndi.gaussian_filter1d(np.bincount(pos[use], light[use].sum(-1), minlength=bins), 10, mode='constant')
        seen = den > 1.2
        slow = ndi.gaussian_filter1d(np.where(seen, num, 0), 150, mode='constant') / np.maximum(ndi.gaussian_filter1d(np.where(seen, den, 0), 150, mode='constant'), 1e-9)
        profile = np.where(seen, num / np.maximum(den, 1e-9) / np.maximum(slow, 1e-9), 1.0)      # bands, not slow drifts
        strength = float(np.sqrt(np.mean((profile[seen] - 1) ** 2))) if seen.any() else 0.0
        notes['flicker_bands'][name] = dict(strength=strength, corrected=bool(strength > 0.01))
        if strength > 0.01:
            y = y / profile[pos][:, :, None].astype(np.float32)

    # 4. A small local correction: each cell from the first readings of itself and its eight neighbours.
    side = int(np.clip(np.sqrt(tr.sum() / 1500), 1, 8))
    yp = np.pad(y, ((1, 1), (1, 1), (0, 0)), mode='edge')
    out = y.copy()
    edges_r, edges_c = np.linspace(0, H, side + 1).astype(int), np.linspace(0, W, side + 1).astype(int)
    for a in range(side):
        for b in range(side):
            r0, r1, c0, c1 = edges_r[a], edges_r[a + 1], edges_c[b], edges_c[b + 1]
            k, d = tr[r0:r1, c0:c1], data[r0:r1, c0:c1]
            if k.sum() < 300:
                continue
            block = np.concatenate([yp[r0 + 1 + i:r1 + 1 + i, c0 + 1 + j:c1 + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], -1).astype(np.float64)
            local = fit(block[k], light[r0:r1, c0:c1][k].astype(np.float64))
            out[r0:r1, c0:c1][d] = local(block[d])
    y = out
    notes['local_rules'] = side * side

    # 5. Brightness and black level once more, block by block, sharing with neighbouring blocks.
    tile, frame = BLOCK, T['frame']
    ty, tx = np.clip((np.arange(H) - frame) // tile, 0, None), np.clip((np.arange(W) - frame) // tile, 0, None)
    shape = (int(ty.max()) + 1, int(tx.max()) + 1)
    tiles = ty[:, None] * shape[1] + tx[None, :]
    for c in range(3):
        t, r = light[:, :, c][tr].astype(np.float64), y[:, :, c][tr].astype(np.float64)
        n, st, sr, stt, srt = (ndi.gaussian_filter(np.bincount(tiles[tr], w, minlength=shape[0] * shape[1]).reshape(shape), 1.5 if sparse else 0.6, mode='constant')
                               for w in (np.ones(len(t)), t, r, t * t, r * t))
        den = n * stt - st * st
        fine = (n > 8) & (den > 1e-6 * np.maximum(n, 1e-9) ** 2)
        slope = np.clip(np.where(fine, (n * srt - st * sr) / np.where(fine, den, 1), 1.0), 0.7, 1.4)
        inter = np.where(fine, (sr - slope * st) / np.maximum(n, 1e-9), 0.0)
        y[:, :, c] = (y[:, :, c] - inter.ravel()[tiles]) / slope.ravel()[tiles]
    return y, gain, notes


def level_model(y, s, M, nominal):
    """For each of the M levels, the average reading and how much readings vary, from cells whose level is
    known.  With few known cells each level leans on a smooth curve through all of them."""
    n = np.bincount(s, minlength=M).astype(float)
    mean = np.bincount(s, y, minlength=M) / np.maximum(n, 1)
    var = np.bincount(s, (y - mean[s]) ** 2, minlength=M) / np.maximum(n - 1, 1)
    x = nominal[s]
    curve = np.c_[np.ones(len(x)), x, x * x]
    at = np.c_[np.ones(M), nominal, nominal ** 2]
    mean_guide = at @ np.linalg.lstsq(curve, y, rcond=None)[0]
    left = (y - curve @ np.linalg.lstsq(curve, y, rcond=None)[0]) ** 2
    var_guide = np.maximum(at @ np.linalg.lstsq(curve, left, rcond=None)[0], 0.2 * left.mean())
    mean = (n * mean + 8 * mean_guide) / (n + 8)
    var = (np.maximum(n - 1, 0) * var + 30 * var_guide) / (np.maximum(n - 1, 0) + 30)
    return mean, var + 1e-12


def carried(ll, s, M):
    """Bits carried by each cell: how much the readings narrow down which of M levels was shown.  Also how often
    the likeliest level is wrong, and the bits carried by each binary digit of the level, coarsest first."""
    bits = max(0.0, float((np.log(M) + np.mean(ll[np.arange(len(s)), s] - logsumexp(ll, axis=1))) / np.log(2)))
    wrong = float(np.mean(ll.argmax(1) != s))
    digits, ks = [], np.arange(M)
    for b in range(int(np.log2(M)) - 1, -1, -1):
        agree = (ks[None, :] >> (b + 1)) == (s[:, None] >> (b + 1))
        one = ((ks >> b) & 1)[None, :] == 1
        l1 = logsumexp(np.where(agree & one, ll, -np.inf), axis=1)
        l0 = logsumexp(np.where(agree & ~one, ll, -np.inf), axis=1)
        sign = np.where((s >> b) & 1, 1.0, -1.0)
        digits.append(float(1 - np.mean(np.logaddexp(0, -sign * (l1 - l0))) / np.log(2)))
    return bits, wrong, digits


def kilobytes(bits_per_cell, cells):
    return cells * (1 - OVERHEAD) * bits_per_cell * CODE / 8000


def shapes(across):
    """The three sizes of picture the answer is given for, in page pixels, each 375 wide: square, 4:3 and as
    tall as a small phone screen.  `across` is how many of the photographed cells fit across 375 page pixels:
    375 at one cell to a page pixel, 750 at one to a real pixel of a 2x screen, 187.5 at two page pixels to a
    cell.  Returns each size's name and how many such cells it holds."""
    return [(f'{BASE}x{h}', across * across * h / BASE) for h in (BASE, 500, 667)]


def score(y, T, light, known, test):
    """How much the test cells carried, for each kind of cell in the picture."""
    kind, scored, out = T['kind'], T['scored'], []
    for k, K in enumerate(T['kinds']):
        M, nominal = K['M'], decode(K['code']).astype(np.float64)
        tr, te = known & scored & (kind == k), test & (kind == k)
        per, wrong, digits, off = [], [], [], []
        for c in range(3):
            r, s = y[:, :, c].astype(np.float64), T['level'][:, :, c].astype(int)
            if tr.sum() < 4 * M or te.sum() < 50:
                per.append(0.0); wrong.append(1.0); digits.append([0.0] * int(np.log2(M))); off.append(None)
                continue
            mean, var = level_model(r[tr], s[tr], M, nominal)
            ll = -(r[te][:, None] - mean[None, :]) ** 2 / (2 * var[None, :]) - 0.5 * np.log(var[None, :])
            b, w, d = carried(ll, s[te], M)
            per.append(b); wrong.append(w); digits.append(d); off.append(float(np.std(r[te] - light[:, :, c][te])))
        bits = float(sum(per))
        out.append(dict(bits_per_cell=bits, of_possible=3 * float(np.log2(M)), by_colour=per, wrong_levels=wrong, reading_error=off,
                        by_digit_coarse_to_fine=np.mean(digits, 0).tolist(), cells_tested=int(te.sum()), cells_known=int(tr.sum()),
                        kilobytes={name: kilobytes(bits, cells) for name, cells in shapes(T['across'])}))
    return out


# ---------------------------------------------------------------------------------------------------------------
# What the photo is like

def blur_between(d, h):
    """The blur (sigma, in cells) that best explains how a cell's light spreads (h at offsets d), under two
    opposite guesses about the screen: that a cell is lit across its whole width, or only at a point in its
    middle.  A real screen is in between, so the real blur is between the two answers."""
    def best(shape):
        found = (np.inf, 0.0)
        for s in np.arange(0.03, 3.0, 0.01):
            A = np.c_[shape(s), np.ones_like(d)]
            err = float(((A @ np.linalg.lstsq(A, h, rcond=None)[0] - h) ** 2).sum())
            if err < found[0]:
                found = (err, float(s))
        return found[1]
    whole = best(lambda s: 0.5 * (erf((d + 0.5) / (s * np.sqrt(2))) - erf((d - 0.5) / (s * np.sqrt(2)))))
    point = best(lambda s: np.exp(-d * d / (2 * s * s)))
    return whole, point


def straighten_tones(img, where, T):
    """An ordinary photo has been through the phone's tone curve, so twice the light is not twice the number.
    The sixteen grey patches along the bottom of the picture show the curve; this undoes it."""
    greys = sorted((p for p in T['patches'] if p['name'].startswith('grey ')), key=lambda p: p['light'][0])
    m = 2 * T['u']
    seen = []
    for p in greys:
        v, u = np.mgrid[3 * (p['y'] + m):3 * (p['y'] + p['h'] - m), 3 * (p['x'] + m):3 * (p['x'] + p['w'] - m)]
        seen.append([float(sample(img[:, :, c], *where((u + 0.5) / 3, (v + 0.5) / 3, c)).mean()) for c in range(3)])
    seen, shown = np.array(seen), np.array([p['light'][0] for p in greys])
    out = np.empty_like(img)
    for c in range(3):
        x = np.maximum.accumulate(seen[:, c]) + np.arange(len(shown)) * 1e-7        # must only ever go up
        low, high = (shown[1] - shown[0]) / (x[1] - x[0]), (shown[-1] - shown[-2]) / (x[-1] - x[-2])
        v = img[:, :, c]
        # (Beyond the darkest and the brightest grey the curve carries straight on, but never steeply: a phone
        # that crushes the darkest greys together would otherwise send anything darker far below black.)
        out[:, :, c] = np.where(v < x[0], shown[0] + (v - x[0]) * min(low, 4.0), np.where(v > x[-1], shown[-1] + (v - x[-1]) * min(high, 4.0), np.interp(v, x, shown)))
    return out, dict(grey_shown=shown.tolist(), grey_seen=seen.tolist())


def describe(img, facts, where, rect, gain, T, light, seen, tone_curve=None):
    """Everything about the photo that is not the answer: size, sharpness, colour, brightness."""
    W, H, u = T['W'], T['H'], T['u']
    out = {}
    m, J = where.scale(W / 2, H / 2)
    ms = [m] + [where.scale(a, b)[0] for a, b in ((8, 8), (W - 8, 8), (8, H - 8), (W - 8, H - 8))]
    cx, cy = where(np.array([0.0, W, W, 0.0]), np.array([0.0, 0.0, H, H]), 1)
    gu, gv = where.nodes()
    inside = (gu <= W) & (gv <= H)
    geometry = dict(camera_pixels_to_a_cell=dict(middle=ms[0], corners=ms[1:], least=min(ms), most=max(ms)),
                    corners_in_photo=[[float(a), float(b)] for a, b in zip(cx, cy)],
                    share_of_photo=dict(width=float((cx.max() - cx.min()) / img.shape[1]), height=float((cy.max() - cy.min()) / img.shape[0])),
                    cut_off=bool(cx.min() < 0 or cy.min() < 0 or cx.max() > img.shape[1] - 1 or cy.max() > img.shape[0] - 1),
                    lens_bend_camera_pixels=float(np.hypot(where.shift[1, :, :, 0], where.shift[1, :, :, 1])[inside].max()))
    for c in (0, 2):
        d = (where.shift[c] - where.shift[1])[inside]
        mean = d.mean(0)
        du, dv = np.linalg.solve(J, mean)
        geometry[COLOURS[c] + '_against_green'] = dict(offset_cells=[float(du), float(dv)], fringe_camera_pixels=float(np.hypot(*(d - mean).T).max()))
    out['geometry'] = geometry

    # The plain patches along the bottom.
    flat = rect / np.repeat(np.repeat(gain, 3, 0), 3, 1)
    patches = {}
    for p in T['patches']:
        g = 2 * u
        area = flat[3 * (p['y'] + g):3 * (p['y'] + p['h'] - g), 3 * (p['x'] + g):3 * (p['x'] + p['w'] - g)]
        mids = area[1::3, 1::3]
        if p.get('lines'):
            dy, dx = np.mgrid[g:p['h'] - g, g:p['w'] - g]
            on = {'columns': dx % 2, 'rows': dy % 2, 'checks': (dx + dy) % 2, 'blocks': ((dx >> 1) + (dy >> 1)) % 2}[p['lines']].astype(bool)
            patches[p['name']] = dict(bright=mids[on].mean(0).tolist(), dark=mids[~on].mean(0).tolist())
        else:
            patches[p['name']] = dict(shown=p['light'], seen=area.reshape(-1, 3).mean(0).tolist(), middles=mids.reshape(-1, 3).mean(0).tolist(), uneven=mids.reshape(-1, 3).std(0).tolist())
    white, black = np.array(patches['white']['seen']), np.array(patches['black']['seen'])
    span = np.maximum(white - black, 1e-9)
    full = np.maximum(np.array(patches['white']['middles']) - np.array(patches['black']['middles']), 1e-9)
    out['finest_stripes_kept'] = dict(note='how much of the difference between black and white is left in stripes and checks one cell wide (blocks: two cells wide), read at the middle of each cell',
                                      **{name: ((np.array(patches[name]['bright']) - np.array(patches[name]['dark'])) / full).tolist() for name in ('columns', 'rows', 'checks', 'blocks')})
    primaries = np.array([np.array(patches[name]['seen']) - black for name in COLOURS])          # rows: screen colour; columns: camera colour
    out['colour'] = dict(note='of what each camera colour sees, the share that comes from the screen\'s red, green and blue',
                         camera_sees={COLOURS[c]: (primaries[:, c] / max(primaries[:, c].sum(), 1e-9)).tolist() for c in range(3)},
                         white=white.tolist(), black=black.tolist())
    # Tones: for an ordinary photo, as the phone saved it (before `straighten_tones` undid its curve).
    greys = np.array(tone_curve['grey_seen']) if tone_curve else np.array([patches[f'grey {i}']['seen'] for i in range(16)])
    shown = np.arange(16) / 15
    rel = (greys - greys[0]) / np.maximum(greys[15] - greys[0], 1e-9)
    ok = (shown > 0.15)
    out['tones'] = dict(note='1.0 means twice the light on the page gave twice the number in the photo' + (', as the phone saved it; its curve was undone before reading' if tone_curve else ''),
                        power=[float(np.polyfit(np.log(shown[ok]), np.log(np.maximum(rel[ok, c], 1e-6)), 1)[0]) for c in range(3)],
                        largest_departure=[float(np.abs(rel[:, c] - shown).max()) for c in range(3)], grey_seen=rel.tolist())
    xa, xb, ya, yb = int(max(0, cx.min())), int(min(img.shape[1], cx.max())), int(max(0, cy.min())), int(min(img.shape[0], cy.max()))
    top = 0.985 if facts['linear'] else 0.99
    first = facts.get('unstraightened', img)
    area = first[ya:yb:2, xa:xb:2]
    spot = T['patches'][[p['name'] for p in T['patches']].index('white')]
    wx, wy = where(spot['x'] + spot['w'] / 2, spot['y'] + spot['h'] / 2, 1)
    r = max(2, int(m))
    raw_white = first[int(wy) - r:int(wy) + r + 1, int(wx) - r:int(wx) + r + 1].reshape(-1, 3).mean(0)
    out['exposure'] = dict(white_in_photo=raw_white.tolist(), black_as_share_of_white=(greys[0] / np.maximum(greys[15], 1e-9)).tolist(),
                           share_of_picture_blown_out=[float((area[:, :, c] >= top).mean()) for c in range(3)],
                           uneven_white=(np.array(patches['white']['uneven']) / np.maximum(white, 1e-9)).tolist(),
                           uneven_mid_grey=(np.array(patches['grey 8']['uneven']) / np.maximum(white, 1e-9)).tolist())
    out['patches'] = patches

    # How far a cell's light spreads, across and down, for each camera colour.
    scored = T['scored'] & seen
    offs = np.arange(-2.5, 2.5001, 0.25)
    sub = scored & (np.random.default_rng(7).random(scored.shape) < min(1.0, 40000 / max(1, scored.sum())))
    cv, cu = np.mgrid[0:H, 0:W] + 0.5
    sharp, lows, highs = {}, [], []
    for c, name in enumerate(COLOURS):
        t = light[:, :, c][sub] - light[:, :, c][sub].mean()
        prof = []
        for du, dv in [(d, 0) for d in offs] + [(0, d) for d in offs]:
            o = sample(img[:, :, c], *where(cu[sub] + du, cv[sub] + dv, c))
            prof.append(float(np.mean((o - o.mean()) * t) / t.var()))
        across, down = np.array(prof[:len(offs)]), np.array(prof[len(offs):])
        (aw, ap), (dw, dp) = blur_between(offs, across), blur_between(offs, down)
        sharp[name] = dict(across_cells=[aw, ap], down_cells=[dw, dp], across_camera_pixels=[aw * m, ap * m], down_camera_pixels=[dw * m, dp * m],
                           spread_across=across.tolist(), spread_down=down.tolist())
        lows.append(max(aw, dw)); highs.append(min(ap, dp))
    low, high = float(np.median(lows)), float(np.median(highs))
    # In research/sim, `blur` is the lens alone.  A raw photo read here also has the sensor's own pixels and the
    # filling in of colours in it, which between them add about 0.7 to the square of the blur (selftest.py checks).
    lens = [float(np.sqrt(max(0.0, (v * m) ** 2 - 0.7))) for v in (low, high)] if low <= high and facts['kind'] == 'raw' else None
    out['sharpness'] = dict(note='blur (sigma) that explains how a cell spreads into its neighbours. Each pair is [if a cell is lit across its whole width, if it is lit at a point]; the truth is between. '
                                 'It includes the lens, focus, hand shake, the sensor and the filling in of colours. as_in_simulation takes the last two away, to compare with `blur` in research/sim.',
                            blur_camera_pixels=[low * m, high * m] if low <= high else None, blur_cells=[low, high] if low <= high else None, as_in_simulation=lens,
                            offsets_cells=offs.tolist(), **sharp)
    return out


# ---------------------------------------------------------------------------------------------------------------
# One photo, start to finish

def check(path, out_dir=None, say=print, corners=None, size=None, picture=True, page=1.0):
    """One photo, start to finish.  Whatever goes wrong, the photo still gets result files, which say what.
    `corners`, `size` and `page` (page pixels to the side of a cell) are only for a photo whose corner marks
    cannot be read: otherwise the marks say all three."""
    try:
        return read_photo(path, out_dir, say, corners, size, picture, page)
    except Exception as e:
        import traceback
        steps = [f'{os.path.basename(f.filename)} line {f.lineno}, in {f.name}' for f in traceback.extract_tb(e.__traceback__)]
        result = dict(checker=dict(version=VERSION), photo=dict(file=os.path.basename(path)), where_it_broke=steps,
                      failed=f'The script broke on this photo ({type(e).__name__}: {e}). That is a fault in the script, not in the photo: keep the photo.')
        try:
            result['photo'] = details(path)[0]
        except Exception:
            pass
        say('   ' + result['failed'])
        return finish(result, path, out_dir, None, picture)


def read_photo(path, out_dir, say, corners, size, picture, page=1.0):
    result = dict(checker=dict(version=VERSION, overhead=OVERHEAD, code=CODE, few=FEW))
    try:
        img, facts = load(path)
    except Exception as e:
        why = e.args[0].decode(errors='replace') if e.args and isinstance(e.args[0], bytes) else str(e)
        result.update(photo=dict(file=os.path.basename(path)), failed=f'Could not open the photo ({why}). If it is a RAW file this script cannot read, send the ordinary photo instead.')
        say(f"{os.path.basename(path)}: {result['failed']}")
        return finish(result, path, out_dir, None, picture)
    result['photo'] = facts
    say(f"{facts['file']}: {facts['size'][0]} x {facts['size'][1]}, {facts['kind']}")

    # 1. The corner marks.
    marks = find_marks(img)
    if corners is not None:
        W, H = size
        about = dict(ratio=1, cell=1, screen=[0, 0], flags=0)
        result['marks'] = dict(found=sorted(marks), corners_given_by_hand=True)
    else:
        first = next(iter(marks.values()), None)
        if len(marks) < 3:
            result['failed'] = f"Found {len(marks)} of the 4 corner marks ({', '.join(sorted(marks)) or 'none'}). The whole picture must be in the photo, sharp, with nothing over it."
        elif any((m['W'], m['H'], m['version']) != (first['W'], first['H'], first['version']) for m in marks.values()):
            result['failed'] = 'The corner marks disagree about which picture this is.'
        elif first['version'] != VERSION:
            result['failed'] = f"This is version {first['version']} of the test picture, and this script reads version {VERSION}."
        if 'failed' in result:
            say('   ' + result['failed'])
            return finish(result, path, out_dir, None, picture)
        W, H, about = first['W'], first['H'], dict(ratio=first['ratio'], cell=first['cell'], screen=first['screen'], flags=first['flags'])
        result['marks'] = dict(found=sorted(marks), read_at_scale={k: m['scale'] for k, m in marks.items()})
    T = truth(W, H, about)
    # How many of these cells fit across 375 page pixels.  The corner marks say.  With corners given by hand
    # nothing is known about the screen, so it is what the person said (--page), or one cell to a page pixel.
    T['across'] = BASE / page if corners is not None else BASE * about['ratio'] / about['cell']
    if corners is not None:
        pairs = ([(0, 0), (W, 0), (W, H), (0, H)], corners)
    else:
        src, dst = [], []
        for name, m in marks.items():
            mx, my = T['marks'][name]
            src += [(mx, my), (mx + T['mark'], my), (mx + T['mark'], my + T['mark']), (mx, my + T['mark'])]
            dst += list(m['points'])
        pairs = (src, dst)
    result['picture'] = dict(version=T['version'], cells=[W, H], screen_pixels_to_a_page_pixel=about['ratio'], screen_pixels_to_a_cell=about['cell'], screen_says=about['screen'],
                             page_pixels_to_a_cell=BASE / T['across'], cells_across_375_page_pixels=T['across'],
                             wide_colour=bool(about['flags'] & 1), high_dynamic_range=bool(about['flags'] & 2), page_says_exact=bool(about['flags'] & 4))
    h0 = fit_homography(*pairs)
    light = decode(T['rgb'])
    kind, scored = T['kind'], T['scored']
    data = kind != 255
    roll = np.random.default_rng(1).random((H, W))
    m0 = Where(h0, W, H).scale(W / 2, H / 2)[0]
    say(f"   picture {W} x {H} cells, about {m0:.2f} camera pixels to a cell; marks found: {', '.join(sorted(marks)) or 'none'}")
    # A photo may not have the whole picture in it.  Cells outside it, or within four cells of its edge (a reader
    # looks two cells each way, and the lens's bending is not known yet), are left out of everything that follows.
    cv, cu = np.mgrid[0:H, 0:W] + 0.5
    x0, y0 = Where(h0, W, H)(cu, cv, 1)
    seen = (x0 >= 4 * m0) & (x0 <= img.shape[1] - 1 - 4 * m0) & (y0 >= 4 * m0) & (y0 <= img.shape[0] - 1 - 4 * m0)
    result['picture']['share_in_photo'] = float(seen.mean())
    strip = T['strip']
    if not seen[strip['y']:strip['y'] + strip['h'], strip['x']:strip['x'] + strip['w']].all():
        result['failed'] = 'The strip of plain patches along the bottom of the picture is not all in the photo, and the script needs it. Take the photo again with the whole picture in it.'
    elif seen.mean() < 0.5:
        result['failed'] = f'Only {seen.mean():.0%} of the picture is in the photo.'
    if 'failed' in result:
        say('   ' + result['failed'])
        return finish(result, path, out_dir, None, picture)
    test = scored & (roll >= 0.5) & seen
    readers = dict(half=((roll < 0.5) | ~data) & seen, few=((roll < FEW) | ~data) & seen)

    # 2 to 4, once for each reader.
    result['finding_cells'], result['readers'], scores, keep = {}, {}, {}, {}
    for who, known in readers.items():
        where = Where(h0, W, H)
        result['finding_cells'][who] = register(img, where, light, known, who == 'few', say, who, rough=corners is not None or len(marks) < 4)
        last = [n for n in result['finding_cells'][who] if n['step'] == 'last' and n['colour'] == 'green'][0]
        if last['matched'] < 0.2 * last['places']:
            result['failed'] = 'Could not line the picture up with the photo. It may be too blurred, too small in the photo, or partly covered.'
            say('   ' + result['failed'])
            return finish(result, path, out_dir, None, picture)
        if who == 'half' and not facts['linear']:
            facts['unstraightened'] = img
            img, result['tone_curve'] = straighten_tones(img, where, T)
        m = where.scale(W / 2, H / 2)[0]
        rect = straighten(img, where, max(1, int(round(m / 3))))
        y, gain, notes = read_cells(rect, T, light, known, where(cu, cv, 1), who == 'few')
        result['readers'][who] = notes
        scores[who] = score(y, T, light, known, test)
        if who == 'half':
            keep = dict(where=where, rect=rect, gain=gain, y=y)

    # What the photo is like, from the first reader's work.
    result.update(describe(img, facts, keep['where'], keep['rect'], keep['gain'], T, light, seen, result.get('tone_curve')))
    facts.pop('unstraightened', None)
    result['flicker_bands'] = result['readers']['half']['flicker_bands']

    kinds = []
    for k, K in enumerate(T['kinds']):
        entry = dict(name=K['name'], levels=K['M'], colours=K['M'] ** 3, curve=K['curve'], half=scores['half'][k], few=scores['few'][k])
        kinds.append(entry)
        e = entry['half']
        say(f"   {entry['name']:30s} {e['bits_per_cell']:5.2f} of {e['of_possible']:4.1f} bits a cell (knowing few cells: {entry['few']['bits_per_cell']:5.2f})   wrong levels {np.mean(e['wrong_levels']) * 100:4.1f}%   "
            + '  '.join(f"{name} {v:4.0f} KB" for name, v in e['kilobytes'].items()))
    result['carried'] = dict(note=f'half: a reader that has learnt from half the cells. few: a reader that knows {FEW:.0%} of the cells. Both are tested only on cells they were not told.', kinds=kinds)
    need = {name: 100 / kilobytes(1, cells) for name, cells in shapes(T['across'])}
    result['headline'] = {}
    for who in readers:
        best = max(kinds, key=lambda e: e[who]['bits_per_cell'])
        result['headline'][who] = dict(best=best['name'], bits_per_cell=best[who]['bits_per_cell'], kilobytes=best[who]['kilobytes'])
    result['headline']['bits_per_cell_needed_for_100_kb'] = need
    # How well each part of the picture was read: the typical reading error in each block of cells, as a
    # share of the range from black to white.  A photo is never equally good everywhere.
    tile, frame = BLOCK, T['frame']
    ty, tx = np.clip((np.arange(H) - frame) // tile, 0, None), np.clip((np.arange(W) - frame) // tile, 0, None)
    shape = (int(ty.max()) + 1, int(tx.max()) + 1)
    tiles = ty[:, None] * shape[1] + tx[None, :]
    err = np.abs(keep['y'] - light).mean(-1)
    count = np.bincount(tiles[test], minlength=shape[0] * shape[1])
    emap = np.where(count > 30, np.bincount(tiles[test], err[test], minlength=shape[0] * shape[1]) / np.maximum(count, 1), np.nan).reshape(shape)
    result['reading_error_by_block'] = dict(cells_to_a_block=BLOCK, error=[[None if np.isnan(v) else round(float(v), 4) for v in row] for row in emap])
    parts = emap[~np.isnan(emap)]
    if len(parts) >= 8:
        result['evenness'] = dict(typical=float(np.median(parts)), best=float(np.percentile(parts, 5)), worst=float(np.percentile(parts, 95)))
    views = dict(seen=keep['rect'][1::3, 1::3] / keep['gain'], white=np.array(result['colour']['white']), black=np.array(result['colour']['black']), light=light, read=keep['y'], scored=scored & seen)
    return finish(result, path, out_dir, views, picture)


def told(p):
    """What the file says about how it was taken, and a warning if it says where."""
    lines = []
    cam = ', '.join(str(v) for v in (p.get('model'), p.get('lens')) if v)
    shot = ', '.join(v for v in (f"1/{round(1 / p['exposure_seconds'])} s" if p.get('exposure_seconds') else None, f"ISO {p['iso']:.0f}" if p.get('iso') else None,
                                 f"as a {p['focal_length_as_35mm']:.0f} mm lens" if p.get('focal_length_as_35mm') else None,
                                 f"digital zoom {p['digital_zoom']:g}" if p.get('digital_zoom', 1) not in (0, 1) else None, p.get('taken')) if v)
    if cam or shot:
        lines.append('Taken with: ' + ', '.join(v for v in (cam, shot) if v))
    if p.get('says_where_it_was_taken'):
        lines.append('THIS FILE SAYS WHERE IT WAS TAKEN. Take the place out before the file goes anywhere public (see research/photos/README.md).')
    elif p.get('says_where_it_was_taken') is None:
        lines.append('Could not tell whether this file says where it was taken. Look before it goes anywhere public.')
    return lines


def in_words(r):
    """The result as a few plain lines."""
    p = r.get('photo', {})
    lines = [f"{p.get('file', '?')}: " + (f"{p['size'][0]} x {p['size'][1]}, {p['kind']} photo" if 'kind' in p else f"{p['size'][0]} x {p['size'][1]}" if 'size' in p else 'not opened')]
    lines += told(p)
    if 'failed' in r:
        return lines + ['FAILED: ' + r['failed']]
    pic, g, e = r['picture'], r['geometry'], r['exposure']
    c = g['camera_pixels_to_a_cell']
    n, mac = pic['screen_pixels_to_a_cell'], MAC_RESCALES.get(tuple(pic['screen_says'])) if pic['screen_pixels_to_a_page_pixel'] == 2 else None
    how = f"The corners were given by hand, so nothing is known about the screen: the script was told that a cell is {pic['page_pixels_to_a_cell']:g} page pixel{'s' if pic['page_pixels_to_a_cell'] != 1 else ''} wide." if not pic['screen_says'][0] else (
        f"The page drew each cell as {n} x {n} screen pixel{'s' if n > 1 else ''}, on a screen that said it was {pic['screen_says'][0]} x {pic['screen_says'][1]} at {pic['screen_pixels_to_a_page_pixel']:g} screen pixel{'s' if pic['screen_pixels_to_a_page_pixel'] != 1 else ''} to a page pixel."
        + ('' if pic['page_says_exact'] else ' THAT IS NOT A WHOLE NUMBER, SO THE CELLS WERE NOT DRAWN EXACTLY.')
        + (f" If that is {mac} at its usual setting, the Mac re-scaled what the page drew, so the cells were not exact on the glass." if mac else ''))
    big = pic['page_pixels_to_a_cell']
    if big > 1.01:
        how += (f" Each cell was {big:g} x {big:g} page pixels, so a" if pic['screen_says'][0] else ' A') + f" picture 375 page pixels wide has {pic['cells_across_375_page_pixels']:g} of these cells across."
    lines.append(f"Picture: {pic['cells'][0]} x {pic['cells'][1]} cells. {how}")
    lines.append(f"In the photo: {c['middle']:.2f} camera pixels to a cell ({c['least']:.2f} to {c['most']:.2f} across the picture). The picture fills {g['share_of_photo']['width']:.0%} of the photo's width and {g['share_of_photo']['height']:.0%} of its height."
                 + (f" PART OF THE PICTURE IS OUTSIDE THE PHOTO, OR AT ITS VERY EDGE. The answer is from the {pic['share_in_photo']:.0%} of it that is well inside." if pic['share_in_photo'] < 1 else ''))
    s = r['sharpness']
    stripes = f"One-cell stripes keep {np.mean(r['finest_stripes_kept']['columns']):.0%} (across) and {np.mean(r['finest_stripes_kept']['rows']):.0%} (down) of their contrast."
    if s['blur_camera_pixels']:
        lines.append(f"Sharpness: blur of {s['blur_camera_pixels'][0]:.1f} to {s['blur_camera_pixels'][1]:.1f} camera pixels ({s['blur_cells'][0]:.2f} to {s['blur_cells'][1]:.2f} of a cell)"
                     + (f"; in the simulation's terms, blur {s['as_in_simulation'][0]:.1f} to {s['as_in_simulation'][1]:.1f}" if s.get('as_in_simulation') else '') + '. ' + stripes)
    else:
        lines.append('Sharpness: different across and down (see the file). ' + stripes)
    blown = max(e['share_of_picture_blown_out'])
    lines.append(f"Brightness: white is at {max(e['white_in_photo']):.0%} of the most the photo can hold; " + ('nothing is blown out' if blown < 0.001 else f"{blown:.1%} OF THE PICTURE IS BLOWN OUT (take it darker)")
                 + f". Black is {np.mean(e['black_as_share_of_white']):.1%} of white. Tones: power {np.mean(r['tones']['power']):.2f}" + (' as the phone saved it (undone before reading)' if 'tone_curve' in r else '') + '.')
    bands = [f"{name} {b['strength']:.1%}" + (' (corrected)' if b['corrected'] else '') for name, b in r['flicker_bands'].items() if b['strength'] > 0.005]
    lines.append('Flicker bands: ' + (', '.join(bands) if bands else 'none found') + '.')
    names = [name.replace('x', ' x ') for name in r['carried']['kinds'][0]['half']['kilobytes']]
    lines.append(f"Bits a cell carried, for a reader that learnt from half the cells and for one that knew {FEW:.0%} of them, and the KB a picture of such cells would hold at three sizes (first reader):")
    lines.append(f"  {'':30s} {'half':>6s} {'few':>6s} {'most':>6s}   " + ''.join(f"{name:>12s}" for name in names) + ' page pixels')
    for k in r['carried']['kinds']:
        lines.append(f"  {k['name']:30s} {k['half']['bits_per_cell']:6.2f} {k['few']['bits_per_cell']:6.2f} {k['half']['of_possible']:6.1f}   " + ''.join(f"{v:9.0f} KB" for v in k['half']['kilobytes'].values()))
    if 'evenness' in r:
        v = r['evenness']
        lines.append(f"Across the picture: a typical part was read to within {v['typical']:.1%} of the range from black to white, the best parts {v['best']:.1%}, the worst {v['worst']:.1%}. Every kind of cell is spread over the whole picture.")
    h = r['headline']
    lines.append(f"Best: {h['half']['best']}, {h['half']['bits_per_cell']:.2f} bits a cell; knowing few cells, {h['few']['best']}, {h['few']['bits_per_cell']:.2f}. 100 KB needs "
                 + ', '.join(f"{v:.2f} at {name.replace('x', ' x ')}" for name, v in h['bits_per_cell_needed_for_100_kb'].items()) + '.')
    return lines


def finish(result, path, out_dir, views, picture):
    out_dir = out_dir or os.path.dirname(os.path.abspath(path))
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, os.path.basename(path) + '.check')       # IMG_1.dng and IMG_1.heic must not collide
    result['in_words'] = in_words(result)
    json.dump(result, open(base + '.json', 'w'), indent=1)
    open(base + '.txt', 'w').write('\n'.join(result['in_words']) + '\n')
    if views and picture:
        from PIL import Image
        # Left: the photo straightened, one pixel to a cell.  Middle: what was shown.  Right: how far off each
        # reading was (green: right, red: off by a sixteenth of full brightness or more, black: not a scored cell).
        seen = np.clip((views['seen'] - views['black']) / np.maximum(views['white'] - views['black'], 1e-9), 0, 1) ** (1 / 2.2)
        shown = np.clip(views['light'], 0, 1) ** (1 / 2.2)
        off = np.abs(views['read'] - views['light']).mean(-1)
        heat = np.stack([np.clip(off * 16, 0, 1), np.clip(1 - off * 16, 0, 1), np.zeros_like(off)], -1) * views['scored'][:, :, None]
        gap = np.ones((seen.shape[0], 6, 3))
        Image.fromarray((np.concatenate([seen, gap, shown, gap, heat], 1) * 255).astype(np.uint8)).save(base + '.png')
    return result


def main():
    ap = argparse.ArgumentParser(description='Reads photos of the Bitzy test picture and says how much data a picture like it could carry.')
    ap.add_argument('photos', nargs='+')
    ap.add_argument('--out', help='folder for the results (default: beside each photo)')
    ap.add_argument('--corners', help='if the corner marks cannot be read: the picture\'s four corners in the photo, "x,y x,y x,y x,y", in the order top left, top right, bottom right, bottom left of the picture')
    ap.add_argument('--size', default='375x375', help='with --corners: cells across and down, like 375x667')
    ap.add_argument('--page', type=float, default=1.0, help='with --corners: page pixels to the side of a cell (1, 2 or 3; 0.5 for one cell to a real pixel of a 2x screen)')
    ap.add_argument('--no-picture', action='store_true', help='do not save the straightened picture')
    ap.add_argument('--quiet', action='store_true', help='print only the result')
    ap.add_argument('--facts', action='store_true', help='only say what each file says about itself, and whether it says where it was taken. Quick. Fails if any does.')
    a = ap.parse_args()
    # A whole folder may be given (photos/*), with notes and earlier results in it: only photos are looked at.
    other = [p for p in a.photos if not os.path.isfile(p) or os.path.splitext(p)[1].lower() not in PHOTO_FILES]
    a.photos = [p for p in a.photos if p not in other]
    if other:
        print('Not photos, left alone: ' + ', '.join(os.path.basename(os.path.normpath(p)) for p in other) + '\n')
    if not a.photos:
        print('No photos were given.')
        return 1
    if a.facts:
        where = 0
        for photo in a.photos:
            p, _, ext = details(photo)
            if ext in RAW_FILES:
                try:
                    import rawpy
                    with rawpy.imread(photo) as raw:
                        p['size'] = [int(raw.sizes.width), int(raw.sizes.height)]
                except Exception:
                    pass
            print('\n'.join([f"{p['file']}: " + (f"{p['size'][0]} x {p['size'][1]}, " if 'size' in p else '') + f"{p['bytes']:,} bytes"] + ['   ' + line for line in told(p)]))
            where += p['says_where_it_was_taken'] is not False
        print(f"\n{where} of {len(a.photos)} file{'s' if len(a.photos) != 1 else ''} say where they were taken, or might." if where else '\nNone of these files says where it was taken.')
        return 1 if where else 0
    corners = [tuple(float(v) for v in p.split(',')) for p in a.corners.split()] if a.corners else None
    failed = 0
    for photo in a.photos:
        r = check(photo, a.out, say=(lambda *_: None) if a.quiet else print, corners=corners, size=tuple(int(v) for v in a.size.lower().split('x')), picture=not a.no_picture, page=a.page)
        print('\n'.join(r['in_words']) + '\n')
        failed += 'failed' in r
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
