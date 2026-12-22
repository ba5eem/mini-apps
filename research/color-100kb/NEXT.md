# NEXT.md — Next Concrete Task

## Completed: Milestones M0, M1 & M2 (Tier-1 Simulated)
- **M0:** Optical calibration target (`targets/m0_cal_target_992px.png`) & 31-feature 2D Spatial-Chromatic MMSE analyzer (`0.382%` 32-ary BER in Tier-1 sim).
- **M1:** End-to-end **`25,000-byte` random binary** codec (`336×336` grid, `704×704 px`, 8-ary) passed **10/11 Tier-1 scenarios** with **100.00% exact SHA-256 recovery**.
- **M2:** End-to-end **`50,000-byte` random binary** codec (`384×384` grid, `800×800 px`, Bayer-asymmetric `4R×4G×2B` 32-ary + 4-edge Quadrant-Blended 2D MMSE) passed **10/11 Tier-1 scenarios** with **100.00% exact SHA-256 recovery** (including `3_isp_jpeg420_q85` via outer RS cleanup; `+1.0 to +2.0 dB` SNR gain from quadrant blending under glare).

## Next Step (Awaiting User Approval)
1. **Optional Tier-2 Real iPhone Validation of M0 / M1 / M2:** Open `targets/m2_viewer.html` (50 KB) on a `1920 × 1080` screen at 100% zoom, take a single handheld iPhone photo, and decode offline with:
   `python3 research/color-100kb/src/bitzy_lattice.py decode <photo> M2_50KB_32ARY recovered.bin`
2. **Proceed to Milestone M3 (`75,000 bytes` raw binary + `Bitzy-Walsh` comparison):** Implement Bayer-direct super-sampled module integration, scale to `M3_75KB_32ARY` (`456 × 456` modules = `944 × 944 px`), and run a head-to-head Tier-1 benchmark against an isolated `Bitzy-Walsh` (`src/bitzy_walsh.py`) orthogonal spatial-code implementation.
