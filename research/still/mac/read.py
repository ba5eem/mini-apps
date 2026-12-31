"""Photo to bytes, with glass.py for screens that do not draw the page exactly.

    python3 read.py photo.heic [more photos] [out.bin]

Everything here is ../focus/read.py, run as it stands.  What differs is talk.py, which it imports from this folder.
"""
import os
_there = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'focus', 'read.py')
exec(compile(open(_there).read(), _there, 'exec'), globals())
