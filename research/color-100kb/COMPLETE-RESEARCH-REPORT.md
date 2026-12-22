# Complete Research Report: 100 KB in One Static Optical Code

> **Research Attribution:** Conducted and authored by **Gemini Neon Medium** (`ba5eem/mini-apps`, branch `research/color-100kb`, December 2026).  
> **Strict Honesty Policy:** This report strictly separates **Tier-1 (Simulated)** results from **Tier-2 (Real Physical iPhone Camera)** results. Simulated successes are never presented as real-world validation.

---

## 1. Executive Summary & Honest Verdict

### The Mission
Increase the raw, incompressible arbitrary binary capacity of Bitzy's single-frame static optical code from its simulated **8,578-byte** CMY QR baseline to **100,000 bytes (100 KB)** — displayed on a standard `1920 × 1080` screen at normal QR physical dimensions, captured in **one single handheld iPhone photograph**, and reconstructed **100% bit-exact offline** (verified by **SHA-256**).

### Bottom-Line Reality Check (What Worked vs. What Failed)
1. **In Tier-1 Physical Simulation (Python + Calibrated Optical/Bayer Simulator):**
   - We scaled end-to-end exact SHA-256 binary recovery from `25,000 B` (`10/11` scenarios) → `50,000 B` (`10/11`) → `75,000 B` (`9/11`) → **`100,000 B` (`9/11` scenarios inside `1072 × 1072 px ≤ 1080p`)**, plus a real uncompressed **30-app Bitzy HTML bundle (`99,751 B`)**.
   - We proved three genuine physical-layer mechanisms in simulation: **31-feature Quadrant-Blended 2D Spatial-Chromatic MMSE** (`39.5×` BER drop over per-module unmixing; `+1.0 to +2.0 dB` under glare), **Bayer-Direct super-sampled RGGB readout** (`+0.30 to +0.43 dB` on Red/Blue + `1.39×` faster), and **Encoder 2D Laplacian Pre-Emphasis** (`+0.41 to +0.55 dB` free SNR).
   - We confirmed experimentally that **neural networks do not create extra Shannon capacity**: an isolated 2,691-parameter residual MLP (`Bitzy-NeuroPHY`) matched linear Quadrant-MMSE31 (`4/5 PASS`) with only `+0.000 to +0.070 dB` held-out validation gain.
2. **In Tier-2 Real Physical iPhone Hardware Testing (Xcode Standalone App `Bitzy100KBScanner`):**
   - **Result: `0 / 4` PASS (`25 KB`, `50 KB`, `75 KB`, `100 KB` all returned `DECODE FAILED`).**
   - **Honest Assessment:** We have **NOT** achieved a real-world breakthrough yet. Furthermore, the user's critique is valid: despite replacing QR's 177×177 limit with a custom dense lattice, every architecture we implemented (`Bitzy-Lattice`, `Bitzy-Walsh`, `Bitzy-NeuroPHY`) remained anchored to the **same fundamental paradigm — a dense 2D square-module colour checkerboard** — and we jumped straight to a full iPhone app without first running a **real-iPhone optical calibration capture (Tier-2 M0)** to measure the real display-to-iPhone channel, orientation, moiré, and Bayer pixel format!

---

## 2. Existing Bitzy Baseline Analysis

