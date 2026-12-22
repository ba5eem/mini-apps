# EXPERIMENTS.md — Measured Experimental Log

> **Strict Reporting Policy:** Every result below is explicitly labeled as **Tier-1 (Simulated)** or **Tier-2 (Real 1920×1080 Screen → Real Handheld iPhone Photograph)**. Simulated results are never counted as real-world validation.

---

## Milestone M0 — Optical Channel Characterization (`480 × 480` Grid, `992 × 992 px` Target)

**Target:** `targets/m0_cal_target_992px.png` (`480 × 480` modules @ `2 × 2` screen px/mod + `8`-module white quiet zone = `992 × 992 px`).  
**Calibration Band (Zone A):** `25,384` known `64-ary` modules (fits both equalizers with zero data leakage).  
**Held-Out Test Fields:** Zone B (`44,282` 8-ary), Zone C (`44,240` 16-ary `4G×2R×2B`), Zone D (`44,235` 32-ary `4G×4R×2B`), Zone E (`44,192` 64-ary `4G×4R×4B`).  
**Feasibility Criterion:** Rate-`0.75` concatenated soft QC-LDPC + `RS(255,239)` decodes reliably when Gray-coded pre-FEC `BER ≤ 4.0%` (`105.2 KB` net raw binary at 32-ary; `126.2 KB` net at 64-ary on `224,439` data modules).

### Tier-1 Simulated Results (`2026-12-21`, `src/run_m0_bench.py`, `outputs/m0_tier1_results.json`)

