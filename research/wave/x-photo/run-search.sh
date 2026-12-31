#!/bin/sh
# The first, coarse pass (sizes 5% apart, two codes each, as E24 did it).  One process at a time; each python run stops within about ten minutes.
cd "$(dirname "$0")"
export XPHOTO_TMP="${XPHOTO_TMP:-/tmp}"
export OPENBLAS_NUM_THREADS=1
for s in exact usual; do
  for b in 1.5 2.5 3.5; do
    until nice python3 run.py search $s $b | tee -a results/search-log.txt | tail -1 | grep -q '^done'; do sleep 1; done
  done
done
