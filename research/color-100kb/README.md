# Bitzy 100 KB Static Optical Code Research

> **Attribution:** Independent technical research and experimental prototypes produced by **Gemini Neon Medium** (December 2026).
>
> **Isolation Notice:** Everything in `research/color-100kb/` is isolated experimental research. It does not modify or replace the production Bitzy app, website, or existing 3-channel CMY QR experiment.

## Documents
- [`TECHNICAL-PROPOSAL.md`](./TECHNICAL-PROPOSAL.md) — Complete technical research proposal (existing architecture audit, prior-art survey, first-principles screen-to-Bayer-camera channel capacity, 5 competing architectures, recommended `Bitzy-Lattice` + `NeuroPHY` system, experimental plan, roadmap, and risks).
- [`PRIOR-ART.md`](./PRIOR-ART.md) — Published research and patent comparisons (2010–2026).
- [`ROADMAP.md`](./ROADMAP.md) — Milestone plan from 8.5 KB baseline to 100 KB.
- [`EXPERIMENTS.md`](./EXPERIMENTS.md) — Measured experimental log (strictly separating **Tier-1 Simulated** from **Tier-2 Real iPhone Photographs**).
- [`GEMINI.md`](./GEMINI.md) — Project rules, constraints, and architecture invariants.
- [`NEXT.md`](./NEXT.md) — Next concrete task.

## Calibration Target (Milestone M0)
To run a real-world **Tier-2 iPhone calibration capture**:
1. Open [`targets/viewer.html`](./targets/viewer.html) on a `1920 × 1080` screen at 100% browser zoom (locks `targets/m0_cal_target_992px.png` to exact `1:1` physical pixels).
2. Take a single handheld iPhone photo (standard HEIC/JPEG and/or Bayer RAW `.dng`).
3. Analyze locally with:
   ```bash
   python3 research/color-100kb/src/cal_analyze.py <your_iphone_photo.jpg>
   ```
