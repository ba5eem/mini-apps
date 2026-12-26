#!/bin/bash
# tests.sh FOLDER : waves.py on made-up photos (test.py), and on photos of the project's pretend camera (pretendcam.py)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
H=$(dirname "$(readlink -f "$0")"); D=$1; cd "$D"
A=dcid/iphone_3_0011_gt.jpg; B=uhdm/train_train_pair_15_0020_gt.jpg; C=uhdm/train_train_pair_17_0051_gt.jpg
R="$H/results/test.txt"
echo "shown picture C (17_0051, dark, much contrast)" >> $R
python3 -I "$H/test.py" pretend $C c3.0 c3.0-light c2.0 c0.9 c3.6-light >> $R
echo "shown picture A (3_0011)" >> $R
python3 -I "$H/test.py" pretend $A c0.9 c1.5 c2.0 c3.0 c3.6 >> $R
python3 "$H/pretendcam.py" pretend $A --out "$H/results/pretend.jsonl" plain colour >> "$H/results/pretend.txt"
echo "shown picture B (15_0020)" >> $R
python3 -I "$H/test.py" pretend $B c0.9 c2.0 c3.0 >> $R
python3 "$H/pretendcam.py" pretend $B --out "$H/results/pretend.jsonl" plain colour >> "$H/results/pretend.txt"
echo "shown picture A again, other flaws" >> $R
python3 -I "$H/test.py" pretend $A c3.0-light c3.0-moire c3.0-wobbly c3.0-noisy c1.5-moire c3.0-strong >> $R
# These two were run by hand after the lines above, in this order; here so that every results file can be made again.
python3 -I "$H/noisetest.py" $A $C > "$H/results/noisetest.txt"
for c in c3.0 c2.0; do python3 -I "$H/strength.py" --made $c uhdm/train_train_pair_02_0163_gt.jpg >> "$H/results/strength.txt"; done
python3 -I "$H/strength.py" --made c3.0 dcid/iphone_2_0023_gt.jpg >> "$H/results/strength.txt"
