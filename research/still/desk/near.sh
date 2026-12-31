#!/bin/sh
# ./near.sh      runs near.jobs, two at a time, with the pretend close-up camera of ../worst/trial.py -> near.jsonl
cd "$(dirname "$0")" || exit 1
grep -v '^#' near.jobs | OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 xargs -P 2 -L 1 python3 ../worst/trial.py "$PWD/near.jsonl"
