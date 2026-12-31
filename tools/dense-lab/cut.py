"""Cuts the code's part out of a whole-screen pretend photo: python3 cut.py in.rgb out.rgb x y w h"""
import sys, numpy as np
src, out, x, y, w, h = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
img = np.frombuffer(open(src, 'rb').read(), np.uint8).reshape(4032, 3024, 3)
open(out, 'wb').write(img[y:y + h, x:x + w].tobytes())
