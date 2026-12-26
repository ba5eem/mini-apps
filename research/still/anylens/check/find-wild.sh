#!/bin/bash
# The finding alone on bends it was not made for.  SIMULATION ONLY.  Written down on 25 December 2026 before any of it was run.  Seeds 21001 on: none was used before (21901 to 21903 were used to see that wild.py works).
#     bash find-wild.sh        -> find-wild.txt.  Every photo is reported.
# What I expect: ripple, rows, slanted and turned as good as in ../find-count.txt, or nearly (9 of 12 or more within a cell).  moustache and aside: rarely within a cell, because the shape that is fitted cannot
# do it ("best" says how near it could come at all); the question is whether it is found, and whether the inside is within the 4 cells that the next step looks.  curved: the same.
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
{
echo "SIMULATED: quick pretend photos, brightness only (../quick.py), with the bends of wild.py.  Numbers in cells: worst corner, worst place inside"
n=21001
for k in moustache aside slanted ripple rows curved turned; do echo; python3 find-wild.py $n $((n + 12)) $k; n=$((n + 12)); done
} > find-wild.txt 2>&1
