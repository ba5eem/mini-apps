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
