#!/bin/sh
# ./jobs.sh LIST OUT.jsonl      runs every line of LIST that is not a remark, two at a time
grep -v '^#' "$1" | grep . | OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 xargs -P 2 -L 1 python3 "$(dirname "$0")/trial.py" "$2"
