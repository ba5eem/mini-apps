# Technical Research Proposal: 100 KB in One Static Optical Code

**Project:** Ultra-High-Capacity Single-Frame Screen-to-Camera Optical Encoding for Bitzy  
**Date:** 21 December 2026  
**Status:** Proposal for Review and Approval (Zero Code or Repository Changes Executed)

---

## 1. Executive Summary

### 1.1 Understanding of Bitzy and Current State
**Bitzy** (formerly *Mini Reader*, repository `ba5eem/mini-apps`) is an offline-first iOS application and static web ecosystem housing **1,147 self-contained HTML/JavaScript nano apps** (over 1,000 games and ~100+ utilities, each packed under 2 KB) plus 10 larger "Plus" games in `apps/color/`. Unlike conventional QR workflows that encode a URL pointing to a remote server, a Bitzy code *is the application itself*: the iPhone scans the optical code, reconstructs and verifies the application bytes entirely offline, and executes the app inside a network-blocked WebKit sandbox (`WKContentRuleList` in [`PlayerView.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/PlayerView.swift)) with isolated per-app local storage and permissioned hardware bridges.

Today, Bitzy operates two optical encoding tiers:
1. **Production Monochrome Tier (`2,854 bytes` maximum):** [`pack.js`](file:///home/antigravity/ba5eem/mini-apps/tools/pack.js) compresses HTML with Brotli (quality 11), appends a 2-byte CRC-16/CCITT check over the uncompressed HTML, and maps every 2 bytes into 3 characters from a 41-character subset of the QR Alphanumeric alphabet prefixed with `miniapp:`. A single QR Version 40-L symbol ($177 \times 177$ modules) holds up to `2,854 bytes` of packed payload.
2. **Experimental 3-Channel CMY Colour Tier (`8,578 bytes` maximum):** [`color.js`](file:///home/antigravity/ba5eem/mini-apps/tools/color.js) splits the `miniapp:` character stream into three equal-version QR Version $\le 40$-L symbols (`miniapp:3/`, `1/`, `2/`) rendered subtractively in Magenta (absorbs Green), Cyan (absorbs Red), and Yellow (absorbs Blue). On iOS, [`ScannerView.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ScannerView.swift) detects the green-dominant Magenta layer in the live viewfinder, triggers a still capture, and [`ColorCode.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ColorCode.swift) projects the still image onto scalar R, G, and B channels (with heuristic linear cross-channel subtraction filters) for Apple's built-in `CIDetectorTypeQRCode`.

> [!IMPORTANT]
> **Strict Audit of Validated vs. Simulated Results Today:**
> * **Simulated Validation:** The `8,578-byte` ($177 \times 177$ module) maximum has **only** been demonstrated in the synthetic photographic simulator [`color-sim.py`](file:///home/antigravity/ba5eem/mini-apps/tools/color-sim.py) (requiring a $550\text{ px}$ code width in simulated stills for $\ge 90\%$ pass rate; recorded in [`color-tests.json`](file:///home/antigravity/ba5eem/mini-apps/tools/site/color-tests.json)). A 6-layer, 4-intensity-per-channel (`64-colour`, `17,156-byte`) experiment passed on noiseless digital bitmaps (`perfect: true`) and failed completely under mild Gaussian blur ($\sigma = 2\text{ px}$ on $8\text{ px}$ modules) or simulated screen-camera colour crosstalk (`blurred: false`, `camera_colours: false`).
> * **Real iPhone Camera Validation:** Real-world screen-to-iPhone tests documented in [`NEXT.md`](file:///home/antigravity/ba5eem/mini-apps/NEXT.md) and [`TESTING.md`](file:///home/antigravity/ba5eem/mini-apps/reader/TESTING.md) (21 December 2026) have succeeded on **much smaller colour codes**—such as *Orbit* (`1.0 KB`, $65 \times 65$ modules, decoded down to $1\text{ screen pixel/module}$ held close), *Masyu* (`2.0 KB`, $89 \times 89$ modules), and *Orbit Plus*—and even on those moderate grids, single-shot capture frequently recovered only 2 of 3 layers, requiring multi-shot layer caching across retries.

### 1.2 The 100 KB Objective and Headline Scientific Verdict
The mission is to achieve an **$11.66\times$ increase** over the simulated `8,578-byte` ceiling—encoding **$100{,}000\text{ bytes}$ ($800{,}000\text{ bits}$) of arbitrary, incompressible binary data** into **one static image** displayed on a **$1920 \times 1080$ screen** at **normal QR physical dimensions**, captured in **one single handheld photograph** by an **ordinary iPhone camera**, and reconstructed **100% bit-exact offline** (verified by **SHA-256**).

First-principles optical and information-theoretic analysis yields three decisive conclusions:

1. **Impossible within a QR Version 40 ($177 \times 177$) Grid:** Keeping the $177 \times 177$ module count of QR Version 40 requires $\approx 36.6\text{ coded bits/module}$ at rate-$3/4$ FEC—exceeding the entire $24\text{-bit}$ RGB hardware depth of an 8-bit $1920 \times 1080$ display ($> 4{,}700$ intensity levels per colour channel!). **Any 100 KB solution must abandon the $177 \times 177$ QR grid limit and increase spatial module density while keeping physical millimetre dimensions compact.**
2. **Display Pixel Pitch (PPI) Creates a Hard Physical Dichotomy on $1920 \times 1080$ Screens:** Because physical code size $D$ (in mm) and screen resolution ($1920 \times 1080$) are simultaneously constrained, the available screen pixel budget $N_s = D \cdot \text{PPI} / 25.4$ depends directly on display PPI:
   * **Low-PPI $24"\text{–}27"$ Desktop 1080p Monitors ($82\text{–}92\text{ PPI}$):** A $75\text{ mm} \times 75\text{ mm}$ physical square spans only **$241 \times 241$ to $271 \times 271$ screen pixels**, requiring **$14.3\text{–}19.6\text{ coded bits per }1 \times 1\text{ screen pixel}$**. Under realistic handheld optics, Bayer CFA subsampling, and screen glare, **100 KB inside a $75\text{ mm}$ square on a 24"–27" 1080p desktop monitor is physically unrecoverable** (practical ceiling $\approx 25\text{–}45\text{ KB}$). Reaching 100 KB on a 24" 1080p monitor requires either $600\text{–}800\text{ screen px}$ ($165\text{–}220\text{ mm}$, larger than normal QR dimensions) or a laptop/portable 1080p panel.
   * **Standard $13.3"\text{–}15.6"$ Laptop / Portable 1080p Screens ($141\text{–}166\text{ PPI}$):** A normal physical QR footprint of **$85\text{–}115\text{ mm}$** (or up to $145\text{ mm}$ at $900\text{ px}$) provides **$500 \times 500$ to $960 \times 960$ screen pixels**. In this regime, 100 KB requires only **$1.15\text{ to }4.25\text{ coded bits per screen pixel}$** (e.g., **$4.5\text{–}5.7\text{ coded bits per }2 \times 2\text{-pixel module}$** on a $450 \times 450$ to $512 \times 512$ grid), which sits **solidly inside** both the 12 MP / 24 MP / 48 MP iPhone Bayer Nyquist limit and post-equalization SNR bounds.
3. **Achievable Engineering Path (`Bitzy-Lattice` + Modular `NeuroPHY`):** Reaching 100 KB in one real iPhone shot requires replacing five suboptimal components of the current prototype simultaneously:
   * Capture **unprocessed 12/14-bit Linear Bayer RAW** via iOS `AVCapturePhotoOutput` (supported on **all** ordinary iPhones from iPhone XR through iPhone 17, bypassing Apple ISP chroma denoising, Smart HDR tone-mapping, and sharpening halos).
   * Use a **single custom high-density grid ($450 \times 450$ to $512 \times 512$ modules)** with corner fiducials and an **interleaved 2D pilot lattice** for piecewise local homography mesh unwarping (eliminating perspective/lens-distortion drift below $0.08$ modules).
   * Embed a **De Bruijn $3 \times 3$-context pilot ring** to solve in closed form for each photo's exact $3 \times 3$ colour crosstalk matrix $\mathbf{H}_c$ **and** $3 \times 3$ spatial point-spread function (PSF) kernel, cancelling Cross-Module Interference (CMI) via **2D Spatial-Chromatic MMSE Equalization** (with an optional 32k-parameter `CoreML` Micro-CNN LLR plug-in).
   * Use an **Asymmetric / 3D Lattice Colour Constellation** (e.g., 32-ary $4\text{G} \times 4\text{R} \times 2\text{B}$ or 64-ary $D_3$ lattice) matched to the iPhone Bayer sensor's $2\times$ Green photosite advantage and weak Blue MTF.
   * Replace hard-threshold QR Reed-Solomon with **Bit-Interleaved Coded Modulation (BICM)** feeding a **Concatenated Soft-Decision Quasi-Cyclic LDPC (inner) + Interleaved GF($2^8$) Reed-Solomon (outer)** code.

---

## 2. Existing Architecture Analysis

### 2.1 End-to-End Trace of Current Bitzy Colour Encoding and Decoding
Inspection of the repository reveals a clean, tightly coupled two-part pipeline:

1. **Payload Packing ([`pack.js`](file:///home/antigravity/ba5eem/mini-apps/tools/pack.js#L10-L58) & [`MiniApp.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/MiniApp.swift#L164-L212)):**
   * Input HTML is compressed via `zlib.brotliCompressSync` (quality 11) and suffixed with a 2-byte CRC-16/CCITT checksum.
   * Binary byte pairs ($b_{2i}, b_{2i+1} \in [0, 65535]$) are base-converted into radix-41 triplets ($41^3 = 68{,}921 > 65{,}536$) over `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$*+-.`.
   * Because QR Alphanumeric mode packs character pairs into 11 bits ($5.5\text{ bits/char}$), 16 bits of binary payload consume $3 \times 5.5 = 16.5\text{ QR data bits}$ ($96.97\%$ mode efficiency, losing $3.03\%$ relative to raw 8-bit QR Byte mode to preserve URL/Camera-app text safety).

2. **Three-Channel CMY Layering ([`color.js`](file:///home/antigravity/ba5eem/mini-apps/tools/color.js#L10-L63)):**
   * The packed string body (after stripping `miniapp:`) is sliced into three segments prefixed with `miniapp:3/` (Layer 0, Magenta, shorter body by 10 chars to equalize QR length), `1/` (Layer 1, Cyan), and `2/` (Layer 2, Yellow).
   * Three independent QR matrices $\mathbf{M}_0, \mathbf{M}_1, \mathbf{M}_2 \in \{0,1\}^{n \times n}$ are generated at identical QR `version` ($n = 17 + 4v \le 177$) and `errorCorrectionLevel: 'L'` ($\approx 7\%$ error recovery).
   * At each module $(x, y)$, additive sRGB bytes are written by zeroing individual channels:
     $$(R, G, B) = \bigl(255(1 - M_1), \; 255(1 - M_0), \; 255(1 - M_2)\bigr)$$
     producing 8 vertex colours of the sRGB cube (White, Cyan, Magenta, Yellow, Red, Green, Blue, Black). Finder and alignment patterns coincide across all three layers and render as Black/White.
   * Notably, [`color.js`](file:///home/antigravity/ba5eem/mini-apps/tools/color.js#L44-L45) documents that tagging the PNG as Display P3 on 21 December 2026 *degraded* real iPhone decoding because wide-gamut P3 primaries increased cross-channel red leakage into green/cyan on the camera sensor.

3. **iPhone Capture and Channel Separation ([`ScannerView.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ScannerView.swift#L85-L134) & [`ColorCode.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ColorCode.swift#L46-L125)):**
   * Live scanning uses VisionKit's `DataScannerViewController(recognizedDataTypes: [.barcode(symbologies: [.qr])], qualityLevel: .accurate)`. Because NTSC/Rec.709 luminance $Y = 0.2126R + 0.7152G + 0.0722B$ weights Green at $71.5\%$, the live monochrome scanner sees the green-absorbing Magenta layer (`miniapp:3/...`) directly.
   * Recognizing `miniapp:3/` triggers `scanner.capturePhoto()` to avoid 4:2:0 video chroma subsampling.
   * [`ColorCode.read`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ColorCode.swift#L46-L87) generates candidate views (cropping to $1.3\times$ the first layer's bounding box Lanczos-downscaled to $900\text{ px}$ to smooth LCD pixel grid Moiré, downscaled to $2000\text{ px}$, and full resolution).
   * For each missing channel, it applies `CIColorMatrix` using raw channel extraction (`[1,0,0]`, `[0,1,0]`, `[0,0,1]`), fixed heuristic interference-subtraction vectors (`apart`, e.g., `[2, -0.6, -0.6]` and `[2.5, -1.5, 0]` for Red), hard contrast stretching (`gain = 4.0, bias = -1.4`, clipping $\le 35\%$ intensity to black), and large-radius `CIUnsharpMask`, passing each greyscale `CIImage` into Apple's `CIDetectorTypeQRCode`.

### 2.2 Root-Cause Analysis of Capacity and Reliability Bottlenecks

| Bottleneck | Quantitative Cost / Failure Mechanism | Impact on 100 KB Target |
| :--- | :--- | :--- |
| **1. QR Version 40 Grid Ceiling** | Fixed maximum of $177 \times 177 = 31{,}329$ modules ($3{,}688$ reserved for 3 finders, 46 alignment patterns, timing, format/version; $27{,}641$ data+ECC modules). | Caps 1-bit/ch 3-layer raw capacity at $3 \times 2{,}953 = 8{,}859\text{ B}$ (`8,578 B` in base-41). Fatal structural ceiling. |
| **2. Triplicated Function Overhead** | Finder, timing, alignment, format, and quiet-zone modules are repeated identically across R, G, and B instead of shared once. | Wastes $3 \times 3{,}688 = 11{,}064$ channel-modules ($11.8\%$ of symbol area) plus base-41 framing ($3.0\%$). |
| **3. Black-Box `CIDetector` Demodulation** | `CIDetectorTypeQRCode` expects bimodal black/white print contrast, performs internal local thresholding, and outputs hard bits only (zero soft reliability info). | Prevents joint 3D colour classification, spatial PSF equalization, and soft-decision FEC ($2\text{–}3\text{ dB}$ coding loss). |
| **4. Post-ISP `capturePhoto()` Distortion** | `DataScannerViewController.capturePhoto()` delivers an 8-bit post-ISP image after multi-frame Smart HDR, aggressive chroma bilateral denoising, local tone-mapping, and edge haloing. | ISP smooths high-frequency colour transitions much harder than luminance and warps intermediate RGB levels non-linearly. |
| **5. Blind Fixed Matrix Unmixing** | Fixed `apart` vectors (`[2, -0.6, -0.6]`) guess the screen-camera crosstalk matrix without measuring the actual monitor primaries, ambient glare, or white balance. | Causes single-shot layer misses on real iPhones (`2 of 3 layers` in [`TESTING.md`](file:///home/antigravity/ba5eem/mini-apps/reader/TESTING.md#L68-L70)). |
| **6. Uncompensated Cross-Module Interference (CMI) in 6-Layer Test** | In [`color-sim.py`](file:///home/antigravity/ba5eem/mini-apps/tools/color-sim.py#L41-L91), 4 PAM levels $\{0, \frac{1}{3}, \frac{2}{3}, 1\}$ use decision thresholds at $\{\frac{1}{6}, \frac{3}{6}, \frac{5}{6}\}$ (margin $\Delta/2 = 0.167$) and non-Gray binary mapping (`step % 2 == 1` for LSB, which crosses **all three** thresholds!). | Under a $\sigma = 0.25$-module Gaussian blur, corner/interior neighbours bleed $22\text{–}38\%$ of their swing into a module, shifting levels by up to $0.38 > 0.167$ and causing $>20\%$ raw BER on the LSB layer (collapsing QR ECC-L at $>3.5\%$ BER). |

---

## 3. Prior-Art Investigation

To ensure rigorous scientific grounding and avoid claiming established techniques as novel, we audited foundational and recent (2010–2026) optical barcode, steganography, and screen-camera communication literature and patents.

### 3.1 Master Prior-Art Comparison Table

| System / Publication | Max Demonstrated Capacity | Static Single Image? | Ordinary Phone Camera? | Normal QR Physical Size? | Real Photo Decoding? | Special Hardware? | Key Mechanism & Lesson for Bitzy |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **PCCC / C3B** (Blasinski, Bulan, Sharma, *IEEE TIP* 2013; US9111186B2) | **`~2.5–8.5 KB`** ($3\times$ monochrome QR/Aztec; tested $29\times 29$ to dense print at $20\text{–}30\text{ mm}$) | Yes | Yes (iPhone 4 / Android) | Yes ($20\text{–}30\text{ mm}$) | Yes (Print-to-cam) | No | Per-colorant CMY layers + pilot-block or EM physical ink-crosstalk matrix inversion. *Establishes Bitzy's current 3-layer paradigm; lacks CMI equalization.* |
| **HCC2D** (Querini, Grillo, Italiano, *IEEE TIP* 2014; `hcc2d.com`) | **`11,821 bytes`** absolute max (Version 40, 16-colour `HCC2D16`, $4\text{ bits/mod}$) | Yes | Yes ($\ge 8\text{–}12\text{ MP}$ required at max) | Yes ($40\text{–}80\text{ mm}$) | Yes (Print & screen) | No | Preserves QR geometry + perimeter colour reference palettes for dynamic clustering. *Proves QR V40 hits a hard wall at ~11.8 KB even at 16 colours.* |
| **HiQ & CUHK-CQRC** (Yang, Xu, Deng, Loy, Lau, *IEEE TMM* 2018; `arXiv:1704.06447`) | **`8,859 bytes`** (3-layer 8-colour V40-L; `7.7–8.9 KB` decoded in $38\text{–}42\text{ mm}$ print in $<3\text{ s}$) | Yes | Yes (iPhone 6s Plus, 5,390 real captures) | Yes ($30\text{–}60\text{ mm}$) | Yes (Large benchmark) | No | Identifies **Cross-Module Interference (CMI)** in dense codes; uses QDA-CMI / LSVM-CMI + Robust Geometric Transformation + bit randomization. *Crucial proof that CMI modeling cuts BER by $>60\%$.* |
| **JAB Code** (Fraunhofer SIT; BSI TR-03137; **ISO/IEC 23634:2022** & 2026 v3.0 Seal) | **`~4–6 KB`** single primary symbol ($145\times 145$, 8-col); **`~100+ KB`** only via 61 cascaded symbols | Yes | Yes (Desktop/Wasm/Phone) | **No** at 100 KB (needs multi-symbol page) | Yes (4/8 colours; 64+ fails in print) | No | Embedded 8–64 colour calibration cells + interleaving + **soft-decision LDPC** error correction. *Validates soft LDPC + in-symbol palettes; confirms $>8\text{–}16$ un-equalized colours fail.* |
| **Multilevel Spectral QR** (Shimizu 2011; IST Lisbon Thesis 2021) | **`23.2 KB`** (multilevel RGB QR in synthetic $36\text{ dB}$ SNR simulation; **`~2–4 KB`** in real photos) | Yes | Simulated at 23 KB | Yes | **No** at $>8\text{ KB}$ | No | Combines RGB spectral multiplexing + multi-level intensities inside standard QR decoders. *Confirms Bitzy's 6-layer blur failure when CMI is uncompensated.* |
| **Optar / Paperbak** (Twibright Optar; Yuschuk Paperbak 2007) | **`100–200 KB`** (Optar reproducible; Paperbak claims 500 KB on full A4 sheet) | Yes | **No** (Requires 400–600 DPI flatbed scanner) | **No** (Full A4 $210\times 297\text{ mm}$) | Yes (Flatbed scan only) | Flatbed scanner | Dense $3\times 3$-dot ($200\text{ DPI}$) binary lattice with periodic calibration crosses + Reed-Solomon FEC. *Proves periodic interior alignment crosses enable $500 \times 700+$ grids.* |
| **PixNet** (Perli, Ahmed, Katabi, *ACM SIGCOMM* 2010) | **`~4–8 KB/frame`** (`12 Mbps` video stream across full LCD monitor at up to $10\text{ m}$) | **No** (Video stream) | DSLR / Webcam / Phone | **No** (Full monitor) | Yes (Screen-to-cam) | No | **2D-OFDM** with cyclic prefix turns optical PSF blur into scalar frequency gain and perspective into frequency warping + outer RS FEC. *Inspires Architecture 2.* |
| **RainBar** (Q. Wang, M. Zhou, K. Ren, *IEEE ICDCS* 2015 / *TMC* 2017) | **`~1.5–2.5 KB/frame`** (4-colour blocks streamed at high FPS; $+166\text{ B/frame}$ over COBRA) | **No** (Video stream) | Yes (Android / iPhone) | **No** (Full phone/PC screen) | Yes (Screen-to-cam) | No | Corner Trackers ($3\times 3$ color-ringed blocks) + perimeter Tracking Bars + interior black Code Locators cut block localization error dramatically. *Directly informs our interior pilot lattice.* |
| **Light Field Messaging (LFM)** (Wengrowski & Dana, *CVPR* 2019) | **`128 bytes`** (`1,024 bits` hidden imperceptibly in natural display image) | Yes | Yes (Tested across 4 screen-cam pairs, $45^\circ$) | Full image | Yes (1.9 TB real dataset) | No | Learned **Camera-Display Transfer Function (CDTF)** neural simulator bridges digital-to-photographic radiometric gap. *Useful for training pre-distortion, not steganographic payload.* |
| **StegaStamp** (Tancik, Mildenhall, Ng, *CVPR* 2020) | **`12.5 bytes` raw / `7 bytes` net** (`100 bits` total: `56 message + 40 BCH parity` in $400\times 400$ image) | Yes | Yes (Handheld phone photos) | Yes ($50\text{–}100\text{ mm}$) | Yes (Print & screen) | No | Differentiable physical perturbation pipeline (perspective, defocus, motion blur, colour/gamma jitter, JPEG) + STN + CNN. *$10{,}000\times$ too small for 100 KB due to imperceptibility constraint.* |
| **DeepCCB-OCC** (M. T. Kim & B. W. Kim, *Appl. Sci.* 2022) | **`79.1 bps`** (`~3–10 bits/frame` complementary-colour invisible video packets at $90\text{ cm}, 20^\circ$) | **No** (60 Hz to 30 fps video) | Yes | Full display area | Yes | No | YOLO ROI detector + CNN classifier handles display-camera rolling-shutter jitter on complementary colour pairs. *Irrelevant capacity, confirms CNN robustness to angle/lighting.* |
| **2024–2026 Screen-Cam & Color QR Advances** (*S2SVLC* Jul 2025; *MoiréComm* 2025; *Microscale QR* Dec 2025; *AquaQR* Jun 2026; *Decimen* Jul 2026) | *Decimen*: `~3.1 KB/frame` (`190 KB/s` @ 60 fps video); *AquaQR*: 2-bit B/G + LDPC; *Microscale QR*: Raman $15\text{ }\mu\text{m}$ | Only *Microscale QR* (lab) | Yes (except *Microscale QR*) | Yes | Yes | *Microscale QR* uses 2-photon laser + Raman | *MoiréComm* formalizes screen-Bayer Moiré physics; *S2SVLC* (`arXiv:2506.23002`) models RGB888-to-Bayer PSF deblurring; *AquaQR* (`IEEE TMC` 2026) validates lightweight deblurring + homography + soft LDPC on mobile. |

### 3.2 Established Prior Art vs. Potential Novel Contributions by Bitzy
* **Established in Prior Art (Must Not Claim as Novel):**
  * 3-channel CMY/RGB independent barcode superposition and $3 \times 3$ pilot-block linear interference cancellation (*PCCC*, 2013).
  * Embedded colour reference palettes and soft-decision LDPC in polychrome 2D barcodes (*JAB Code / ISO/IEC 23634*, 2022).
  * Statistical modeling of nearest-neighbour Cross-Module Interference (*HiQ*, 2018) and interior alignment crosses/locators (*Optar*, 2007; *RainBar*, 2015).
  * 2D-OFDM screen-camera transmission (*PixNet*, 2010) and differentiable screen-camera channel training (*LFM*, 2019; *StegaStamp*, 2020).
* **Genuinely Novel Engineering Synthesis if Bitzy Achieves 100 KB:**
  * **No published system in the literature has ever demonstrated $100\text{ KB}$ of raw binary recovery from a single handheld smartphone photograph of one compact static code on an ordinary $1920 \times 1080$ display.** Prior single-symbol smartphone barcodes top out around `8.9–11.8 KB` (*HiQ*, *HCC2D*), while `100–200 KB` static codes (*Optar*) required full A4 sheets and mechanical flatbed scanners, and screen-camera systems (*PixNet*, *RainBar*, *Decimen*) relied on multi-frame video streaming.
  * Combining **iOS hardware Linear Bayer RAW single-shot capture** (eliminating ISP nonlinearities on unmodified consumer iPhones), **De Bruijn $3 \times 3$-context pilot-solved joint 2D spatial-chromatic MMSE/neural equalization**, **Bayer-asymmetric 3D colour constellations** ($G \ge R > B$ allocation), and **BICM concatenated QC-LDPC + Reed-Solomon coding** on a $450^2\text{–}512^2$ sub-millimetre mesh-warped grid represents a genuine physical-layer breakthrough in static optical data density.

---

## 4. Physical and Mathematical Analysis

### 4.1 Complete Screen-to-Camera Channel Model (Research Assignment D)
Let $\mathbf{U} \in \{0, \frac{1}{255}, \dots, 1\}^{N_s \times N_s \times 3}$ denote the digital 8-bit sRGB command sent to a square code region of $N_s \times N_s$ pixels on a $1920 \times 1080$ display ($N_s \le 1080$). The physical observation $\mathbf{Y}_{\text{raw}}$ on the iPhone CMOS sensor is governed by the cascade:

$$\mathbf{I}_{\text{scr}}(\mathbf{x}) = \sum_{\mathbf{n} \in \mathbb{Z}_{N_s}^2} \sum_{c \in \{R,G,B\}} \Gamma_c\!\left(U_c[\mathbf{n}]\right) \, \phi_c(\mathbf{x} - p_{\text{scr}}\mathbf{n}) \, \psi(\theta_{\text{view}})$$

$$\mathbf{Y}_{\text{raw}}[\mathbf{m}] = \mathcal{Q}_{b_{\text{adc}}}\!\left( \mathcal{S}_{\text{Bayer}}\!\left[ g_{\text{exp}} \, V(\mathbf{m}) \left( \mathbf{H}_c \, \mathcal{W}_{\mathbf{P}}\!\left(\mathbf{I}_{\text{scr}}\right) + \mathbf{A}_{\text{amb}} \right) * h_{\text{PSF}} \right](\mathbf{m}) + \eta_{\text{shot}}(\mathbf{m}) + \eta_{\text{read}}(\mathbf{m}) \right)$$

where:
1. **Display Subpixel Aperture & EOTF:** $p_{\text{scr}} = 25.4 / \text{PPI}\text{ mm}$ is the screen pixel pitch; $\phi_c(\mathbf{x})$ is the physical subpixel emission aperture (typically three vertical stripes of width $\approx p_{\text{scr}}/3$ with black-matrix dead space); $\Gamma_c(u) \approx u^{2.2}$ is the display electro-optical transfer function; and $\psi(\theta_{\text{view}})$ models off-axis LCD contrast/gamma shift.
2. **Ambient Reflection & Vignetting:** $\mathbf{A}_{\text{amb}}(\mathbf{x})$ is additive specular/diffuse ambient light reflected off the screen glass; $V(\mathbf{m})$ is $\cos^4(\alpha)$ lens vignetting; $g_{\text{exp}}$ is camera exposure gain.
3. **Spectral Mixing Matrix $\mathbf{H}_c \in \mathbb{R}^{3 \times 3}$:** Entry $H_{ij} = \int S_i(\lambda) E_j(\lambda)\,d\lambda$ couples screen primary $j$ into camera Bayer filter $i$.
4. **Geometric Projection $\mathcal{W}_{\mathbf{P}}$:** 8-DOF planar homography $\mathbf{P} \in \mathbb{R}^{3 \times 3}$ composed with radial lens distortion $(1 + k_1 r^2 + k_2 r^4)$.
5. **Optical Blur $h_{\text{PSF}}$:** Convolution of the diffraction Airy disk ($d_{\text{Airy}} = 2.44 \lambda (f/\#) \approx 2.1\text{ }\mu\text{m}$ at $\lambda = 550\text{ nm}, f/1.6$ on iPhone wide lens), defocus circle of confusion $c_{\text{defocus}}$, and handheld micro-tremor during shutter integration ($t_{\text{exp}} \approx 1/120\text{–}1/500\text{ s}$ on a bright $300\text{ cd/m}^2$ screen).
6. **Bayer CFA Sampling $\mathcal{S}_{\text{Bayer}}$:** Standard RGGB mosaic recording **only one colour per sensor photosite** ($25\%$ Red, $50\%$ Green quincunx, $25\%$ Blue).
7. **Sensor Noise & ISP:** $\eta_{\text{shot}} \sim \mathcal{N}(0, \alpha_{\text{shot}} \mu)$ is Poisson photon shot noise, $\eta_{\text{read}}$ is thermal/readout noise, and $\mathcal{Q}_{b_{\text{adc}}}$ is 12/14-bit ADC quantization (followed, in non-RAW mode, by Apple ISP demosaicing, bilateral chroma denoising, Smart HDR local tone mapping, and 8-bit JPEG/HEIC compression).

---

### 4.2 Colour Channel Multiplexing & Rank Proof (Research Assignment A)
**Question:** *Can additional independent optical channels ($>3$) be created using an ordinary iPhone camera and standard display?*

**Proof of Strict Rank-3 Spectral Ceiling:**
Let $E(\lambda) = \sum_{j=1}^{3} x_j E_j(\lambda)$ be the spectral radiance emitted by a screen module with linear primary weights $\mathbf{x} = (x_R, x_G, x_B)^T \in [0,1]^3$. An ordinary iPhone camera employs an IR-cut filter ($\lambda \in [400, 670]\text{ nm}$) and three broadband absorptive dye filters $S_R(\lambda), S_G(\lambda), S_B(\lambda)$. The noiseless linear sensor response is $\mathbf{y} = \mathbf{H}_c \mathbf{x}$. By elementary linear algebra:

$$\text{rank}(\mathbf{H}_c) \le \min\bigl(\dim(\mathcal{E}_{\text{display}}), \, \dim(\mathcal{S}_{\text{camera}})\bigr) = \min(3, 3) = 3$$

Even if an external display used 4+ primaries (e.g., RGBW or quantum-dot multi-primary), projection onto the iPhone's 3 photoreceptor classes collapses metamers onto at most **3 linearly independent colour degrees of freedom per spatial sample**. Conversely, encoding "6 layers" or "16 colours" does **not** add new orthogonal spectral channels; it subdivides the existing 3D vector space $[0,1]^3$ into multi-level amplitude constellations.

**Noise Amplification from Spectral Crosstalk:**
Using Bitzy's empirical screen-to-camera mixing matrix from [`color-sim.py`](file:///home/antigravity/ba5eem/mini-apps/tools/color-sim.py#L45):

$$\mathbf{H}_c = \begin{bmatrix} 0.80 & 0.14 & 0.03 \\ 0.12 & 0.78 & 0.12 \\ 0.03 & 0.14 & 0.80 \end{bmatrix} \implies \mathbf{H}_c^{-1} = \begin{bmatrix} 1.285 & -0.228 & -0.014 \\ -0.196 & 1.352 & -0.196 \\ -0.014 & -0.228 & 1.285 \end{bmatrix}$$

Singular value decomposition yields singular values $\boldsymbol{\sigma}(\mathbf{H}_c) = (1.052, \, 0.770, \, 0.658)$ (condition number $\kappa(\mathbf{H}_c) = 1.599$). Zero-forcing channel inversion amplifies additive sensor noise by $\|\mathbf{H}_{c,i}^{-1}\|_2 = (1.305, \, 1.380, \, 1.305)$, inflicting an unavoidable **$2.31\text{ dB}$ (R, B) to $2.80\text{ dB}$ (G) SNR penalty** relative to hypothetical orthogonal lasers. Furthermore, transforming into the eigen-colour basis $\mathbf{U}^T \mathbf{y}$ (Luminance $Y \approx R+G+B$ with gain $1.052$, Red-Blue opponent $R-B$ with gain $0.770$, and Green-Magenta opponent $2G-R-B$ with gain $0.658$) proves that **luminance carries $4.1\text{ dB}$ higher signal gain than the weakest chrominance axis**!

**RGB vs. CMY Polarity:**
Mathematically, CMY on an emissive screen is simply $\mathbf{x}_{\text{CMY}} = \mathbf{1} - \mathbf{x}_{\text{RGB}}$ (identical Euclidean constellation distances). However, keeping average reflectance/luminance around $50\%$ (balanced constellation) avoids saturating the iPhone's auto-exposure while keeping shutter times fast ($\le 1/200\text{ s}$) to freeze hand motion.

---

### 4.3 Multi-Level Optical Encoding & Distinguishable State Bound (Research Assignment B)
Consider $L$-ary Pulse Amplitude Modulation ($L$-PAM) on a linearised, equalized channel $r = x + z$ with peak swing $A = 0.90$ (after $4\%$ black floor + ambient glare pedestal) and effective residual noise+ISI standard deviation $\sigma_{\text{eff}}$ (incorporating shot noise, read noise, residual crosstalk, and uncancelled neighbour ISI). For uniformly spaced levels, minimum half-distance is $d_{\min}/2 = \frac{A}{2(L-1)}$, giving per-channel symbol error rate:

$$P_{s,\text{ch}} = 2\left(1 - \frac{1}{L}\right) Q\!\left(\frac{A}{2(L-1)\sigma_{\text{eff}}}\right)$$

With a modern rate-$0.75$ soft-decision QC-LDPC code (waterfall threshold around raw bit error rate $\text{BER}_{\text{raw}} \approx 3.5\text{–}4.5\%$, corresponding to Gray-coded symbol error rate $P_{s,\text{ch}} \lesssim 4\%$, i.e., $Q^{-1}(0.025) \approx 1.96$), the maximum reliably recoverable levels per channel $L_{\max}$ and 3D states $M_{\max}$ are:

$$L_{\max}(\sigma_{\text{eff}}) \approx 1 + \frac{A}{3.92\,\sigma_{\text{eff}}}, \qquad C_{\text{Shannon, 3ch}} = \sum_{k=1}^{3} \frac{1}{2}\log_2\!\left(1 + \frac{(\lambda_k A)^2}{12\,\sigma_0^2}\right)$$

| Capture & Processing Regime | Effective Post-Eq $\sigma_{\text{eff}}$ | Effective Channel SNR | Shannon Capacity ($3\text{ ch}$) | Practical Levels/Ch ($P_s \le 4\%$) | Practical 3D States $M$ (Coded Bits/Mod) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Un-equalized Post-ISP JPEG** (*Bitzy today*) | $0.090\text{–}0.130$ | $7.0\text{–}10.2\text{ dB}$ | $4.0\text{–}5.3\text{ bits}$ | $L = 2\text{ (binary)}$ | **$M = 8$ ($3.0\text{ bits}$)** |
| **Equalized Post-ISP Still** (Pilot 2D MMSE + LUT) | $0.055\text{–}0.075$ | $11.0\text{–}13.5\text{ dB}$ | $5.6\text{–}6.9\text{ bits}$ | $L \approx 3\text{–}4$ ($4\times 3\times 2$ to $4^3$) | **$M = 16\text{–}32$ ($4.0\text{–}5.0\text{ bits}$)** |
| **Linear Bayer RAW + Pilot 2D MMSE** ($\kappa \ge 4.5\text{ px/mod}$) | $0.032\text{–}0.048$ | $14.7\text{–}18.2\text{ dB}$ | $7.4\text{–}9.1\text{ bits}$ | $L \approx 4\text{–}6$ ($4\times 4\times 2$ to $4\times 4\times 4$) | **$M = 32\text{–}64$ ($5.0\text{–}6.0\text{ bits}$)** |
| **Ideal Close-Macro RAW Benchtop Limit** ($\kappa \ge 7\text{ px/mod}$) | $0.018\text{–}0.028$ | $19.4\text{–}23.2\text{ dB}$ | $9.7\text{–}11.6\text{ bits}$ | $L \approx 8\text{–}10$ | **$M = 128\text{–}256$ ($7.0\text{–}8.0\text{ bits}$)** |

**Critical Physical Insight — Bayer Asymmetry:** On an iPhone RGGB CMOS sensor, Green has **twice** the spatial sampling density of Red and Blue, highest quantum efficiency, and sharpest lens focus, whereas Blue ($\sim 450\text{ nm}$) suffers worst chromatic aberration, lowest display radiance stability, and highest shot noise ($\sigma_{\text{eff},B} \approx 1.45\,\sigma_{\text{eff},G}$). Therefore, an **asymmetric constellation** such as **$4\text{G} \times 4\text{R} \times 2\text{B} = 32\text{ states}$ ($5\text{ bits/module}$)** or a **sphere-packed $D_3$ / $A_3$ 3D lattice** in whitened camera space outperforms naive $4 \times 4 \times 4$ cubic RGB by **$2.1\text{–}3.4\text{ dB}$** in minimum Euclidean distance!

---

### 4.4 Spatial and Subpixel Encoding Analysis (Research Assignment C)
Can tiny screen regions encode multiple bits via internal spatial structure rather than flat single-colour squares?
1. **Direct Subpixel Addressing ($1/3\text{-pixel}$ RGB LCD stripes):** **Physically fragile and rejected.** A $1920 \times 1080$ monitor can use vertical RGB stripes (IPS), vertical BGR stripes (many VA panels), or non-stripe subpixel layouts (OLED), and any non-100% OS/browser scaling destroys subpixel registration. Worse, when the camera resolves individual $p_{\text{scr}}/3$ subpixels, spatial beating between the LCD subpixel pitch and the iPhone's RGGB Bayer grid generates intense **chromatic Moiré fringes**—a phenomenon Bitzy already encountered empirically in [`ColorCode.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ColorCode.swift#L100-L101).
2. **Structured $2 \times 2$ Macro-Cells vs. $1 \times 1$ Equalized Grids:** Consider a $2 \times 2$ screen-pixel macro-cell ($4$ pixels). By Parseval's theorem, transforming those 4 pixels via the orthogonal $2 \times 2$ **Walsh-Hadamard basis** $\{\mathbf{W}_0\text{ (DC)}, \mathbf{W}_x\text{ (vertical edge)}, \mathbf{W}_y\text{ (horizontal edge)}, \mathbf{W}_{xy}\text{ (checkerboard)}\}$ reveals the exact spatial-frequency trade-off:
   * The optical MTF $M(f_x, f_y) = |\mathcal{F}\{h_{\text{PSF}}\}|$ passes $\mathbf{W}_0$ with gain $1.0$, attenuates cardinal edges $\mathbf{W}_x, \mathbf{W}_y$ (at $f = \frac{1}{2 p_{\text{scr}}}$) by $M(0.5) \approx 0.45\text{–}0.70$, and attenuates the diagonal checkerboard $\mathbf{W}_{xy}$ (at $f = \frac{\sqrt{2}}{2 p_{\text{scr}}}$) by $M(0.707) \approx 0.20\text{–}0.45$.
   * Crucially, $\mathbf{W}_x, \mathbf{W}_y, \mathbf{W}_{xy}$ have **strictly zero local mean**, making them immune to additive screen glare $\mathbf{A}_{\text{amb}}$! However, information-theoretically, allocating $(b_0, b_x, b_y, b_{xy})$ bits across the four Walsh modes of $230{,}400$ macro-cells ($960 \times 960$ screen px) is **mathematically isomorphic** to water-filling across spatial frequencies, bounded by the exact same 2D Space-Bandwidth-SNR integral derived below.

---

### 4.5 Minimum Optical States Required & Display-PPI Feasibility Matrix (Research Assignment D)
To deliver **$100{,}000\text{ bytes} = 800{,}000\text{ net bits}$** plus a 32-byte SHA-256 digest and 8-byte header ($B_{\text{net}} = 800{,}320\text{ bits}$), let the symbol occupy $N_m \times N_m$ modules (with $7\%$ reserved for corner fiducials, De Bruijn calibration ring, and sparse interior pilot lattice, leaving $N_{\text{data}} = 0.93\,N_m^2$ payload modules) protected by FEC of code rate $R_c \in \{0.85, 0.75, 0.67\}$:

$$b_{\text{mod}} = \frac{B_{\text{net}}}{R_c \cdot N_{\text{data}}}, \qquad M_{\min} = 2^{b_{\text{mod}}}, \qquad L_{\text{sym/ch}} = 2^{b_{\text{mod}}/3}$$

#### Table 4.1: Minimum Distinguishable Optical States Required for 100,000 Bytes

| Module Grid $N_m \times N_m$ | Data Modules ($N_{\text{data}}$) | Screen Pixels @ $2\times 2\text{ px/mod}$ ($1\times 1\text{ px}$) | Coded Bits/Mod ($R_c = 0.75$) | Min Optical States $M_{\min}$ ($R_c = 0.75$) | Equiv. Levels/Ch $L_{\min}$ | Camera Pixels/Mod (Code $= 2500\text{ px}$ in 12 MP) | Physical Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **$177 \times 177$** *(QR V40)* | $29{,}135$ | $354\times 354$ ($177^2$) | **$36.63\text{ bits}$** | **$1.08 \times 10^{11}$** | **$4{,}733$** | $14.1\text{ px}$ | **IMPOSSIBLE** ($>24\text{-bit}$ RGB screen limit) |
| **$256 \times 256$** | $60{,}948$ | $512\times 512$ ($256^2$) | **$17.51\text{ bits}$** | **$186{,}428$** | **$57.1$** | $9.77\text{ px}$ | **IMPOSSIBLE** (Needs $>35\text{ dB}$ post-eq SNR) |
| **$320 \times 320$** | $95{,}232$ | $640\times 640$ ($320^2$) | **$11.21\text{ bits}$** | **$2{,}361$** | **$13.3$** | $7.81\text{ px}$ | **UNLIKELY** (Needs $\sim 23\text{ dB}$ post-eq SNR) |
| **$360 \times 360$** | $120{,}528$ | $720\times 720$ ($360^2$) | **$8.85\text{ bits}$** | **$463$** | **$7.73$** | $6.94\text{ px}$ | **MARGINAL** (Benchtop macro RAW only) |
| **$400 \times 400$** | $148{,}800$ | $800\times 800$ ($400^2$) | **$7.17\text{ bits}$** | **$144$** *(128 @ $R_c=0.77$)* | **$5.24$** | $6.25\text{ px}$ | **BORDERLINE FEASIBLE** (High-SNR RAW + ML) |
| **$450 \times 450$** | $188{,}325$ | $900\times 900$ ($450^2$) | **$5.67\text{ bits}$** | **$51 \rightarrow 64$** ($6\text{ b}$) | **$3.70 \rightarrow 4$** | $5.56\text{ px}$ | **FEASIBLE** ($64$-ary + RAW + 2D MMSE) |
| **$480 \times 480$** | $214{,}272$ | $960\times 960$ ($480^2$) | **$4.98\text{ bits}$** | **$32$** ($5\text{ b}$) | **$3.17$** ($4\times 4\times 2$) | $5.21\text{ px}$ | **SWEET SPOT** (Asymmetric 32-ary, $2\times 2\text{ px/mod}$) |
| **$512 \times 512$** | $243{,}793$ | $1024\times 1024$ ($512^2$) | **$4.38\text{ bits}$** | **$21 \rightarrow 32$** ($5\text{ b}$) | **$2.75$** | $4.88\text{ px}$ | **SWEET SPOT** ($114\text{ KB}$ net @ 32-ary, $R_c=0.75$) |
| **$600 \times 600$** | $334{,}800$ | N/A ($>1080$) ($600^2$) | **$3.19\text{ bits}$** | **$9.1 \rightarrow 16$** ($4\text{ b}$) *(8 @ $R_c=0.80$)* | **$2.09$** | $4.17\text{ px}$ | **FEASIBLE AT $1\times 1\text{ px/mod}$** (Moiré risk!) |

#### Table 4.2: Physical Code Size vs. $1920 \times 1080$ Display PPI Compatibility
Because $1920 \times 1080$ displays span a $4\times$ range of pixel densities, Table 4.2 maps physical QR widths ($75\text{ mm}$, $100\text{ mm}$, $125\text{ mm}$, $150\text{ mm}$) directly to screen pixel budgets:

| $1920 \times 1080$ Display Class | PPI (Pixel Pitch) | $75\text{ mm}$ Square | $100\text{ mm}$ Square | $125\text{ mm}$ Square | $150\text{ mm}$ Square | 100 KB Feasibility Assessment |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **6.7" 1080p Smartphone** | $329\text{ PPI}$ ($0.077\text{ mm}$) | $971\times 971\text{ px}$ | *(Max $83\text{ mm} = 1080\text{ px}$)* | — | — | **Highly Feasible** at $75\text{ mm}$ ($480^2$ @ $2\times 2\text{ px}$) |
| **13.3" 1080p Laptop** | $166\text{ PPI}$ ($0.153\text{ mm}$) | $489\times 489\text{ px}$ | $652\times 652\text{ px}$ | $816\times 816\text{ px}$ | $980\times 980\text{ px}$ | **Feasible** at $90\text{–}145\text{ mm}$ ($1\times 1$ or $2\times 2\text{ px}$) |
| **14.0" 1080p Laptop** | $157\text{ PPI}$ ($0.161\text{ mm}$) | $465\times 465\text{ px}$ | $619\times 619\text{ px}$ | $774\times 774\text{ px}$ | $929\times 929\text{ px}$ | **Feasible** at $95\text{–}150\text{ mm}$ |
| **15.6" 1080p Laptop** | $141\text{ PPI}$ ($0.180\text{ mm}$) | $417\times 417\text{ px}$ | $556\times 556\text{ px}$ | $694\times 694\text{ px}$ | $833\times 833\text{ px}$ | **Feasible** at $100\text{–}155\text{ mm}$ |
| **24.0" 1080p Desktop Monitor** | $91.8\text{ PPI}$ ($0.277\text{ mm}$) | **$271\times 271\text{ px}$** | **$361\times 361\text{ px}$** | $452\times 452\text{ px}$ | $542\times 542\text{ px}$ | **Impossible at $75\text{ mm}$**; requires $\ge 135\text{–}220\text{ mm}$ |

**Camera & Bayer Sampling Verification:**
On a standard **12 MP iPhone sensor ($4032 \times 3024$)** where the square code fills $83\%$ of the short sensor axis ($2500 \times 2500$ sensor pixels), a $480 \times 480$ module grid provides **$5.21 \times 5.21 \approx 27.1$ sensor photosites per module** ($\approx 6.8$ Red, $13.6$ Green, and $6.8$ Blue physical Bayer photosites per module)—exceeding the 2D Nyquist sampling threshold ($\ge 2 \times 2 = 4$ same-colour photosites/module) with comfortable margin against perspective foreshortening up to $25^\circ$. On **iPhone 15/16/17 (24 MP / 48 MP capture modes)**, luminance spatial oversampling doubles again to $10.4 \times 10.4$ photosites per module.

---

### 4.6 Machine-Learning-Assisted Decoding Analysis (Research Assignment E)
By Shannon's Data Processing Inequality ($I(\mathbf{X}; \hat{\mathbf{X}}) \le I(\mathbf{X}; \mathbf{Y}_{\text{raw}})$), **neural networks cannot create physical information capacity** that was destroyed by optical diffraction, Bayer aliasing, or photon shot noise. However, conventional barcode pipelines lose $4\text{–}7\text{ dB}$ of available channel capacity through heuristic suboptimality (separating demosaicing, unmixing, sharpening, and hard thresholding).

| ML Technique | Scientific Evaluation for 100 KB Target | Resource Fit (8 GB Mac & Offline iPhone) |
| :--- | :--- | :--- |
| **1. End-to-End Neural FEC** *(StegaStamp FC/CNN style)* | **Rejected.** Scales as $O(B^2)$ for blocklength $B = 800{,}000\text{ bits}$; cannot approach sparse-graph LDPC/Polar codes which operate within $0.5\text{ dB}$ of Shannon capacity with rigorous guarantees. | Infeasible on 8 GB RAM. |
| **2. Tiny Local Spatial-Chromatic LLR Equalizer (`Micro-CNN`)** | **High Value.** A 3-layer convolutional network ($5\times 5\times 3$ input window of module + 24 neighbours $\rightarrow 32\text{k}$ params $\rightarrow b_{\text{mod}}$ soft bit LLRs) jointly learns nonlinear 2D PSF deconvolution, Bayer demosaicing residuals, and sRGB clipping curvature. | Trains in $<10\text{ min}$ on 8 GB Mac CPU/MPS; runs $230\text{k}$ modules in **$<35\text{ ms}$** on iPhone Neural Engine (`CoreML`). |
| **3. Pilot-Conditioned Domain Adaptation (FiLM / Ridge Head)** | **Critical Enabler.** Prevents overfitting to one monitor/phone pair: the embedded pilot ring extracts a per-photo channel descriptor that adapts the final linear/FiLM layer **at scan time in $<5\text{ ms}$**. | Zero heavy runtime memory ($<5\text{ MB}$). |
| **4. Differentiable Constellation & Pre-Emphasis Optimization** | **Moderate-to-High Value.** Offline optimization of the 32/64-colour constellation coordinates and $3\times 3$ display pre-sharpening filter through a differentiable screen-Bayer forward model maximizes post-channel $d_{\min}$. | Offline one-time optimization ($<2\text{ min}$ in PyTorch/NumPy). |

---

## 5. Five Competing Technical Architectures

Below are five fundamentally distinct physical-layer architectures—differing in modulation domain (spatial lattice vs. 2D Fourier subcarriers vs. zero-mean orthogonal micro-patterns vs. differentiable neural modem vs. hierarchical superposition SIC)—evaluated on identical hardware constraints ($1920 \times 1080$ display, single iPhone photograph, offline decoding).

---

### Architecture 1: `Bitzy-Lattice` — Pilot-Equalized High-Density 3D Asymmetric Chromatic Matrix + Linear Bayer RAW + Soft QC-LDPC/RS
1. **Encoding Mechanism:** Replaces QR entirely with a single $480 \times 480$ module matrix rendered at $2 \times 2$ screen pixels/module ($960 \times 960\text{ px}$; or adaptive $540 \times 540$ at $1\times 1\text{ px}$ for smaller physical screens). Payload bits are whitened, outer-encoded with interleaved $\text{RS}(255, 239)$ over $\text{GF}(2^8)$, inner-encoded with rate-$0.78$ Quasi-Cyclic LDPC, bit-interleaved (BICM), and Gray-mapped onto an **Asymmetric 32-ary ($4\text{G} \times 4\text{R} \times 2\text{B} = 5\text{ bits/mod}$) or 64-ary $D_3$-Lattice ($6\text{ bits/mod}$)** colour constellation. Four concentric corner fiducials, an interior $12 \times 12$-stride sparse pilot grid, and a 576-module **De Bruijn $3 \times 3$-context calibration ring** are embedded.
2. **Theoretical Capacity:** $230{,}400 \text{ modules} \times 5\text{ bits} = 1{,}152{,}000\text{ bits}$ (`144.0 KB` raw at 32-ary; `172.8 KB` raw at 64-ary).
3. **Practical Recoverable Capacity:** After $6.5\%$ structural/pilot overhead ($215{,}424$ data modules) and concatenated FEC rate $R_{\text{tot}} = 0.78 \times \frac{239}{255} = 0.731$:
   * At **32-ary ($5\text{ b/mod}$)**: **$98{,}420\text{ bytes}$** (reaches **$103{,}100\text{ bytes}$** at $R_{\text{tot}} = 0.766$, or **$111{,}600\text{ bytes}$** on a $512 \times 512$ grid = $1024 \times 1024\text{ px}$).
   * At **64-ary ($6\text{ b/mod}$)** on a compact $448 \times 448$ grid ($896 \times 896\text{ px}$): **$109{,}800\text{ bytes}$** net.
4. **Expected Failure Modes:** Local specular screen reflection saturating $>15\%$ of the code area; camera held so far back that code spans $< 1{,}800\text{ sensor px}$ (causing Bayer chroma aliasing); severe out-of-focus blur ($\sigma_{\text{PSF}} > 0.85$ module widths) where MMSE deconvolution noise enhancement exceeds LDPC threshold.
5. **Physical Limitations:** Requires $\ge 450 \times 450$ modules ($\approx 900 \times 900$ screen pixels for Moiré-free $2 \times 2\text{ px/mod}$ rendering), constraining physical code size on low-PPI desktop monitors (Table 4.2).
6. **iPhone Camera Compatibility:** **100% compatible with all ordinary iPhones (XR–17)** using `AVCapturePhotoOutput` 12 MP Linear Bayer RAW (and benefits further from 24/48 MP on iPhone 15–17).
7. **Implementation Complexity:** **Medium.** Pure linear algebra (homography mesh, closed-form $27$-tap ridge-regression Wiener equalizer, lookup-table LLR demapper, layered Min-Sum LDPC + RS). Zero neural frameworks required.
8. **Relevant Prior Art:** Synthesizes *HiQ* (CMI modeling), *JAB Code* (ISO/IEC 23634 soft LDPC + palettes), *RainBar*/*Optar* (interior alignment grid), and wireless BICM MIMO equalization.
9. **Why Better Than Current Bitzy:** Eliminates QR V40's $177 \times 177$ ceiling, eliminates $3\times$ redundant finders, bypasses iOS ISP chroma destruction via Bayer RAW, cancels neighbour blur via 2D MMSE equalization, protects weak Blue SNR via asymmetric constellations, and gains $\sim 3\text{ dB}$ via soft LDPC.

---

### Architecture 2: `Bitzy-OFDM` — 2D Spatial-Frequency Multicarrier Optical OFDM Tiles
1. **Encoding Mechanism:** Continuous-tone frequency-domain synthesis (no discrete colour squares). The $960 \times 960$ display square is tiled into $30 \times 30 = 900$ blocks of $32 \times 32$ screen pixels. Each block encodes data onto Hermitian-symmetric **2D-IFFT / 2D-DCT spatial frequency subcarriers** $(k_x, k_y)$ across decorrelated $(Y, C_o, C_g)$ colour axes, surrounded by a $2\text{-pixel}$ cyclic prefix ($28 \times 28$ active transform core) so optical PSF convolution becomes exact diagonal complex multiplication $Y[k_x, k_y] = H[k_x, k_y] X[k_x, k_y] + Z[k_x, k_y]$. Bit loading uses **2D Water-Filling** (64-QAM on low spatial frequencies, 16-QAM on mid frequencies, 4-QAM near cutoff, pilot tones on sparse lattice frequencies) protected by global LDPC.
2. **Theoretical Capacity:** $\approx 165\text{ KB}$ raw across $900$ tiles under linear AWGN + Gaussian MTF at $18\text{ dB}$ SNR.
3. **Practical Recoverable Capacity:** **`60–92 KB` net** (reaching `100 KB` is marginal and fragile).
4. **Expected Failure Modes:** **Peak-to-Average Power Ratio (PAPR) clipping** on $[0, 255]$ display bounds combined with imperfect display gamma ($\gamma \neq 2.2$) creates broadband intermodulation noise across all QAM subcarriers; sub-tile perspective shear breaks 2D-FFT orthogonality (inter-carrier interference) unless per-tile projective unwarping is accurate to $<0.1\text{ px}$.
5. **Physical Limitations:** Non-negativity and bounded dynamic range $[0,1]^3$ of incoherent optical intensity force DC bias + PAPR backoff of $6\text{–}9\text{ dB}$ (just as in DCO-OFDM LiFi), sacrificing half the multi-level SNR advantage.
6. **iPhone Camera Compatibility:** **Strictly requires Linear Bayer RAW**; post-ISP local tone-mapping and edge sharpening introduce severe harmonic distortion across 2D-FFT bins.
7. **Implementation Complexity:** **High.** Sub-pixel per-tile perspective rectification, iterative clipping-noise cancellation, pilot phase-ramp tracking, and 2D FFT/DCT soft-QAM demapping.
8. **Relevant Prior Art:** *PixNet* (Perli et al., *SIGCOMM* 2010), *SDMT* (Spatial Discrete Multitone OCC), DCO-OFDM visible light communication.
9. **Why Better Than Current Bitzy:** Naturally diagonalizes arbitrary isotropic or anisotropic camera defocus blur without spatial matrix inversion and gracefully degrades capacity across distance via frequency water-filling.

---

### Architecture 3: `Bitzy-Walsh` — Zero-Mean Differential Walsh-Hadamard Spatial-Chromatic Micro-Tiles
1. **Encoding Mechanism:** Divides a $960 \times 960$ screen region into $480 \times 480 = 230{,}400$ macro-cells of $2 \times 2$ screen pixels (or $320 \times 320$ cells of $3 \times 3$ pixels). Rather than modulating absolute RGB levels, each $2 \times 2$ cell encodes:
   * **3 bits in Chromaticity Ratio** of the cell mean $\mathbf{W}_0$ (hue/saturation direction on the normalised chromaticity simplex $(R,G,B)/(R+G+B)$, invariant to local brightness scaling!), plus
   * **3–4 bits in Zero-Mean Internal Spatial Micro-Patterns** using Spatial Index & Polarity Modulation over the orthogonal Haar/Walsh edge patterns $\{\pm\mathbf{W}_x, \pm\mathbf{W}_y, \pm\mathbf{W}_{xy}\}$ in luminance and Red-Green opponent channels.
2. **Theoretical Capacity:** $230{,}400 \text{ cells} \times 6.5\text{ bits/cell} \approx 187.2\text{ KB}$ raw.
3. **Practical Recoverable Capacity:** **`70–102 KB` net** under sharp close-range focus ($\ge 6\text{ camera px}$ per $2 \times 2$ macro-cell, i.e., $\ge 2{,}900\text{ sensor px}$ across code on 12/24/48 MP iPhone); drops to **`40–55 KB`** under slight hand defocus.
4. **Expected Failure Modes:** Because internal micro-edges toggle every **single screen pixel** ($1\text{ px}$ half-period!), even modest optical defocus crushes $\mathbf{W}_{xy}$ and $\mathbf{W}_x$ contrast; furthermore, vertical RGB LCD subpixel stripes introduce directional asymmetry (a vertical $\mathbf{W}_x$ black-white transition places Red next to Blue subpixels differently than a horizontal $\mathbf{W}_y$ transition!).
5. **Physical Limitations:** Operates at the absolute Nyquist frequency of the $1920 \times 1080$ display ($0.5\text{ cycles/screen-pixel}$), making it highly sensitive to camera MTF roll-off and Bayer demosaicing artifacts.
6. **iPhone Camera Compatibility:** Works best on **iPhone 15/16/17 24 MP / 48 MP modes** where luminance sampling easily resolves $1\text{-pixel}$ internal screen edges; borderline on older 12 MP iPhones unless held close to fill the frame.
7. **Implementation Complexity:** **Medium.** Fast $2 \times 2$ Hadamard matched-filter correlation + chromaticity normalization + soft LDPC.
8. **Relevant Prior Art:** Optical Spatial Modulation (*OSM* / *Index Modulation* OCC), *ShiftCode* shape-pattern barcodes, Haar wavelet watermarking.
9. **Why Better Than Current Bitzy:** Zero-mean spatial basis functions and normalized chromaticity ratios provide **intrinsic physical invariance** to ambient screen glare, monitor backlight non-uniformity, and camera vignetting without needing dense flat-field estimation.

---

### Architecture 4: `Bitzy-NeuroPHY` — Differentiable Pre-Distorted Optical Modem + Pilot-Adapted Micro-CNN Soft-LLR Demodulator
1. **Encoding Mechanism:** Uses the same $480 \times 480$ to $512 \times 512$ pilot-anchored grid and outer/inner Concatenated QC-LDPC + RS code as `Bitzy-Lattice`, but replaces hand-crafted constellation geometry and linear Wiener equalization with a **jointly trained physics-informed neural physical layer**:
   * **Encoder:** Maps 5-bit or 6-bit symbols through a learned 3D non-linear constellation table followed by a lightweight $3 \times 3$ spatial-chromatic pre-emphasis convolution (clamped smoothly to $[0, 255]^3$) trained end-to-end to pre-cancel expected Bayer/PSF cross-module bleed.
   * **Decoder:** After deterministic sub-pixel pilot-mesh unwarping, a **32k-parameter Micro-CNN** ($5 \times 5 \times 12$ sub-module oversampled patch around each module $\rightarrow 3$ depthwise-separable conv layers $\rightarrow$ calibrated bit LLRs) demodulates the entire grid. Crucially, an embedded 512-module pilot patch feeds a tiny 2-layer calibration encoder that modulates the Micro-CNN via **FiLM (Feature-wise Linear Modulation)** + closed-form ridge recalibration on every single photo in $<5\text{ ms}$!
2. **Theoretical Capacity:** Bounded by the identical physical Shannon ceiling as Architecture 1 (`144–185 KB` raw).
3. **Practical Recoverable Capacity:** **`105–125 KB` net** (highest practical recoverable capacity of all five approaches, recovering an estimated $+1.5\text{ to }+2.5\text{ dB}$ effective SINR over linear MMSE on real non-linear display/ISP captures).
4. **Expected Failure Modes:** Domain shift on out-of-distribution hardware distortions (e.g., aggressive OLED PWM banding, extreme privacy-screen polarization, or unseen iOS ISP sharpening mode if RAW fallback fails) if not represented in the differentiable training simulator.
5. **Physical Limitations:** Subject to the same display-PPI and Bayer Nyquist bounds as Architecture 1; ML reduces *demodulation loss*, not *diffraction or shot-noise entropy*.
6. **iPhone Camera Compatibility:** **Excellent across all iPhones**—works on both Linear Bayer RAW **and** post-ISP HEIC/BGRA captures because the Micro-CNN explicitly handles non-linear gamma, clipping, and ISP halo interactions.
7. **Implementation Complexity:** **Medium-High.** Requires building a calibrated PyTorch/NumPy differentiable screen-to-Bayer simulator (runnable comfortably on an 8 GB RAM Mac since patch-based training operates on $32 \times 32$ mini-tiles using $<600\text{ MB}$ RAM!) and exporting a $<150\text{ KB}$ FP16 `CoreML` model for iOS.
8. **Relevant Prior Art:** *Light Field Messaging* (Wengrowski & Dana, *CVPR* 2019 CDTF), *StegaStamp* (*CVPR* 2020), *Deep D2C-Net* (2021), *Screen-Cam Imitation Module* (*Sensors* Nov 2025), neural BICM receivers in 6G wireless.
9. **Why Better Than Current Bitzy:** Jointly untangles non-linear sRGB gamma, highlight clipping, anisotropic lens coma/chromatic aberration near photo corners, and Bayer demosaicing artifacts while outputting calibrated soft probabilities to LDPC.

---

### Architecture 5: `Bitzy-Strata` — Multi-Scale Hierarchical Superposition Coding with Successive Interference Cancellation (SIC)
1. **Encoding Mechanism:** Superimposes two coaxial optical layers at different spatial scales in a single static image:
   * **Coarse Base Layer ($\mathbf{X}_{\text{base}}$, $160 \times 160$ modules at $6 \times 6$ screen px/module $= 960 \times 960\text{ px}$, amplitude weight $\alpha_1 = 0.58$, 8 CMY colours):** Carries a `~6.5 KB` ultra-robust payload (optionally readable as a standalone fallback nano app!) protected by high-rate RS/LDPC.
   * **Fine Enhancement Layer ($\mathbf{X}_{\text{enh}}$, $480 \times 480$ sub-modules at $2 \times 2$ screen px/sub-module, amplitude weight $\alpha_2 = 0.42$, $32$-ary / $4.5\text{–}5\text{ bits/sub-module}$):** Added directly on top of $\mathbf{X}_{\text{base}}$: $\mathbf{U} = \alpha_1 \mathbf{X}_{\text{base}} + \alpha_2 \mathbf{X}_{\text{enh}}$.
   * **SIC Receiver:** Decodes $\mathbf{X}_{\text{base}}$ first with near-100% reliability (massive $6 \times 6\text{ px}$ modules average out $\mathbf{X}_{\text{enh}}$). Once $\mathbf{X}_{\text{base}}$ is known bit-exact, **all $25{,}600$ coarse modules become a full-area known pilot reference**, allowing the decoder to fit a spatially varying PSF, vignette map, and sub-pixel warp across every $6 \times 6\text{ px}$ patch of the screen, synthesize $\hat{\mathbf{Y}}_{\text{base}}$, subtract it ($\mathbf{R} = \mathbf{Y} - \hat{\mathbf{Y}}_{\text{base}}$), and decode $\mathbf{X}_{\text{enh}}$!
2. **Theoretical Capacity:** `8.5 KB` (Base) + `135.0 KB` (Enhancement) = `143.5 KB` raw.
3. **Practical Recoverable Capacity:** **`72–98 KB` net** (reaches `100 KB` only under very clean linear RAW capture).
4. **Expected Failure Modes:** **Error propagation & self-interference:** scaling $\mathbf{X}_{\text{enh}}$ by $\alpha_2 = 0.42$ costs $-7.5\text{ dB}$ of signal power upfront! Any $2\%$ forward-model residual error when subtracting the high-power Base Layer ($\alpha_1 = 0.58$) acts as correlated interference on the low-power Enhancement Layer, particularly along coarse $6 \times 6$ block boundaries.
5. **Physical Limitations:** Power-splitting penalty on an 8-bit ($256$-level) display reduces $\mathbf{X}_{\text{enh}}$ to only $\sim 107$ effective display DAC steps per channel and demands extreme radiometric linearity ($\Delta \gamma < 0.03$) for clean cancellation.
6. **iPhone Camera Compatibility:** Requires **Linear Bayer RAW** (post-ISP tone curves break additive superposition linearity $\mathcal{H}(\alpha_1 X_1 + \alpha_2 X_2) \neq \mathcal{H}(\alpha_1 X_1) + \mathcal{H}(\alpha_2 X_2)$).
7. **Implementation Complexity:** **High.** Dual-scale encoder/decoder + spatially varying forward physical synthesizer for exact subtraction.
8. **Relevant Prior Art:** *Strata* (Hu et al., *ACM MobiCom* 2014), *InFrame++*, Dirty-Paper Coding / NOMA Superposition Coding in information theory.
9. **Why Better Than Current Bitzy:** Preserves graceful multi-tier fallback (instant `6.5 KB` coarse scan from afar, `100 KB` full scan up close) and uses the entire code surface as a dense channel sounder without dedicating dead area to pilots.

---

## 6. Comparative Evaluation

Each competing architecture is scored from `1` (Poor / Low) to `10` (Exceptional / Ideal) across the six required evaluation axes, accounting for the strict $100{,}000\text{-byte}$ single-shot offline requirement and the 8 GB RAM Mac development constraint.

| Evaluation Criterion | Arch 1: `Bitzy-Lattice` *(Pilot MMSE + Bayer RAW + LDPC)* | Arch 2: `Bitzy-OFDM` *(2D Spatial Multicarrier QAM)* | Arch 3: `Bitzy-Walsh` *(Zero-Mean Hadamard Micro-Tiles)* | Arch 4: `Bitzy-NeuroPHY` *(Pre-Distort + Pilot Micro-CNN)* | Arch 5: `Bitzy-Strata` *(Multi-Scale Superposition SIC)* |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Potential Capacity** *(Net KB)* | **9 / 10** (`98–115 KB`) | **7 / 10** (`60–92 KB`) | **7 / 10** (`70–102 KB`) | **10 / 10** (`105–125 KB`) | **7 / 10** (`72–98 KB`) |
| **2. Photographic Robustness** *(Blur, Tilt, Glare)* | **8.5 / 10** (Strong w/ pilot mesh & 2D MMSE) | **6 / 10** (Fragile to PAPR clip & local shear) | **7 / 10** (Glare-immune, defocus-fragile) | **9.5 / 10** (Handles nonlinear ISP/clip/coma) | **6.5 / 10** (Sensitive to SIC subtraction residual) |
| **3. Technical Feasibility** *(100 KB on iPhone)* | **9 / 10** (Proven comms blocks, deterministic) | **5.5 / 10** (Gamma/PAPR floor limits QAM) | **6.5 / 10** (LCD subpixel directional bias) | **8.5 / 10** (Needs sim-to-real calibration dataset) | **6 / 10** ($-7.5\text{ dB}$ enhancement power hit) |
| **4. Computational Fit** *(8 GB Mac & iPhone)* | **9.5 / 10** ($<100\text{ MB}$ RAM, $<180\text{ ms}$ Swift/Accelerate) | **7.5 / 10** (900 2D-FFTs + iterative clip cancel) | **9 / 10** (Ultra-fast $2\times 2$ integer transforms) | **8 / 10** (Patch training fits 8 GB; $<40\text{ ms}$ ANE) | **7 / 10** (Full-image PSF forward synthesis) |
| **5. Implementation Complexity** *(10 = Simplest)* | **8 / 10** (Clean modular NumPy/OpenCV/C) | **4.5 / 10** (Complex 2D sync & phase tracking) | **7.5 / 10** (Moderate sync + basis demapper) | **6 / 10** (Simulator + PyTorch + CoreML export) | **5 / 10** (Two coupled codecs + SIC synthesizer) |
| **6. Research Novelty** | **8 / 10** (Bayer-RAW + De Bruijn 2D MMSE + Asymmetric Lattice) | **8 / 10** (Static high-density colour 2D-OFDM) | **8.5 / 10** (Chromaticity-simplex + Walsh IM) | **9.5 / 10** (Pilot-FiLM neural PHY at 100 KB scale) | **9 / 10** (Full-area SIC channel sounding) |
| **Overall Weighted Rank** | **#1 (Recommended Core)** | **#5** | **#3 (Glare Fallback)** | **#2 (Recommended Stage-2 Plug-In)** | **#4** |

### Strategic Synthesis Behind Our Selection
Notice a remarkable structural synergy between **#1 (`Bitzy-Lattice`)** and **#2 (`Bitzy-NeuroPHY`)**: they share **100% of their framing, binary format, fiducial/pilot-mesh geometry, De Bruijn calibration ring, Linear Bayer RAW capture pipeline, and Concatenated QC-LDPC + Reed-Solomon FEC**! They differ *exclusively* in the local spatial-chromatic LLR demapper (closed-form 27-tap polynomial MMSE equalizer vs. 32k-parameter pilot-conditioned Micro-CNN) and optional encoder pre-emphasis. By building **`Bitzy-Lattice` as the deterministic foundation** and isolating **Arch 3 (`Bitzy-Walsh`)** and **Arch 4 (`Bitzy-NeuroPHY`)** as drop-in physical-layer modules in the experimental harness, we obtain maximal scientific rigour, zero black-box risk, and a clean upgrade path if real iPhone optics demand non-linear neural equalization to cross 100 KB.

---

## 7. Recommended Architecture: `Bitzy-Lattice` (with Modular `NeuroPHY` Demapper)

### 7.1 Complete System Architecture Diagrams

```mermaid
flowchart TD
    subgraph TX["Offline Encoder (JS / Python / Swift)"]
        A["Raw Binary Payload (100,000 Bytes)"] --> B["SHA-256 Digest (32 B) + Header (12 B)"]
        B --> C["ChaCha20 / PRNG Stream Whitening (Flat Spectrum)"]
        C --> D["Outer FEC: Interleaved Reed-Solomon RS(255, 239) over GF(256)"]
        D --> E["Inner FEC: Rate-0.78 Quasi-Cyclic LDPC + Bit Interleaver (BICM)"]
        E --> F["Gray Mapper: Asymmetric 32-ary (4Gx4Rx2B) or 64-ary D3 Lattice"]
        F --> G["Frame Assembler: 4 Corner Fiducials + De Bruijn Ring + 12x12 Pilot Mesh"]
        G --> H["Linear-to-sRGB Pre-Emphasis & 1:1 Pixel-Locked PNG (960x960 px on 1920x1080)"]
    end

    subgraph CH["Physical Screen-to-Camera Channel"]
        H --> I["1920x1080 Display (sRGB EOTF, Subpixel Aperture, Ambient Glare)"]
        I --> J["Single iPhone Still Capture: AVCapturePhotoOutput 12/14-bit Linear Bayer RAW"]
    end

    subgraph RX["Offline iPhone Decoder (< 250 ms Total Target)"]
        J --> K["Coarse ROI Detection: 4 Concentric Corner Fiducials"]
        K --> L["Sub-Pixel Piecewise Homography Mesh Unwarp via 12x12 Interior Pilots"]
        L --> M["Bayer-Aware Super-Sampled Module Extraction"]
        M --> N["De Bruijn Ring Solver: Joint Flat-Field + 3x3 Color Matrix + 3x3 PSF Kernel"]
        N --> O["2D Spatial-Chromatic MMSE Equalizer (or Plug-In 32k Micro-CNN LLR Head)"]
        O --> P["Soft Bit Log-Likelihood Ratio (LLR) De-Interleaver"]
        P --> Q["Inner Decoder: 25-Iter Layered Min-Sum QC-LDPC"]
        Q --> R["Outer Decoder: Interleaved RS(255, 239) Burst/Floor Cleanup"]
        R --> S["De-Whitening + Exact 100,000-Byte Truncation"]
        S --> T{"SHA-256 Match?"}
        T -- "Exact Match" --> U["Verified 100,000-Byte Binary Output"]
        T -- "Mismatch" --> V["Reject & Report Diagnostic Metrics (Zero Silent Corruption)"]
    end
```

### 7.2 Optical Frame Layout ($480 \times 480$ Modules $\rightarrow 960 \times 960$ Screen Pixels)

```mermaid
flowchart LR
    subgraph FRAME["960 x 960 Screen Pixel Symbol (480 x 480 Modules @ 2x2 px/module + 16 px Quiet Zone)"]
        direction TB
        F1["4 Asymmetric Concentric Corner Bullseyes (14x14 modules each: 0/90/180/270 deg orientation + scale)"]
        F2["Perimeter Timing Alternating Ticks (1-module border with 2x2 phase markers)"]
        F3["De Bruijn 3x3-Context Calibration Ring (640 modules: covers all colour states & neighbour transitions)"]
        F4["Uncoded/BCH-Protected Format Header (128 modules: version, grid size, constellation ID, FEC rate)"]
        F5["Payload + FEC Body (214,800 modules) interleaved with 12x12-stride Known Pilot Anchors (1,521 pilots)"]
        F1 --> F2 --> F3 --> F4 --> F5
    end
```

### 7.3 Detailed Subsystem Specification

1. **Binary Payload Format (`100,044 bytes` pre-FEC container):**
   * `Magic` (`2 bytes`: `0xB1 0x72`, identifying Bitzy high-density binary container v1).
   * `Flags & Mode` (`2 bytes`: grid profile, constellation ID, FEC rate; bit 0 = `is_compressed`, **strictly `0` for all 100 KB raw binary benchmarks**).
   * `Payload Length` (`4 bytes`, uint32 LE: `100,000` bytes).
   * `Reserved / Sequence` (`4 bytes`: reserved for metadata / app MIME type).
   * `Payload` (`100,000 bytes`: raw arbitrary binary bytes).
   * `SHA-256 Digest` (`32 bytes`: full SHA-256 hash computed over the `100,000` raw payload bytes).
   * **Stream Whitening:** Before FEC, bytes `12..100043` are XORed with a fixed, deterministic PRNG keystream (ChaCha20 with fixed public nonce). *Why essential?* Arbitrary binary files (e.g., zero-padded buffers, uncompressed bitmaps, or WASM tables) often contain long runs of `0x00` or `0xFF`, which would render as huge solid-colour blotches that bias local flat-field/PSF estimation and camera auto-exposure. Whitening guarantees uniform colour state distribution and flat spatial power spectrum for **every** input file.

2. **Concatenated Error Correction (Outer RS + Inner Soft QC-LDPC):**
   * **Outer Code:** The `100,044` whitened bytes are zero-padded to `420` blocks of $239\text{ bytes}$ (`100,380 B`), encoded via $\text{RS}(255, 239)$ over $\text{GF}(2^8)$ (correcting up to $8$ arbitrary byte errors or $16$ erasures per block; $6.27\%$ overhead $\rightarrow 106{,}680\text{ bytes} = 853{,}440\text{ bits}$), and block-interleaved across all `420` codewords so a localized screen reflection or dust speck spreads across hundreds of RS blocks.
   * **Inner Code:** `853,440` outer-coded bits are partitioned into `20` Quasi-Cyclic LDPC codewords of length $N_{\text{ldpc}} = 53{,}760\text{ bits}$ (rate $R_{\text{ldpc}} = 0.7937$, total coded bits $= 1{,}075{,}200\text{ bits}$), followed by a pseudo-random global bit-channel interleaver (mapping MSB/LSB bit levels evenly across LDPC variable nodes).
   * *Why Concatenated LDPC + RS?* Pure LDPC codes can exhibit rare 5–20 bit "trapping-set" error floors even at high SNR; a lightweight $6.3\%$ outer RS code sweeps away any residual LDPC error floor to guarantee **exact SHA-256 bit-perfection** without wasting heavy LDPC parity!

3. **Encoder & Optical Image Format (`480 × 480` Baseline Profile):**
   * Total grid: $480 \times 480 = 230{,}400$ modules.
   * Structural & calibration budget:
     * 4 corner bullseye fiducials ($4 \times 14 \times 14 = 784$ modules; top-left, top-right, bottom-right, and an asymmetric inverted bottom-left fiducial for unambiguous $90^\circ$ orientation).
     * Perimeter timing tracks ($1{,}864$ modules).
     * Repeated BCH(127, 29)-protected format metadata ($256$ modules).
     * **De Bruijn $3 \times 3$ Calibration Ring ($1{,}536$ modules)** distributed across 4 edge bands (so vignette and viewing-angle shifts across top/bottom/left/right of the monitor are all sampled!).
     * **Sparse Interior Pilot Lattice ($39 \times 39 = 1{,}521$ modules, stride $12$)** with alternating high-contrast Black/White/Primary anchors.
     * **Net Payload Modules:** $230{,}400 - 5{,}961 = \mathbf{224{,}439\text{ data modules}}$.
   * **Symbol Mapping (Baseline 32-ary Asymmetric $4\text{G} \times 4\text{R} \times 2\text{B} = 5\text{ bits/module}$):**
     * $224{,}439 \times 5 = \mathbf{1{,}122{,}195\text{ available coded bits}}$ ($> 1{,}075{,}200$ required coded bits, giving extra LDPC parity margin down to $R_{\text{ldpc}} = 0.760$, overall rate $R_{\text{tot}} = 0.713$!).
     * Nominal pre-emphasized linear levels: $G \in \{0.04, 0.34, 0.66, 0.96\}$, $R \in \{0.04, 0.34, 0.66, 0.96\}$, $B \in \{0.06, 0.94\}$, passed through inverse sRGB EOTF ($\text{sRGB}(x)$) and rendered at **exact integer $2 \times 2$ physical device pixels per module** ($960 \times 960\text{ px}$ + $16\text{ px}$ white quiet zone = $992 \times 992\text{ px}$, fitting comfortably inside $1920 \times 1080$ with `devicePixelRatio`-locked HTML Canvas rendering so CSS never bilinearly blurs pixels!).

4. **iPhone Camera Capture (`AVCapturePhotoOutput` Linear Bayer RAW):**
   * Live viewfinder uses lightweight corner-bullseye detection (or center bootstrap detection) to verify focus stability and framing ($\ge 2{,}000\text{ px}$ projected code width), locks lens position and exposure (`setExposureModeCustom` / highlight-protected `-0.7 EV` bias to prevent white clipping on bright monitors!), and triggers **one single-frame `AVCapturePhotoOutput` capture** requesting `availableRawPhotoPixelFormatTypes.first` (`12-bit/14-bit Linear Bayer DNG`, supported on **every** iPhone XR through iPhone 17), with lossless uncompressed 4:4:4 `kCVPixelFormatType_32BGRA` (24/48 MP on iPhone 15–17) as automatic fallback.

5. **Image Calibration, Mesh Unwarping & 2D Spatial-Chromatic MMSE Equalization:**
   * **Step 1 (Sub-Pixel Mesh Unwarp):** Corner bullseye centroids establish an initial 8-DOF homography $\mathbf{P}_0$. The decoder then refines the centroids of all $1{,}521$ interior $12 \times 12$-stride pilot anchors via local correlation, fitting a **piecewise bilinear / thin-plate spline homography mesh** across $38 \times 38$ sub-tiles. This cancels radial lens distortion ($k_1, k_2$), screen curvature, and rolling-shutter micro-skew to **$< 0.06$ module widths** across all $230{,}400$ modules!
   * **Step 2 (Bayer-Direct Module Integration):** Instead of running photographic demosaicing (which hallucinates false edge colours!), raw R, G1, G2, and B photosites falling inside the central $70\%$ core of each unwarped module are accumulated directly in linear sensor space, weighted by a raised-cosine aperture window.
   * **Step 3 (Closed-Form De Bruijn Channel & PSF Solver):** Let $\mathbf{y}_{i,j} \in \mathbb{R}^3$ be the observed linear RGB vector at calibration module $(i,j)$, and let $\boldsymbol{\phi}_{i,j} \in \mathbb{R}^{31}$ stack $[1, \, \mathbf{x}_{i,j}, \, \mathbf{x}_{i\pm 1, j}, \, \mathbf{x}_{i, j\pm 1}, \, \mathbf{x}_{i\pm 1, j\pm 1}, \, \mathbf{x}_{i,j}^2]$ (bias/glare + center + 8 nearest neighbours + quadratic display gamma residual). Over the $1{,}536$ known De Bruijn calibration modules (divided into 4 spatial quadrants to track monitor viewing-angle variation!), we solve the regularized least-squares MMSE equalizer $\mathbf{W}_{\text{eq}} \in \mathbb{R}^{3 \times 31}$ directly:
     $$\mathbf{W}_{\text{eq}} = \mathbf{X}_{\text{cal}} \boldsymbol{\Psi}^T \left(\boldsymbol{\Psi} \boldsymbol{\Psi}^T + \lambda \mathbf{I}\right)^{-1}$$
     where $\boldsymbol{\Psi}$ stacks the observed $3 \times 3$ neighbourhoods $\mathbf{y}_{i+\delta_x, j+\delta_y}$ ($27$ linear + $3$ quadratic + $1$ bias $= 31$ features). Inversion of a $31 \times 31$ matrix takes **$< 0.2\text{ milliseconds}$** and simultaneously removes ambient glare, $3 \times 3$ spectral bleed, and 8-neighbour optical blur (CMI)!
   * **Step 4 (Soft LLR Demapping & Concatenated Decoding):** From the empirical residual covariance $\boldsymbol{\Sigma}_e$ measured on the calibration ring, exact Gaussian log-likelihood ratios for each of the $5$ Gray-coded bits per module are computed:
     $$\text{LLR}(b_k) = \ln \frac{\sum_{\mathbf{s} \in \mathcal{S}_k^{(0)}} \exp\!\left(-\frac{1}{2}(\hat{\mathbf{x}} - \mathbf{s})^T \boldsymbol{\Sigma}_e^{-1} (\hat{\mathbf{x}} - \mathbf{s})\right)}{\sum_{\mathbf{s} \in \mathcal{S}_k^{(1)}} \exp\!\left(-\frac{1}{2}(\hat{\mathbf{x}} - \mathbf{s})^T \boldsymbol{\Sigma}_e^{-1} (\hat{\mathbf{x}} - \mathbf{s})\right)}$$
     fed into 25-iteration vectorized Layered Min-Sum QC-LDPC decoding, outer $\text{RS}(255, 239)$ decoding, ChaCha20 de-whitening, and **SHA-256 verification**.

---

## 8. Experimental Plan

All implementation will take place **after approval** inside an isolated directory (proposed: `research/color-100kb/`) using lightweight Python 3 (`numpy`, `opencv-python-headless`, `Pillow`, `reedsolo`, and a vectorized NumPy/C-extension QC-LDPC codec, peak memory $< 1.2\text{ GB}$ on an 8 GB RAM Mac), leaving existing Bitzy files untouched.

### 8.1 Hypothesis-Driven Experiments

| ID | Hypothesis Under Test | Independent Variable | Pass / Falsification Metric |
| :--- | :--- | :--- | :--- |
| **E1** | **Bayer RAW vs. Post-ISP JPEG/HEIC:** Linear Bayer RAW (`AVCapturePhotoOutput`) yields $\ge 3.5\text{ dB}$ higher post-equalization SINR on dense colour grids than `DataScannerViewController` post-ISP JPEG/HEIC. | Paired simultaneous RAW + HEIC captures on real iPhone of $320^2, 400^2, 480^2$ test grids. | Measure empirical cluster variance $\boldsymbol{\Sigma}_e$ and raw pre-FEC BER across R, G, B. |
| **E2** | **$2 \times 2$ vs. $1 \times 1$ Screen Pixel Pitch & Moiré:** $2 \times 2$ screen px/module suppresses LCD-to-Bayer chromatic Moiré by $\ge 4\text{ dB}$ compared to $1 \times 1$ screen px/module across distance/angle sweeps. | Render identical $480^2$ vs $600^2$ grids at $1\times 1$ and $2\times 2\text{ px/mod}$ on $1920\times 1080$ screen; photograph from $18\text{–}45\text{ cm}$. | Spatial FFT Moiré spike power & spatial BER heatmaps. |
| **E3** | **Piecewise $12 \times 12$ Pilot Mesh vs. 4-Corner Homography:** Global 4-corner homography drifts by $> 0.35$ modules on $480 \times 480$ grids due to lens distortion, whereas $12 \times 12$ interior pilot mesh keeps registration error $< 0.08$ modules. | Tilt angle $\theta \in \{0^\circ, 10^\circ, 20^\circ, 30^\circ\}$ and off-center framing. | Sub-pixel registration RMSE on held-out test pilots & pre-FEC BER. |
| **E4** | **2D Spatial-Chromatic MMSE vs. Per-Module Colour Unmixing:** Joint 27-tap $3 \times 3$ neighbourhood equalization reduces pre-FEC BER on 32/64-ary codes from $>15\%$ to $<3.5\%$ under $\sigma \le 0.6$-module blur. | Defocus sweep ($\sigma_{\text{PSF}} \in [0.2, 1.0]$ modules) in Tier-1 sim + Tier-2 real photos. | Pre-FEC BER & post-LDPC frame recovery rate. |
| **E5** | **Asymmetric $4\text{G} \times 4\text{R} \times 2\text{B}$ (32-ary) vs. Cubic/Symmetric Palettes:** Dropping Blue to binary while allocating 4 levels to Green and Red cuts Blue-induced symbol errors by $>60\%$ at equal or higher bit density. | Compare $8, 16, 32\text{ (asym)}, 32\text{ (lattice)}, 64\text{ (cubic)}$ constellations on real iPhone RAW/HEIC captures. | Per-bit-channel Mutual Information $I(B_k; \text{LLR}_k)$ and post-FEC decode threshold. |
| **E6** | **Head-to-Head Architecture Bake-Off (`Lattice` vs. `Walsh` vs. `OFDM` vs. `NeuroPHY`):** Fair comparison on identical random payloads and real iPhone captures. | Identical $960 \times 960\text{ px}$ footprint across all candidate encoders. | Exact 100% SHA-256 recovery rate, max working tilt/distance, decode latency (ms). |

### 8.2 Two-Tier Benchmarking Protocol & Mandatory Distortion Matrix
Every experiment in `EXPERIMENTS.md` will be strictly segregated into **Tier 1 (Calibrated Physical Channel Simulator)**—explicitly modeling RGB stripe subpixels, sRGB $\gamma=2.2$, $3 \times 3$ spectral bleed, radial lens distortion, perspective homography, wavelength-dependent PSF ($\sigma_B > \sigma_R > \sigma_G$), RGGB Bayer mosaic subsampling, Poisson-Gaussian shot/read noise, and JPEG/RAW pipelines—and **Tier 2 (Real $1920 \times 1080$ Screen $\rightarrow$ Real Handheld iPhone Photographs)**. **Simulated results will never be reported or counted as real-world validation.**

**Parametric Sweep Matrix (10 Distortion Axes):**
1. **Defocus & Motion Blur:** Isotropic Gaussian $\sigma \in [0, 1.2]$ module widths + directional linear motion blur ($1\text{–}6\text{ camera px}$).
2. **Perspective Distortion:** Pitch and yaw tilt angles $\theta \in \{0^\circ, 10^\circ, 20^\circ, 30^\circ\}$.
3. **In-Plane Rotation:** $\phi \in [0^\circ, 360^\circ]$ uniform random sweeps.
4. **Screen Brightness & Viewing-Angle Gamma:** Monitor brightness $30\%\text{–}100\%$, gamma perturbation $\gamma \in [1.9, 2.5]$.
5. **Exposure Variation & Highlight Clipping:** $\Delta\text{EV} \in [-1.5, +1.0]\text{ stops}$ (testing highlight saturation resilience).
6. **Colour Shifts & Ambient Illumination:** White-balance shifts $2700\text{ K}\text{–}6500\text{ K}$ + additive diagonal specular glare gradient ($5\%\text{–}25\%$ full scale).
7. **Sensor Shot & Read Noise:** Equivalent ISO $50\text{–}800$ Poisson-Gaussian noise sweeps.
8. **Camera Distance / Resizing (Oversampling $\kappa$):** Code width in camera frame from $1{,}400\text{ px}$ to $3{,}000\text{ px}$ ($\kappa \in [2.9, 6.2]\text{ cam px/mod}$).
9. **Image Compression:** Uncompressed 12-bit Bayer DNG vs. lossless PNG/BGRA vs. iOS HEIC / JPEG ($Q \in \{95, 85, 75\}$ with 4:4:4 and 4:2:0 subsampling).
10. **Partial Obstruction:** Localized opaque / specular occlusion patches covering $1\%, 2\%, 4\%, 6\%$ of code area (testing burst interleaver + outer RS erasure recovery).

**Recorded Metrics for Every Run:**
* Raw binary payload size (bytes; primary benchmark = `/dev/urandom` incompressible random bytes; secondary benchmark = bundled multi-asset Bitzy HTML apps; optional transport compression reported strictly separately).
* Pre-FEC raw bit error rate (BER), post-LDPC BER, and post-RS exact byte recovery percentage.
* **SHA-256 cryptographic match (`PASS` / `FAIL`)**.
* Total structural + FEC overhead percentage and net spectral efficiency ($\text{net bits / screen pixel}$).
* End-to-end decoding latency (ms) and peak RAM usage (MB) on the 8 GB Mac (and later iPhone).
* Physical code dimensions on screen ($\text{mm} \times \text{mm}$ and $\text{px} \times \text{px}$), monitor model/PPI, iPhone model, capture mode (RAW vs. HEIC), camera distance ($\text{cm}$), angle ($\text{deg}$), and successful single-shot captures ($K / N$ trials).

---

## 9. Development Roadmap

Each milestone produces reproducible metrics logged in `EXPERIMENTS.md` and pauses for review before major architectural shifts:

```mermaid
flowchart LR
    M0["M0: Baseline & Real-Channel Audit (8.5 KB)"] --> M1["M1: Custom Pilot-Mesh + Soft LDPC/RS (25 KB)"]
    M1 --> M2["M2: De Bruijn 2D MMSE + 16/32-ary Lattice (50 KB)"]
    M2 --> M3["M3: Linear Bayer RAW + 480x480 BICM (75 KB)"]
    M3 --> M4["M4: Full 100 KB Target + NeuroPHY Bake-Off (100 KB)"]
    M4 --> M5["M5: Offline iOS Swift/Accelerate Integration"]
```

| Milestone | Target Net Raw Binary | Key Engineering Deliverables | Measurable Exit Gate |
| :--- | :---: | :--- | :--- |
| **M0: Project Setup & Physical Channel Audit** | `8,578 B` *(Baseline)* | Create isolated `research/color-100kb/` docs (`GEMINI.md`, `TECHNICAL-PROPOSAL.md`, `PRIOR-ART.md`, `ROADMAP.md`, `EXPERIMENTS.md`, `NEXT.md`) & Bayer-accurate Tier-1 simulator. Capture first real $1920\times 1080 \rightarrow \text{iPhone}$ RAW + HEIC calibration set to measure ground-truth $\mathbf{H}_c$, PSF, and noise. | Simulator reproduces real iPhone pre-FEC BER within $\pm 20\%$ on baseline 8-colour grids. |
| **M1: Custom Dense Grid + Pilot Mesh + Soft FEC** | **`25,000 bytes`** | Implement $320 \times 320$ custom symbol (4 bullseyes, $12\times 12$ pilot mesh, 8-colour 3-bit constellation, ChaCha20 whitening, Concatenated QC-LDPC + RS(255,239), SHA-256). | $\ge 95\%$ SHA-256 match in Tier-1 sim; $\ge 9/10$ single-shot real iPhone captures at $25{,}000\text{ B}$ random `/dev/urandom` data. |
| **M2: De Bruijn 2D MMSE Equalizer & Asymmetric Constellation** | **`50,000 bytes`** | Add 4-edge De Bruijn $3\times 3$ calibration ring, closed-form 31-feature 2D spatial-chromatic MMSE equalizer, and Asymmetric 16-ary / 32-ary ($4\text{G}\times 4\text{R}\times 2\text{B}$) constellations on $384 \times 384$ grid. | $\ge 9/10$ single-shot real iPhone SHA-256 recovery of $50{,}000\text{ B}$ random binary at up to $15^\circ$ handheld tilt. |
| **M3: Linear Bayer RAW Pipeline & High-Density Scaling** | **`75,000 bytes`** | Build Bayer-direct DNG super-sampled module integrator (plus iOS minimal RAW/still capture test harness if Mac/Xcode connected), scale grid to $448 \times 448$ / $480 \times 480$, and benchmark `Bitzy-Walsh` vs `Bitzy-Lattice`. | $\ge 9/10$ single-shot real iPhone SHA-256 recovery of $75{,}000\text{ B}$ random binary; decode time $< 500\text{ ms}$ on 8 GB Mac. |
| **M4: 100 KB Optimisation & `NeuroPHY` Bake-Off** | **`100,000 bytes`** | Tune encoder linear pre-emphasis, adaptive quadrant equalization, and LDPC rate allocation for $100{,}000\text{ B}$. Train lightweight 32k-param pilot-FiLM `Micro-CNN` LLR head on real + simulated patches and compare fairly against deterministic 2D MMSE. | **$\ge 9/10$ single-shot handheld real iPhone SHA-256 recovery of $100{,}000\text{ B}$ random binary** on $1920\times 1080$ display (or exact determination of physical ceiling if $<100\text{ KB}$). |
| **M5: Offline iPhone Prototype Decoder** | **`100,000 bytes`** *(On-Device)* | Port winning offline decoder to standalone Swift module (`Accelerate` `vDSP`/`BLAS` + `CryptoKit` SHA-256 + `AVCapturePhotoOutput` RAW/BGRA, zero external packages, zero network) alongside isolated viewer test without breaking existing `MiniReader`. | On-device offline iPhone single-shot decode + SHA-256 pass in **$< 1.0\text{ s}$** (target $< 350\text{ ms}$). |

---

## 10. Risks, Physical Limits, and Unresolved Questions

1. **The Display-PPI vs. Physical-Millimetre Conflict (Highest Physical Risk):**
   * As proven in Table 4.2, "normal QR physical dimensions" ($75\text{–}100\text{ mm}$) and "standard $1920 \times 1080$ screen" intersect very differently on a **14" 1080p laptop ($157\text{ PPI}$, $100\text{ mm} = 619\text{ px}$)** versus a **24" 1080p desktop monitor ($91.8\text{ PPI}$, $100\text{ mm} = 361\text{ px}$)**.
   * On a 24" 1080p desktop monitor, a $75\text{–}90\text{ mm}$ square literally does not contain enough physical display pixels to reach 100 KB under real optics. Even on a 14"–15.6" 1080p laptop, if physical dimensions are strictly capped at $\le 95\text{ mm}$ ($530\text{–}600\text{ screen px}$), we are forced into **$1 \times 1$ screen pixel per module** (risking LCD-Bayer Moiré) or **$8+\text{ bits}$ per $2 \times 2$ macro-cell** (requiring $\ge 18\text{ dB}$ post-equalization SINR). Conversely, if a $125\text{–}155\text{ mm}$ on-screen square ($800\text{–}960\text{ screen px}$ on a 1080p laptop) is acceptable as "normal on-screen scan size," the $2 \times 2\text{ px/module}$ $480 \times 480$ architecture enjoys a massive safety margin.
2. **iPhone Minimum Focus Distance (Macro Defocus Wall on Newer Large-Sensor iPhones):**
   * Paradoxically, newer Pro iPhones (iPhone 14 Pro through 17 Pro) have larger $1/1.28"$ main wide sensors whose **minimum focus distance is $\approx 19\text{–}20\text{ cm}$** (closer than $20\text{ cm}$, iOS Camera tries to switch to the Ultra-Wide macro lens, which has lower optical sharpness and stronger barrel distortion, unless locked to the main Wide lens!). At $22\text{ cm}$ distance with a $24\text{ mm}$-equivalent lens ($\sim 73^\circ$ HFOV $\implies \approx 26\text{ cm}$ horizontal field width), a $100\text{ mm}$ code spans $\approx 0.38 \times 4032 = \mathbf{1{,}540\text{ sensor pixels}}$ in 12 MP mode ($\mathbf{3{,}080\text{ px}}$ in 48 MP mode, or $\mathbf{2{,}310\text{ px}}$ via $1.5\times$ centre sensor crop on 48 MP sensors!).
   * **Unresolved Question:** On older 12 MP-only iPhones (e.g., iPhone 11–14 non-Pro, whose minimum focus distance is closer at $\sim 10\text{–}12\text{ cm}$), holding the phone at $14\text{ cm}$ gives $2{,}500\text{ px}$ across a $100\text{ mm}$ code; on 48 MP iPhones (iPhone 15–17) at $22\text{ cm}$, we must request **24 MP / 48 MP or unbinned centre-crop RAW** via `AVCapturePhotoOutput` so $1{,}540$ 12-MP pixels does not bottleneck a $480 \times 480$ colour grid ($3.2\text{ px/mod}$ would approach the Bayer R/B Nyquist limit of $4.0\text{ px/mod}$!).
3. **LCD Viewing-Angle Gamma Shift & Specular Screen Glare:**
   * Across a $100\text{–}140\text{ mm}$ square photographed from $20\text{ cm}$, the corners subtend an off-axis viewing angle of $\sim 19^\circ\text{–}24^\circ$ relative to the screen normal. On cheaper TN/VA 1080p panels (unlike IPS), off-axis gamma shifts spatially across the code. Our **4-edge quadrant-partitioned De Bruijn calibration ring** is designed specifically to track spatial gamma/colour drift, but severe VA panel contrast inversion could cap practical constellations at 16–32 states (`65–85 KB`) on non-IPS monitors.
4. **Browser/OS Display Scaling Integrity:**
   * As Bitzy's [`color.html`](file:///home/antigravity/ba5eem/mini-apps/tools/site/color.html#L32) already proved at $1.5\text{ px/module}$, **fractional CSS scaling is fatal** to dense optical codes. The display viewer must query `window.devicePixelRatio` and render exact integer physical monitor pixels on an unscaled `<canvas>`.
5. **Possible Outcome Where Target Proves Physically Unreachable Under Handheld Conditions:**
   * If real handheld iPhone captures across ordinary monitors yield post-equalization $\sigma_{\text{eff}} > 0.065$ even with Linear Bayer RAW + 2D MMSE + `Micro-CNN`, practical single-shot capacity at normal physical dimensions will plateau around **`55–80 KB`** rather than `100 KB`. In compliance with project rules, we will measure and report the exact physical ceiling honestly rather than relaxing constraints or inflating numbers with compression.

---

## 11. Success Criteria

A **successful 100 KB demonstration** is defined strictly by satisfying **every one** of the following falsifiable criteria simultaneously:

1. **Payload Entropy & Size:** Input file is exactly **`100,000 bytes`** drawn from a cryptographic CSPRNG (`/dev/urandom`, empirical Shannon entropy $\ge 7.998\text{ bits/byte}$, verified incompressible by Brotli/Zstd). Secondary validation must also demonstrate a `100,000-byte` rich offline Bitzy application archive.
2. **Single Static Display Image:** Rendered as **one static PNG/Canvas frame** on an unmodified commercial **$1920 \times 1080$ display** at normal physical scan size (target envelope discussed for sign-off below; zero temporal animation, flickering, or frame sequencing).
3. **Single Handheld iPhone Capture:** Captured in **one single still shutter actuation** on an unmodified consumer iPhone held by hand (no tripod required, natural indoor ambient lighting, camera tilt $0^\circ\text{–}15^\circ$). Multi-shot layer accumulation across retries (as currently used in [`ScannerView.swift`](file:///home/antigravity/ba5eem/mini-apps/reader/MiniReader/ScannerView.swift#L59-L60)) is **disallowed** for counting a pass.
4. **100% Offline Self-Contained Decoding:** Decoded completely locally with Wi-Fi and cellular disabled (Airplane Mode), zero external servers, and zero prior knowledge of the payload bytes (only the public codec specification).
5. **Exact Bit-for-Bit Recovery & Cryptographic Verification:** Output length is `100,000 bytes` (`0` bit errors out of `800,000 bits`) and its computed **SHA-256 digest matches the source file's SHA-256 digest identically**.
6. **Statistical Reproducibility:** Achieves **$\ge 90\%$ single-shot SHA-256 pass rate** ($\ge 18 / 20$ consecutive handheld iPhone captures across varied random 100,000-byte seeds) with median offline decoding latency **$< 1.0\text{ second}$** and full reproducible logs/images archived in `EXPERIMENTS.md`.
