# NEXT.md — Next Concrete Task

## Completed: Milestone M0 & Milestone M1 (Tier-1 Simulated)
- **M0:** Optical calibration target (`targets/m0_cal_target_992px.png`) & 31-feature 2D Spatial-Chromatic MMSE analyzer (`0.382%` 32-ary BER in Tier-1 sim).
- **M1:** Full end-to-end **`25,000-byte` random binary** encoder/decoder (`src/fec_codec.py`, `src/bitzy_lattice.py`, `targets/m1_25kb_704px.png`) passed **10/11 Tier-1 distortion scenarios** with **100.00% exact SHA-256 recovery**.

## Next Step (Awaiting User Approval)
1. **Optional Tier-2 Real iPhone Validation of M0 / M1:** Open `targets/viewer.html` (M0) or `targets/m1_viewer.html` (M1 25 KB) on your `1920 × 1080` screen at 100% zoom, take a single handheld iPhone photo, and share or run `cal_analyze.py` / `bitzy_lattice.py` to record our first Tier-2 real-world data points.
2. **Proceed to Milestone M2 (`50,000 bytes` raw binary):** Activate the `M2_50KB_32ARY` profile (`384 × 384` modules, `784 × 784 px`, Bayer-asymmetric `4R × 4G × 2B` 32-ary constellation, quadrant-adaptive 2D MMSE equalization, and full Tier-1 11-scenario SHA-256 benchmark).
