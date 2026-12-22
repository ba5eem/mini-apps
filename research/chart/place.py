#!/usr/bin/env python3
"""Says whether files say where on Earth they were taken.  Run it before a photo goes anywhere public.

    python3 research/chart/place.py research/photos/2026-12-23-macbook-air-13

Give it files or folders.  It needs nothing but Python 3.9 or later, which a Mac with Xcode's tools has, so
it can be run before anything else is set up.  It prints one line a file, and fails (exit 1) unless it can
pass every file.  It never prints, keeps or returns the place: only whether one is there.  (It looks at a
position's bytes for one thing, whether they are all zero, which is how some phones write "not known".)

What it looks for, in every file whatever its name:

  - a position in a photo's own details (EXIF GPS): latitude or longitude, a destination, or a named area.
    This is where an iPhone writes it, in HEIC, JPEG and RAW alike, when the Camera may use Location
    Services.  Height, time and compass heading without a position do not count, and nor does a position
    left blank.  A file can hold more than one set of details, and every set is looked at;
  - a position or a place name in the notes some programs add (XMP, and the older IPTC), also where a PNG
    squeezes them;
  - a position in a video's details (QuickTime), as in the video half of a Live Photo, or in a video stuck
    on the end of a picture.

What it passes: a HEIC, JPEG, PNG or TIFF picture (an iPhone's RAW file is a TIFF), or a file of plain words,
in which it found none of that.  It passes nothing else:

  - not a video, even one in which it finds no position.  It has only been tried on made ones, and a video
    carries the sound of the room as well.  Nothing here measures a video, so leave it out;
  - not a kind of file it does not know, such as another camera maker's own RAW format;
  - not a file whose details it cannot follow to their end.

What it does not look for, so a file it passes can still hold one:

  - a place name a camera maker keeps in its own private notes.  A few cameras write the city their clock is
    set to there.  Nothing of the kind is in exiftool's list of what an iPhone keeps in its own;
  - anything a file keeps squeezed or scrambled, other than a PNG's text;
  - details kept in pieces in different parts of a file, which no phone is known to write;
  - a place written in plain words, in notes or in a file's name;
  - what the picture itself shows: a window, a letter on the desk, a reflection in the screen;
  - what else every photo says of itself: the phone and its software, the lens, the day and the time, and how
    far the phone's clock was from world time.  Those are not a place, and this script leaves them be.

It has been tested on made files, on files exiftool wrote, and against exiftool on other people's files,
some of them from real iPhones (place-test.py, results/place/).  It has not been tested on a photo from the
phone it is meant for: research/photos/README.md says how to do that once, on purpose.
"""
import hashlib, mmap, os, struct, sys, zlib

# In a photo's GPS list: N or S, latitude, E or W, longitude, the same four for a destination, and a named area.
PLACE_TAGS = {1, 2, 3, 4, 19, 20, 21, 22, 28}
POSITION_WORDS = ('GPSLatitude', 'GPSLongitude', 'GPSDestLatitude', 'GPSDestLongitude', 'GPSCoordinates', 'GPSPosition', 'GPSAreaInformation',
                  'quicktime.location', 'location.ISO6709')
NAME_WORDS = ('photoshop:City', 'photoshop:State', 'photoshop:Country', 'Iptc4xmpCore:Location', 'Iptc4xmpCore:CountryCode', 'LocationShown', 'LocationCreated')
OLD_NOTES = b'8BIM\x04\x04'            # how the older kind of notes (IPTC) begins inside a JPEG
OLD_NOTES_PLACES = {26, 27, 90, 92, 95, 100, 101}   # in them: the place shown, city, part of a city, state, country code and name
NAMED_AS_PICTURES = ('.heic', '.heif', '.hif', '.avif', '.jpg', '.jpeg', '.jpe', '.png', '.tif', '.tiff', '.dng', '.nef', '.cr2', '.cr3', '.arw', '.raf', '.rw2',
                     '.mov', '.mp4', '.m4v', '.webp', '.jxl', '.gif', '.bmp')
PICTURES = (b'heic', b'heix', b'mif1', b'avif')      # how a HEIC or AVIF picture names itself in its first bytes
LEFT_ALONE = ('.DS_Store',)           # the Finder's own files, which .gitignore keeps out of the repository
MOST_TEXT = 64 << 20                  # the most squeezed text that is opened, and the biggest file read as words
MOST_STARTS = 5000                    # the most places in one file that are followed as the start of some details
MOST_LISTS = 1000                     # the most lists of details that are followed from one start
MOST_ENTRIES = 1000                   # the most entries a list may have.  A photo's longest has under two hundred
LETTERS = ('ascii', 'utf-16-le', 'utf-16-be', 'utf-32-le', 'utf-32-be')      # the ways notes (XMP) may be written

