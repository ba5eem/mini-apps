#!/usr/bin/env python3
"""Tests place.py, the check that a file does not say where it was taken.

    python3 place-test.py [--exiftool "perl /path/to/exiftool"] [--others folder ...] [--python python3.9]

It makes small files of every kind that could end up in research/photos/, with and without a place, and looks
at what place.py says of each.  The place is made up: 12.3456 north, 65.4321 east, which is open sea.

Three kinds of file, so that place.py is not only tested on files written by the person who wrote it:

  1. made here, byte by byte or with Pillow, pillow-heif and ffmpeg: every case, including the odd ones;
  2. the same pictures with a place written in by exiftool, the program most people use for this, if it is
     given (--exiftool).  exiftool is also asked about every file in 1 and 2, as a second opinion;
  3. other people's files, if folders of them are given (--others): the pictures that imaging libraries
     keep for their own tests, some of them from real cameras and phones.  They are not kept in this
     repository.  For these no right answer is written down, so place.py is held against exiftool: a file
     in which exiftool finds a place and place.py finds nothing is a miss.  Then a wider net: exiftool is
     asked for everything it can name in each file, and any name that sounds like a place, in a file
     place.py passes, has to be one that somebody has looked at and written down here.  The photos with a
     position are also cut short at every byte, and the recipe for taking a position out is tried on them.

It also runs place.py as a person would, on the whole folder, and checks that it fails when it should, passes
when the files with a place are taken away, and never prints the place.  --python runs that part with another
Python, to check that the one a Mac ships with (3.9) is enough.

Needs pillow, pillow-heif, tifffile and ffmpeg to make the files.  place.py itself needs none of them.
Writes results/place/place-test.txt and .json.
"""
import argparse, json, os, re, shlex, shutil, struct, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import place

RESULTS = os.path.join(HERE, 'results', 'place')
NORTH, EAST = 12.3456, 65.4321                       # made up: open sea
RECIPE = ['-gps*=']                                  # how research/photos/README.md says to take a position out with exiftool
SAY = {True: 'says where', False: 'nothing found', None: 'cannot tell'}
# What exiftool calls the things that say where a file was made.
ASKED = ['GPSLatitude', 'GPSLongitude', 'GPSPosition', 'GPSCoordinates', 'GPSDestLatitude', 'GPSDestLongitude', 'GPSAreaInformation',
         'LocationInformation', 'City', 'State', 'Province-State', 'Country', 'Country-PrimaryLocationName', 'Sub-location', 'Location', 'LocationShown', 'LocationCreated']
# A wider net, for the question "is there anything else?": exiftool is asked for everything it can name in a
# file, and any name that sounds as if it could be about a place on Earth is looked at.
# exiftool's names are written LikeThis, so "City" is looked for with its capital: "Opacity" is not a city.
SOUNDS_LIKE_A_PLACE = re.compile(r'GPS\w*(Lat|Long|Position|Coord|Dest|Area)|City|Country|Province|^State$|Locat|Address|Postal|Hometown|Latitude|Longitude|[Gg]eo[Tt]ag|[Gg]eo[Ll]oc')
# Names that sound like one and were found in files place.py passes, with what each is.  A name that is not here
# fails the test, so that somebody looks.
NOT_LOOKED_FOR = {
    'HometownCity': "the city a camera's clock is set to, in the maker's own notes. place.py does not look in those, as it says",
    'TimeZoneCity': "the city a camera's clock is set to, in the maker's own notes. place.py does not look in those, as it says",
    'WorldTimeLocation': "whether a camera's clock is on home or travel time. Not a place",
    'FocusLocation': 'where in the picture the camera focused. Not a place',
}


# ---------------------------------------------------------------------------------------------------------------
# A photo's details (EXIF), written byte by byte in either byte order

def details(order, gps=None, phone='Pretend Phone', extra=()):
    """The block of details a camera puts in a photo.  `gps`: a list of (tag, kind, values) for the GPS list, or
    None for no GPS list at all.  `extra`: more entries for the first list.  An iPhone writes this block in the
    'MM' order."""
    o = '>' if order == 'MM' else '<'
    kinds = {2: 's', 3: 'H', 4: 'I', 5: 'II', 7: 'B'}

    def packed(kind, values):
        if kind == 2:
            return values.encode() + b'\0', len(values) + 1
        if kind == 5:                                    # fractions: a number is written over 10000, a pair as it stands
            return b''.join(struct.pack(o + 'II', *(v if isinstance(v, tuple) else (round(v * 10000), 10000))) for v in values), len(values)
        return b''.join(struct.pack(o + kinds[kind], v) for v in values), len(values)

    def a_list(entries, at):
        """One list of facts, placed at `at`.  Values longer than four bytes go straight after the list."""
        after = at + 2 + 12 * len(entries) + 4
        head, tail = struct.pack(o + 'H', len(entries)), b''
        for tag, kind, values in sorted(entries):
            data, count = packed(kind, values)
            if len(data) <= 4:
                head += struct.pack(o + 'HHI', tag, kind, count) + data.ljust(4, b'\0')
            else:
                head += struct.pack(o + 'HHII', tag, kind, count, after + len(tail))
                tail += data + (b'\0' if len(data) % 2 else b'')
        return head + struct.pack(o + 'I', 0) + tail

    first = [(271, 2, 'Pretend'), (272, 2, phone), (0x8769, 4, [0])] + ([(0x8825, 4, [0])] if gps is not None else []) + list(extra)
    size = len(a_list(first, 8))
    more = [(0x9003, 2, '2026:12:23 10:00:00'), (0x829A, 5, [0.01]), (0x8827, 3, [50])]
    exif_at = 8 + size
    gps_at = exif_at + len(a_list(more, exif_at))
    first = [(t, k, [exif_at] if t == 0x8769 else [gps_at] if t == 0x8825 else v) for t, k, v in first]
    body = a_list(first, 8) + a_list(more, exif_at) + (a_list(gps, gps_at) if gps is not None else b'')
    return order.encode() + struct.pack(o + 'H', 42) + struct.pack(o + 'I', 8) + body


