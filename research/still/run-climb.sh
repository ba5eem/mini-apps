#!/bin/sh
# The biggest code read from three photos out of three, for 24 kinds of pretend photo.  About 40 minutes on 3 cores.
# Usage: run-climb.sh JOBS TAG   (JOBS: a file with one line of `trials.py climb` options each)
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
xargs -P "${P:-2}" -I{} sh -c "nice python3 trials.py climb $2 {}" < "$1"
