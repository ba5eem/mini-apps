# NEXT.md — Next Concrete Task

## Completed: Milestones M0, M1, M2 & M3 (Tier-1 Simulated)
- **M0:** Optical calibration target (`targets/m0_cal_target_992px.png`) & 31-feature 2D Spatial-Chromatic MMSE analyzer (`0.382%` 32-ary BER in Tier-1 sim).
- **M1:** End-to-end **`25,000-byte` random binary** codec (`336×336` grid, `704×704 px`, 8-ary) passed **10/11 Tier-1 scenarios** with **100.00% exact SHA-256 recovery**.
- **M2:** End-to-end **`50,000-byte` random binary** codec (`384×384` grid, `800×800 px`, Bayer-asymmetric `4R×4G×2B` 32-ary + 4-edge Quadrant-Blended 2D MMSE) passed **10/11 Tier-1 scenarios** with **100.00% exact SHA-256 recovery**.
- **M3:** End-to-end **`75,000-byte` random binary** codec (`456×456` grid, `944×944 px`, Bayer-Direct super-sampled readout) passed **9/11 Tier-1 scenarios** (`+0.30 to +0.43 dB` R/B SNR gain & `1.39×` speedup over demosaiced RAW). Isolated `Bitzy-Walsh` 2D Hadamard competitor tied `Bitzy-Lattice` at **5/6** on the bake-off subset.

## Next Step (Awaiting User Approval)
1. **Optional Tier-2 Real iPhone Validation of M3 (`75,000 B`):** Open `targets/m3_viewer.html` on a `1920 × 1080` screen at 100% zoom, take a single handheld iPhone photo, and decode offline with:
   `python3 research/color-100kb/src/bitzy_lattice.py decode <photo> M3_75KB_32ARY recovered.bin`
2. **Proceed to Milestone M4 (`100,000 bytes` Target + Encoder Pre-Emphasis + `Bitzy-NeuroPHY` Bake-Off):**
   - Scale to **`M4_100KB_32ARY`** (`504 × 504` modules = `1040 × 1040 px`, fits inside `1920 × 1080`!).
   - Test **encoder linear pre-emphasis** (2D unsharp sharpening) to push past the `psf = 0.55` defocus wall.
   - Build an isolated lightweight **`Bitzy-NeuroPHY`** non-linear MLP/Micro-CNN LLR equalizer head (NumPy-only, 8 GB Mac friendly) and benchmark it head-to-head against 31-feature 2D MMSE.
   - Benchmark both **100,000 bytes of incompressible random binary** (primary metric) and a **real Bitzy mini-app payload** (secondary metric).
