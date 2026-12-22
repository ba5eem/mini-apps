# GEMINI.md — Project Rules & Architecture (`research/color-100kb`)

## Mission
Investigate and engineer a single-frame static optical encoding system capable of carrying **100,000 bytes (100 KB) of arbitrary, incompressible binary data** on a standard **1920 × 1080 screen** at normal QR physical dimensions, captured in **one handheld iPhone photograph**, and reconstructed **100% bit-exact offline** (verified by **SHA-256**).

## Strict Non-Negotiable Rules
1. **Isolation:** Never destroy, overwrite, or modify the existing Bitzy implementation (`apps/`, `tools/`, `site/`, `reader/`, root `ROADMAP.md`, root `NEXT.md`, `CLAUDE.md`). All research code, targets, and docs live under `research/color-100kb/`.
2. **Honesty & Scientific Rigour:**
   - Strictly separate **Tier-1 (Simulated)** results from **Tier-2 (Real 1920×1080 Screen → Real iPhone Photograph)** results. Never present simulated results as real-world validation.
   - Never fabricate or extrapolate experimental data.
   - Primary capacity benchmark is **incompressible CSPRNG random binary data** (`/dev/urandom`). Compression is optional transport optimization and must **never** be counted as additional raw optical capacity.
   - Challenge assumptions: if a physical limit prevents 100 KB under a given screen/camera regime, measure and report the true ceiling honestly.
3. **Lightweight Toolchain (8 GB RAM Mac Constraint):**
   - Prefer Python 3, NumPy, OpenCV (`opencv-python-headless`), Pillow, and small vectorized C/NumPy codecs.
   - Avoid bloated neural networks or specialized hardware.
   - Keep competing physical-layer architectures (`Bitzy-Lattice`, `Bitzy-Walsh`, `Bitzy-NeuroPHY`, etc.) cleanly isolated so they can be benchmarked fairly on identical payloads and captures.
4. **Incremental Milestones:** Present measurable results at every milestone and wait for user approval before major architectural changes.

## Directory Layout
- `GEMINI.md` — Project rules and architectural overview (this file).
- `TECHNICAL-PROPOSAL.md` — Complete approved technical research proposal.
- `PRIOR-ART.md` — Prior-art literature, patent, and benchmark comparisons.
- `ROADMAP.md` — Milestone plan from 8.5 KB baseline to 100 KB.
- `EXPERIMENTS.md` — Measured experimental log (Tier-1 Simulated vs. Tier-2 Real iPhone).
- `NEXT.md` — Next concrete actionable task.
- `src/` — Isolated Python encoder, channel simulator, calibration analyzer, and codec prototypes.
- `targets/` — Generated static optical calibration targets and pixel-locked HTML display viewer.
- `outputs/` — Reproducible benchmark JSON logs and diagnostic plots (gitignored if large).

## Core Recommended Architecture (`Bitzy-Lattice` + Modular `NeuroPHY`)
1. **Binary Container:** `Magic (2 B) + Flags (2 B) + Length (4 B) + Reserved (4 B) + Raw Payload (100,000 B) + SHA-256 (32 B)`, stream-whitened with deterministic ChaCha20/PRNG.
2. **Concatenated FEC:** Outer interleaved `RS(255, 239)` over `GF(256)` + Inner rate-`0.76–0.79` Quasi-Cyclic LDPC with BICM bit interleaving.
3. **Optical Grid:** `480 × 480` modules rendered at integer `2 × 2` screen pixels/module (`960 × 960 px` + quiet zone on `1920 × 1080`), with 4 asymmetric concentric corner bullseyes, `12 × 12`-stride interior pilot mesh, and 4-edge De Bruijn `3 × 3`-context calibration ring.
4. **Modulation:** Bayer-matched Asymmetric 32-ary (`4G × 4R × 2B`, 5 bits/module) or 64-ary `D3` lattice (6 bits/module) with Gray coding.
5. **Capture & Receiver:** Single-shot iPhone `AVCapturePhotoOutput` Linear Bayer RAW (or lossless BGRA/HEIC comparison) → piecewise pilot-mesh homography unwarp → Bayer-aware super-sampled extraction → closed-form 31-feature 2D Spatial-Chromatic MMSE equalizer (or plug-in 32k Micro-CNN LLR head) → soft Layered Min-Sum LDPC → outer RS → SHA-256 verification.
