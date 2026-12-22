#!/usr/bin/env python3
"""Generate the Milestone M0 480x480 optical calibration target and pixel-locked HTML viewer.

Layout (480 x 480 modules, rendered at integer 2x2 screen px/module = 960 x 960 px,
plus 16 px white quiet zone -> 992 x 992 px, fitting cleanly inside 1920 x 1080):
  - 4 Corner Concentric Bullseyes (14x14 modules each; BL has hollow center for 0/90/180/270 orientation)
  - 19x19 Interior Pilot Lattice (stride 24, 3x3 high-contrast W-in-B anchor) for local homography mesh
  - Calibration Zone (Zone A, top/bottom strips): known 3x3-context random 64-ary/32-ary transitions
    used to fit the 31-feature 2D Spatial-Chromatic MMSE equalizer
  - Four Held-Out Evaluation Quadrants:
      Zone B (TL): 8-ary  (2R x 2G x 2B, 3 bits/mod)
      Zone C (TR): 16-ary (2R x 4G x 2B, 4 bits/mod, Bayer-asymmetric)
      Zone D (BL): 32-ary (4R x 4G x 2B, 5 bits/mod, primary 100 KB sweet spot)
      Zone E (BR): 64-ary (4R x 4G x 4B, 6 bits/mod, upper envelope)
"""
import json
import os
import numpy as np
from PIL import Image

GRID_N = 480
PX_PER_MOD = 2
QUIET_MODS = 8  # 16 screen pixels quiet zone on each side -> 992 x 992 px total
FINDER_SIZE = 14
PILOT_STRIDE = 24
CAL_BAND_ROWS = 28  # top & bottom calibration bands (rows 16..43 and 436..463)

# Linear-light constellation levels (mapped through inverse sRGB EOTF for display)
LEVELS_2 = np.array([0.04, 0.96], dtype=np.float32)
LEVELS_4 = np.array([0.04, 0.34, 0.66, 0.96], dtype=np.float32)

# Gray coding for 2-level (1 bit) and 4-level (2 bits)
GRAY_2 = np.array([[0], [1]], dtype=np.uint8)
GRAY_4 = np.array([[0, 0], [0, 1], [1, 1], [1, 0]], dtype=np.uint8)

CONSTELLATIONS = {
    "8ary":  {"name": "8-ary (2R x 2G x 2B)",  "r": LEVELS_2, "g": LEVELS_2, "b": LEVELS_2, "bits": 3},
    "16ary": {"name": "16-ary (2R x 4G x 2B)", "r": LEVELS_2, "g": LEVELS_4, "b": LEVELS_2, "bits": 4},
    "32ary": {"name": "32-ary (4R x 4G x 2B)", "r": LEVELS_4, "g": LEVELS_4, "b": LEVELS_2, "bits": 5},
    "64ary": {"name": "64-ary (4R x 4G x 4B)", "r": LEVELS_4, "g": LEVELS_4, "b": LEVELS_4, "bits": 6},
}


def linear_to_srgb_u8(lin: np.ndarray) -> np.ndarray:
    """Convert linear light [0, 1] to 8-bit sRGB."""
    lin = np.clip(lin, 0.0, 1.0)
    srgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)
    return np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)


def srgb_u8_to_linear(u8: np.ndarray) -> np.ndarray:
    """Convert 8-bit sRGB [0, 255] to linear light [0, 1]."""
    s = np.clip(u8.astype(np.float32) / 255.0, 0.0, 1.0)
    return np.where(s <= 0.04045, s / 12.92, np.power((s + 0.055) / 1.055, 2.4))


def draw_bullseye(grid: np.ndarray, r0: int, c0: int) -> None:
    """Draw a 14x14 high-contrast concentric square bullseye (2-module thick rings) at (r0, c0)."""
    # 14x14 white quiet border
    grid[r0:r0 + 14, c0:c0 + 14, :] = 1.0
    # 12x12 black outer frame (2 modules thick)
    grid[r0 + 1:r0 + 13, c0 + 1:c0 + 13, :] = 0.0
    # 8x8 white inner ring (2 modules thick)
    grid[r0 + 3:r0 + 11, c0 + 3:c0 + 11, :] = 1.0
    # 4x4 solid black center
    grid[r0 + 5:r0 + 9, c0 + 5:c0 + 9, :] = 0.0