Bitzy (`ba5eem/mini-apps`) packs offline HTML/JS nano-apps (`< 2 KB` each, 1,147 apps) into standalone QR codes:
- **Monochrome QR V40-L (`tools/pack.js`):** Max `2,854 bytes` (Brotli-11 + CRC-16 + base-41 Alphanumeric mode).
- **3-Layer CMY Colour QR (`tools/color.js`, `reader/MiniReader/ColorCode.swift`):** Max `8,578 bytes` **in simulation only** (`tools/color-sim.py`). Real iPhone scans succeeded on smaller `1–2 KB` (`65×65` to `89×89`) codes and often required multi-shot layer caching.
- **Why the Existing 3-Layer CMY QR Cannot Reach 100 KB:**
  1. **QR V40 (`177 × 177`) hard grid wall:** Fitting `100,000 B` at rate-0.75 FEC inside `29,135` data modules requires **`36.6 bits/module`** (`> 4,700` levels/channel — exceeding 24-bit RGB display hardware).
  2. **Post-ISP `capturePhoto()` chroma smoothing & Smart HDR:** Destroys high-frequency colour transitions and warps multi-level intensities.
  3. **Uncompensated Cross-Module Interference (CMI):** In Bitzy's earlier 6-layer (64-colour) test, mild optical blur bled `22–38%` of neighbour intensity across module boundaries, exceeding the `±0.167` 4-PAM decision margin.
  4. **Black-box `CIDetectorTypeQRCode`:** Hard binary thresholding only — throws away `2–3 dB` of soft-decision FEC gain and cannot perform joint 2D spatial-chromatic equalization.

---

## 3. Prior-Art Audit (2013–2026)

| System / Reference | Year / Venue | Max Demonstrated Capacity | Static Single Image? | Ordinary Phone Camera? | Normal QR Size? | Real Photo? | Key Takeaway for Bitzy |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **PCCC / C3B** (Blasinski et al.) | 2013 *IEEE TIP* / US9111186B2 | `~2.5–8.5 KB` | Yes | Yes | Yes | Yes (print) | Establishes 3-layer CMY + $3\times 3$ crosstalk matrix; no spatial CMI equalizer. |
| **HCC2D** (Querini et al.) | 2014 *IEEE TIP* | `11,821 B` (QR V40, 16-col) | Yes | Yes | Yes | Yes | Confirms QR V40 hits an absolute ceiling near `~12 KB`. |
| **HiQ / CUHK-CQRC** (Yang et al.) | 2018 *IEEE TMM* | `8,859 B` (8-col V40-L) | Yes | Yes (iPhone 6s+) | Yes | Yes (5,390 shots) | Identifies **Cross-Module Interference (CMI)**; neighbour modeling cuts BER `>60%`. |
| **JAB Code** (Fraunhofer SIT) | ISO/IEC 23634:2022 | `~4–6 KB` single (`100 KB` needs 61 symbols) | Yes | Yes | **No** at 100 KB | Yes (4/8 col) | Validates embedded palettes + soft LDPC; `64+` colours fail un-equalized. |
| **Multilevel Spectral QR** | 2011–2021 | `23.2 KB` (sim only); `~2–4 KB` real | Yes | Sim only at 23 KB | Yes | **No** at `>8 KB` | Confirms multi-level RGB collapses under blur without 2D equalization. |
| **Optar / Paperbak** | 2007–2020 | `100–200 KB` on A4 | Yes | **No** (flatbed) | **No** (A4) | Flatbed only | Proves periodic interior calibration crosses enable `500×700+` dense grids. |
| **PixNet** (Perli et al.) | 2010 *ACM SIGCOMM* | `~4–8 KB/frame` (`12 Mbps` video) | **No** (Video) | DSLR / Webcam | **No** | Yes | **2D-OFDM** turns optical PSF blur into per-frequency scalar gain; suffers PAPR clipping. |
| **RainBar** (Wang et al.) | 2015 *ICDCS* / 2017 *TMC* | `~1.5–2.5 KB/frame` | **No** (Video) | Yes | **No** | Yes | Interior code locators + perimeter tracking bars reduce geometric drift. |
| **Light Field Messaging** | 2019 *CVPR* | `128 B` (imperceptible) | Yes | Yes | Full image | Yes | Learned Camera-Display Transfer Function (CDTF) bridges sim-to-real radiometry. |
| **StegaStamp** (Tancik et al.) | 2020 *CVPR* | `7 B` net (`100` coded bits) | Yes | Yes | Yes | Yes | Differentiable perturbation pipeline; `10,000×` too small for 100 KB. |
| **DeepCCB-OCC** | 2022 *Appl. Sci.* | `79.1 bps` (video) | **No** (Video) | Yes | Full display | Yes | Complementary-colour video packets; tiny capacity. |
| **2024–2026 Works** (*S2SVLC*, *MoiréComm*, *AquaQR*, *Decimen*) | 2024–2026 | *Decimen*: `~3.1 KB/frame` video | No | Yes | Yes | Yes | *MoiréComm* formalizes LCD-Bayer Moiré; *S2SVLC* models RGB-to-Bayer PSF. |

