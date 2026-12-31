#!/bin/bash
# Runs a list of whole reads, one after the other: ./trials.sh trials.jobs whole.jsonl
# Each line of the list: SCREEN CAMERA RUNG COUNT RULE READER [READER ...]   (see trials.py)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$(dirname "$0")"
while read -r screen camera rung count rule readers; do
  timeout 3000 python3 trials.py "$2" "$screen" "$camera" "$rung" "$count" "$rule" $readers < /dev/null
done < "$1"