def pilot_positions() -> list[tuple[int, int]]:
    """Return centers (r, c) of the interior pilot lattice (stride 24, outside finders)."""
    pts = []
    for r in range(PILOT_STRIDE, GRID_N - PILOT_STRIDE + 1, PILOT_STRIDE):
        for c in range(PILOT_STRIDE, GRID_N - PILOT_STRIDE + 1, PILOT_STRIDE):
            # Exclude anything too close to the 4 corner 14x14 bullseyes or 6x6 orientation beacons
            in_tl = r < FINDER_SIZE + 8 and c < FINDER_SIZE + 8
            in_tr = r < FINDER_SIZE + 8 and c >= GRID_N - FINDER_SIZE - 8
            in_bl = r >= GRID_N - FINDER_SIZE - 8 and c < FINDER_SIZE + 8
            in_br = r >= GRID_N - FINDER_SIZE - 8 and c >= GRID_N - FINDER_SIZE - 8
            if not (in_tl or in_tr or in_bl or in_br):
                pts.append((r, c))
    return pts


def build_calibration_grid(seed: int = 20261221):
    """Build deterministic 480x480 linear-RGB calibration grid, zone map, and symbol indices.

    Zone codes:
      0 = structural (finders, timing, pilots)
      1 = Zone A: calibration band (fits 2D MMSE equalizer)
      2 = Zone B: held-out 8-ary
      3 = Zone C: held-out 16-ary (4G x 2R x 2B)
      4 = Zone D: held-out 32-ary (4G x 4R x 2B)
      5 = Zone E: held-out 64-ary (4G x 4R x 4B)
    """
    rng = np.random.default_rng(seed)
    grid = np.full((GRID_N, GRID_N, 3), 0.5, dtype=np.float32)
    zones = np.zeros((GRID_N, GRID_N), dtype=np.uint8)
    # Store per-module channel level indices (r_idx, g_idx, b_idx) for exact BER scoring
    level_idx = np.full((GRID_N, GRID_N, 3), -1, dtype=np.int8)

    mid = GRID_N // 2
    r_top_start, r_top_end = 16, 16 + CAL_BAND_ROWS
    r_bot_start, r_bot_end = GRID_N - 16 - CAL_BAND_ROWS, GRID_N - 16

    # Assign zones first (excluding 2-module perimeter timing border)
    zones[r_top_start:r_top_end, 4:GRID_N - 4] = 1
    zones[r_bot_start:r_bot_end, 4:GRID_N - 4] = 1
    zones[r_top_end:mid, 4:mid] = 2       # Zone B: 8-ary
    zones[r_top_end:mid, mid:GRID_N - 4] = 3  # Zone C: 16-ary
    zones[mid:r_bot_start, 4:mid] = 4     # Zone D: 32-ary (primary target)
    zones[mid:r_bot_start, mid:GRID_N - 4] = 5  # Zone E: 64-ary

    # Fill each zone with deterministic pseudo-random symbols from its constellation
    zone_specs = {
        1: CONSTELLATIONS["64ary"],  # rich 4x4x4 transitions for full 3x3 PSF + gamma + crosstalk estimation
        2: CONSTELLATIONS["8ary"],
        3: CONSTELLATIONS["16ary"],
        4: CONSTELLATIONS["32ary"],
        5: CONSTELLATIONS["64ary"],
    }
    for zcode, spec in zone_specs.items():
        mask = zones == zcode
        count = int(mask.sum())
        ri = rng.integers(0, len(spec["r"]), size=count, dtype=np.int8)
        gi = rng.integers(0, len(spec["g"]), size=count, dtype=np.int8)
        bi = rng.integers(0, len(spec["b"]), size=count, dtype=np.int8)
        grid[mask, 0] = spec["r"][ri]
        grid[mask, 1] = spec["g"][gi]
        grid[mask, 2] = spec["b"][bi]
        level_idx[mask, 0] = ri
        level_idx[mask, 1] = gi
        level_idx[mask, 2] = bi

    # Perimeter alternating timing border (rows/cols 0..1 and 478..479)
    for i in range(GRID_N):
        v = 0.0 if (i % 2 == 0) else 1.0
        grid[0, i, :] = v
        grid[GRID_N - 1, i, :] = v
        grid[i, 0, :] = v
        grid[i, GRID_N - 1, :] = v
    grid[1, 1:GRID_N - 1, :] = 1.0
    grid[GRID_N - 2, 1:GRID_N - 1, :] = 1.0
    grid[1:GRID_N - 1, 1, :] = 1.0
    grid[1:GRID_N - 1, GRID_N - 2, :] = 1.0
    zones[:4, :] = 0
    zones[-4:, :] = 0
    zones[:, :4] = 0
    zones[:, -4:] = 0

    # 4 Identical 14x14 Corner Concentric Bullseyes (2-module thick rings)
    draw_bullseye(grid, 0, 0)
    draw_bullseye(grid, 0, GRID_N - FINDER_SIZE)
    draw_bullseye(grid, GRID_N - FINDER_SIZE, GRID_N - FINDER_SIZE)
    draw_bullseye(grid, GRID_N - FINDER_SIZE, 0)
    for (r0, c0) in [(0, 0), (0, GRID_N - FINDER_SIZE), (GRID_N - FINDER_SIZE, 0), (GRID_N - FINDER_SIZE, GRID_N - FINDER_SIZE)]:
        zones[r0:r0 + FINDER_SIZE + 1, c0:c0 + FINDER_SIZE + 1] = 0

    # Unambiguous 6x6 Orientation Beacons (90-degree rotationally symmetric positions):
    # TL beacon is solid WHITE (1.0); TR, BR, BL beacons are solid BLACK (0.0)
    beacons = [
        (4, 16, 1.0),                              # TL: bright white
        (16, GRID_N - 10, 0.0),                    # TR: dark black
        (GRID_N - 10, GRID_N - 22, 0.0),           # BR: dark black
        (GRID_N - 22, 4, 0.0),                     # BL: dark black
    ]
    for (br, bc, bval) in beacons:
        grid[br:br + 6, bc:bc + 6, :] = bval
        zones[max(0, br - 1):min(GRID_N, br + 7), max(0, bc - 1):min(GRID_N, bc + 7)] = 0

    # Interior 19x19 Pilot Anchors (3x3 black box with 1x1 white center)
    pilots = pilot_positions()
    for (pr, pc) in pilots:
        grid[pr - 1:pr + 2, pc - 1:pc + 2, :] = 0.0
        grid[pr, pc, :] = 1.0
        # Mark 5x5 around pilot as structural so held-out BER excludes pilot edges
        zones[pr - 2:pr + 3, pc - 2:pc + 3] = 0

    return grid, zones, level_idx, pilots


