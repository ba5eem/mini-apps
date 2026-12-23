#!/bin/bash
# One check: fresh photos (take.py), a read by a copy of the reader that can see nothing else, and a comparison.  SIMULATION ONLY.
#
#   SCRATCH=folder ./check.sh NAME near|main|other SCREEN COUNT ENDING [what take.py knows ...]
#
# The reader runs in a namespace of its own (needs root), where an empty disk lies over this whole repository and over the folder with the truth.
# It has: a copy of final/'s seven files and of ldpc.py and chaincode.py, and the photo files.  strace lists every file it asks for.
# Used again with PHOTOS_OF=NAME the photos of an earlier check are read once more, and with EDIT='sed words' ON=file by a copy of the reader in which
# one file has been changed that way (words after the ending then say what in results.txt).
# One line is added to results.txt, and what the reader said is kept in said/NAME.txt.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../../../.." && pwd)"
S="${SCRATCH:?}"; name=$1 kind=$2 screen=$3 count=$4 ending=$5; shift 5
old="${PHOTOS_OF:-$name}"; P="$S/photos/$old" T="$S/truth" R="$S/reader${EDIT:+-$name}"
mkdir -p "$P" "$T" "$HERE/said"
if [ ! -d "$R" ]; then                                            # laid out as in the repository, because cellcode.py looks for the two codes by place
  mkdir -p "$R/still/final" "$R/still/coding" "$R/wave"
  (cd "$HERE/.." && cp read.py frame.py pixels.py pixels.c glass.py rounds.py cellcode.py "$R/still/final/" && cp ../coding/chaincode.py "$R/still/coding/" && cp ../../wave/ldpc.py "$R/wave/")
  if [ -n "$EDIT" ]; then sed -i "$EDIT" "$R/still/final/$ON"; diff "$HERE/../$ON" "$R/still/final/$ON" > "$S/$name.diff" && { echo "nothing was changed"; exit 1; }; fi
fi
if [ -n "$PHOTOS_OF" ]; then { echo "the photos of $old"; [ -n "$EDIT" ] && grep '^[<>]' "$S/$name.diff"; } > "$S/$name.made"; else
python3 "$HERE/take.py" "$kind" "$screen" "$P" "$T/$name" "$count" "$ending" "$@" > "$S/$name.made" 2>&1 || { tail -5 "$S/$name.made"; exit 1; }
fi
rm -f "$P"/*.json "$S/$name.out"; mkdir -p "$S/out/$name"
start=$SECONDS
unshare -m bash -c "mount -t tmpfs none '$REPO' && mount -t tmpfs none '$T' && cd '$P' && exec env -i PATH=\"$PATH\" HOME=/tmp TMPDIR=/tmp OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  timeout 1500 strace -f -qq -e trace=openat,open,connect,execve -o '$S/$name.trace' python3 '$R/still/final/read.py' *.$ending '$S/out/$name/out.bin'" > "$S/$name.said" 2>&1
took=$((SECONDS - start))
if [ ! -e "$S/out/$name/out.bin" ]; then v="NOT READ"; elif cmp -s "$S/out/$name/out.bin" "$T/$old"; then v="read, $(stat -c %s "$T/$old") bytes, all the same"; else v="WRONG BYTES"; fi
best=$(grep -o 'carried: [0-9.]*' "$S/$name.said" | cut -d' ' -f2 | sort -n | tail -1); first=$(grep -o 'carried: [0-9.]*' "$S/$name.said" | cut -d' ' -f2 | head -1)
{ echo "$name: $v.  $kind $screen, $count $ending, $* | carried ${first:--} to ${best:--} (rate 0.7513), $(grep -o "'rounds': [0-9]*" "$S/$name.said"), $took s"; sed 's/^ */    /' "$S/$name.made"; } | tee -a "$HERE/results.txt"
cp "$S/$name.said" "$HERE/said/$name.txt"; sed -i "s#$S/##g" "$HERE/said/$name.txt"
