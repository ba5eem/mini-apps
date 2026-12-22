# NEXT.md — Next Concrete Task

## Current Milestone: M0 (Setup & Real-Channel Audit)

### Immediate Action After M0 Tooling Completes
1. Open `research/color-100kb/targets/viewer.html` on your `1920 × 1080` test screen at **100% browser zoom** (the viewer automatically locks `devicePixelRatio` to exact physical monitor pixels).
2. Measure the physical width (in mm) of the rendered `960 × 960 px` calibration target on your screen.
3. Capture **2 to 5 handheld single-shot photos** with your iPhone from ~20–30 cm (standard HEIC/JPEG photo, plus a Bayer RAW `.dng` photo if available) and note your screen size/model and iPhone model.
4. Feed the photo(s) into `python3 research/color-100kb/src/cal_analyze.py <photo_path>` to measure your real screen-to-iPhone spectral matrix $\mathbf{H}_c$, optical PSF blur, post-MMSE $\sigma_{\text{eff}}$ per channel, and exact achievable raw capacity.
5. Record the Tier-2 Real iPhone measurements in `EXPERIMENTS.md` and proceed to **Milestone M1 (`25,000 bytes` end-to-end SHA-256 codec)** upon approval.
