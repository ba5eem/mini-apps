#!/bin/sh
# Runs a list of trials one after another: WORK=folder ./jobs.sh trials.jobs     Each line: trial.py's own arguments (KEEP=name first, if wanted).
# "AGAIN again.txt NAME READERS" reads a kept photo once more (again.py).  "RUN command" runs a command.  Lines can be added while it runs.  "stop" ends it.
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
n=1
while :; do
  line=$(sed -n "${n}p" "$1")
  if [ "$line" = stop ]; then exit; fi
  if [ -z "$line" ]; then sleep 3; continue; fi
  case "$line" in AGAIN*) python3 again.py ${line#* } ;; RUN*) sh -c "${line#* }" ;; KEEP=*) env "${line%% *}" python3 trial.py ${line#* } ;; *) python3 trial.py $line ;; esac
  n=$((n + 1))
done
