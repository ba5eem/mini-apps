#!/bin/bash
# Every real pair of a list (draw2.txt, draw.txt): laid (pair.py), measured (measure.py).    run.sh LIST PHOTO-FOLDER OUT-FOLDER     The big files are removed as it goes, what is left over (-e.npz) is kept in OUT-FOLDER for twice.py.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd); list=$1; in=$2; out=$3; mkdir -p "$out"
one() {                                                       # kind, photo, shown, name
  [ -s "$out/$4.json" ] && return
  python3 -I "$here/pair.py" "$1" "$2" "$3" "$out/$4.npz" && python3 -I "$here/measure.py" "$out/$4.npz" "$out"
  rm -f "$out/$4.npz"
}
d=($(grep ^dcid "$list" | cut -d' ' -f2- | awk '{for(i=1;i<=NF;i++) a[NR,i]=$i} END{for(i=1;i<=NF;i++) for(j=1;j<=NR;j++) print a[j,i]}'))
u=($(grep ^uhdm "$list" | cut -d' ' -f2-))
for i in $(seq 0 $((${#d[@]} - 1))); do
  n=${d[$i]}
  one flow "$in/dcid/${n}_m.jpg" "$in/dcid/${n}_gt.jpg" "m_$n"
  one wide "$in/dcid/${n}_w.jpg" "$in/dcid/${n}_gt.jpg" "w_$n"
  [ $i -lt ${#u[@]} ] && n=${u[$i]} && one smooth "$in/uhdm/train_train_${n}_moire.jpg" "$in/uhdm/train_train_${n}_gt.jpg" "u_$n"
done
echo all done
