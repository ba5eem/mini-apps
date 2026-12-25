#!/usr/bin/env python3
"""The project's own pretend camera (../../../chart/pretend.py) photographs a shown picture of the sets, and waves.py measures the pretend photo as it does a real one.  SIMULATED.

    python3 pretendcam.py scratch-folder shown.jpg --out result.jsonl [camera ...]

Screen: 2.03 camera pixels to a screen pixel, as in the sets.  The pretend photo is saved as the phone would (HEIC) and then, like the real ones, once more as JPEG 95 with colour at half size.
Cameras: plain   blur 1.0, sharpening 0.6, noise 0.02, HEIC quality 60: the pretend camera most of the still codes were tried with
         colour  the same, and the colour differences smoothed by 2.2 pixels before saving, as ../../zoom/check/camera.py does
"""
import importlib.util, json, os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'chart'))
_s = importlib.util.spec_from_file_location('test', os.path.join(HERE, 'test.py'))
T = importlib.util.module_from_spec(_s); _s.loader.exec_module(T)
V, J = T.V, T.J
CAMERAS = {'plain': (1.0, .6, .02, 60, 0), 'colour': (1.0, .6, .02, 60, 2.2), 'colour3': (1.0, .6, .02, 60, 3.0)}


def photo(folder, path, name, m=2.03, seed=1):
    import pretend, pillow_heif
    from PIL import Image
    pillow_heif.register_heif_opener()
    blur, sharpen, noise, quality, smooth = CAMERAS[name]
    im = J.light(path, True)
    n = [min(int((q - 24) / 2), top) for q, top in zip(im.shape[:2], (820, 1080))]
    cells = np.uint8(np.round(255 * T.encode(im[11:11 + 2 * n[0]:2, 11:11 + 2 * n[1]:2])))              # one number for each screen pixel and colour
    del im
    SH, SW = int(n[0] * m) // 2 * 2 - 24, int(n[1] * m) // 2 * 2 - 24
    out = os.path.join(folder, name + '.heic')
    a = pretend.arguments().parse_args([out, '--m', str(m), '--blur', str(blur), '--sharpen', str(sharpen), '--noise', str(noise), '--quality', str(quality),
                                        '--rotate', '0', '--tilt', '0', '0', '--shift', '0', '0', '--bend', '0', '--sensor', str(SW), str(SH), '--seed', str(seed)])
    pretend.pretend(a, rgb=cells)
    v = np.asarray(Image.open(out).convert('RGB'), np.float32) / 255
    v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)
    if smooth:
        y = v @ V.YW.astype(np.float32)
        v = np.stack([y + ndi.gaussian_filter(v[..., c] - y, smooth) for c in range(3)], -1)
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    lin = np.where(cells <= 10, cells / 255 / 12.92, ((cells / 255 + .055) / 1.055) ** 2.4).astype(np.float32)
    shown = np.stack([ndi.map_coordinates(lin[..., c], [(yy - (SH - 1) / 2) / m + n[0] / 2 - .5, (xx - (SW - 1) / 2) / m + n[1] / 2 - .5], order=1, mode='nearest') for c in range(3)], -1)
    os.remove(out); os.remove(out[:-5] + '.json')
    return T.save(v, 2, 95), T.save(shown, 2, 95)


if __name__ == '__main__':
    a = sys.argv[1:]
    out = a.pop(a.index('--out') + 1) if '--out' in a else None
    a = [q for q in a if q != '--out']
    folder, path, names = a[0], a[1], a[2:] or ['plain', 'colour']
    for name in names:
        p, s = photo(folder, path, name)
        r = V.measure(J.light(p), J.light(s, True), planes=J.planes(p))
        if 'data' not in r:
            print(name, 'too few tiles', r); continue
        q = dict(photo='pretend ' + name + ' ' + os.path.basename(path)[-24:-7], tried=r['tried'], **V.summary(r))
        print(V.line(q), flush=True)
        if out:
            open(out, 'a').write(json.dumps(q) + '\n')
