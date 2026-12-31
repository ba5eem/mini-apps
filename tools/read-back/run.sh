#!/usr/bin/env bash
# Plays the built /send/ page in a test browser at every setting, photographs its frames, reads them with
# ZXing (a QR reader that shares nothing with this repository) and puts the file back together.
# Needs Playwright, and Python 3 with: pip install zxing-cpp pillow numpy
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
node "$here/shoot.js" "$work"
python3 "$here/read.py" "$work/"
node "$here/check.js" "$work"
