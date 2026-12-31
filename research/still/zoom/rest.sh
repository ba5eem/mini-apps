#!/bin/sh
# ./rest.sh LIST OUT.jsonl      runs every line of LIST that has no result in OUT.jsonl yet, two at a time (rest.py)
python3 "$(dirname "$0")/rest.py" "$1" "$2" | OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 xargs -P 2 -L 1 python3 "$(dirname "$0")/trial.py" "$2"
