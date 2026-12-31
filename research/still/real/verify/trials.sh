#!/bin/bash
# Five more still codes at the softer end of what the evidence allows (blur 1.2 and 1.4, sharpening 1.2, noise 0.035 and 0.02), new seeds.  SIMULATION ONLY.
#   ./trials.sh folder-for-the-photos trials.txt
# Each line: size letter (see ../cellcode.py list), setting, pretend.py's options, and what the reader said.
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
here=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$1"; out=$2
try() {  # letter seed name options...
  local r=$1 s=$2 n=$3; shift 3
  local f="$FOLDER/$n-$r-$s.heic"
  python3 "$here/../shoot.py" $r "$f" $s --contrast 0.8 "$@" >/dev/null 2>&1
  local t=$(date +%s)
  timeout 540 python3 "$here/../read.py" "$f" "$FOLDER/out.bin" > "$FOLDER/log.txt" 2>&1
  python3 - "$here" $r $s "$FOLDER/out.bin" <<'P' > "$FOLDER/same.txt"
import sys; sys.path.insert(0, sys.argv[1] + '/..')
import shoot
try: print('READ, every byte right' if open(sys.argv[4], 'rb').read() == shoot.data_for(sys.argv[2], int(sys.argv[3])) else 'WRONG BYTES')
except OSError: print('not read')
P
  rm -f "$FOLDER/out.bin"
  echo "$r $n seed $s | $* | $(cat "$FOLDER/same.txt") | $(( $(date +%s) - t )) s" | tee -a "$out"
}
FOLDER=$1
EXACT="--sub 2 --m 3.3"; USUAL="--sub 2 --m 2.9 --rescale 0.8707"
[ -s "$out" ] || echo "SIMULATED.  One HEIC photo each, one try each.  Exact: a Mac at its exact display setting.  Usual: at its usual one." > "$out"
try f 951 exact $EXACT --blur 1.2 --sharpen 1.2 --noise 0.035
try d 952 usual $USUAL --blur 1.2 --sharpen 1.2 --noise 0.035
try f 953 exact $EXACT --blur 1.4 --sharpen 1.2 --noise 0.035
try d 954 usual $USUAL --blur 1.2 --sharpen 1.2 --noise 0.02
try f 955 exact $EXACT --blur 1.4 --sharpen 1.2 --noise 0.02
