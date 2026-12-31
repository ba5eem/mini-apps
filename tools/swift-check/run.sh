#!/usr/bin/env bash
# Compiles the reader's moving-code files without a Mac and feeds them packets made by tools/beam.js.
# Needs Swift 6.2 for Linux (https://www.swift.org/install/linux/), Node and Python 3:
#
#   SWIFTC=/path/to/usr/bin/swiftc tools/swift-check/run.sh
#
# It covers Beam.swift, BeamFile.swift, BeamGatherer.swift and the camera class in BeamView.swift.
# Apple's unsqueezing, SHA-256, camera and QR finder are stand-ins, and the SwiftUI screens aren't
# compiled at all, so a pass here doesn't mean the app builds.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); reader="$here/../../reader/MiniReader"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir "$work/sums" "$work/camera"
# The same language settings as the Xcode project.
flags=(-swift-version 6 -default-isolation MainActor -enable-upcoming-feature NonisolatedNonsendingByDefault -enable-upcoming-feature InferIsolatedConformances)

cp "$reader/Beam.swift" "$reader/BeamGatherer.swift" "$here/Apple.swift" "$here/main.swift" "$work/sums/"
sed -e '/^import Compression$/d' -e '/^import CryptoKit$/d' -e 's/, \.completeFileProtection//' "$reader/BeamFile.swift" > "$work/sums/BeamFile.swift"
# The part of MiniApp.swift that undoes the packing alphabet.
{ printf 'import Foundation\nnonisolated extension Data {\n'; awk '/^    init\?\(packed text: String\)/ { on = 1 } on { print } on && /^    }$/ { exit }' "$reader/MiniApp.swift"; echo '}'; } > "$work/sums/Packed.swift"
{ cat "$here/Camera.swift"; sed -n '/^\/\/\/ Runs the camera and reads each video frame/,$p' "$reader/BeamView.swift"; echo 'print("The camera code compiles.")'; } > "$work/camera/main.swift"

"${SWIFTC:-swiftc}" "${flags[@]}" "$work/camera/main.swift" -o "$work/camera/run" && "$work/camera/run"
node "$here/vectors.js" "$work/vectors.json"
"${SWIFTC:-swiftc}" -O "${flags[@]}" "$work"/sums/*.swift -o "$work/sums/run" && "$work/sums/run" "$work/vectors.json"
