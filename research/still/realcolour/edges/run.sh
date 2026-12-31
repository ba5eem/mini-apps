#!/bin/sh
# All steps on photo after photo, one process at a time; what is done already is not done again:
#   sh run.sh FOLDER-OF-PHOTOS FOLDER-FOR-TILES FOLDER-FOR-RESULTS end-of-name name [name ...]
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
P="$1"; T="$2"; R="$3"; E="$4"; shift 4
new() { ! grep -qs "\"$n\"" "$R/$1.jsonl"; }
for n in "$@"; do
  [ -f "$T/$n.npz" ] || python3 -I prepare.py "$P" "$T" "$n"
  [ -f "$T/$n.npz" ] || continue
  new "fir$E" && python3 -I fir.py "$R/fir$E.jsonl" "$T" "$n" | cut -c1-700
  new "fir$E-coded" && python3 -I fir.py --coded "$R/fir$E-coded.jsonl" "$T" "$n" | cut -c1-700
  new "local$E" && python3 -I local.py "$R/local$E.jsonl" "$T" "$n"
  new "local$E-coded" && python3 -I local.py --coded "$R/local$E-coded.jsonl" "$T" "$n"
  new "edges$E" && python3 -I edges.py "$R/edges$E.jsonl" "$T" "$n"
  new "edges$E-coded" && python3 -I edges.py --coded "$R/edges$E-coded.jsonl" "$T" "$n"
done
