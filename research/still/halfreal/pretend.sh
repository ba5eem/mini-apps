#!/bin/bash
# The pretend pairs, through the same laying and measuring as the real ones.   pretend.sh PHOTO-FOLDER OUT-FOLDER      p_ : 1x (main15), c_ : 0.5x (close); -flat: the 0.5x lens no softer at the sides
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd); in=$1; out=$2; mkdir -p "$out" "$in/pretend"
one() {                                                       # name, kind, shown, lens, words
  [ -s "$out/$1.json" ] && return
  python3 "$here/pretend.py" "$3" "$in/pretend" "$1" "${@:4}" && python3 -I "$here/pair.py" "$2" "$in/pretend/$1_photo.jpg" "$in/pretend/$1_shown.jpg" "$out/$1.npz" && python3 -I "$here/measure.py" "$out/$1.npz" "$out"
  rm -f "$out/$1.npz"
}
for n in iphone_1_0011 iphone_2_0077 iphone_3_0011 iphone_1_0000 iphone_3_0046 iphone_2_0023; do
  one "c_$n" wide "$in/dcid/${n}_gt.jpg" close flow=0.3
  one "p_$n" flow "$in/dcid/${n}_gt.jpg" main15 flow=0.3
done
for n in pair_19_0162 pair_03_0031 pair_15_0091 pair_25_0159; do one "pu_$n" smooth "$in/uhdm/train_train_${n}_gt.jpg" main15 big=1; done
for n in iphone_1_0011 iphone_3_0011; do one "c_flat_$n" wide "$in/dcid/${n}_gt.jpg" close flow=0.3 blur_corner=1.15; done
echo pretend done