**Novelty Boundary:** No published system has ever demonstrated `100 KB` of raw arbitrary binary recovered from **one handheld smartphone photograph** of **one compact static code** on an ordinary `1920 × 1080` screen.

---

## 4. Physical & Mathematical Limits

1. **Strict Rank-3 Spectral Limit:** Because an ordinary iPhone camera has 3 broadband Bayer filter classes ($S_R, S_G, S_B$) behind an IR-cut filter, $\text{rank}(\mathbf{H}_c) \le 3$. You cannot create $>3$ independent spectral channels; adding more colours subdivides the 3D RGB radiance cube $[0,1]^3$ and shrinks minimum Euclidean distance.
2. **Spectral Crosstalk Penalty:** Empirical screen-to-camera mixing $\mathbf{H}_c$ has singular values $(1.052, 0.770, 0.658)$, imposing a `2.3–2.8 dB` noise-amplification penalty on zero-forcing unmixing and giving luminance `4.1 dB` more gain than the weakest chrominance axis.
3. **RGGB Bayer Asymmetry:** iPhone sensors have `2×` Green photosites vs. Red and Blue, and Blue (`~450 nm`) suffers worst chromatic aberration and lowest SNR (`~5–6 dB` below Green). Keeping Blue binary (`4R × 4G × 2B`, 32-ary = 5 bits/mod) matches the physical sensor far better than symmetric `4×4×4` 64-ary.
4. **The `1920 × 1080` Display PPI Dichotomy:**
   - **24"–27" Desktop 1080p Monitor (`82–92 PPI`):** A `75 mm` physical square spans only `241–271 px`, requiring `14.3–19.6 coded bits/pixel` — **physically impossible** for handheld 100 KB.
   - **13.3"–15.6" Laptop / Portable 1080p Panel (`141–166 PPI`):** A `1072 × 1072 px` (`520 × 520` @ `2×2 px/mod`) code fits inside 1080p (`~160–190 mm` at `2×2`, or `~80–95 mm` at `1×1 px/mod`) and requires `~4.4–5.0 coded bits/module`, which sits inside theoretical 12 MP Bayer Nyquist bounds (`~4.85 sensor px/mod`) — *provided* Moiré, focus, glare, and geometric registration are controlled.

---

## 5. Five Competing Architectures Evaluated

