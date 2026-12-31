#!/bin/bash
# Both measurers' scripts on one pair after another, one process at a time.  What is done already is not done again.
#   bash run.sh PHOTOS SCRATCH JOBS         PHOTOS: folder with NAME_photo.jpg and NAME_shown.jpg.   JOBS: lines "NAME" (a real pair) or "NAME CAMERA" (a pretend one, made by cameras.py)
# Results go to results/waves.jsonl (waves/waves.py) and results/fir*.jsonl, results/local-coded.jsonl (edges/).  Photos and tiles stay in SCRATCH; pretend photos and tiles are deleted after use.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
H=$(dirname "$(readlink -f "$0")"); P=$1; S=$2; R=$H/results; mkdir -p "$R" "$S/pretend" "$S/tiles"
while read -r name cam what; do
  [ -z "$name" ] && continue
  n=$name; from=$P
  if [ -n "$cam" ] && [ "$cam" != real ]; then n=${cam}_$name; from=$S/pretend; fi
  w=${what:-both}
  new() { ! grep -qsF "\"$2\"" "$R/$1.jsonl"; }
  todo=0
  [ $w != edges ] && new waves "${n}_photo.jpg" && todo=1
  [ $w != waves ] && new local-coded "$n" && todo=1
  [ $todo = 0 ] && continue
  [ -f "$from/${n}_photo.jpg" ] || python3 -I "$H/cameras.py" "$P/${name}_shown.jpg" "$S/pretend" "$name" "$cam"
  if [ $w != edges ] && new waves "${n}_photo.jpg"; then python3 -I "$H/waves/waves.py" --out "$R/waves.jsonl" "$from/${n}_photo.jpg" "$from/${n}_shown.jpg"; fi
  if [ $w != waves ]; then
    [ -f "$S/tiles/$n.npz" ] || python3 -I "$H/edges/prepare.py" "$from" "$S/tiles" "$n"
    if [ -f "$S/tiles/$n.npz" ]; then
      new fir "$n" && python3 -I "$H/edges/fir.py" "$R/fir.jsonl" "$S/tiles" "$n"
      new fir-coded "$n" && python3 -I "$H/edges/fir.py" --coded "$R/fir-coded.jsonl" "$S/tiles" "$n"
      new local-coded "$n" && python3 -I "$H/edges/local.py" --coded "$R/local-coded.jsonl" "$S/tiles" "$n"
    fi
    rm -f "$S/tiles/$n.npz"
  fi
  [ "$from" = "$S/pretend" ] && rm -f "$from/${n}_photo.jpg" "$from/${n}_shown.jpg"
done < "$3" 2>&1 | cut -c1-900
