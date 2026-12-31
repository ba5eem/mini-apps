#!/bin/sh
# Runs a list of trials one after another: ./jobs.sh trials.jobs     Each line: the results file, then trial.py's own arguments.
# Lines can be added while it runs.  A line that says "stop" ends it.  A trial takes 2 to 6 minutes.
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
n=1
while :; do
  line=$(sed -n "${n}p" "$1")
  if [ "$line" = stop ]; then exit; fi
  if [ -z "$line" ]; then sleep 5; continue; fi
  python3 trial.py $line
  n=$((n + 1))
done
