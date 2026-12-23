#!/bin/sh
# Runs a list of trials, one line of `trials.py` arguments each, P at a time (default 2).  final.jobs takes about an hour on 4 cores.
# Usage: P=4 ./run-climb.sh JOBS
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
xargs -P "${P:-2}" -I{} sh -c "nice python3 trials.py {}" < "$1"
