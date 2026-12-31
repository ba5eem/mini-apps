# The dense-code bench

For working on the dense-code reader (`reader/MiniReader/Dense.swift`) without a Mac or a phone. Why it exists and what it found is in [`docs/code-research.md`](../../docs/code-research.md).

It needs `swiftc` 6.2 for Linux (from swift.org; it was used with 6.2.3), Python 3 with NumPy and Pillow, and Playwright for the photos. Say where Swift is if it isn't on the path:

```bash
export SWIFT=/path/to/swift/usr/bin
```

| Command | What it does | Time |
|---|---|---|
| `tools/dense-lab/lab.sh test` | Runs `DenseTests.swift` on Linux. `OPT=-Onone` for an unoptimised run (3 minutes) | under a minute |
| `tools/dense-lab/lab.sh types` | Type-checks `ScannerView.swift` and `Dense.swift` against `Stubs.swift`. `DensePicture.swift` (Core Image) is not covered | seconds |
| `tools/dense-lab/lab.sh photos` | Photographs D4, D5 and D6 from the built page with a pretend camera, 22 cm away, then smooths the colour in steps. Needs several GB of memory and 2 GB of disk | 4 minutes, once |
| `tools/dense-lab/lab.sh ladder` | Reads each step and prints the same code as the card on the phone, and the time | seconds |
| `tools/dense-lab/lab.sh pictures 4.5` | Whole photos at one step, two pictures each, as the camera screen reads them | a minute |

Files go in `$WORK` (a temporary folder unless you set it). After changing the codes on the page, empty it and make the photos again.

The figure to watch is the one after `n`: how many hundredths of each bit the picture carries. Compare it with the figure on a phone's card, not with the smoothing step. On 31 December 2026 the ladder read 14 of 27: D4 down to n52 (not n48), D5 down to n56 (not n52) and D6 down to n69 (not n63). These are pretend photos and say nothing certain about a phone.
