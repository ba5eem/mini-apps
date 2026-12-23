#!/bin/sh
# Runs the lines of a list one after another:  ./jobs.sh LIST.jobs OUT.jsonl
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
while read -r l; do
  case "$l" in ''|'#'*) continue;; esac
  python3 harsh.py trial "$2" $l
done < "$1"