PLACE = [(1, 2, 'N'), (2, 5, [12, 20, 44.16]), (3, 2, 'E'), (4, 5, [65, 25, 55.56])]           # 12.3456 N, 65.4321 E
NUMBERS_ONLY = [(2, 5, [12, 20, 44.16]), (4, 5, [65, 25, 55.56])]
NOTHING = (0, 0)                                                                                  # zero over zero: no number at all
BLANK = [(1, 2, '\0'), (2, 5, [NOTHING] * 3), (3, 2, '\0'), (4, 5, [NOTHING] * 3), (5, 7, [0]), (6, 5, [NOTHING])]    # as a Samsung Galaxy S24 Ultra writes "not known"
ZERO_ZERO = [(1, 2, 'N'), (2, 5, [0, 0, 0]), (3, 2, 'E'), (4, 5, [0, 0, 0])]                      # 0 north, 0 east is a place
ZERO_ZERO_BARE = [(2, 5, [0, 0, 0]), (4, 5, [0, 0, 0])]                                           # so is 0, 0 written as real numbers
NO_PLACE = [(0, 7, [2, 3, 0, 0]), (5, 7, [0]), (6, 5, [15.0]), (7, 5, [2, 0, 0]), (16, 2, 'T'), (17, 5, [271.5]), (29, 2, '2026:12:23')]
AREA = [(28, 7, list(b'ASCII\0\0\0Nowhere'))]
DEST = [(19, 2, 'N'), (20, 5, [12, 20, 44.16]), (21, 2, 'E'), (22, 5, [65, 25, 55.56])]



def old_notes(*entries):
    """The older kind of notes (IPTC): entries of (number, words)."""
    return b''.join(b'\x1c\x02' + bytes([number]) + struct.pack('>H', len(words)) + words for number, words in ((0, b'\0\x02'),) + entries)


def in_a_jpeg(notes):
    """Those notes wrapped as a JPEG keeps them."""
    return b'Photoshop 3.0\0' + b'8BIM\x04\x04' + b'\0\0' + struct.pack('>I', len(notes)) + notes + (b'\0' if len(notes) % 2 else b'')


CITY = old_notes((120, b'the test picture'), (90, b'Nowhere'), (101, b'Noland'))
NO_CITY = old_notes((120, b'the test picture'), (5, b'a title'))
EMPTY_CITY = old_notes((120, b'the test picture'), (90, b''))

XMP = ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
       '<rdf:Description rdf:about="" xmlns:exif="http://ns.adobe.com/exif/1.0/" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/" %s/></rdf:RDF></x:xmpmeta><?xpacket end="w"?>')
XMP_PLACE = XMP % 'exif:GPSLatitude="12,20.736N" exif:GPSLongitude="65,25.926E"'
XMP_CITY = XMP % 'photoshop:City="Nowhere"'
XMP_NONE = XMP % 'exif:PixelXDimension="64"'


def gps_list(o, at):
    """A GPS list with the made-up place, written to sit `at` bytes into some details."""
    after = at + 2 + 12 * 4 + 4
    numbers = lambda *values: b''.join(struct.pack(o + 'II', round(v * 10000), 10000) for v in values)
    return (struct.pack(o + 'H', 4) + struct.pack(o + 'HHI', 1, 2, 2) + b'N\0\0\0' + struct.pack(o + 'HHII', 2, 5, 3, after)
            + struct.pack(o + 'HHI', 3, 2, 2) + b'E\0\0\0' + struct.pack(o + 'HHII', 4, 5, 3, after + 24) + struct.pack(o + 'I', 0)
            + numbers(12, 20, 44.16) + numbers(65, 25, 55.56))


def chain(n):
    """A TIFF file of n lists of details, one after another, with a position hanging off the last."""
    out, at = b'MM\0*' + struct.pack('>I', 8), 8
    for _ in range(n - 1):
        out += struct.pack('>H', 1) + struct.pack('>HHII', 256, 4, 1, 64) + struct.pack('>I', at + 18)
        at += 18
    gps_at = at + 2 + 12 * 2 + 4
    return out + struct.pack('>H', 2) + struct.pack('>HHII', 256, 4, 1, 64) + struct.pack('>HHII', 0x8825, 4, 1, gps_at) + struct.pack('>I', 0) + gps_list('>', gps_at)


def box(name, *parts):
    """One box of a HEIC, MOV or MP4 file."""
    body = b''.join(parts)
    return struct.pack('>I', 8 + len(body)) + name + body


def with_block(jpeg, marker, block):
    """A JPEG with one more block of details put in straight after its first two bytes."""
    return jpeg[:2] + b'\xff' + bytes([marker]) + struct.pack('>H', len(block) + 2) + block + jpeg[2:]