IN_DETAILS = 'a position in its details (EXIF GPS)'
IN_NOTES = 'a position in its notes (XMP)'
NAME_IN_NOTES = 'a place name in its notes (XMP)'
NAME_IN_OLD_NOTES = 'a place name in its notes (IPTC)'
IN_VIDEO = 'a position in its video details (QuickTime)'
A_VIDEO = 'a video, or a file built like one. This script passes none: leave it out'
CANNOT_FOLLOW = 'its details cannot be followed to their end'


def sha256(path):
    """The file's fingerprint, which changes if a single byte of it does."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            h.update(part)
    return h.hexdigest()


def _old_notes_name_a_place(data, start, end):
    """Whether a run of the older kind of notes (IPTC) names a place: a city, a part of one, a state or a country."""
    at = start
    while at + 5 <= end and data[at] == 0x1C:
        record, which, length = data[at + 1], data[at + 2], struct.unpack_from('>H', data, at + 3)[0]
        at += 5
        if length & 0x8000:                              # a long entry gives its length in the bytes that follow
            n = length & 0x7FFF
            if n > 4 or at + n > end:
                return False
            length, at = int.from_bytes(bytes(data[at:at + n]), 'big'), at + n
        if record == 2 and which in OLD_NOTES_PLACES and length and at + length <= end:
            return True
        at += length
    return False


def _blank(data, size, base, order, kind, n, value):
    """Whether one entry of a GPS list holds nothing: no values, or nothing but zero bytes and spaces (empty
    words; fractions of zero over zero).  None if its values are not in the file."""
    width = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}.get(kind)
    if width is None:
        return False                                     # a kind of value this script does not know counts as something
    if n == 0:
        return True
    if width * n <= 4:
        raw = value[:width * n]
    else:
        at = base + struct.unpack(order + 'I', value)[0]
        if at + width * n > size:
            return None
        raw = bytes(data[at:at + width * n])
    return not raw.strip(b'\0 ')


def _details(data, size, base, found):
    """Follows the lists of details (TIFF, which EXIF is written in) whose start is at `base`, adding to `found`
    any place they hold.  Returns two answers.  Whether they could be followed: not if the first list, or a GPS
    list or a position that is promised, is not there to be read, or if there are more lists than any photo
    has, because then nobody can say what the file holds.  And whether these surely are details, and not four
    bytes that happen to look like the start of some.  A list for a small preview picture that runs off the
    end, which real phones do write, is not held against the file, because a position is never kept there."""
    order = {b'II': '<', b'MM': '>'}.get(bytes(data[base:base + 2]))
    if order is None or base + 8 > size or struct.unpack_from(order + 'H', data, base + 2)[0] != 42:
        return False, False
    todo, seen, followed, sure = [struct.unpack_from(order + 'I', data, base + 4)[0]], set(), True, False
    while todo:
        at = todo.pop()
        if at in seen:
            continue
        if len(seen) >= MOST_LISTS:
            return False, sure
        first = not seen
        seen.add(at)
        start = base + at
        count = struct.unpack_from(order + 'H', data, start)[0] if at >= 8 and start + 2 <= size else 0
        if count == 0 or count > MOST_ENTRIES or start + 2 + 12 * count > size:
            if first:
                return False, False                      # the first list is not there to read
            continue
        entries = [struct.unpack_from(order + 'HHI4s', data, start + 2 + 12 * i) for i in range(count)]
        if first:
            sure = all(1 <= kind <= 13 for _, kind, _, _ in entries)
        for tag, kind, n, value in entries:
            pointer = struct.unpack(order + 'I', value)[0]
            if tag == 0x8825:                            # the GPS list.  Some phones write an empty one when they may not know the place.
                gps = base + pointer
                many = struct.unpack_from(order + 'H', data, gps)[0] if pointer >= 8 and gps + 2 <= size else None
                in_it = [struct.unpack_from(order + 'HHI4s', data, gps + 2 + 12 * j) for j in range(many)] if many is not None and many <= 64 and gps + 2 + 12 * many <= size else None
                if in_it is None or any(what > 31 or not 1 <= its_kind <= 13 for what, its_kind, _, _ in in_it):
                    followed = False                     # a GPS list is promised, and what is there cannot be read as one
                    continue
                for what, its_kind, its_n, its_value in in_it:
                    if what in PLACE_TAGS:
                        blank = _blank(data, size, base, order, its_kind, its_n, its_value)
                        if blank is None:
                            followed = False             # a position is promised and its numbers are not in the file
                        elif not blank:
                            found.add(IN_DETAILS)
            elif tag in (0x8769, 0xA005):                # more lists of details: followed in case a GPS list hangs off them
                todo.append(pointer)
            elif tag == 0x014A and kind in (4, 13):      # the lists of the pictures inside a RAW file
                if n == 1:
                    todo.append(pointer)
                elif n <= 16 and base + pointer + 4 * n <= size:
                    todo.extend(struct.unpack_from(order + '%dI' % n, data, base + pointer))
            elif tag == 33723:                           # the older kind of notes (IPTC), kept whole in a TIFF or RAW file
                length = n * (4 if kind == 4 else 1)
                if length > 4 and base + pointer + length <= size:
                    notes = bytes(data[base + pointer:base + pointer + length])
                    if notes[:1] != b'\x1c' and notes[3:4] == b'\x1c':      # some programs write them four bytes at a time, back to front
                        notes = b''.join(notes[j:j + 4][::-1] for j in range(0, len(notes) - 3, 4))
                    if _old_notes_name_a_place(notes, 0, len(notes)):
                        found.add(NAME_IN_OLD_NOTES)
        if start + 2 + 12 * count + 4 <= size:
            following = struct.unpack_from(order + 'I', data, start + 2 + 12 * count)[0]
            if following:
                todo.append(following)
    return followed, sure


def _video_position(data):
    """Whether a position is written the way videos keep one (the boxes named (c)xyz and loci), anywhere in
    the bytes: some phones stick a short video on the end of a picture."""
    at = data.find(b'\xa9xyz')
    while at != -1:
        after = bytes(data[at + 4:at + 12])              # in a video's own notes: two lengths, then + or -.  In a list of notes: a box named data
        if after[4:5] in (b'+', b'-') or after[4:8] == b'data':
            return True
        at = data.find(b'\xa9xyz', at + 1)
    return data.find(b'loci\0\0\0\0') != -1


def _look(data, size, found, unsure, kind=None):
    """Looks through one run of bytes for a place, adding what it finds to `found` and `unsure`.  `kind`: what
    the whole file is, if these bytes are a whole file."""
    starts = 0
    for mark in (b'II*\x00', b'MM\x00*', OLD_NOTES):
        at = data.find(mark)
        while at != -1:
            starts += 1
            if starts > MOST_STARTS:                     # no photo looks like this: stop, and do not pass it
                unsure.add('it has more details than this script will follow')
                break
            if mark is OLD_NOTES:                        # the older kind of notes, as a JPEG and others keep them
                if at + 7 <= size:
                    name = 1 + data[at + 6]              # the block's name: a byte that says how long, then the letters
                    body = at + 6 + name + name % 2
                    if body + 4 <= size and _old_notes_name_a_place(data, body + 4, min(size, body + 4 + struct.unpack_from('>I', data, body)[0])):
                        found.add(NAME_IN_OLD_NOTES)
            else:
                # Details that cannot be followed stop the file from passing, if they surely are details: by what
                # is in them, or by where they are.  Before them come the letters Exif in a JPEG and in a HEIC from
                # a phone, the name eXIf in a PNG, and in a HEIC from some programs four zero bytes.
                followed, sure = _details(data, size, at, found)
                before = bytes(data[max(0, at - 6):at])
                if not followed and (sure or (at == 0 and kind == 'tiff') or before == b'Exif\0\0' or before[-4:] == b'eXIf' or (kind == 'heif' and before[-4:] == b'\0\0\0\0')):
                    unsure.add(CANNOT_FOLLOW)
            at = data.find(mark, at + 1)
    for words, why in ((POSITION_WORDS, IN_NOTES), (NAME_WORDS, NAME_IN_NOTES)):
        for word in words:
            if any(data.find(word.encode(how)) != -1 for how in LETTERS):
                found.add(IN_VIDEO if 'location' in word else why)
    if _video_position(data):
        found.add(IN_VIDEO)


def _png_texts(data, size):
    """The text a PNG keeps squeezed, opened.  Yields runs of bytes, or None for one that would not open."""
    at = 8
    while at + 12 <= size:
        length, name = struct.unpack_from('>I4s', data, at)
        body = bytes(data[at + 8:at + 8 + length]) if name in (b'tEXt', b'zTXt', b'iTXt') and at + 12 + length <= size else b''
        at += 12 + length
        if not body or b'\0' not in body:
            continue
        key, rest = body.split(b'\0', 1)
        try:
            if name == b'zTXt':
                rest = zlib.decompressobj().decompress(rest[1:], MOST_TEXT)
            elif name == b'iTXt':
                squeezed, rest = rest[:1] == b'\x01', rest[2:].split(b'\0', 2)[-1]
                if squeezed:
                    rest = zlib.decompressobj().decompress(rest, MOST_TEXT)
            if key.startswith(b'Raw profile type'):          # details written out as letters, two to a byte
                rest = bytes.fromhex(b''.join(rest.split()[2:]).decode('ascii'))
        except Exception:
            yield None
            continue
        if name != b'tEXt' or key.startswith(b'Raw profile type'):
            yield rest


def says_where(path):
    """(True, [how]) if the file says where it was taken, (False, []) if it is a kind of file this script
    passes and nothing of the sort was found in it, (None, [why]) otherwise.  The place itself is never read."""
    found, unsure = set(), set()
    ext = os.path.splitext(path)[1].lower()
    try:
        size = os.path.getsize(path)
        if size == 0:
            return (None, ['named as a photo or a video, and empty']) if ext in NAMED_AS_PICTURES else (False, [])
        with open(path, 'rb') as f:
            data = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            head = bytes(data[:16])
            kind = ('jpeg' if head[:3] == b'\xff\xd8\xff' else 'tiff' if head[:4] in (b'II*\x00', b'MM\x00*') else 'png' if head[:8] == b'\x89PNG\r\n\x1a\n'
                    else 'heif' if head[4:8] == b'ftyp' and head[8:12] in PICTURES
                    else 'video' if head[4:8] in (b'ftyp', b'moov', b'mdat', b'wide', b'free', b'skip') else None)
            if kind is None and size <= MOST_TEXT:
                try:
                    whole = bytes(data)
                    whole.decode('utf-16' if whole[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8')
                    if whole[:2] in (b'\xff\xfe', b'\xfe\xff') or b'\0' not in whole:
                        kind = 'words'
                except UnicodeError:
                    pass
            if kind is None:
                return None, ['not a kind of file this script can look into']
            if kind == 'words' and ext in NAMED_AS_PICTURES:
                return None, ['named as a photo or a video, but holds only words']
            _look(data, size, found, unsure, kind)
            if kind == 'video':
                unsure.add(A_VIDEO)
            if kind == 'png':
                for text in _png_texts(data, size):
                    if text is None:
                        unsure.add('it has squeezed text that would not open')
                    else:
                        _look(text, len(text), found, unsure)
        finally:
            data.close()
    except Exception as e:
        return None, ['it could not be read (%s)' % type(e).__name__]
    if found:
        return True, sorted(found)
    return (None, sorted(unsure)) if unsure else (False, [])


def main(args):
    if not args or args[0] in ('-h', '--help'):
        print(__doc__.strip())
        return 0 if args else 2
    files, missing = [], []
    for given in args:
        if os.path.isdir(given):
            for folder, inside, names in os.walk(given):
                inside[:] = sorted(d for d in inside if d != '.git')        # git's own folder is the one thing in a folder that git never commits
                files += [(os.path.relpath(os.path.join(folder, n), given), os.path.join(folder, n)) for n in sorted(names) if n not in LEFT_ALONE]
        elif os.path.isfile(given):
            files.append((os.path.basename(given), given))
        else:
            missing.append(given)
    width = min(60, max([len(shown) for shown, _ in files] + [8]))
    where = unknown = 0
    for shown, path in files:
        said, why = says_where(path)
        where += said is True
        unknown += said is None
        verdict = 'no place found' if said is False else ('SAYS WHERE IT WAS TAKEN: ' if said else 'CANNOT TELL: ') + '; '.join(why)
        print('%-*s %14s bytes   %s' % (width, shown, format(os.path.getsize(path), ',') if os.path.exists(path) else '?', verdict))
    for given in missing:
        print('%-*s %14s         NOT THERE' % (width, given, ''))
    n = len(files)
    print()
    if not where and not unknown and not missing:
        print('No file was given.' if not n else 'This file does not say where it was taken.' if n == 1 else 'None of these %d files says where it was taken.' % n)
        return 0 if n else 1
    parts = (['%d of %d file%s say%s where %s taken' % (where, n, '' if n == 1 else 's', 's' if where == 1 else '', 'it was' if where == 1 else 'they were')] if where else []) \
        + (['%d cannot be passed' % unknown] if unknown else []) + (['%d %s not there' % (len(missing), 'is' if len(missing) == 1 else 'are')] if missing else [])
    print(', '.join(parts) + '.')
    print('Do not commit or push these until that is put right: research/photos/README.md says how.')
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
