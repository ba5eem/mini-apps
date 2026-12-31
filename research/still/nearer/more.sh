#!/bin/sh
# More whole trials with the close-up camera, run after the report on it: a phone tipped over, more noise, other screens, bigger
# codes, and the same thing several times over.  Every trial is a line of results-more.jsonl, read or not.   ./more.sh
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
while read -r l; do
  case "$l" in ''|'#'*) continue;; esac
  python3 trial.py results-more.jsonl $l
done <<'JOBS'
usual wide_careful f 1 tiltx=10 tilty=-6
usual crop_careful f 1 tiltx=10 tilty=-6
usual wide_careful f 1 noise=.035
usual crop_careful f 1 noise=.035
phone wide_careful f 1
usual wide_careful h 1
usual crop_careful h 1
usual far_careful f 1
tablet crop_careful f 1
usual wide_careful f 3
usual crop_careful f 3
JOBS
