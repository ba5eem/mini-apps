#!/bin/bash
# Is colour narrow in light and wide on coded values also where the camera smears it in light?  edges/local.py both ways on real photos and on pretend photos of the same pictures.
#   bash light.sh PHOTOS SCRATCH NAME [NAME ...]        adds to results/local-light.jsonl; the coded values are in results/local-coded.jsonl and edges/results/raw/ already
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
H=$(dirname "$(readlink -f "$0")"); P=$1; S=$2; shift 2; T=$S/light; mkdir -p "$T/tiles"
for n in "$@"; do
  for c in near,colour=1.5 maker,colour=1.5; do python3 -I "$H/cameras.py" "$P/${n}_shown.jpg" "$T" "$n" "$c"; done
  cp "$P/${n}_photo.jpg" "$P/${n}_shown.jpg" "$T/"
  for m in "$n" "near,colour=1.5_$n" "maker,colour=1.5_$n"; do
    python3 -I "$H/edges/prepare.py" "$T" "$T/tiles" "$m"
    python3 -I "$H/edges/fir.py" "$T/fir.jsonl" "$T/tiles" "$m"
    python3 -I "$H/edges/local.py" "$T/local.jsonl" "$T/tiles" "$m"
    rm -f "$T/${m}"_*.jpg "$T/tiles/$m.npz"
  done
done
cat "$T/local.jsonl" >> "$H/results/local-light.jsonl"
