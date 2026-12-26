#!/bin/bash
# Fresh photos, each read whole from its file alone by the new reader and the old one.   S=folder ./whole.sh >> results/whole.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$(dirname "$0")"
both() { python3 whole.py make "$@" | grep -v 'burnt out'; python3 whole.py new $1; python3 whole.py old $1; }
both edge1x  f 201 edge=2.0 -- --sub 2 --m 3.3 --blur 1.0 --contrast 0.8
both edge2x  f 202 edge=4.0 -- --sub 2 --m 6.6 --blur 2.5 --noise 0.04 --contrast 0.8
both usual1x f 204 -- --sub 2 --m 2.9 --blur 1.0 --rescale 0.8707 --contrast 0.8
both soft2x  f 206 -- --sub 2 --m 6.6 --blur 3.5 --noise 0.04 --contrast 0.8
both soft1x  n 207 -- --sub 2 --m 3.3 --blur 2.0 --contrast 0.8
both nine2x  n 203 desk=1 uneven=0.15 window=0.03 shake=2.0 chroma=2.0 core=0.02 lumcurve=0.8 local=0.2 edge=3.0 -- --sub 2 --m 6.0 --blur 1.5 --noise 0.04 --rescale 0.8707 --quality 80
both sharp1x i 208 -- --sub 2 --m 3.3 --blur 1.0 --contrast 0.8
