#!/bin/sh
# The second pass, one process at a time.  Each python run stops by itself within about fifteen minutes and is run again until done.
# Usage: run-fine.sh "COMMAND ARGS" ["COMMAND ARGS" ...]; with nothing, everything (about four hours).  SIMULATION ONLY.
cd "$(dirname "$0")"
export XPHOTO_TMP="${XPHOTO_TMP:-/tmp}"
export OPENBLAS_NUM_THREADS=1
if [ $# = 0 ]; then
  set -- "effects 1.5 1" "effects 3.5 1" "effects 2.5 1" "effects 1.5 2" "effects 3.5 2" "effects 2.5 2"
  for s in exact usual smooth; do for b in 1.5 2.5 3.5; do set -- "$@" "design $s $b"; done; done
  for s in exact usual smooth; do for b in 1.5 2.5 3.5; do set -- "$@" "confirm $s $b"; done; done
  set -- "$@" "quality 1.5" "quality 3.5" "holds 1.5" "holds 3.5" report
fi
for job in "$@"; do
  tries=0
  while :; do
    nice python3 fine.py $job >> results/fine-log.txt 2>&1
    last=$(tail -1 results/fine-log.txt)
    [ "$last" = "run again" ] || break
    tries=$((tries + 1)); [ $tries -gt 12 ] && break
  done
  echo "== $job: $last" >> results/fine-log.txt
done
