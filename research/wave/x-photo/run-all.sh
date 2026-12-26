#!/bin/sh
# Everything, one process at a time.  Each python run stops by itself within about ten minutes; searches are run again until done.
# About an hour and a half on a shared 4-core machine.  SIMULATION ONLY.
cd "$(dirname "$0")"
export XPHOTO_TMP="${XPHOTO_TMP:-/tmp}"
nice python3 run.py tables
for b in 1.5 2.5 3.5; do
  [ -f results/parts/effects-$b.json ] || nice python3 run.py effects $b
done
for s in exact usual; do
  for b in 1.5 2.5 3.5; do
    until nice python3 run.py search $s $b | tee -a results/search-log.txt | grep -q '^done'; do :; done
  done
done
nice python3 run.py report
