#!/bin/bash
# The count: whole reads of fresh pretend photos of a k100 code (100,146 bytes), one line of the list below at a time.  SIMULATION ONLY.
#
#   ./count.sh &  ./count.sh &        two at a time; a third and fourth work just as well.  Stop them whenever you like and start them again.
#   ROUNDS=3 ./count.sh               stop when every line has been tried 3 times (as often as you like if not given)
#
# Each line: SCREEN CAMERA PHOTOS (trial.py says what they are), the most important first.  A line is tried again only when every line above
# and below it has been tried as often, so after each round of the list every box of the table has one trial more.  What has been done is
# counted in results/counts.jsonl itself.  A trial that was cut off left nothing there and is simply made anew.
# results/table.md is written again after every trial.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$(dirname "$0")" || exit 1
OUT=results/counts.jsonl
LOCKS=${TMPDIR:-/tmp}/still-count.$(id -u)
mkdir -p "$LOCKS"; touch "$OUT"

read -r -d '' LIST <<'END'
usual  close 1
exact  close 1
phone  close 1
tablet close 1
exact  typical 1
usual  careful_raw 3
tablet typical 3
phone  typical 3
usual  typical_raw 3
exact  careful 1
tablet careful_raw 3
phone  careful_raw 3
usual  typical 3
exact  typical_raw 1
exact  careful_raw 1
tablet typical_raw 3
phone  typical_raw 3
usual  careful 3
tablet careful 3
phone  careful 3
tablet typical 1
phone  typical 1
usual  typical 1
usual  typical_raw 1
usual  careful_raw 1
tablet typical_raw 1
tablet careful_raw 1
phone  typical_raw 1
phone  careful_raw 1
usual  careful 1
tablet careful 1
phone  careful 1
exact  typical 3
exact  careful 3
exact  typical_raw 3
exact  careful_raw 3
END

tried() { grep -c "\"screen\": \"$1\", \"camera\": \"$2\", \"photos\": $3, \"more\": \[\]" "$OUT"; }

for ((round = 1; round <= ${ROUNDS:-1000000}; round++)); do
  while read -r screen camera photos; do
    [ "$(tried "$screen" "$camera" "$photos")" -ge "$round" ] && continue
    exec 9> "$LOCKS/$screen-$camera-$photos"
    flock -n 9 || continue                                      # another one is at it
    [ "$(tried "$screen" "$camera" "$photos")" -ge "$round" ] && continue
    python3 trial.py "$OUT" "$screen" "$camera" "$photos" < /dev/null | cut -c1-260 && python3 table.py > "results/.table$$" && mv "results/.table$$" results/table.md
  done <<< "$LIST"
done