| # | Architecture | Core Mechanism | Implemented & Benchmarked? | Summary Verdict |
| :-: | :--- | :--- | :---: | :--- |
| **1** | **`Bitzy-Lattice`** | Dense `520×520` 32-ary (`4R×4G×2B`) spatial grid + blur-proof `4×4` pilots + 4-edge calibration ring + Quadrant-Blended 31-feature 2D MMSE + Bayer-Direct readout + Concatenated QC-LDPC(3072,2304) + RS(255,239). | **Yes (M1–M5)** | Best simulated performer (`9/11` at `100 KB`), **failed `0/4` on first real iPhone hardware test** (still a dense square grid!). |
| **2** | **`Bitzy-Walsh`** | `2 × 2` 2D Walsh-Hadamard frequency-domain blocks (`W0..W3`) with optical-MTF water-filling (`R/G: 8-4-4-2 PAM`, `B: 4-2-2-0` dropping diagonal `W3`). | **Yes (M3)** | Tied `Bitzy-Lattice` (`5/6` at `75 KB`), hit the exact same `psf=0.55` defocus wall, ~10–15% slower. |
| **3** | **`Bitzy-NeuroPHY`** | Lightweight pure-NumPy 2,691-param residual MLP (`29 → 48 → 24 → 3`) self-calibrated per capture on top of Quadrant-MMSE31. | **Yes (M4)** | Tied `Bitzy-Lattice` (`4/5` at `100 KB`) with only `+0.000 to +0.070 dB` gain at `+700–920 ms` overhead. Proves ML cannot create Shannon capacity. |
| **4** | **`Bitzy-OFDM`** | Continuous-tone **2D Spatial-Frequency OFDM** tiles (2D-IDFT + cyclic prefix): turns optical PSF blur into per-frequency scalar multiplication rather than square-module ISI. | **Not yet implemented** | High PAPR clipping risk on 8-bit screens, **but genuinely breaks out of square-module grids** — top candidate for out-of-the-box next phase. |
| **5** | **`Bitzy-HexSphere`** | Band-limited continuous **Hexagonal / $D_3$ Sphere-Packed Lattice** (15.5% tighter 2D packing than square grids, lower Moiré beating against rectangular LCD/Bayer grids). | **Not yet implemented** | Strong anti-Moiré & packing geometry; genuinely non-square spatial paradigm. |

---

## 6. Complete Measured Experimental Log (Milestones M0–M5)

### 6.1 Tier-1 Simulated Progression (`Bitzy-Lattice`, Random Incompressible Binary)

| Milestone | Payload (Raw Binary) | Grid & Image Size | Constellation | Tier-1 Pass Rate | Nominal Cal SNR (R, G, B) dB | Nominal Decode Time (Python) | Key Discovery |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **M0** | Channel Audit | `480×480` (`992 px`) | 8/16/32/64-ary | `39.5×` BER drop | `12.2, 14.0, 7.5` | `1.51 s` | `MMSE31` dropped 32-ary BER from `15.09%` (`Lin4`) → **`0.382%`**. |
| **M1** | **`25,000 B`** | `336×336` (`704 px`) | 8-ary (`3 b/mod`) | **`10 / 11`** (`90.9%`) | `10.5, 12.4, 8.2` | `1.10 s` | Blur-proof `4×4` pilots locked `168/168` even at `psf=0.75`. |
| **M2** | **`50,000 B`** | `384×384` (`800 px`) | 32-ary (`4R×4G×2B`) | **`10 / 11`** (`90.9%`) | `13.6, 15.7, 10.9` | `2.09 s` | Outer RS fixed 177 B on `JPEG 4:2:0 Q85`; Quadrant MMSE gained **`+1.57/+1.98/+0.95 dB`** under 20% glare. |
| **M3** | **`75,000 B`** | `456×456` (`944 px`) | 32-ary (`4R×4G×2B`) | **`9 / 11`** (`81.8%`) | `13.7, 15.4, 11.0` | `1.80 s` | Bayer-Direct gained **`+0.30–0.43 dB`** R/B + `1.39×` speedup. `Bitzy-Walsh` tied `5/6`. |
| **M4** | **`100,000 B`** | `520×520` (`1072 px`) | 32-ary (`4R×4G×2B`) | **`9 / 11`** (`81.8%`) | `13.5, 15.0, 10.8` | `2.28 s` | Pre-emphasis (`α=0.25`) gained **`+0.41–0.55 dB`**. `Bitzy-NeuroPHY` tied `4/5` (`+0.00–0.07 dB`). **30 real Bitzy HTML apps (`99,751 B` raw)** PASSED SHA-256. |

*Simulated failure modes across M3 & M4:* Only `3_isp_jpeg420_q85` (4:2:0 chroma subsampling wall) and `5_raw_blur_055` (heavy defocus `psf=0.55 mod`) failed in Tier-1 simulation.