def make(folder, say):
    """Makes the files of kind 1 and returns [(name, what place.py should say, note)]."""
    import numpy as np
    from PIL import Image, PngImagePlugin
    import pillow_heif
    import tifffile
    pillow_heif.register_heif_opener()
    im = Image.fromarray((np.random.default_rng(2).random((48, 64, 3)) * 255).astype(np.uint8))
    out = []

    def keep(name, data, should, note='', exiftool=...):
        """`exiftool`: what exiftool is known to say of this file, where that is not what place.py should say."""
        if data is not None:
            os.makedirs(os.path.dirname(os.path.join(folder, name)), exist_ok=True)
            with open(os.path.join(folder, name), 'wb') as f:
                f.write(data)
        out.append((name, should, note) + (() if exiftool is ... else (exiftool,)))

    def saved(ext, **how):
        path = os.path.join(folder, 'tmp' + ext)
        im.save(path, **how)
        with open(path, 'rb') as f:
            data = f.read()
        os.remove(path)
        return data

    plain = saved('.jpg', quality=90)
    for order in ('MM', 'II'):
        keep(f'photo-place-{order}.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details(order, PLACE)), True, 'latitude and longitude in its details')
        keep(f'photo-no-gps-list-{order}.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details(order)), False, 'as a phone writes with Location Services off')
    keep('photo-gps-list-without-a-place.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', NO_PLACE)), False, 'height, time and compass heading only')
    keep('photo-empty-gps-list.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', [])), False, 'a GPS list with nothing in it, as some phones write with Location Services off')
    keep('photo-old-notes-city.jpg', with_block(plain, 0xED, in_a_jpeg(CITY)), True, 'a city and a country in the older kind of notes (IPTC)')
    keep('photo-old-notes-no-place.jpg', with_block(plain, 0xED, in_a_jpeg(NO_CITY)), False, 'a title and a caption in the older kind of notes')
    keep('photo-old-notes-empty-city.jpg', with_block(plain, 0xED, in_a_jpeg(EMPTY_CITY)), False, 'a city left blank in the older kind of notes')
    keep('photo-blank-gps-list.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', BLANK)), False, 'a position left blank: no letters, zero over zero, as some phones write')
    keep('photo-zero-zero.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', ZERO_ZERO)), True, '0 north, 0 east with its letters, which is a place')
    keep('photo-zero-zero-no-letters.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', ZERO_ZERO_BARE)), True, '0 and 0 as real numbers, without letters')
    junk = bytearray(details('MM', PLACE))
    at = junk.index(struct.pack('>HHI', 0x8825, 4, 1)) + 8
    junk[at:at + 4] = struct.pack('>I', len(junk) + 600)                                           # the GPS list is promised where the picture is
    keep('photo-gps-list-is-not-one.jpg', with_block(plain, 0xE1, b'Exif\0\0' + bytes(junk)), None, 'the GPS list is promised at a spot that holds something else')
    whole = with_block(plain, 0xE1, b'Exif\0\0' + details('MM', NUMBERS_ONLY))
    cut = whole.index(b'MM\0*') + len(details('MM', NUMBERS_ONLY))
    keep('photo-gps-list-cut-off.jpg', whole[:cut - 48 - 20], None, 'the file ends inside its GPS list')                      # the list is 30 bytes, its numbers 48
    keep('photo-position-cut-off.jpg', whole[:cut - 38], None, 'the file ends inside the numbers of its position')
    preview = bytearray(details('MM'))
    preview[8 + 2 + 12 * 3:8 + 2 + 12 * 3 + 4] = struct.pack('>I', 0x00FFFFF0)                      # the list after the first: far beyond the end
    keep('photo-preview-list-off-the-end.jpg', with_block(plain, 0xE1, b'Exif\0\0' + bytes(preview)), False, 'a preview list that runs off the end, no GPS list, as some phones write')
    keep('photo-area-name.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', AREA)), True, 'a named area, no numbers')
    keep('photo-destination.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', DEST)), True, 'a destination')
    keep('photo-no-details.jpg', plain, False)
    keep('photo-notes-place.jpg', with_block(plain, 0xE1, b'http://ns.adobe.com/xap/1.0/\0' + XMP_PLACE.encode()), True, 'a position in its notes (XMP) only')
    keep('photo-notes-place-utf16.jpg', with_block(plain, 0xE1, b'http://ns.adobe.com/xap/1.0/\0' + XMP_PLACE.encode('utf-16-le')), True, 'the same, in two-byte letters')
    keep('photo-notes-city.jpg', with_block(plain, 0xE1, b'http://ns.adobe.com/xap/1.0/\0' + XMP_CITY.encode()), True, 'a city name in its notes (XMP)')
    keep('photo-notes-no-place.jpg', with_block(plain, 0xE1, b'http://ns.adobe.com/xap/1.0/\0' + XMP_NONE.encode()), False, 'notes (XMP) without a place')
    keep('photo-place-cut-short.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', PLACE))[:400], True, 'a file cut off after its details')
    keep('photo-notes-place-utf32.jpg', with_block(plain, 0xE1, b'http://ns.adobe.com/xap/1.0/\0' + XMP_PLACE.encode('utf-32-le')), True, 'the same, in four-byte letters')
    stray = b'see MM\0*' + struct.pack('>IH', 8, 3) + b'A' * 36 + b' and II*\0' + struct.pack('<I', 0x7FFFFFF0) + b' and \0\0\0\0MM\0*' + struct.pack('>I', 0x7FFFFFF0)
    keep('photo-stray-marks.jpg', with_block(plain, 0xFE, stray), False, 'letters in a comment that look like the start of some details and are not')
    keep('.out-of-sight/photo-place.jpg', with_block(plain, 0xE1, b'Exif\0\0' + details('MM', PLACE)), True, 'a photo with a place, in a folder whose name starts with a dot')
    keep('photo-pillow-place.jpg', saved('.jpg', exif=pillow_exif(True)), True, 'details written by Pillow')
    keep('photo-pillow-no-place.jpg', saved('.jpg', exif=pillow_exif(False)), False, 'details written by Pillow')

    for order in ('MM', 'II'):
        keep(f'photo-place-{order}.heic', saved('.heic', exif=b'Exif\0\0' + details(order, PLACE)), True, 'latitude and longitude in its details')
    keep('photo-no-gps-list.heic', saved('.heic', exif=b'Exif\0\0' + details('MM')), False, 'as a phone writes with Location Services off')
    keep('photo-no-details.heic', saved('.heic'), False)
    keep('photo-notes-place.heic', saved('.heic', xmp=XMP_PLACE.encode()), True, 'a position in its notes (XMP) only')
    keep('photo-empty-gps-list.heic', saved('.heic', exif=b'Exif\0\0' + details('MM', [])), False, 'a GPS list with nothing in it')
    keep('photo-blank-gps-list.heic', saved('.heic', exif=b'Exif\0\0' + details('MM', BLANK)), False, 'a position left blank')
    both = os.path.join(folder, 'photo-two-sets-of-details.heic')
    heif = pillow_heif.from_pillow(im)
    heif.add_from_pillow(im)
    heif[0].info['exif'], heif[1].info['exif'] = b'Exif\0\0' + details('MM'), b'Exif\0\0' + details('MM', PLACE)
    heif.save(both)
    keep('photo-two-sets-of-details.heic', None, True, 'two pictures in one file, a position only in the second one\'s details')
    keep('photo-gps-list-without-a-place.heic', saved('.heic', exif=b'Exif\0\0' + details('MM', NO_PLACE)), False, 'height, time and compass heading only')
    brand = box(b'ftyp', b'heic', b'\0\0\0\0', b'mif1heic')
    short = details('MM', NUMBERS_ONLY)[:-48 - 20]                                                # stops inside its GPS list
    keep('photo-bare-details-cut-off.heic', brand + struct.pack('>I', 8 + 4 + len(short) + 68) + b'mdat' + b'\0\0\0\0' + short, None,
         'made like a HEIC: details without the letters "Exif" before them, and the file ends inside the GPS list')
    keep('photo-bare-details-no-list.heic', brand + box(b'mdat', b'\0\0\0\0', b'MM\0*' + struct.pack('>I', 0x00FFFFF0)), None, 'made like a HEIC: details that say their first list is beyond the end')
    keep('photo-details-out-of-place.heic', brand + struct.pack('>I', 8 + 4 + len(short) + 68) + b'mdat' + b'abcd' + short, None, 'made like a HEIC: details where none are expected, and the file ends inside the GPS list')
    keep('photo-another-maker.cr3', box(b'ftyp', b'crx ', b'\0\0\0\1', b'crx isom') + box(b'moov', box(b'CMT4', b'MM\0*' + struct.pack('>I', 8) + gps_list('>', 8))), None,
         'made like a Canon RAW file, which keeps its GPS list where place.py does not look: a kind it must not pass')

    for order in ('MM', 'II'):
        keep(f'raw-place-{order}.dng', details(order, PLACE), True, 'the start of a RAW file, with a place')
        keep(f'raw-no-place-{order}.dng', details(order), False, 'the start of a RAW file, without')
    padded = CITY + b'\0' * (-len(CITY) % 4)
    back_to_front = b''.join(padded[i:i + 4][::-1] for i in range(0, len(padded), 4))
    for order in ('MM', 'II'):
        o = '>' if order == 'MM' else '<'
        keep(f'raw-old-notes-city-{order}.dng', details(order, extra=[(33723, 7, list(CITY))]), True, 'a city in the older kind of notes, in a RAW file')
        keep(f'raw-old-notes-city-back-to-front-{order}.dng', details(order, extra=[(33723, 4, list(struct.unpack(o + '%dI' % (len(padded) // 4), back_to_front)))]), True, 'the same, written four bytes at a time back to front, as some programs do')
    keep('raw-old-notes-no-place.dng', details('MM', extra=[(33723, 7, list(NO_CITY))]), False, 'a title in the older kind of notes, in a RAW file')
    path = os.path.join(folder, 'raw-tifffile.dng')
    tifffile.imwrite(path, (np.random.default_rng(3).random((48, 64)) * 4095).astype(np.uint16), photometric='minisblack', metadata=None)
    keep('raw-tifffile.dng', None, False, 'a whole TIFF file written by tifffile')
    keep('raw-broken.dng', b'II*\0' + struct.pack('<I', 99999), None, 'says its details are beyond its own end')
    keep('raw-70-lists.tif', chain(70), True, 'seventy lists of details, a position hanging off the last')
    keep('raw-1500-lists.tif', chain(1500), None, 'fifteen hundred lists: more than place.py follows, so it must not pass')
    keep('raw-words-only.dng', b'this is not a photo\n', None, 'named as a photo, holds only words')
    keep('named-as-a-photo.heic', os.urandom(4096), None, 'named as a photo, holds noise')

    keep('picture-no-details.png', saved('.png'), False, 'as check.py writes its pictures')
    keep('picture-place.png', saved('.png', exif=pillow_exif(True)), True, 'details inside a PNG')
    packed = PngImagePlugin.PngInfo()
    packed.add_itxt('XML:com.adobe.xmp', XMP_PLACE, zip=True)
    keep('picture-notes-place-packed.png', saved('.png', pnginfo=packed), True, 'a position in notes (XMP) that are squeezed')
    hexed = PngImagePlugin.PngInfo()
    block = b'Exif\0\0' + details('MM', PLACE)
    hexed.add_text('Raw profile type exif', '\nexif\n%8d\n%s\n' % (len(block), block.hex()), zip=True)
    keep('picture-place-as-letters.png', saved('.png', pnginfo=hexed), True, 'details written out as letters and squeezed, as ImageMagick does')
    bare = saved('.png')
    short = details('MM', NUMBERS_ONLY)[:-48 - 20]
    keep('picture-details-cut-off.png', bare[:33] + struct.pack('>I', len(short) + 68) + b'eXIf' + short, None, 'a PNG that ends inside the GPS list of its details')
    clean = PngImagePlugin.PngInfo()
    clean.add_text('Comment', 'the test picture, straightened', zip=True)
    keep('picture-comment.png', saved('.png', pnginfo=clean), False, 'a squeezed comment without a place')

    video = os.path.join(folder, 'tmp.mov')
    have = shutil.which('ffmpeg')
    listed = box(b'meta', b'\0\0\0\0', box(b'hdlr', b'\0' * 8, b'mdirappl', b'\0' * 9), box(b'ilst', box(b'\xa9xyz', box(b'data', struct.pack('>II', 1, 0), b'+%07.4f+%08.4f/' % (NORTH, EAST)))))
    keep('video-place-in-a-list.mp4', box(b'ftyp', b'isom', b'\0\0\2\0', b'isomiso2mp41') + box(b'moov', box(b'mvhd', b'\0' * 100), box(b'udta', listed)) + box(b'mdat', b'\0' * 64), True,
         'a place where music players keep their notes, which some programs use for videos')
    for name, flags, should, note in (('video-no-place.mov', [], None, 'a short video without a place: place.py passes no video'),
                                      ('video-place.mov', ['-metadata', f'location=+{NORTH:07.4f}+{EAST:08.4f}/'], True, 'a place as most cameras write it in a video'),
                                      ('video-place-apple-key.mov', ['-movflags', 'use_metadata_tags', '-metadata', f'com.apple.quicktime.location.ISO6709=+{NORTH:07.4f}+{EAST:08.4f}/'], True, 'a place as an iPhone writes it in the video half of a Live Photo')):
        if not have:
            say(f'   (no ffmpeg: {name} was not made)')
            continue
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=gray:s=64x48:d=0.2', '-c:v', 'mpeg4'] + flags + [video], check=True)
        with open(video, 'rb') as f:
            keep(name, f.read(), should, note)
        os.remove(video)

    keep('notes.md', b'# 23 December 2026, a laptop\n\n- Screen: a 13-inch laptop\n- Rows photographed: 1 and 2\n', False, 'notes in words')
    keep('IMG_0001.HEIC.check.json', json.dumps(dict(photo=dict(file='IMG_0001.HEIC', says_where_it_was_taken=False))).encode(), False, 'a result file')
    keep('IMG_0001.AAE', b'<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>adjustmentFormatVersion</key><integer>1</integer></dict></plist>\n', False, 'the edits file a phone sends beside a photo')
    keep('IMG_0001.xmp', XMP_PLACE.encode(), True, 'notes with a position, in a file of their own')
    keep('empty.txt', b'', False, 'an empty file')
    keep('noise.bin', os.urandom(4096), None, 'a kind of file place.py does not know')
    with open(os.path.join(folder, '.DS_Store'), 'wb') as f:                 # the Finder leaves these; git ignores them, and so does place.py
        f.write(b'\0\0\0\1Bud1' + os.urandom(64))
    os.makedirs(os.path.join(folder, '.git'))                                # git's own folder is never committed
    with open(os.path.join(folder, '.git', 'packed-thing'), 'wb') as f:
        f.write(os.urandom(64))
    return out


def pillow_exif(with_place):
    from PIL import Image
    e = Image.Exif()
    e[272] = 'Pretend Phone'
    if with_place:
        g = e.get_ifd(0x8825)
        g[1], g[2], g[3], g[4] = 'N', (12.0, 20.0, 44.16), 'E', (65.0, 25.0, 55.56)
    return e


# ---------------------------------------------------------------------------------------------------------------
# exiftool: a second writer and a second opinion

class Exiftool:
    def __init__(self, command):
        self.command = shlex.split(command)
        self.version = subprocess.run(self.command + ['-ver'], capture_output=True, text=True, check=True).stdout.strip()

    def write(self, source, target, *changes):
        shutil.copy(source, target)
        r = subprocess.run(self.command + ['-q', '-overwrite_original'] + list(changes) + [target], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(target):
            if os.path.exists(target):
                os.remove(target)
            return (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else 'exiftool would not write it'
        return None

    def ask(self, paths):
        """What exiftool makes of each file: {path: (True, False or None if it cannot read the file, the names
        of what it found, the camera)}.  Only names are kept, never what a file says the place is."""
        with tempfile.NamedTemporaryFile('w', suffix='.args', delete=False) as f:
            f.write('\n'.join(paths) + '\n')
        r = subprocess.run(self.command + ['-json', '-a', '-G1', '-n', '-ee', '-Make', '-Model', '-Error'] + ['-' + t for t in ASKED] + ['-@', f.name], capture_output=True, text=True)
        os.remove(f.name)
        out = {}
        for d in json.loads(r.stdout or '[]'):
            last = {k: k.split(':')[-1] for k in d}
            found = sorted({last[k] for k in d if last[k] in ASKED and str(d[k]).strip()})      # a city left blank names no place
            broken = any(last[k] == 'Error' for k in d)
            out[d['SourceFile']] = (None if broken and not found else bool(found), found, ' '.join(str(d[k]).strip() for k in d if last[k] in ('Make', 'Model')))
        return {p: out.get(p, (None, [], '')) for p in paths}

    def says_where(self, path):
        return self.ask([path])[path][:2]

    def everything(self, paths):
        """A wider net.  exiftool is asked for everything it can name in each file, the things it has no name
        for too, and the names that sound as if they could be about a place are kept, with the part of the file
        each is in: {path: ['GPS:GPSLatitude', ...]}.  Names only, never what they say."""
        with tempfile.NamedTemporaryFile('w', suffix='.args', delete=False) as f:
            f.write('\n'.join(paths) + '\n')
        r = subprocess.run(self.command + ['-json', '-a', '-G1', '-n', '-ee', '-u', '-@', f.name], capture_output=True, text=True)
        os.remove(f.name)
        out = {}
        for d in json.loads(r.stdout or '[]'):
            out[d['SourceFile']] = sorted(k for k in d if k != 'SourceFile' and SOUNDS_LIKE_A_PLACE.search(k.split(':')[-1]) and str(d[k]).strip())
        return {p: out.get(p, []) for p in paths}


def by_exiftool(folder, tool, say):
    """Kind 2: files a place was written into by exiftool, and one it was then taken out of again."""
    from PIL import Image
    import numpy as np
    import pillow_heif
    import tifffile
    pillow_heif.register_heif_opener()
    im = Image.fromarray((np.random.default_rng(4).random((48, 64, 3)) * 255).astype(np.uint8))
    base = {}
    for ext in ('.jpg', '.heic', '.png'):
        base[ext] = os.path.join(folder, 'base' + ext)
        im.save(base[ext])
    base['.dng'] = os.path.join(folder, 'base.dng')
    tifffile.imwrite(base['.dng'], (np.random.default_rng(5).random((48, 64)) * 4095).astype(np.uint16), photometric='minisblack', metadata=None)
    if shutil.which('ffmpeg'):
        base['.mov'] = os.path.join(folder, 'base.mov')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=gray:s=64x48:d=0.2', '-c:v', 'mpeg4', base['.mov']], check=True)
    gps = [f'-GPSLatitude={NORTH}', '-GPSLatitudeRef=N', f'-GPSLongitude={EAST}', '-GPSLongitudeRef=E']
    ways = [('place', gps, True, 'a position, written by exiftool where it puts one by default'),
            ('notes-place', [f'-XMP:GPSLatitude={NORTH}', f'-XMP:GPSLongitude={EAST}'], True, 'a position in the notes (XMP), written by exiftool'),
            ('notes-city', ['-XMP-photoshop:City=Nowhere'], True, 'a city name in the notes (XMP), written by exiftool'),
            ('old-notes-city', ['-IPTC:City=Nowhere'], True, 'a city name in the older kind of notes (IPTC), written by exiftool'),
            ('no-place', ['-Artist=Nobody', '-XMP:Description=the test picture'], False, 'other details written by exiftool, no place')]
    out = []
    for ext, source in base.items():
        for name, changes, should, note in ways:
            target = os.path.join(folder, f'exiftool-{name}{ext}')
            why = tool.write(source, target, *changes)
            if not why and name != 'no-place' and not tool.says_where(target)[0]:
                why = 'it wrote nothing of that kind into this kind of file'          # then the file proves nothing
                os.remove(target)
            if why:
                say(f'   (exiftool did not make exiftool-{name}{ext}: {why[:90]})')
                continue
            out.append((os.path.basename(target), should if should or ext != '.mov' else None, note))
        # The recipe in research/photos/README.md for taking a place out: afterwards nothing may be found.
        placed, cleaned = os.path.join(folder, f'exiftool-place{ext}'), os.path.join(folder, f'exiftool-place-taken-out{ext}')
        if os.path.exists(placed) and not tool.write(placed, cleaned, *RECIPE):
            out.append((os.path.basename(cleaned), False if ext != '.mov' else None, 'a position written by exiftool and taken out again by exiftool'))
    for source in base.values():
        os.remove(source)
    return out


def every(data, mark):
    at = data.find(mark)
    while at != -1:
        yield at
        at = data.find(mark, at + 1)


def holds_a_place(data, at):
    found = set()
    return place._details(data, len(data), at, found)[0] and bool(found)


def same_picture(one, other):
    """Whether two files hold the same picture, pixel for pixel.  None if either cannot be opened."""
    try:
        import numpy as np
        from PIL import Image
        import pillow_heif
        pillow_heif.register_heif_opener()
        with Image.open(one) as a, Image.open(other) as b:
            return a.size == b.size and a.mode == b.mode and bool(np.array_equal(np.asarray(a), np.asarray(b)))
    except Exception:
        return None


# ---------------------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description='Tests place.py.')
    ap.add_argument('--exiftool', help='how to run exiftool, like "exiftool" or "perl /path/to/exiftool", for a second writer and a second opinion')
    ap.add_argument('--others', nargs='+', default=[], metavar='FOLDER', help="folders of other people's files to hold place.py against exiftool on (needs --exiftool). They are not copied or kept.")
    ap.add_argument('--others-are', default='', help='one line saying what those folders are, for the record')
    ap.add_argument('--python', default=sys.executable, help='the Python to run place.py with as a person would (default: this one)')
    ap.add_argument('--keep', help='leave the made files in this folder')
    a = ap.parse_args()
    lines, fails, record = [], [], dict(place=dict(north=NORTH, east=EAST, note='made up: open sea'))

    def say(text=''):
        print(text, flush=True)
        lines.append(text)

    def expect(ok, what):
        if not ok:
            fails.append(what)
        return '' if ok else '   <-- NOT AS EXPECTED'

    tool = Exiftool(a.exiftool) if a.exiftool else None
    version = subprocess.run([a.python, '-c', 'import sys; print(sys.version.split()[0])'], capture_output=True, text=True).stdout.strip()
    say('place.py: does a file say where it was taken?  A test on made files' + (" and on other people's." if a.others else '.'))
    say(f'The place in the made files is made up: {NORTH} north, {EAST} east, which is open sea.')
    say(f'This test ran on Python {sys.version.split()[0]}; place.py was also run as a person would with Python {version}.')
    say('Second opinion: ' + (f'exiftool {tool.version}.' if tool else 'none (exiftool was not given).'))
    record.update(python=sys.version.split()[0], python_for_the_command=version, exiftool=tool.version if tool else None)

    with tempfile.TemporaryDirectory() as folder:
        if a.keep:
            folder = a.keep
            os.makedirs(folder, exist_ok=True)
        cases = [('made here', make(folder, say))]
        if tool:
            cases.append(('a place written by exiftool', by_exiftool(folder, tool, say)))
        rows = []
        for title, files in cases:
            say()
            say(f'Files: {title}.')
            say(f"   {'file':40s}{'should say':16s}{'place.py':16s}{'exiftool':16s}")
            asked = tool.ask([os.path.join(folder, case[0]) for case in files]) if tool else {}
            for name, should, note, *known in files:
                path = os.path.join(folder, name)
                said, why = place.says_where(path)
                second, found = asked[path][:2] if tool else (None, [])
                # exiftool is only a second opinion where it can read the file and place.py claims to know.  Where
                # it is known to say something else, that is written down with the file, and held to.
                agree = (not tool) or (second == known[0] if known else second is None or should is None or second == should)
                say(f"   {name:40s}{SAY[should]:16s}{SAY[said]:16s}{(SAY[second] if tool else '-'):16s}{note}"
                    + expect(said is should, f'{name}: place.py said "{SAY[said]}", should say "{SAY[should]}"')
                    + expect(agree, f'{name}: exiftool said "{SAY[second]}"'))
                rows.append(dict(file=name, group=title, should=should, said=said, why=why, exiftool=second if tool else None, exiftool_found=found, note=note))
        record['files'] = rows

        # As a person would run it: the whole folder, then the folder without the files that should not pass.
        say()
        say('Run as a person would: python3 place.py FOLDER')
        r = subprocess.run([a.python, os.path.join(HERE, 'place.py'), folder], capture_output=True, text=True)
        bad = [row['file'] for row in rows if row['should'] is not False]
        named = [name for name in bad if any(line.startswith(name + ' ') and ('SAYS WHERE' in line or 'CANNOT TELL' in line) for line in r.stdout.splitlines())]
        say(f'   With every file: exit {r.returncode}, {len(named)} of {len(bad)} files that should stop it are named.'
            + expect(r.returncode == 1 and len(named) == len(bad), 'the command should fail and name every file that says where or cannot be told'))
        shown = [d for d in ('12.3456', '65.4321', '12,20', '65,25', '44.16', '55.56', '+12.34', '+065.4') if d in r.stdout + r.stderr]
        say(f"   The place itself in what it printed: {'no' if not shown else 'YES ' + str(shown)}." + expect(not shown, 'the place was printed'))
        say('   .DS_Store left alone: ' + ('yes' if '.DS_Store' not in r.stdout else 'NO') + '.' + expect('.DS_Store' not in r.stdout, '.DS_Store should be left alone'))
        say("   git's own folder left alone: " + ('yes' if 'packed-thing' not in r.stdout else 'NO') + '.' + expect('packed-thing' not in r.stdout, 'the .git folder should be left alone'))
        for name in bad:
            os.remove(os.path.join(folder, name))
        r2 = subprocess.run([a.python, os.path.join(HERE, 'place.py'), folder], capture_output=True, text=True)
        say(f'   With those {len(bad)} taken away: exit {r2.returncode}.' + expect(r2.returncode == 0, 'the command should pass when nothing says where'))
        say('   ' + (r2.stdout.strip().splitlines() or ['(nothing printed)'])[-1])
        r3 = subprocess.run([a.python, os.path.join(HERE, 'place.py'), os.path.join(folder, 'no-such-file.heic')], capture_output=True, text=True)
        say(f'   A file that is not there: exit {r3.returncode}.' + expect(r3.returncode == 1, 'a missing file should fail'))
        record['command'] = dict(all=r.returncode, clean=r2.returncode, missing=r3.returncode, place_printed=shown)

    if a.others:
        say()
        say("Other people's files, held against exiftool" + ('' if tool else ' (NOT DONE: exiftool was not given)') + '.')
        if a.others_are:
            say('   ' + a.others_are)
        paths = sorted(os.path.join(root, n) for top in a.others for root, _, names in os.walk(top) for n in names if not n.startswith('.'))
        asked = tool.ask(paths) if tool else {}
        rows, tally = [], dict(files=len(paths), exiftool_could_read=0, exiftool_finds_a_place=0, both_find_it=0, missed=0, place_py_cannot_tell_where_exiftool_finds_one=0,
                               only_place_py_finds_one=0, place_py_cannot_tell=0, place_py_nothing=0)
        verdict = {}
        for path in paths:
            said, why = place.says_where(path)
            second, found, camera = asked.get(path, (None, [], ''))
            verdict[path] = said
            tally['exiftool_could_read'] += second is not None
            tally['place_py_cannot_tell'] += said is None
            tally['place_py_nothing'] += said is False
            if second:
                tally['exiftool_finds_a_place'] += 1
                tally['both_find_it' if said else 'missed' if said is False else 'place_py_cannot_tell_where_exiftool_finds_one'] += 1
            elif said and second is False:
                tally['only_place_py_finds_one'] += 1
            if second or said:
                shown = os.path.join(os.path.basename(os.path.dirname(path)), os.path.basename(path))
                rows.append(dict(file=shown, path=path, bytes=os.path.getsize(path), sha256=place.sha256(path), said=said, why=why, exiftool=second, exiftool_found=found, camera=camera))
        say(f"   {tally['files']} files. exiftool could read {tally['exiftool_could_read']} of them and finds a place in {tally['exiftool_finds_a_place']}.")
        say(f"   Of those {tally['exiftool_finds_a_place']}, place.py finds a place in {tally['both_find_it']}, cannot tell in {tally['place_py_cannot_tell_where_exiftool_finds_one']}, and misses {tally['missed']}."
            + expect(tally['missed'] == 0, f"{tally['missed']} of other people's files with a place were missed"))
        say(f"   place.py finds a place where exiftool finds none in {tally['only_place_py_finds_one']}. In all it passes {tally['place_py_nothing']} files and does not pass {tally['place_py_cannot_tell']} (videos, kinds it does not know, and details it cannot follow).")
        if tool:
            # A wider net, for "is there anything else?".  In the files place.py passes, every name exiftool can give
            # that sounds like a place must be one somebody has looked at and written down (NOT_LOOKED_FOR).
            wider = tool.everything(paths)
            names = {}
            for path in paths:
                if verdict[path] is False:
                    for full in wider[path]:
                        names.setdefault(full.split(':')[-1], []).append(full.split(':')[0])
            say(f"   A wider net: exiftool was asked for everything it can name in each file, the things it has no name for too.")
            say(f"   In the {tally['place_py_nothing']} files place.py passes, these names sound as if they could be about a place:" + ('' if names else ' none.'))
            for name, groups in sorted(names.items()):
                say(f"      {name:20s}{len(groups):3d} file{'s' if len(groups) != 1 else ' '}  in the notes of {', '.join(sorted(set(groups)))}: " + NOT_LOOKED_FOR.get(name, 'NOBODY HAS LOOKED AT THIS')
                    + expect(name in NOT_LOOKED_FOR, f'{name}: a name that sounds like a place, in a file place.py passes'))
            apple = [p for p in paths if asked[p][2].startswith('Apple')]
            elsewhere = sorted({full for p in apple for full in wider[p] if full.split(':')[0] not in ('GPS', 'Composite')})
            say(f"   In the {len(apple)} files from Apple's cameras, every such name is in the GPS list: {'yes' if not elsewhere else 'NO: ' + ', '.join(elsewhere)}."
                + expect(not elsewhere, "a name that sounds like a place outside the GPS list, in a file from an Apple camera"))
            record['wider_net'] = dict(how='exiftool -a -G1 -n -ee -u', sounds_like_a_place=SOUNDS_LIKE_A_PLACE.pattern, in_files_place_py_passes={k: sorted(set(v)) for k, v in names.items()},
                                       files_from_apple=len(apple), names_outside_the_gps_list_in_those=elsewhere)
        # The recipe in research/photos/README.md, on other people's photos.  Afterwards the two must agree on
        # whether a position is still there, and the picture itself must be untouched.  Whether the recipe got
        # everything out is a result, not a test: exiftool cannot reach every part of every file.
        with tempfile.TemporaryDirectory() as scratch:
            tried, agree, same, compared, missed, names_left, still, located = 0, 0, 0, 0, 0, 0, [], []
            for i, row in enumerate(rows):
                source = row.pop('path')
                if not (tool and row['said'] and any(name.startswith('GPS') for name in row['exiftool_found'])):
                    continue
                located.append((row, source))
                target = os.path.join(scratch, '%d%s' % (i, os.path.splitext(source)[1]))
                if tool.write(source, target, *RECIPE):
                    continue
                tried += 1
                after, after_too = place.says_where(target)[0], tool.says_where(target)[0]
                unchanged = same_picture(source, target)
                left = tool.everything([target])[target]
                row['after_the_recipe'] = dict(place_py=after, exiftool=after_too, picture_unchanged=unchanged, names_left_that_sound_like_a_place=left)
                names_left += bool(left) and after is False
                agree += after is after_too
                missed += after is False and bool(after_too)
                same += unchanged is True
                compared += unchanged is not None
                if after is not False or after_too:
                    still.append(f"{row['file']} (place.py: {SAY[after]}; exiftool: {SAY[after_too]})")
            say(f"   The recipe for taking a position out (exiftool {' '.join(RECIPE)}), tried on the {tried} of them exiftool can write:")
            say(f"      afterwards place.py passes none in which exiftool still finds a position: {'true' if not missed else 'FALSE'}." + expect(missed == 0, 'place.py passed a file in which exiftool still finds a position'))
            say(f"      the picture is the same, pixel for pixel, in {same} of the {compared} that Pillow could open to compare." + expect(same == compared, 'the recipe changed a picture'))
            say(f"      in those place.py then passes, exiftool can name nothing at all that sounds like a place: {'true' if not names_left else 'FALSE'}." + expect(names_left == 0, 'something that sounds like a place was left in a file place.py passes'))
            say(f"      {tried - len(still)} of {tried} came out clean by both, and the two agree on {agree}." + (' Not clean:' if still else ''))
            for one in still:
                say('         ' + one)
            # A photo cut short, as a broken download or a full disk leaves one.  Once the start of the details that
            # hold the position is in the file, place.py may say "says where" or "cannot tell", never "nothing found".
            cuts = passed_wrongly = 0
            for row, source in located:
                with open(source, 'rb') as f:
                    whole = f.read()
                starts = [at for mark in (b'II*\x00', b'MM\x00*') for at in every(whole, mark) if holds_a_place(whole, at)]
                if not starts:
                    continue
                target = os.path.join(scratch, 'cut' + os.path.splitext(source)[1])
                for cut in range(min(starts) + 4, min(len(whole), min(starts) + 6000)):
                    with open(target, 'wb') as f:
                        f.write(whole[:cut])
                    cuts += 1
                    passed_wrongly += place.says_where(target)[0] is False
            say(f"   Cut short at every byte for 6,000 bytes from where the details with the position begin ({cuts:,} cut files from {len(located)} photos):")
            say(f"      passed although the start of those details was in the file: {passed_wrongly}." + expect(passed_wrongly == 0, 'a photo cut short was passed'))
            record['cut_short'] = dict(photos=len(located), cut_files=cuts, passed_wrongly=passed_wrongly)
            record['recipe'] = dict(recipe=RECIPE, tried=tried, agree=agree, clean=tried - len(still), pictures_compared=compared, pictures_the_same=same, still_with_a_position=still)
        say()
        say(f"   Every file in which either finds a place:")
        say(f"   {'file':52s}{'place.py':16s}{'exiftool':16s}{'what exiftool names':44s}camera")
        for row in rows:
            say(f"   {row['file'][:50]:52s}{SAY[row['said']]:16s}{SAY[row['exiftool']]:16s}{', '.join(row['exiftool_found'])[:42]:44s}{row['camera'][:40]}"
                + ('   <-- MISSED' if row['exiftool'] and row['said'] is False else ''))
        record['others'] = dict(what=a.others_are, tally=tally, files=rows)

    say()
    say(f"{len(fails)} thing{'s' if len(fails) != 1 else ''} not as expected." + ''.join('\n   ' + f for f in fails))
    record['not_as_expected'] = fails
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, 'place-test.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(RESULTS, 'place-test.json'), 'w') as f:
        json.dump(record, f, indent=1)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
