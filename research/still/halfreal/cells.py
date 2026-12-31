#!/usr/bin/env python3
"""Our picture as cells, 375 x 375 x 3, for halfreal.py and codepair.py: random bytes in the code z100.   python3 cells.py SEED OUT.npy     results/check.txt was made with seed 1"""
import sys
import numpy as np
import halfreal as H
cc = H.load('near', '..', 'zoom', 'check', 'near.py').camera.module('cellcode', 'stronger', 'cellcode.py')
text = np.random.default_rng(int(sys.argv[1])).integers(0, 256, cc.layout('z100').nbytes, dtype=np.uint8).tobytes()
np.save(sys.argv[2], cc.make('z100', text))