### 6.2 Tier-2 Real Physical iPhone Hardware Test (`2026-12-21`, Milestone M5 App)

We ported `Bitzy-Lattice` into a standalone zero-dependency Xcode app (`research/color-100kb/ios/Bitzy100KBScanner/`, Apple `Accelerate` + `CryptoKit` + `AVCapturePhotoOutput`) with unified SplitMix64 targets in `targets/scan-gallery.html`.

| Capture | Target | Real iPhone Result |
| :--- | :--- | :---: |
| `T2-01` | `M1_25KB_8ARY` (`25,000 B`, `704×704 px`) | **FAIL** (`DECODE FAILED`) |
| `T2-02` | `M2_50KB_32ARY` (`50,000 B`, `800×800 px`) | **FAIL** (`DECODE FAILED`) |
| `T2-03` | `M3_75KB_32ARY` (`75,000 B`, `944×944 px`) | **FAIL** (`DECODE FAILED`) |
| `T2-04` | `M4_100KB_32ARY` (`100,000 B`, `1072×1072 px`) | **FAIL** (`DECODE FAILED`) |

---

## 7. Honest Post-Mortem: Why Tier-2 Failed & Architectural Self-Critique

### A. Concrete Real-World Failure Causes (Sim-to-Real Gap)
1. **Skipped Real-Camera Diagnostics (Tier-2 M0):** We never captured and inspected a single real iPhone photo of `m0_cal_target_992px.png` before building the M5 scanner app. As a result, we flew blind on real-world failure stages (did the Swift `1:1:2:1:1` bullseye finder fail to lock corners? Did `AVCapturePhotoOutput` return a **landscape-oriented** sensor buffer rotated `90°` relative to portrait? Did Bayer CFA layout on the specific iPhone model use `BGGR`/`GRBG` instead of `RGGB`? Did LCD subpixel Moiré destroy the `2×2 px` modules?).
2. **Real iPhone Sensor & Display Physics Missing from Tier-1 Simulator:**
   - **LCD/OLED Subpixel Moiré:** Real `1920 × 1080` panels have physical black-matrix grids and RGB vertical stripes that beat violently against the iPhone's Bayer CFA when focused sharply — our Tier-1 simulator modeled continuous square pixels, not physical subpixel apertures!
   - **Bayer Pattern & Black-Level Pedestal:** iPhone DNG/RAW buffers have a non-zero black level (`~512` out of `4095`), per-channel lens shading maps, and sensor-specific CFA phase (`RGGB` vs `BGGR`/`GRBG`). Normalizing only by `maxVal` without subtracting black level or verifying CFA phase shifts all colour channels.
   - **Handheld Autofocus Hunting & Micro-Shake:** On a dense `336×336` to `520×520` high-frequency pattern, iPhone phase-detect autofocus can hunt or lock slightly off-plane (`psf > 0.55 mod`), instantly collapsing 32-ary decoding.
   - **Zero Diagnostic Telemetry Saved on Failure:** The M5 app only displayed `DECODE FAILED` without saving the failed photo + corner overlay + per-stage error (corners vs. pilots vs. SNR) for inspection.

### B. Deeper Architectural Critique: Still Stuck in the QR Square-Grid Paradigm
The user's observation is spot-on: **`Bitzy-Lattice`, `Bitzy-Walsh`, and `Bitzy-NeuroPHY` are all variations of a dense square-module colour grid** (essentially "hyper-dense colour QR without the QR V40 cap"). Square-module grids suffer from three structural weaknesses on real screens:
1. **Hard Sharp Edges Maximize Moiré & Aliasing:** Sharp `2×2` pixel squares inject infinite harmonics right at the display-to-Bayer Nyquist beating frequency.
2. **Catastrophic Sensitivity to Sub-Module Geometric Drift:** A `0.35`-module registration error on a `520×520` grid smears every single module into its neighbour, causing total cliff failure (`0%` recovery) instead of graceful degradation.
3. **Hard Cliff Instead of Progressive/Hierarchical Capacity:** If focus or distance is slightly suboptimal, the entire `100 KB` decode collapses to zero instead of cleanly revealing the achievable SNR ceiling.

