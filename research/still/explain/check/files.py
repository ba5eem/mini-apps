#!/usr/bin/env python3
"""Files of unusual kinds, and files that hold an invented position, through the first step of ../explain.py (what a file says of itself) and its words.
Nothing is photographed: every picture here is a small grey one.  A few seconds.

    python3 files.py FOLDER              FOLDER is for the files, which can be deleted afterwards
"""
import io, os, struct, sys, traceback
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import explain                                                               # noqa: E402
import pillow_heif                                                           # noqa: E402
pillow_heif.register_heif_opener()
# invented: a spot in the open sea.  Any of these in what the tool says is a leak
LAT, LON = (47.0, 11.0, 22.33), (31.0, 44.0, 55.66)
WORDS = ('47.18', '31.74', '47,', '22.33', '55.66', '44.0', '31, 44', '47.0', '31.0', 'Atlantis')

folder = sys.argv[1]
os.makedirs(folder, exist_ok=True)
grey = Image.fromarray(np.full((300, 400, 3), 128, np.uint8))


def details(gps=True, **more):
    e = Image.Exif()
    e[271], e[272], e[274] = 'Apple', 'iPhone 16 Pro', more.get('turned', 1)
    x = e.get_ifd(0x8769)
    x[33434], x[0x8827], x[37386], x[0xa405], x[0xa434] = more.get('time', 1 / 120), more.get('iso', 80), 2.22, more.get('eq', 13), 'iPhone 16 Pro back triple camera 2.22mm f/2.2'
    if gps:
        g = e.get_ifd(0x8825)
        g[1], g[2], g[3], g[4], g[5], g[6] = 'N', LAT, 'W', LON, b'\0', 12.5
    return e


XMP = b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description xmlns:exif="http://ns.adobe.com/exif/1.0/" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/" exif:GPSLatitude="47,11.37N" exif:GPSLongitude="31,44.93W" photoshop:City="Atlantis"/></rdf:RDF></x:xmpmeta>'
made = {}


def put(name, holds, save):
    p = os.path.join(folder, name)
    save(p)
    made[name] = (p, holds)


put('gps.jpg', True, lambda p: grey.save(p, exif=details()))
put('gps.heic', True, lambda p: grey.save(p, exif=details().tobytes()))
put('gps-in-notes.jpg', True, lambda p: grey.save(p, xmp=XMP))
put('gps-in-notes.heic', True, lambda p: grey.save(p, xmp=XMP))
put('gps.png', True, lambda p: grey.save(p, exif=details()))
put('gps.dng', True, lambda p: open(p, 'wb').write(details().tobytes().removeprefix(b'Exif\0\0')))        # the details alone are a TIFF file, as a .dng is; no picture in it
put('no-gps.jpg', False, lambda p: grey.save(p, exif=details(False)))
put('plain.jpg', False, lambda p: grey.save(p))
put('gps-47.18-31.74.jpg', True, lambda p: grey.save(p, exif=details()))         # a position in the file's own name
put('time-none.jpg', False, lambda p: grey.save(p, exif=details(False, time=0)))
put('time-three-seconds.jpg', False, lambda p: grey.save(p, exif=details(False, time=3.0)))
put('eq-none.jpg', False, lambda p: grey.save(p, exif=details(False, eq=0)))
put('one-colour.jpg', False, lambda p: grey.convert('L').save(p))
put('cmyk.jpg', False, lambda p: grey.convert('CMYK').save(p))
put('see-through.png', False, lambda p: grey.convert('RGBA').save(p))
put('empty.jpg', None, lambda p: open(p, 'wb').close())
put('words.jpg', None, lambda p: open(p, 'w').write('this is not a photo\n' * 50))
put('half.jpg', None, lambda p: (lambda b: open(p, 'wb').write(b[:len(b) // 2]))((lambda f: (grey.save(f, 'JPEG', exif=details()), f.getvalue())[1])(io.BytesIO())))
put('HEIC-named-jpg.jpg', True, lambda p: grey.save(p, format='HEIF', exif=details().tobytes()))
for name, (p, holds) in made.items():
    try:
        f = explain.about_file(p)
        o = dict(photo=os.path.basename(p), file=f, verdict=explain.verdict(dict(found=False)), found=False)
        said = explain.words(o) + repr(o)
        leak = [w for w in WORDS if w in said.replace(name, 'NAME')]
        in_name = [w for w in WORDS if w in name]
        print(f"{name:24s} holds one: {holds!s:5s} said: {f['holds_a_position']!s:5s} {'LEAK ' + str(leak) if leak else 'nothing of it printed'}{', but the file name with it in is printed' if in_name else ''}   {said.splitlines()[1].strip()}")
    except Exception as e:
        print(f'{name:24s} holds one: {holds!s:5s} CRASH in about_file: {type(e).__name__}: {str(e)[:80]}')
    try:
        v, ok = explain.load('near_reader', 'nearer', 'read.py').base.open_photo(p) if len(sys.argv) > 2 else (None, None)
        if v is not None:
            print(' ' * 24, 'opened:', v.shape)
    except Exception as e:
        print(' ' * 24, 'does not open:', type(e).__name__, str(e)[:80].replace(folder, 'FOLDER'))
