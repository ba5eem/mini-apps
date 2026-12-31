#!/bin/bash
# The kept photos that everything in this folder is measured on.  S=folder ./states.sh   (about 1.5 minutes each)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$(dirname "$0")"
s() { python3 state.py "$@" 2>&1 | grep -v 'burnt out'; }
s edge1x  f heic 16 edge=2.0 -- --sub 2 --m 3.3 --blur 1.0 --contrast 0.8
s edge2x  f heic 54 edge=4.0 -- --sub 2 --m 6.6 --blur 2.5 --noise 0.04 --contrast 0.8
s nine2x  e heic 53 desk=1 uneven=0.15 window=0.03 shake=2.0 chroma=2.0 core=0.02 lumcurve=0.8 local=0.2 edge=3.0 -- --sub 2 --m 6.0 --blur 1.5 --noise 0.04 --rescale 0.8707 --quality 80
s soft1x  c heic 61 -- --sub 2 --m 3.3 --blur 2.5 --contrast 0.8
s sharp1x h heic 62 -- --sub 2 --m 3.3 --blur 1.0 --contrast 0.8
s usual1x e heic 63 -- --sub 2 --m 2.9 --blur 1.0 --rescale 0.8707 --contrast 0.8
s soft2x  f heic 64 -- --sub 2 --m 6.6 --blur 3.5 --noise 0.04 --contrast 0.8
s usual2x e heic 65 -- --sub 2 --m 6.0 --blur 2.5 --noise 0.04 --rescale 0.8707 --contrast 0.8