---

## 8. Out-of-the-Box Directions (Beyond Square-Module QR Grids)

If this research continues, we should **stop tweaking square-module grids** and pursue genuinely different optical paradigms — starting with real iPhone telemetry first:

1. **Continuous-Tone 2D Optical OFDM / Spatial-Frequency Multiplexing (`Bitzy-OFDM`):**
   - Instead of sharp square cells, transmit a **smooth, band-limited continuous-tone colour image** synthesized via 2D Inverse FFT (with cyclic prefix tiles).
   - **Why it breaks the QR paradigm:** Optical defocus blur ($h_{\text{PSF}}$) is a **convolution** in space, which becomes a **simple scalar multiplication** in 2D Fourier space! Defocus no longer creates cross-symbol interference — low/mid spatial frequencies remain crystal clear even when slightly out of focus, AND smooth band-limited waves dramatically suppress LCD-Bayer Moiré!
2. **Moiré-Free Band-Limited Hexagonal / Continuous Colour Fields (`Bitzy-HexSphere`):**
   - Replace rectangular square pixels with a **hexagonal lattice** (which has `15.5%` higher packing density and does not align with rectangular LCD/Bayer grids, drastically reducing Moiré fringes) rendered with raised-cosine / Gaussian-windowed smooth pulses rather than hard step edges.
3. **Progressive Multi-Resolution / Wavelet Rateless Encoding (Fountain / RaptorQ):**
   - Encode data across **spatial frequency octaves** (coarse → medium → fine) using a rateless fountain code so that a single photo automatically decodes *whatever capacity the real optics actually supported* (e.g., `18 KB`, `42 KB`, or `100 KB`) rather than suffering an all-or-nothing cliff failure.
4. **Diagnostic-First Real iPhone Capture Tool (Mandatory Step 0 Before Any New Codec):**
   - Before writing another decoder, capture **5 real iPhone RAW + HEIC photos** of a simple multi-frequency chirp/sinusoid + colour-ramp calibration target on the actual target `1920 × 1080` screen, measure the **real 2D optical MTF $M(f_x, f_y)$**, **real Moiré peaks**, and **real per-channel SNR**, and compute the **true empirical Shannon capacity in KB** of that exact screen-to-iPhone pair.

---

## 9. Repository Index (`research/color-100kb/`)

All code, targets, benchmarks, and the standalone Xcode app remain isolated on branch `research/color-100kb` (zero changes to `main` or production Bitzy):
- `COMPLETE-RESEARCH-REPORT.md` — **This unified report**
- `TECHNICAL-PROPOSAL.md` — Full 515-line initial proposal & mathematical derivations
- `PRIOR-ART.md` — Detailed prior-art & patent audit
- `EXPERIMENTS.md` — Chronological Tier-1 (Simulated) & Tier-2 (Real iPhone) log
- `ROADMAP.md` & `NEXT.md` — Milestone tracker
- `src/` — Python codecs & benchmarks (`bitzy_lattice.py`, `bitzy_walsh.py`, `bitzy_neurophy.py`, `fec_codec.py`, `channel_sim.py`, `run_m0_bench.py`–`run_m4_bench.py`)
- `targets/` — Generated PNG targets (`m0`–`m4`) & `scan-gallery.html`
- `ios/Bitzy100KBScanner/` — Standalone Xcode iPhone scanner app (`Bitzy100KBScanner.xcodeproj`)
- `ios/BitzyLatticeKit/` — Standalone SwiftPM library & macOS CLI
