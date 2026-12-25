#!/bin/bash
# runall.sh FOLDER  : every photo chosen by rule.txt, one after another.  FOLDER holds dcid/ and uhdm/ (not in the repository)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
H=$(dirname "$(readlink -f "$0")"); D=$1; cd "$D"
A=(iphone_3_0011 iphone_1_0040 iphone_3_0049 iphone_2_0023 iphone_2_0077 iphone_3_0071 iphone_1_0016 iphone_1_0000 iphone_1_0015 iphone_2_0040 iphone_3_0070 iphone_1_0011 iphone_2_0008 iphone_1_0085)
B=(19_0162 15_0020 03_0031 15_0091 02_0163 15_0037 01_0103 17_0051 00_0056 04_0084 19_0160 17_0011 25_0030 21_0007)
for i in $(seq 0 13); do
  python3 -I "$H/waves.py" --out "$H/results/photos-14pro.jsonl" dcid/${A[$i]}_m.jpg dcid/${A[$i]}_gt.jpg >> "$H/results/photos-14pro.txt"
  python3 -I "$H/waves.py" --out "$H/results/photos-xr13.jsonl" uhdm/train_train_pair_${B[$i]}_moire.jpg uhdm/train_train_pair_${B[$i]}_gt.jpg >> "$H/results/photos-xr13.txt"
done
