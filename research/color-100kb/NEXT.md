# NEXT.md — Next Concrete Task

## Completed: Milestones M0, M1, M2, M3 & M4 (Tier-1 Simulated)
- **M0:** Optical calibration target (`targets/m0_cal_target_992px.png`) & 31-feature 2D Spatial-Chromatic MMSE analyzer (`0.382%` 32-ary BER in Tier-1 sim).
- **M1:** **`25,000 B`** (`336×336`, `704×704 px`, 8-ary) — **10/11 Tier-1 SHA-256 PASS**.
- **M2:** **`50,000 B`** (`384×384`, `800×800 px`, 32-ary `4R×4G×2B` + Quadrant MMSE) — **10/11 Tier-1 SHA-256 PASS**.
- **M3:** **`75,000 B`** (`456×456`, `944×944 px`, Bayer-Direct + `Bitzy-Walsh` bake-off) — **9/11 Tier-1 SHA-256 PASS** (`Bitzy-Walsh` tied `5/6`).
- **M4:** **`100,000 B`** (`520×520`, **`1072×1072 px ≤ 1080p`**, Bayer-Direct + pre-emphasis `+0.5 dB` + `Bitzy-NeuroPHY` bake-off + 30-app real Bitzy bundle) — **9/11 Tier-1 SHA-256 PASS** (`1.5–2.8 s` pure Python/NumPy).

## Next Step (Awaiting User Approval)
1. **Tier-2 Real iPhone Validation (Critical Gate Before Claiming Real-World Breakthrough):** Open `targets/m1_viewer.html` (`25 KB`), `targets/m2_viewer.html` (`50 KB`), `targets/m3_viewer.html` (`75 KB`), or `targets/m4_viewer.html` (`100 KB`) on a `1920 × 1080` screen at 100% zoom, capture a single handheld iPhone photograph, and decode offline via:
   `python3 research/color-100kb/src/bitzy_lattice.py decode <photo> M4_100KB_32ARY recovered.bin`
2. **Proceed to Milestone M5 (Standalone Offline iPhone Swift / Accelerate Prototype):**
   - Port the winning `Bitzy-Lattice` decoder (corner bullseye detector, 2-pass `4×4` pilot mesh tracker, Bayer-direct `AVCapturePhotoOutput` RAW/BGRA readout, Quadrant-Blended 31-feature 2D MMSE via Apple `Accelerate`/`vDSP`/`LAPACK`, vectorized Normalized Min-Sum QC-LDPC, `RS(255,239)`, and `CryptoKit` SHA-256) into an isolated Swift package under `research/color-100kb/ios/` without modifying production `reader/MiniReader/`.
