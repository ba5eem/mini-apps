# BitzyLatticeKit — Standalone Offline Swift / Accelerate Decoder (Milestone M5)

> **Research Attribution:** Developed by **Gemini Neon Medium** under `research/color-100kb/`. Completely isolated from production `reader/MiniReader/`. Zero external Swift packages, zero network calls.

## Architecture
- **`BitzyLatticeCore`** (`Accelerate` + `CryptoKit` + `CoreGraphics` + `ImageIO`):
  - `Profiles.swift`: Exact `M1_25KB_8ARY` through `M4_100KB_32ARY` (`520 × 520` grid, `1072 × 1072 px`) definitions & zone masks.
  - `OpticalGeometry.swift`: LAPACK `dgesv_` homography solver + multi-core **Bayer-Direct Super-Sampled RGGB** module readout.
  - `MMSEEqualizer.swift`: Quadrant-Blended 31-feature 2D Spatial-Chromatic MMSE equalizer via Apple `Accelerate` (`LAPACK dposv_` Cholesky + `vDSP_mmul` SGEMM) + calibrated Gaussian LLR demapper with specular erasure attenuation.
  - `QCLDPC.swift`: Exact `6 × 24`, `Z = 128` (`3072, 2304`) Normalized Min-Sum QC-LDPC decoder parallelized across all Apple Silicon / iPhone cores via `DispatchQueue.concurrentPerform`.
  - `ReedSolomon.swift`: Pure-Swift GF(256) (`0x11d, fcr=0, gen=2`) Berlekamp-Massey + Chien + Forney `RS(255, 239)` codec matching Python `reedsolo.RSCodec(16)`.
  - `ContainerFEC.swift`: SHA-256-CTR stream de-whitening + `CryptoKit.SHA256` exact payload verification.
- **`BitzyLatticeiOS`** (`AVFoundation` + `SwiftUI`, iOS 17+):
  - `RawCaptureScannerView.swift`: Single-shot 12-bit/14-bit linear Bayer RAW camera capture controller (`AVCapturePhotoOutput`, no video, no internet).
- **`BitzyDecodeCLI`** (macOS 14+ CLI):
  - Decodes Python-exported Tier-1/Tier-2 golden vectors and prints exact Apple Silicon decode latency and SHA-256 verification.

## Build & Verify on Your 8 GB Mac (Xcode / Swift 5.9+)

> **Note:** Because this research VM runs Linux without Apple Xcode/Swift, `swift test` and `swift run` have **not** been executed in the VM — run them directly on your Mac to compile and benchmark Apple `Accelerate` performance.

```bash
cd research/color-100kb/ios/BitzyLatticeKit

# 1. Run unit tests (RS(255,239), QC-LDPC, Homography, SHA-256 whitening)
swift test

# 2. Verify bit-exact 100,000-byte cross-language decode against the Python golden vector
#    (First export the vector once with: python3 research/color-100kb/src/export_m5_vectors.py)
swift run -c release bitzy-decode verify-vector ../../outputs/m5_golden_m4_100kb
```

## Tier-2 Real Handheld iPhone Camera Test Protocol
1. Open `research/color-100kb/targets/m1_viewer.html` (`25 KB`), `m2_viewer.html` (`50 KB`), `m3_viewer.html` (`75 KB`), or `m4_viewer.html` (`100 KB`) on a `1920 × 1080` display at **100% browser zoom**.
2. Capture a single handheld iPhone photograph (ideally ProRAW/Bayer RAW or lossless 4:4:4) at ~`25–35 cm` distance so the code fills `~70%` of the frame.
3. Decode offline on Mac:
   ```bash
   python3 research/color-100kb/src/bitzy_lattice.py decode <iphone_photo> M4_100KB_32ARY recovered.bin
   ```
4. Record the measured capture in `research/color-100kb/EXPERIMENTS.md` under the **Tier-2 Real iPhone Camera Results** table.
