#!/bin/bash
# THE COUNT of the finding alone, on the quick pretend photos of quick.py.  SIMULATION ONLY.  Written down on 25 December 2026 before any of it was run.  Seeds from 20001 on: none was used before.
#     bash find-count.sh        -> find-count.txt.  Every photo is reported.
# What I expect: find.py within a cell on 95 of 100 or more in the first part, the usual way on about half, and find.py on 90 of 100 or more in each of the others.
cd "$(dirname "$0")"
{
echo "SIMULATED: quick pretend photos, brightness only (quick.py).  yes: all four corners within a cell of the true ones"
echo; echo "1. 200 photos, everything drawn by lot, three ways of finding on the same photos";  python3 find-test.py 20001 20201 all
echo; echo "2. from near, sides bowed inwards by 15 cells";                                   python3 find-test.py 20201 20241 way=near bow=-15
echo; echo "3. from near, sides bowed outwards by 15 cells";                                  python3 find-test.py 20241 20281 way=near bow=15
echo; echo "4. tipped by 15 degrees";                                                         python3 find-test.py 20281 20321 tip=15
echo; echo "5. turned by 25 degrees, the middle of the bend 150 camera pixels off";           python3 find-test.py 20321 20361 turn=25 apart=150
echo; echo "6. another phone's screen from 20 cm, straight";                                  python3 find-test.py 20361 20401 kind=phone way=far bow=0
} > find-count.txt 2>&1
