#!/bin/sh
# Runs a list of whole trials one after another.  Each line of the list is what trial.py takes after the name of its results file.
#   ./jobs.sh LIST.jobs RESULTS.jsonl
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
while read -r l; do
  case "$l" in ''|'#'*) continue;; esac
  python3 trial.py "$2" $l
done < "$1"
