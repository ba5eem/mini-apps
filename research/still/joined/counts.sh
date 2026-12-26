#!/bin/sh
# More of the same trials as in results/counts.jsonl, one after another.   ./counts.sh
cd "$(dirname "$0")"
while read -r l; do
  case "$l" in ''|'#'*) continue;; esac
  python3 trial.py results/counts.jsonl $l
done <<'JOBS'
exact careful k100 1 1
exact typical k100 1 1
tablet typical k100 1 1
phone typical_raw k100 1 1
tablet careful_raw k100 1 1
exact careful c100 1 1
phone typical k100 3 1
tablet careful k100 3 1
exact careful k100 1 2
exact typical k100 1 2
tablet typical k100 1 2
phone typical_raw k100 1 2
JOBS