def render_png(grid_lin: np.ndarray, px_per_mod: int = PX_PER_MOD, quiet_mods: int = QUIET_MODS) -> np.ndarray:
    """Render linear grid into an exact integer-pixel sRGB uint8 image with white quiet zone."""
    srgb = linear_to_srgb_u8(grid_lin)
    padded = np.pad(srgb, ((quiet_mods, quiet_mods), (quiet_mods, quiet_mods), (0, 0)), constant_values=255)
    return np.repeat(np.repeat(padded, px_per_mod, axis=0), px_per_mod, axis=1)


def write_viewer_html(out_html: str, png_filename: str, img_size: int) -> None:
    """Write a zero-dependency pixel-locked HTML viewer that cancels browser devicePixelRatio scaling."""
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Bitzy 100 KB Research — M0 Optical Calibration Target</title>
<style>
  html, body {{
    margin: 0; padding: 0; background: #14161a; color: #e8eaed;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, sans-serif;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    min-height: 100vh;
  }}
  .hud {{
    position: fixed; top: 10px; left: 14px; font-size: 12px; line-height: 1.5;
    background: rgba(20,22,26,0.88); padding: 8px 12px; border-radius: 8px;
    border: 1px solid #303640; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }}
  .warn {{ color: #ff8a65; font-weight: 600; }}
  .ok {{ color: #81c784; font-weight: 600; }}
  #frame {{
    background: #ffffff;
    box-shadow: 0 0 0 1px #444;
    display: block;
    image-rendering: pixelated;
    image-rendering: crisp-edges;
  }}
</style>
</head>
<body>
  <div class="hud" id="hud">Loading pixel-locked target...</div>
  <img id="frame" src="{png_filename}" alt="M0 Calibration Target ({img_size}x{img_size} physical pixels)">
  <script>
    const img = document.getElementById('frame');
    const hud = document.getElementById('hud');
    const PHYS = {img_size};
    function lockPixels() {{
      const dpr = window.devicePixelRatio || 1;
      const cssPx = PHYS / dpr;
      img.style.width = cssPx + 'px';
      img.style.height = cssPx + 'px';
      const fits = (window.innerWidth * dpr >= PHYS) && (window.innerHeight * dpr >= PHYS);
      hud.innerHTML =
        '<b>Bitzy 100 KB — M0 Calibration Target</b><br>' +
        'Physical size: ' + PHYS + ' × ' + PHYS + ' px (480×480 mod @ 2×2 px)<br>' +
        'Screen: ' + Math.round(screen.width * dpr) + '×' + Math.round(screen.height * dpr) +
        ' px | DPR: ' + dpr.toFixed(2) + ' | CSS: ' + cssPx.toFixed(1) + ' px<br>' +
        (fits ? '<span class="ok">1:1 physical pixel lock OK</span>' :
                '<span class="warn">Viewport smaller than ' + PHYS + 'px — press Fullscreen (F11)</span>');
    }}
    window.addEventListener('resize', lockPixels);
    lockPixels();
  </script>
</body>
</html>
"""
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    targets_dir = os.path.join(base_dir, "targets")
    os.makedirs(targets_dir, exist_ok=True)

    grid_lin, zones, level_idx, pilots = build_calibration_grid()
    img_u8 = render_png(grid_lin, PX_PER_MOD, QUIET_MODS)

    png_path = os.path.join(targets_dir, "m0_cal_target_992px.png")
    Image.fromarray(img_u8).save(png_path, compress_level=9)

    npz_path = os.path.join(targets_dir, "m0_cal_ground_truth.npz")
    np.savez_compressed(
        npz_path,
        grid_lin=grid_lin,
        zones=zones,
        level_idx=level_idx,
        pilots=np.array(pilots, dtype=np.int32),
    )

    viewer_path = os.path.join(targets_dir, "viewer.html")
    write_viewer_html(viewer_path, "m0_cal_target_992px.png", img_u8.shape[0])

    meta = {
        "grid_n": GRID_N,
        "px_per_mod": PX_PER_MOD,
        "quiet_mods": QUIET_MODS,
        "image_px": int(img_u8.shape[0]),
        "finder_size": FINDER_SIZE,
        "pilot_stride": PILOT_STRIDE,
        "num_pilots": len(pilots),
        "zone_counts": {
            "cal_A": int((zones == 1).sum()),
            "8ary_B": int((zones == 2).sum()),
            "16ary_C": int((zones == 3).sum()),
            "32ary_D": int((zones == 4).sum()),
            "64ary_E": int((zones == 5).sum()),
        },
    }
    with open(os.path.join(targets_dir, "m0_cal_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    print(f"Generated {png_path} ({img_u8.shape[1]}x{img_u8.shape[0]} px)")
    print(f"Generated {viewer_path}")
    print("Zone module counts:", json.dumps(meta["zone_counts"]))


if __name__ == "__main__":
    main()
