#!/bin/bash
# The dense-code bench, for working on the reader without a Mac or a phone. See README.md beside this file.
#   lab.sh test           DenseTests.swift, run on Linux
#   lab.sh types          type-checks ScannerView.swift against stand-ins for Apple's frameworks
#   lab.sh photos         makes pretend photos of D4, D5 and D6 with the colour smoothed more and more (about 4 minutes)
#   lab.sh ladder         reads the parts of those photos with the code in, and says which read
#   lab.sh pictures 4.5   whole photos at one smoothing, two pictures each, as the camera screen reads them
# SWIFT is the folder with swiftc in it, when it isn't on the path. WORK is where everything is put (2 GB with the photos).
set -e
here="$(cd "$(dirname "$0")" && pwd)"; root="$(cd "$here/../.." && pwd)"
WORK="${WORK:-${TMPDIR:-/tmp}/dense-lab}"; mkdir -p "$WORK"
swiftc="${SWIFT:+$SWIFT/}swiftc"; flags=(-swift-version 6 -default-isolation MainActor)
dense="$root/reader/MiniReader/Dense.swift"
STEPS="${STEPS:-3 3.5 4 4.25 4.5 4.75 5 5.1 5.5}"
build() { mkdir -p "$WORK/$1"; cp "$here/$1.swift" "$WORK/$1/main.swift"; "$swiftc" "${flags[@]}" -O "$dense" "$WORK/$1/main.swift" -o "$WORK/$1/run"; }
case "$1" in
test)
  python3 "$here/tests.py" "$root/reader/MiniReaderTests/DenseTests.swift" "$WORK/Tests.swift"
  "$swiftc" "${flags[@]}" "${OPT:--O}" -parse-as-library "$dense" "$WORK/Tests.swift" -o "$WORK/tests"
  "$WORK/tests" | tee "$WORK/tests.txt" | grep "FAILED\|passed"; grep -q "failed 0$" "$WORK/tests.txt" ;;
types)
  sed -e 's/^import CoreImage$/import Foundation/' -e '/^import SwiftUI$/d' -e '/^import VisionKit$/d' -e 's/\[RecognizedItem\]/[Item]/g' "$root/reader/MiniReader/ScannerView.swift" > "$WORK/ScannerView.swift"
  echo "import Foundation" > "$WORK/main.swift"
  "$swiftc" "${flags[@]}" -typecheck "$here/Stubs.swift" "$WORK/ScannerView.swift" "$dense" "$WORK/main.swift" && echo "types are right" ;;
photos)
  node "$here/shots.js" "$WORK" | tee "$WORK/shots.txt"
  # One at a time: a scene takes several GB of memory. scene.py expects the code 262 down in the screenshot; the rest is how far off it is.
  one() {
    local d=$1 y; y=$(sed -n "s/^D$d .*\"y\":\([0-9]*\).*/\1/p" "$WORK/shots.txt")
    [ -f "$WORK/n$d.rgb" ] || python3 "$here/scene.py" "$WORK/d$d.png" "$WORK/n$d.rgb" 22 '{"glare":0.02,"shade":0.8,"blur":1.2,"contrast":0.4,"expose":1.05,"seed":3'$d'}' 0 $((y - 262))
    for s in $STEPS; do
      [ -f "$WORK/n$d-$s.rgb" ] && continue
      python3 "$here/chroma.py" "$WORK/n$d.rgb" "$WORK/whole-$d.rgb" "b$s"
      python3 "$here/cut.py" "$WORK/whole-$d.rgb" "$WORK/n$d-$s.rgb" 900 1400 1400 1350
    done
  }
  one 4; one 5; one 6 ;;
ladder)
  build parts; cd "$WORK"; args=()
  for d in 4 5 6; do for s in $STEPS; do [ -f "n$d-$s.rgb" ] && args+=("n$d-$s.rgb:1400:1350"); done; done
  [ ${#args[@]} -gt 0 ] || { echo "no photos yet: lab.sh photos"; exit 1; }
  ./parts/run "${args[@]}" ;;
pictures)
  build pictures; cd "$WORK"
  for d in 4 5 6; do python3 "$here/chroma.py" "n$d.rgb" whole.rgb "b${2:-4.5}"; echo "D$d, colour smoothed ${2:-4.5}"; ./pictures/run 3024 4032 whole.rgb quick 0 0 0; done ;;
*) sed -n '2,8s/^# \{0,1\}//p' "$0"; exit 1 ;;
esac