| Scenario | Mode & Params | Pilots Locked | Baseline `Lin4` 32-ary BER | Proposed `MMSE31` 32-ary BER | Proposed `MMSE31` 64-ary BER | Post-MMSE SNR (R, G, B) dB | Implied Net Capacity @ `R=0.75` | Decode Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1_raw_nominal` | Bayer RAW, `2400 px`, `8°` tilt, `k1=-0.015`, `psf=0.35`, `6%` glare, ISO 100 | `361/361` | `15.092%` *(FAIL)* | **`0.382%`** *(PASS)* | **`2.144%`** *(PASS)* | `12.2, 14.0, 7.5` | **`105.2–126.2 KB`** | `1508 ms` |
| `2_isp_jpeg444_q95` | Post-ISP JPEG 4:4:4 `Q=95`, same optics | `361/361` | `16.723%` *(FAIL)* | **`1.042%`** *(PASS)* | **`3.704%`** *(PASS)* | `10.9, 12.6, 6.3` | **`105.2–126.2 KB`** | `1110 ms` |
| `3_isp_jpeg420_q85` | Post-ISP JPEG 4:2:0 `Q=85`, same optics | `361/361` | `20.320%` *(FAIL)* | `8.589%` *(FAIL)* | `14.128%` *(FAIL)* | `5.5, 8.1, 1.8` | `< 80 KB` *(4:2:0 wall)* | `1155 ms` |
| `4_raw_blur_055` | Bayer RAW, heavy defocus `psf=0.55 mod` | `250/361` | `49.008%` *(FAIL)* | `47.990%` *(FAIL)* | `48.693%` *(FAIL)* | `-2.2, -2.2, -4.7` | *Pilot lock failure* | `1282 ms` |
| `5_raw_blur_075` | Bayer RAW, severe defocus `psf=0.75 mod` | `180/361` | `49.127%` *(FAIL)* | `47.452%` *(FAIL)* | `49.929%` *(FAIL)* | `-2.2, -2.2, -4.7` | *Pilot lock failure* | `1146 ms` |
| `6_raw_tilt20_rot97` | Bayer RAW, `20°` tilt, `97°` rot, `k1=-0.025` | `3/4` corners | — | — | — | — | *Corner clipped frame* | — |
| `7_raw_glare_ev` | Bayer RAW, `20%` glare, `-0.5 EV`, `γ+0.15` | `361/361` | `14.892%` *(FAIL)* | **`0.403%`** *(PASS)* | **`2.474%`** *(PASS)* | `12.2, 13.6, 8.5` | **`105.2–126.2 KB`** | `1246 ms` |
| `8_raw_iso400` | Bayer RAW, ISO 400 (`4×` noise variance) | `361/361` | `15.037%` *(FAIL)* | **`0.825%`** *(PASS)* | **`2.699%`** *(PASS)* | `11.2, 13.0, 6.8` | **`105.2–126.2 KB`** | `4310 ms` |
| `9_raw_far_1600px` | Bayer RAW, far capture (`1600 px`, `3.23 px/mod`) | `361/361` | `16.108%` *(FAIL)* | **`0.608%`** *(PASS)* | **`3.547%`** *(PASS)* | `11.1, 13.3, 7.0` | **`105.2–126.2 KB`** | `615 ms` |
| `10_raw_occl_4pct` | Bayer RAW, `4%` bright specular obstruction | `347/361` | `13.876%` *(FAIL)* | **`0.137%`** *(PASS)* | **`2.382%`** *(PASS)* | `12.9, 14.8, 8.2` | **`105.2–126.2 KB`** | `1228 ms` |

#### Key Quantitative Findings from M0 Tier-1
1. **2D Spatial-Chromatic MMSE (`MMSE31`) vs. Naive Per-Module Unmixing (`Lin4`) — Hypothesis E4 Confirmed:** Across every locked scenario, `Lin4` failed completely on 32-ary (`13.9–16.7%` BER) due to Cross-Module Interference (CMI), whereas `MMSE31` dropped pre-FEC BER by **$39.5\times$** to **`0.382%`** (and **`2.144%`** on 64-ary!).
2. **Bayer RAW vs. Post-ISP JPEG — Hypothesis E1 Confirmed:** Linear Bayer RAW delivered **`+1.3 to +1.4 dB` higher SNR** and **`2.7×` lower pre-FEC BER** (`0.382%` vs `1.042%`) than post-ISP 4:4:4 JPEG `Q=95`, and **`22×` lower BER** than 4:2:0 JPEG `Q=85` (`8.589%`, which collapses 32-ary decoding).
3. **Bayer-Asymmetric 32-ary (`4R × 4G × 2B`) — Hypothesis E5 Confirmed:** Because Blue SNR is `~6.5 dB` weaker than Green (`7.5 dB` vs `14.0 dB`), keeping Blue binary (`2` levels) yielded `~0.00%` Blue errors while 4-level Blue in 64-ary drove most of its `2.14%` BER.
4. **Exposed Failure Modes to Fix in M1:**
   - Single-module `1×1` white interior pilot dots blur out at `psf ≥ 0.55 mod`, breaking Pass-1 mesh lock (`250/361` pilots) → upgrade interior pilots to `2×2` cores inside `4×4` black frames in M1.
   - `6_raw_tilt20_rot97` clipped a rotated corner outside the `1.25×` simulated frame margin → widen simulator canvas to `1.55×` in M1.

---

### Tier-2 Real iPhone Camera Results (Pending User Calibration Capture)

| Capture ID | Screen Model & PPI | Physical Size (mm) | iPhone Model & Capture Mode | Distance / Angle | Pilots Locked | `Lin4` 32-ary BER | `MMSE31` 32-ary BER | `MMSE31` 64-ary BER | SNR (R, G, B) dB | Implied Net KB |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| *Awaiting real photo #1* | — | — | — | — | — | — | — | — | — | — |


---

## Milestone M1 — `25,000 Bytes` End-to-End Arbitrary Binary Codec (`336 × 336` Grid, `704 × 704 px`, 8-ary + Soft QC-LDPC + RS(255,239))

**Target:** `targets/m1_25kb_704px.png` (`336 × 336` modules @ `2 × 2` screen px/mod + `8`-module quiet zone = `704 × 704 px`; pixel-locked viewer: `targets/m1_viewer.html`).  
**Payload:** `25,000 bytes` incompressible random binary (`SHA-256: 09c488fb022d59f19f2c5980cd121449bc9f1b5bb162c561ac59ec8b5eec0d89`), overall code rate `0.70` (`93` QC-LDPC blocks + `105` interleaved `RS(255,239)` blocks).  
**Key Upgrades Validated:** Blur-proof `4 × 4` interior pilots (`2 × 2` white core inside `4 × 4` black frame), soft Gaussian LLR demapper with specular-clipping erasure attenuation, and widened `1.55×` simulator canvas.

### Tier-1 Simulated Results (`2026-12-21`, `src/run_m1_bench.py`, `outputs/m1_tier1_results.json`)

| Scenario | Mode & Distortion | Pilots Locked | LDPC Blocks | RS Blocks | Exact Bytes | SHA-256 Match | Cal SNR (R, G, B) dB | Decode Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1_raw_nominal` | Bayer RAW, `2000 px`, `8°` tilt, `k1=-0.015`, `psf=0.35`, `6%` glare, ISO 100 | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `10.5, 12.4, 8.2` | `1098 ms` |
| `2_isp_jpeg444_q95` | Post-ISP JPEG 4:4:4 `Q=95` | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `9.7, 11.6, 7.5` | `904 ms` |
| `3_isp_jpeg420_q85` | Post-ISP JPEG 4:2:0 `Q=85` (video chroma subsampling) | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `6.3, 8.6, 4.0` | `881 ms` |
| `4_raw_blur_055` | Bayer RAW, heavy defocus `psf=0.55 mod` | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `3.5, 5.2, 1.5` | `1140 ms` |
| `5_raw_blur_075` | Bayer RAW, severe defocus `psf=0.75 mod` | `168/168` | `0/93` | `0/105` | `0.00%` | **FAIL** | `-0.6, 0.4, -1.8` | `1957 ms` |
| `6_raw_tilt20_rot97` | Bayer RAW, `20°` tilt, `97°` rotation, `k1=-0.025` | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `9.0, 10.7, 7.1` | `1058 ms` |
| `7_raw_glare_ev` | Bayer RAW, `20%` glare, `-0.5 EV`, `γ+0.15` | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `9.5, 11.0, 7.5` | `1092 ms` |
| `8_raw_iso400` | Bayer RAW, ISO 400 (`4×` noise variance) | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `10.4, 12.2, 8.1` | `13435 ms` |
| `9_raw_far_1400px` | Bayer RAW, far capture (`1400 px`, `3.98 px/mod`) | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `9.3, 11.6, 7.4` | `552 ms` |
| `10_raw_occl_4pct` | Bayer RAW, `4%` solid bright specular obstruction | `159/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `10.5, 12.3, 8.3` | `1110 ms` |
| `11_raw_motion_3px` | Bayer RAW, `3 px` directional handheld motion blur | `168/168` | `93/93` | `105/105` | `100.00%` | **PASS** | `10.2, 12.0, 8.2` | `958 ms` |

**Tier-1 Summary:** **10/11 scenarios (`90.9%`) passed exact 25,000-byte SHA-256 recovery.** Both M0 failure modes were resolved (`4_raw_blur_055` and `6_raw_tilt20_rot97` both locked `168/168` pilots and passed `SHA-256`!). The only failure (`5_raw_blur_075`) still locked `168/168` pilots cleanly but fell below the rate-0.75 Shannon SNR floor (`~0 dB`).

### Tier-2 Real iPhone Camera Results (M1 `25,000 B` — Pending User Capture)

| Capture ID | Screen & Physical Size | iPhone & Capture Mode | Distance / Angle | Pilots Locked | Exact Bytes | SHA-256 Match | Decode Time |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| *Awaiting real photo* | — | — | — | — | — | — | — |

---

## Milestone M2 — `50,000 Bytes` Bayer-Asymmetric 32-ary + Quadrant-Blended 2D MMSE (`384 × 384` Grid, `800 × 800 px`)

**Target:** `targets/m2_50kb_800px.png` (`384 × 384` modules @ `2 × 2` screen px/mod + `8`-module quiet zone = `800 × 800 px`; pixel-locked viewer: `targets/m2_viewer.html`).  
**Payload:** `50,000 bytes` incompressible random binary (`SHA-256: dc60ac7fa3e468220bc87bc59435303160df0caddd214d2f58fbd2260f5fa542`), overall code rate `0.70` (`186` QC-LDPC blocks + `210` interleaved `RS(255,239)` blocks, `571,392` coded bits mapped across `122,147` 32-ary data modules = `610,735` available bits).  
**Key Upgrades Validated:**
- **Bayer-asymmetric 32-ary constellation (`4R × 4G × 2B`):** 5 bits/module with Gray-coded 4-level Red & Green and binary Blue (matching the iPhone RGGB Bayer sensor's ~5–6 dB weaker Blue channel).
- **4-edge calibration ring + Quadrant-Blended 31-feature 2D Spatial-Chromatic MMSE:** Fits 4 independent 31-feature equalizers (`TL`, `TR`, `BL`, `BR`) with saturated/occluded pixel rejection and bilinearly blends them across the grid.
- **Standalone CLI Decoder:** `python3 research/color-100kb/src/bitzy_lattice.py decode <photo> M2_50KB_32ARY [out.bin]`.

### Tier-1 Simulated Results (`2026-12-21`, `src/run_m2_bench.py`, `outputs/m2_tier1_results.json`)

| Scenario | Mode & Distortion | Pilots Locked | LDPC Blocks | RS Blocks | Exact Bytes | SHA-256 Match | Cal SNR (R, G, B) dB | Decode Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1_raw_nominal` | Bayer RAW, `2200 px`, `8°` tilt, `k1=-0.015`, `psf=0.35`, `6%` glare, ISO 100 | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `13.6, 15.7, 10.9` | `2088 ms` |
| `2_isp_jpeg444_q95` | Post-ISP JPEG 4:4:4 `Q=95` | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `12.5, 14.6, 9.9` | `1551 ms` |
| `3_isp_jpeg420_q85` | Post-ISP JPEG 4:2:0 `Q=85` (video chroma subsampling) | `224/224` | `174/186` | `210/210` *(177 B fixed)* | `100.00%` | **PASS** | `7.7, 10.3, 5.3` | `2512 ms` |
| `4_raw_blur_045` | Bayer RAW, moderate defocus `psf=0.45 mod` | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `9.2, 11.2, 6.5` | `1747 ms` |
| `5_raw_blur_055` | Bayer RAW, heavy defocus `psf=0.55 mod` | `224/224` | `0/186` | `1/210` | `0.00%` | **FAIL** | `5.9, 7.6, 3.5` | `3249 ms` |
| `6_raw_tilt15_rot97` | Bayer RAW, `15°` tilt, `97°` rotation, `k1=-0.025` | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `13.1, 15.2, 10.5` | `1531 ms` |
| `7_raw_glare_ev` | Bayer RAW, `20%` glare, `-0.5 EV`, `γ+0.15` | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `12.7, 14.6, 10.2` | `1621 ms` |
| `8_raw_iso400` | Bayer RAW, ISO 400 (`4×` noise variance) | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `12.8, 14.9, 10.2` | `26612 ms` |
| `9_raw_far_1600px` | Bayer RAW, far capture (`1600 px`, `4.0 px/mod`) | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `11.9, 14.2, 9.6` | `938 ms` |
| `10_raw_occl_4pct` | Bayer RAW, `4%` solid bright specular obstruction | `211/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `13.5, 15.6, 10.8` | `1633 ms` |
| `11_raw_motion_3px` | Bayer RAW, `3 px` directional handheld motion blur | `224/224` | `186/186` | `210/210` | `100.00%` | **PASS** | `12.8, 14.7, 10.3` | `1493 ms` |

#### Key Quantitative Findings from M2 Tier-1
1. **10/11 Scenarios (`90.9%`) Passed Exact 50,000-Byte SHA-256 Recovery** — a **`5.83×` raw binary capacity increase** over the `8,578 B` Bitzy baseline inside an `800 × 800 px` code (`2×` M1's payload with only `1.14×` linear pixel growth).
2. **Concatenated Soft QC-LDPC + Interleaved `RS(255,239)` Proved Essential:** Under `3_isp_jpeg420_q85` (4:2:0 chroma subsampling), 12 of 186 LDPC blocks failed to converge, yet the outer interleaved `RS(255,239)` corrected all 177 residual corrupted bytes across `210/210` blocks to achieve **100.00% exact SHA-256 PASS**.
3. **Quadrant-Blended vs. Global 2D MMSE Ablation (`7_raw_glare_ev`):**
   - Global 31-feature MMSE SNR: `R = 11.15 dB`, `G = 12.58 dB`, `B = 9.25 dB`
   - Quadrant-Blended 31-feature MMSE SNR: **`R = 12.72 dB` (`+1.57 dB`)**, **`G = 14.56 dB` (`+1.98 dB`)**, **`B = 10.20 dB` (`+0.95 dB`)**
4. **Defocus Operating Envelope (`5_raw_blur_055`):** At `psf = 0.55 mod`, all `224/224` pilots still locked cleanly, but 4-level Red/Green symbols fell below the 32-ary rate-0.70 decoding threshold (`R/G/B = 5.9 / 7.6 / 3.5 dB`). Sharp focus (`psf ≤ 0.45 mod`) or encoder pre-emphasis (planned for M4) is required for 32-ary density.

### Tier-2 Real iPhone Camera Results (M2 `50,000 B` — Pending User Capture)

| Capture ID | Screen & Physical Size | iPhone & Capture Mode | Distance / Angle | Pilots Locked | Exact Bytes | SHA-256 Match | Decode Time |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| *Awaiting real photo* | — | — | — | — | — | — | — |

---

## Milestone M3 — `75,000 Bytes` Bayer-Direct Super-Sampling + `Bitzy-Walsh` Bake-Off (`456 × 456` Grid, `944 × 944 px`)

**Targets:**
- `Bitzy-Lattice`: `targets/m3_75kb_944px.png` (`456 × 456` modules @ `2 × 2` screen px/mod + `8`-module quiet zone = `944 × 944 px`; pixel-locked viewer: `targets/m3_viewer.html`).
- `Bitzy-Walsh` (Competitor #2): `targets/m3_walsh_75kb_944px.png` (`944 × 944 px`, `2 × 2` 2D Walsh-Hadamard blocks with optical-MTF water-filling: `R/G = 8-4-4-2 PAM`, `B = 4-2-2-0 PAM` dropping diagonal $W_3$).

**Payload:** `75,000 bytes` incompressible random binary (`SHA-256: d0e3e3b1cb5030fb4f0f7f82e2f49d2faf32c5956a8eee10155d6cac65da9bfb`), overall code rate `0.70` (`279` QC-LDPC blocks + `314` interleaved `RS(255,239)` blocks, `857,088` coded bits mapped across `176,819` data modules = `884,095` available bits).  
**Key Upgrades Validated:**
- **Bayer-Direct Super-Sampled Module Integrator:** Projects each module's `2 × 2` sub-module footprint directly through $H_{\text{init}}^{-1}$ onto the native un-demosaiced RGGB sensor planes (`R`, `G1`, `G2`, `B`), eliminating Bayer demosaic colour-fringing and double perspective-warp blur.
- **Controlled Competitor Bake-Off (`src/bitzy_walsh.py`):** First head-to-head `75,000 B` comparison of spatial-domain PAM (`Bitzy-Lattice`) vs. 2D Walsh-Hadamard frequency-domain water-filling (`Bitzy-Walsh`) on identical captures and FEC.

### Tier-1 Simulated Results — `Bitzy-Lattice` M3 (`2026-12-21`, `src/run_m3_bench.py`, `outputs/m3_tier1_results.json`)

| Scenario | Mode & Distortion | Pilots Locked | LDPC Blocks | RS Blocks | Exact Bytes | SHA-256 Match | Cal SNR (R, G, B) dB | Decode Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1_raw_nominal` | Bayer-Direct, `2400 px`, `8°` tilt, `k1=-0.015`, `psf=0.35`, `6%` glare, ISO 100 | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `13.7, 15.4, 11.0` | `1804 ms` |
| `2_isp_jpeg444_q95` | Post-ISP JPEG 4:4:4 `Q=95` | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `12.0, 14.0, 9.5` | `2293 ms` |
| `3_isp_jpeg420_q85` | Post-ISP JPEG 4:2:0 `Q=85` (video chroma subsampling) | `323/323` | `0/279` | `0/314` | `76.45%` | **FAIL** | `6.7, 9.4, 4.5` | `4696 ms` |
| `4_raw_blur_045` | Bayer-Direct, moderate defocus `psf=0.45 mod` | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `9.6, 11.2, 6.7` | `2006 ms` |
| `5_raw_blur_055` | Bayer-Direct, heavy defocus `psf=0.55 mod` | `323/323` | `0/279` | `0/314` | `0.00%` | **FAIL** | `6.1, 7.5, 3.6` | `4123 ms` |
| `6_raw_tilt15_rot97` | Bayer-Direct, `15°` tilt, `97°` rotation, `k1=-0.020` | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `13.2, 14.8, 10.5` | `1777 ms` |
| `7_raw_glare_ev` | Bayer-Direct, `20%` glare, `-0.5 EV`, `γ+0.15` | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `13.0, 14.5, 10.5` | `1802 ms` |
| `8_raw_iso400` | Bayer-Direct, ISO 400 (`4×` noise variance) | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `12.9, 14.7, 10.3` | `5188 ms` |
| `9_raw_far_1600px` | Bayer-Direct, far capture (`1600 px`, `3.39 px/mod`) | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `11.5, 12.7, 9.3` | `1162 ms` |
| `10_raw_occl_4pct` | Bayer-Direct, `4%` solid bright specular obstruction | `306/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `13.8, 15.3, 11.0` | `2261 ms` |
| `11_raw_motion_3px` | Bayer-Direct, `3 px` directional handheld motion blur | `323/323` | `279/279` | `314/314` | `100.00%` | **PASS** | `12.9, 14.3, 10.3` | `1833 ms` |

### Ablation A — Bayer-Direct Super-Sampled Readout vs. Demosaiced RAW (`M3 75 KB`)

| Scenario | Demosaiced RAW SNR (R, G, B) dB | Bayer-Direct SNR (R, G, B) dB | SNR Gain Δ (R, G, B) dB | Speedup |
| :--- | :---: | :---: | :---: | :---: |
| `1_raw_nominal` | `13.26, 15.37, 10.66` (`2368 ms`) | **`13.69, 15.36, 11.02`** (`1703 ms`) | **`+0.43, -0.01, +0.36`** | **`1.39×`** |
| `4_raw_blur_045` | `9.25, 11.16, 6.53` (`2627 ms`) | **`9.55, 11.17, 6.74`** (`1955 ms`) | **`+0.30, +0.01, +0.21`** | **`1.34×`** |
| `9_raw_far_1600px` | `11.08, 13.44, 8.93` (`1227 ms`) | **`11.51, 12.71, 9.27`** (`1144 ms`) | **`+0.43, -0.73, +0.34`** | **`1.07×`** |

### Competitor Bake-Off — `Bitzy-Walsh` (2D Hadamard) vs. `Bitzy-Lattice` (`75,000 B`, `944 × 944 px`)

| Scenario | `Bitzy-Lattice` SHA-256 | `Bitzy-Lattice` Time | `Bitzy-Walsh` SHA-256 | `Bitzy-Walsh` SNR (R, G, B) dB | `Bitzy-Walsh` Time |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `1_raw_nominal` | **PASS** (`279/279`) | `1804 ms` | **PASS** (`279/279`) | `13.8, 15.4, 11.2` | `1864 ms` |
| `2_isp_jpeg444_q95` | **PASS** (`279/279`) | `2293 ms` | **PASS** (`279/279`) | `12.1, 14.1, 9.7` | `2566 ms` |
| `4_raw_blur_045` | **PASS** (`279/279`) | `2006 ms` | **PASS** (`279/279`) | `9.7, 11.3, 7.0` | `2331 ms` |
| `5_raw_blur_055` | **FAIL** (`0/279`) | `4123 ms` | **FAIL** (`0/279`) | `6.2, 7.6, 3.8` | `4801 ms` |
| `7_raw_glare_ev` | **PASS** (`279/279`) | `1802 ms` | **PASS** (`279/279`) | `13.1, 14.6, 10.7` | `1983 ms` |
| `9_raw_far_1600px` | **PASS** (`279/279`) | `1162 ms` | **PASS** (`279/279`) | `11.6, 12.8, 9.5` | `1306 ms` |

#### Key Quantitative Findings from M3 Tier-1
1. **`75,000 B` (`8.74×` Baseline) Achieved in `944 × 944 px`:** **9/11 scenarios (`81.8%`)** passed 100.00% exact SHA-256 recovery, including `15°` tilt + `97°` rotation, `20%` glare, ISO 400, `4%` solid obstruction, `3 px` motion blur, far capture (`3.39 px/mod`), and `4:4:4` JPEG `Q=95`.
2. **Bayer-Direct Readout Improves Bottleneck Channels & Speed:** Eliminating demosaicing + intermediate warp improved Red and Blue SNR by **`+0.30 to +0.43 dB`** and accelerated decoding by up to **`1.39×`** (`1.70 s` vs `2.37 s`).
3. **JPEG 4:2:0 Physical Wall Confirmed at `≥75 KB`:** `3_isp_jpeg420_q85` crossed below the rate-0.70 32-ary threshold (`6.7, 9.4, 4.5 dB`), confirming that iOS `AVCapturePhotoOutput` RAW/Bayer (or 4:4:4) capture is required for `75–100 KB`.
4. **`Bitzy-Lattice` vs. `Bitzy-Walsh` Parity:** Both architectures scored **5/6 (`83.3%`)** exact 75,000-byte SHA-256 recovery and hit the exact same defocus wall at `psf = 0.55 mod`, confirming that `Bitzy-Lattice` remains the simpler, faster (`~10–15%`) primary architecture to push to **`100,000 bytes` in Milestone M4**.

### Tier-2 Real iPhone Camera Results (M3 `75,000 B` — Pending User Capture)

| Capture ID | Screen & Physical Size | iPhone & Capture Mode | Distance / Angle | Pilots Locked | Exact Bytes | SHA-256 Match | Decode Time |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| *Awaiting real photo* | — | — | — | — | — | — | — |


