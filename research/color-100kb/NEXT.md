# NEXT.md — Next Concrete Task

## Completed: Milestones M0–M4 (Tier-1 Simulated) & Milestone M5 (Standalone Swift / Accelerate Prototype)
- **M0:** Optical calibration target (`targets/m0_cal_target_992px.png`) & 31-feature 2D Spatial-Chromatic MMSE analyzer (`0.382%` 32-ary BER in Tier-1 sim).
- **M1:** **`25,000 B`** (`336×336`, `704×704 px`, 8-ary) — **10/11 Tier-1 SHA-256 PASS**.
- **M2:** **`50,000 B`** (`384×384`, `800×800 px`, 32-ary `4R×4G×2B` + Quadrant MMSE) — **10/11 Tier-1 SHA-256 PASS**.
- **M3:** **`75,000 B`** (`456×456`, `944×944 px`, Bayer-Direct + `Bitzy-Walsh` bake-off) — **9/11 Tier-1 SHA-256 PASS** (`Bitzy-Walsh` tied `5/6`).
- **M4:** **`100,000 B`** (`520×520`, **`1072×1072 px ≤ 1080p`**, Bayer-Direct + pre-emphasis `+0.5 dB` + `Bitzy-NeuroPHY` bake-off + 30-app real Bitzy bundle) — **9/11 Tier-1 SHA-256 PASS** (`1.5–2.8 s` pure Python/NumPy).
- **M5:** Isolated zero-dependency SwiftPM package (`ios/BitzyLatticeKit/`) implementing Bayer-Direct RGGB readout, Apple `Accelerate` (`dposv_` + `vDSP_mmul`) 2D MMSE, multi-core QC-LDPC, pure-Swift `RS(255,239)`, `CryptoKit` SHA-256, `AVCapturePhotoOutput` RAW view, `XCTest` suite, and macOS CLI verifier (`bitzy-decode`). *(Authored on Linux VM; requires macOS/Xcode compilation.)*

## Next Step: macOS Build Verification & Tier-2 Real Handheld iPhone Captures
1. **Compile & Benchmark Swift Package on Your 8 GB Mac:**
   ```bash
   python3 research/color-100kb/src/export_m5_vectors.py
   cd research/color-100kb/ios/BitzyLatticeKit
   swift test
   swift run -c release bitzy-decode verify-vector ../../outputs/m5_golden_m4_100kb_32ary
   ```
2. **Run Tier-2 Real Single-Shot iPhone Camera Validation (Required Before Claiming Real-World Breakthrough):**
   - Display `targets/m1_viewer.html` (`25 KB`) → `m2_viewer.html` (`50 KB`) → `m3_viewer.html` (`75 KB`) → `m4_viewer.html` (`100 KB`) on a `1920 × 1080` screen at 100% zoom.
   - Take a single handheld iPhone photo (ProRAW / Bayer RAW or lossless 4:4:4) and decode offline:
     `python3 research/color-100kb/src/bitzy_lattice.py decode <photo> M4_100KB_32ARY recovered.bin`
   - Log all Tier-2 real camera measurements in `research/color-100kb/EXPERIMENTS.md`.
