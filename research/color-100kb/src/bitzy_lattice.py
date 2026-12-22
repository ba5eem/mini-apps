#!/usr/bin/env python3
"""Bitzy-Lattice End-to-End Static Optical Codec (Milestone M1: 25,000 B -> scalable to M4: 100,000 B).

Architecture:
  - Profile-driven square module grid rendered at integer 2x2 screen pixels/module + white quiet zone.
  - 4 identical 14x14 concentric corner bullseyes (2-module thick rings) + 6x6 orientation beacons (TL=White).
  - Blur-proof 4x4 interior pilot anchors (2x2 solid White core inside 4x4 solid Black frame, stride 24)
    so 2-pass radial-polynomial + local mesh unwarping locks cleanly even under heavy defocus (psf >= 0.55 mod).
  - Top & bottom calibration bands (known pseudo-random 3x3-context transitions) fitting a 31-feature
    2D Spatial-Chromatic MMSE Equalizer per photograph.
  - Gray-coded Bit-Interleaved Coded Modulation (BICM) with soft Gaussian LLR demapping + specular erasure attenuation.
  - Concatenated Soft-Decision QC-LDPC (rate 0.75) + Interleaved RS(255,239) + SHA-256 verification.
"""
import math
import time
import numpy as np
import cv2

from cal_target import (
    CONSTELLATIONS, GRAY_2, GRAY_4,
    linear_to_srgb_u8, srgb_u8_to_linear, draw_bullseye,
)
from fec_codec import encode_payload_to_bits, decode_llrs_to_payload

FINDER_SIZE = 14
PILOT_STRIDE = 24
CANON_SCALE = 4
CANON_PAD = 12

PROFILES = {
    "M1_25KB_8ARY":   dict(profile_id=1, grid_n=336, px_per_mod=2, quiet_mods=8, cal_ring=8,  constellation="8ary",  target_bytes=25000),
    "M2_50KB_32ARY":  dict(profile_id=2, grid_n=384, px_per_mod=2, quiet_mods=8, cal_ring=12, constellation="32ary", target_bytes=50000),
    "M3_75KB_32ARY":  dict(profile_id=3, grid_n=456, px_per_mod=2, quiet_mods=8, cal_ring=12, constellation="32ary", target_bytes=75000),
    "M4_100KB_32ARY": dict(profile_id=4, grid_n=520, px_per_mod=2, quiet_mods=8, cal_ring=8,  constellation="32ary", target_bytes=100000),
}


def _pilot_centers(grid_n: int) -> list[tuple[int, int]]:
    """Return centers (r, c) of each 4x4 blur-proof interior pilot (stride 24)."""
    pts = []
    for r in range(PILOT_STRIDE, grid_n - PILOT_STRIDE + 1, PILOT_STRIDE):
        for c in range(PILOT_STRIDE, grid_n - PILOT_STRIDE + 1, PILOT_STRIDE):
            in_tl = r < FINDER_SIZE + 10 and c < FINDER_SIZE + 10
            in_tr = r < FINDER_SIZE + 10 and c >= grid_n - FINDER_SIZE - 10
            in_bl = r >= grid_n - FINDER_SIZE - 10 and c < FINDER_SIZE + 10
            in_br = r >= grid_n - FINDER_SIZE - 10 and c >= grid_n - FINDER_SIZE - 10
            if not (in_tl or in_tr or in_bl or in_br):
                pts.append((r, c))
    return pts


def _build_layout(profile_name: str):
    """Build deterministic structural masks, 4-edge calibration ring, and payload module coordinates."""
    p = PROFILES[profile_name]
    N = p["grid_n"]
    ring = p["cal_ring"]
    spec = CONSTELLATIONS[p["constellation"]]

    # Zone codes: 0 = structural, 1 = 4-edge calibration ring, 2 = payload data
    zones = np.full((N, N), 2, dtype=np.uint8)
    grid_struct = np.full((N, N, 3), 0.5, dtype=np.float32)

    # Perimeter 3-module border (timing + white guard)
    for i in range(N):
        v = 0.0 if (i % 2 == 0) else 1.0
        grid_struct[0, i, :] = v
        grid_struct[N - 1, i, :] = v
        grid_struct[i, 0, :] = v
        grid_struct[i, N - 1, :] = v
    grid_struct[1, 1:N - 1, :] = 1.0
    grid_struct[N - 2, 1:N - 1, :] = 1.0
    grid_struct[1:N - 1, 1, :] = 1.0
    grid_struct[1:N - 1, N - 2, :] = 1.0
    zones[:3, :] = 0
    zones[-3:, :] = 0
    zones[:, :3] = 0
    zones[:, -3:] = 0

    # 4-edge calibration ring (top, bottom, left, right strips inside the border)
    zones[16:16 + ring, 3:N - 3] = 1
    zones[N - 16 - ring:N - 16, 3:N - 3] = 1
    zones[16:N - 16, 3:3 + ring] = 1
    zones[16:N - 16, N - 3 - ring:N - 3] = 1

    # 4 identical 14x14 corner bullseyes (2-module thick rings)
    for (r0, c0) in [(0, 0), (0, N - FINDER_SIZE), (N - FINDER_SIZE, N - FINDER_SIZE), (N - FINDER_SIZE, 0)]:
        draw_bullseye(grid_struct, r0, c0)
        zones[r0:r0 + FINDER_SIZE + 1, c0:c0 + FINDER_SIZE + 1] = 0

    # 6x6 Orientation Beacons (TL = White, TR/BR/BL = Black)
    beacons = [
        (4, 16, 1.0),
        (16, N - 10, 0.0),
        (N - 10, N - 22, 0.0),
        (N - 22, 4, 0.0),
    ]
    for (br, bc, bval) in beacons:
        grid_struct[br:br + 6, bc:bc + 6, :] = bval
        zones[max(0, br - 1):min(N, br + 7), max(0, bc - 1):min(N, bc + 7)] = 0

    # Blur-proof 4x4 interior pilot anchors: 2x2 White core inside 4x4 Black frame, centered at (pr, pc)
    pilots = _pilot_centers(N)
    for (pr, pc) in pilots:
        grid_struct[pr - 2:pr + 2, pc - 2:pc + 2, :] = 0.0
        grid_struct[pr - 1:pr + 1, pc - 1:pc + 1, :] = 1.0
        zones[pr - 2:pr + 2, pc - 2:pc + 2] = 0

    # Fill 4-edge calibration ring (zone 1) with deterministic cross-language SplitMix64 transitions
    # Matches Swift `LatticeProfile.buildCalibrationGroundTruth()` bit-for-bit!
    cal_mask = (zones == 1)
    cal_spec = CONSTELLATIONS["64ary"] if p["constellation"] != "8ary" else spec
    lv_r, lv_g, lv_b = cal_spec["r"], cal_spec["g"], cal_spec["b"]
    nr, ng, nb = len(lv_r), len(lv_g), len(lv_b)
    mask64 = 0xFFFFFFFFFFFFFFFF
    state = (777000 + p["profile_id"]) & mask64

    def _sm64_next():
        nonlocal state
        state = (state + 0x9E3779B97F4A7C15) & mask64
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask64
        return z ^ (z >> 31)

    rs, cs = np.where(cal_mask)
    for r_i, c_i in zip(rs, cs):
        grid_struct[r_i, c_i, 0] = lv_r[_sm64_next() % nr]
        grid_struct[r_i, c_i, 1] = lv_g[_sm64_next() % ng]
        grid_struct[r_i, c_i, 2] = lv_b[_sm64_next() % nb]

    return grid_struct, zones, np.array(pilots, dtype=np.int32)


def _bits_to_linear_rgb(bits: np.ndarray, n_mods: int, spec: dict) -> np.ndarray:
    """Gray-map coded bitstream onto linear RGB values for n_mods modules."""
    b_mod = spec["bits"]
    total_slots = n_mods * b_mod
    if len(bits) < total_slots:
        # Pad remaining unused trailing modules deterministically (balanced)
        pad = np.random.default_rng(4242).integers(0, 2, size=total_slots - len(bits), dtype=np.uint8)
        bits = np.concatenate([bits, pad])
    B = bits[:total_slots].reshape(n_mods, b_mod)

    rgb = np.empty((n_mods, 3), dtype=np.float32)
    off = 0
    for ch, key in enumerate(("r", "g", "b")):
        levels = spec[key]
        if len(levels) == 2:
            idx = B[:, off]
            off += 1
        else:
            # Inverse Gray-4: 00->0, 01->1, 11->2, 10->3
            b0, b1 = B[:, off], B[:, off + 1]
            idx = (b0 << 1) | (b0 ^ b1)
            off += 2
        rgb[:, ch] = levels[idx]
    return rgb


def _linear_rgb_to_llrs(est_rgb: np.ndarray, raw_obs: np.ndarray, sigma_rgb: np.ndarray, spec: dict) -> np.ndarray:
    """Compute calibrated soft bit LLRs (positive => bit 0, negative => bit 1) for all payload modules."""
    n_mods = est_rgb.shape[0]
    b_mod = spec["bits"]
    llrs = np.empty((n_mods, b_mod), dtype=np.float32)

    # Soft erasure attenuation for severely saturated/occluded modules (e.g. bright specular reflection)
    clipped = (raw_obs[:, 0] > 0.96) & (raw_obs[:, 1] > 0.96) & (raw_obs[:, 2] > 0.96)
    erasure_scale = np.where(clipped, 0.05, 1.0).astype(np.float32)

    off = 0
    for ch, key in enumerate(("r", "g", "b")):
        levels = spec[key]
        sig = max(0.02, float(sigma_rgb[ch]))
        inv2v = 1.0 / (2.0 * sig * sig)
        x = est_rgb[:, ch]
        if len(levels) == 2:
            s0, s1 = float(levels[0]), float(levels[1])
            # Exact Gaussian LLR: log P(0|x)/P(1|x) = ((x-s1)^2 - (x-s0)^2)/(2*sig^2)
            llrs[:, off] = ((x - s1) ** 2 - (x - s0) ** 2) * inv2v * erasure_scale
            off += 1
        else:
            # 4-level Gray-coded (00, 01, 11, 10)
            # d_i = -(x - s_i)^2 / (2*sig^2)
            d = -((x[:, None] - levels[None, :]) ** 2) * inv2v  # (n_mods, 4)
            # Bit 0 (MSB): 0 for {0, 1}, 1 for {2, 3}
            l0 = np.logaddexp(d[:, 0], d[:, 1]) - np.logaddexp(d[:, 2], d[:, 3])
            # Bit 1 (LSB): 0 for {0, 3}, 1 for {1, 2}
            l1 = np.logaddexp(d[:, 0], d[:, 3]) - np.logaddexp(d[:, 1], d[:, 2])
            llrs[:, off] = l0 * erasure_scale
            llrs[:, off + 1] = l1 * erasure_scale
            off += 2

    return np.clip(llrs.ravel(), -20.0, 20.0)


def encode_image(
    payload: bytes,
    profile_name: str = "M1_25KB_8ARY",
    pre_emphasis: float = 0.0,
) -> tuple[np.ndarray, dict]:
    """Encode arbitrary binary payload into a static sRGB uint8 PNG-ready image.

    When pre_emphasis > 0 (e.g., 0.15-0.25), applies 2D high-frequency Laplacian pre-emphasis
    to the linear radiance calibration+data grid to pre-compensate optical PSF rolloff.
    """
    t0 = time.perf_counter()
    p = PROFILES[profile_name]
    spec = CONSTELLATIONS[p["constellation"]]
    grid, zones, pilots = _build_layout(profile_name)

    data_mask = (zones == 2)
    n_data_mods = int(data_mask.sum())
    max_coded_bits = n_data_mods * spec["bits"]

    coded_bits, fec_meta = encode_payload_to_bits(
        payload, profile_id=p["profile_id"], fixed_payload_bytes=p["target_bytes"]
    )
    if len(coded_bits) > max_coded_bits:
        raise ValueError(f"Payload needs {len(coded_bits)} coded bits, but profile {profile_name} has {max_coded_bits}.")

    grid[data_mask] = _bits_to_linear_rgb(coded_bits, n_data_mods, spec)

    if pre_emphasis > 0.0:
        # Apply 2D unsharp pre-emphasis strictly to non-structural modules (zones >= 1)
        active = (zones >= 1)
        # Slightly contract base signal toward 0.50 so Laplacian overshoot avoids hard [0, 1] clipping
        scale = 1.0 / (1.0 + 0.5 * pre_emphasis)
        g_scaled = np.where(active[:, :, None], 0.5 + (grid - 0.5) * scale, grid).astype(np.float32)
        nbr_avg = cv2.GaussianBlur(g_scaled, (3, 3), 0.85, borderType=cv2.BORDER_REPLICATE)
        g_pre = np.clip(g_scaled + pre_emphasis * (g_scaled - nbr_avg), 0.0, 1.0)
        grid = np.where(active[:, :, None], g_pre, grid).astype(np.float32)

    srgb = linear_to_srgb_u8(grid)
    q = p["quiet_mods"]
    px = p["px_per_mod"]
    padded = np.pad(srgb, ((q, q), (q, q), (0, 0)), constant_values=255)
    img_u8 = np.repeat(np.repeat(padded, px, axis=0), px, axis=1)

    meta = {
        "profile": profile_name,
        "pre_emphasis": pre_emphasis,
        "grid_n": p["grid_n"],
        "image_px": int(img_u8.shape[0]),
        "total_mods_with_quiet": p["grid_n"] + 2 * q,
        "data_modules": n_data_mods,
        "available_coded_bits": max_coded_bits,
        "encode_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        **fec_meta,
    }
    return img_u8, meta


def _detect_corners(img_gray_u8: np.ndarray, grid_n: int) -> np.ndarray:
    """Detect 4 corner bullseyes and orient [TL, TR, BR, BL] using the 6x6 orientation beacons."""
    h, w = img_gray_u8.shape
    block = max(31, (min(h, w) // 20) | 1)
    # Mild 3x3 blur prevents high-ISO sensor shot noise from spawning 100k+ spurious micro-contours
    smooth = cv2.GaussianBlur(img_gray_u8, (3, 3), 0.8)
    bw = cv2.adaptiveThreshold(smooth, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block, 5)
    contours, hierarchy = cv2.findContours(bw, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None or len(contours) == 0:
        raise RuntimeError("No contours found.")
    hier = hierarchy[0]

    candidates = []
    min_area = (min(h, w) * 0.005) ** 2
    max_area = (min(h, w) * 0.14) ** 2
    for idx, cnt in enumerate(contours):
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_area:
            continue
        c = hier[idx][2]
        if c < 0:
            continue
        has_gc = False
        while c >= 0:
            ca = cv2.contourArea(contours[c])
            if 0.15 * area <= ca <= 0.78 * area and hier[c][2] >= 0:
                gc = hier[c][2]
                while gc >= 0:
                    gca = cv2.contourArea(contours[gc])
                    if 0.02 * area <= gca <= 0.55 * area:
                        has_gc = True
                        break
                    gc = hier[gc][0]
            if has_gc:
                break
            c = hier[c][0]
        if not has_gc:
            continue
        rect = cv2.minAreaRect(cnt)
        rw, rh = rect[1]
        if rw < 5 or rh < 5 or (max(rw, rh) / min(rw, rh)) > 2.2 or (area / (rw * rh)) < 0.52:
            continue
        M = cv2.moments(cnt)
        if M["m00"] <= 0:
            continue
        candidates.append((M["m10"] / M["m00"], M["m01"] / M["m00"], area, rw, rh))

    if len(candidates) < 4:
        raise RuntimeError(f"Found only {len(candidates)} corner bullseyes (need 4).")

    candidates.sort(key=lambda t: t[2], reverse=True)
    merged = []
    for cand in candidates:
        cx, cy, area, rw, rh = cand
        if any(math.hypot(cx - m[0], cy - m[1]) < 0.6 * max(rw, rh) for m in merged):
            continue
        merged.append(cand)
    if len(merged) < 4:
        raise RuntimeError(f"Only {len(merged)} distinct bullseyes.")

    if len(merged) > 4:
        from itertools import combinations
        best_q, best_s = None, -1.0
        for quad in combinations(merged[:10], 4):
            qa = [p[2] for p in quad]
            if max(qa) / min(qa) > 3.2:
                continue
            pts = np.array([[p[0], p[1]] for p in quad], dtype=np.float32)
            if len(cv2.convexHull(pts)) != 4:
                continue
            s = cv2.contourArea(cv2.convexHull(pts))
            if s > best_s:
                best_s, best_q = s, quad
        if best_q is None:
            raise RuntimeError("No valid 4-corner quadrilateral.")
        merged = list(best_q)

    pts = np.array([[m[0], m[1]] for m in merged], dtype=np.float32)
    center = pts.mean(axis=0)
    pts = pts[np.argsort(np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0]))]

    # Orient TL using the 6x6 white beacon at (19, 7)
    c_off = FINDER_SIZE * 0.5
    canon_c = np.array([[c_off, c_off], [grid_n - c_off, c_off], [grid_n - c_off, grid_n - c_off], [c_off, grid_n - c_off]], dtype=np.float32)
    H_inv = cv2.getPerspectiveTransform(canon_c, pts)
    b_canon = np.array([[[19.0, 7.0]], [[grid_n - 7.0, 19.0]], [[grid_n - 19.0, grid_n - 7.0]], [[7.0, grid_n - 19.0]]], dtype=np.float32)
    b_img = cv2.perspectiveTransform(b_canon, H_inv).reshape(4, 2)
    b_vals = []
    for (bx, by) in b_img:
        ix, iy = int(round(bx)), int(round(by))
        patch = img_gray_u8[max(0, iy - 3):min(h, iy + 4), max(0, ix - 3):min(w, ix + 4)]
        b_vals.append(float(patch.mean()) if patch.size else 0.0)
    tl_idx = int(np.argmax(b_vals))
    return np.roll(pts, -tl_idx, axis=0)


def _poly3_design(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3])


def _fit_robust_poly3(xs: np.ndarray, ys: np.ndarray, vals: np.ndarray) -> np.ndarray:
    A = _poly3_design(xs, ys).astype(np.float64)
    b = vals.astype(np.float64)
    w = np.ones_like(b)
    for _ in range(5):
        coef, _, _, _ = np.linalg.lstsq(A * w[:, None], b * w, rcond=None)
        resid = np.abs(A @ coef - b)
        mad = max(0.05, float(np.median(resid)))
        w = 1.0 / np.maximum(1.0, resid / (2.0 * mad))
    return coef


def _match_pilots_4x4(
    canon_gray: np.ndarray,
    p_coords: list[int],
    pilot_set: set[tuple[int, int]],
    tmpl: np.ndarray,
    search_r: int,
    init_dx: np.ndarray | None = None,
    init_dy: np.ndarray | None = None,
    min_corr: float = 0.45,
) -> tuple[np.ndarray, np.ndarray]:
    """Match blur-proof 4x4 (2x2 White inside 4x4 Black) pilot template centered at (pr, pc)."""
    S = CANON_SCALE
    pad_px = CANON_PAD * S
    h, w = canon_gray.shape
    tw = 4 * S
    half_t = tw // 2
    gn = len(p_coords)
    dx_grid = np.full((gn, gn), np.nan, dtype=np.float32)
    dy_grid = np.full((gn, gn), np.nan, dtype=np.float32)

    for gi, pr in enumerate(p_coords):
        for gj, pc in enumerate(p_coords):
            if (pr, pc) not in pilot_set:
                continue
            ox0 = float(init_dx[gi, gj]) if init_dx is not None else 0.0
            oy0 = float(init_dy[gi, gj]) if init_dy is not None else 0.0
            # Pilot spans [pr-2..pr+2) so its exact geometric center is at module coordinate (pc, pr)
            cx = (pc + ox0) * S + pad_px
            cy = (pr + oy0) * S + pad_px
            ix, iy = int(round(cx)), int(round(cy))
            x0 = ix - half_t - search_r
            y0 = iy - half_t - search_r
            x1 = x0 + tw + 2 * search_r
            y1 = y0 + tw + 2 * search_r
            if x0 < 0 or y0 < 0 or x1 >= w or y1 >= h:
                continue
            roi = canon_gray[y0:y1, x0:x1].astype(np.float32)
            res = cv2.matchTemplate(roi, tmpl, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)
            if max_val < min_corr:
                continue
            mx, my = max_loc
            sub_x, sub_y = float(mx), float(my)
            if 0 < mx < res.shape[1] - 1:
                v0, v1, v2 = res[my, mx - 1], res[my, mx], res[my, mx + 1]
                denom = (v0 - 2 * v1 + v2)
                if abs(denom) > 1e-6:
                    sub_x += 0.5 * (v0 - v2) / denom
            if 0 < my < res.shape[0] - 1:
                v0, v1, v2 = res[my - 1, mx], res[my, mx], res[my + 1, mx]
                denom = (v0 - 2 * v1 + v2)
                if abs(denom) > 1e-6:
                    sub_y += 0.5 * (v0 - v2) / denom

            found_cx = x0 + sub_x + half_t
            found_cy = y0 + sub_y + half_t
            dx_grid[gi, gj] = (found_cx - pad_px) / S - pc
            dy_grid[gi, gj] = (found_cy - pad_px) / S - pr

    return dx_grid, dy_grid


def _refine_mesh_4x4(canon_gray: np.ndarray, grid_n: int, pilots: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict]:
    S = CANON_SCALE
    tmpl = np.zeros((4 * S, 4 * S), dtype=np.float32)
    tmpl[S:3 * S, S:3 * S] = 1.0
    tmpl -= tmpl.mean()

    p_coords = list(range(PILOT_STRIDE, grid_n - PILOT_STRIDE + 1, PILOT_STRIDE))
    gn = len(p_coords)
    pilot_set = set((int(r), int(c)) for r, c in pilots)
    p_norm = (np.array(p_coords, dtype=np.float32) / (grid_n * 0.5)) - 1.0
    gy_norm, gx_norm = np.meshgrid(p_norm, p_norm, indexing="ij")

    dx1, dy1 = _match_pilots_4x4(canon_gray, p_coords, pilot_set, tmpl, search_r=int(round(4.5 * S)), min_corr=0.45)
    valid1 = ~np.isnan(dx1)
    if valid1.sum() < 15:
        return np.zeros((grid_n, grid_n), dtype=np.float32), np.zeros((grid_n, grid_n), dtype=np.float32), {
            "pilots_locked": int(valid1.sum()), "pilots_total": int(len(pilots)),
        }

    cx_poly = _fit_robust_poly3(gx_norm[valid1], gy_norm[valid1], dx1[valid1])
    cy_poly = _fit_robust_poly3(gx_norm[valid1], gy_norm[valid1], dy1[valid1])
    A_grid = _poly3_design(gx_norm.ravel(), gy_norm.ravel())
    dx_pred = (A_grid @ cx_poly).reshape(gn, gn).astype(np.float32)
    dy_pred = (A_grid @ cy_poly).reshape(gn, gn).astype(np.float32)

    dx2, dy2 = _match_pilots_4x4(
        canon_gray, p_coords, pilot_set, tmpl,
        search_r=int(round(1.25 * S)), init_dx=dx_pred, init_dy=dy_pred, min_corr=0.35,
    )
    valid2 = ~np.isnan(dx2)
    if valid2.sum() >= 15:
        cx_poly = _fit_robust_poly3(gx_norm[valid2], gy_norm[valid2], dx2[valid2])
        cy_poly = _fit_robust_poly3(gx_norm[valid2], gy_norm[valid2], dy2[valid2])
        dx_pred = (A_grid @ cx_poly).reshape(gn, gn).astype(np.float32)
        dy_pred = (A_grid @ cy_poly).reshape(gn, gn).astype(np.float32)

    res_x = np.where(valid2 & (np.abs(dx2 - dx_pred) < 0.45), dx2 - dx_pred, 0.0).astype(np.float32)
    res_y = np.where(valid2 & (np.abs(dy2 - dy_pred) < 0.45), dy2 - dy_pred, 0.0).astype(np.float32)
    res_x = cv2.GaussianBlur(res_x, (3, 3), 0.7, borderType=cv2.BORDER_REPLICATE)
    res_y = cv2.GaussianBlur(res_y, (3, 3), 0.7, borderType=cv2.BORDER_REPLICATE)

    yy, xx = np.mgrid[0:grid_n, 0:grid_n].astype(np.float32)
    A_full = _poly3_design(((xx / (grid_n * 0.5)) - 1.0).ravel(), ((yy / (grid_n * 0.5)) - 1.0).ravel())
    dx_full = (A_full @ cx_poly).reshape(grid_n, grid_n).astype(np.float32)
    dy_full = (A_full @ cy_poly).reshape(grid_n, grid_n).astype(np.float32)

    map_x = np.clip((xx - PILOT_STRIDE) / PILOT_STRIDE, 0.0, gn - 1.0)
    map_y = np.clip((yy - PILOT_STRIDE) / PILOT_STRIDE, 0.0, gn - 1.0)
    dx_full += cv2.remap(res_x, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    dy_full += cv2.remap(res_y, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    return dx_full, dy_full, {"pilots_locked": int(valid2.sum()), "pilots_total": int(len(pilots))}


def _extract_modules(canon_lin: np.ndarray, grid_n: int, dx_mod: np.ndarray, dy_mod: np.ndarray) -> np.ndarray:
    S = CANON_SCALE
    pad_px = CANON_PAD * S
    yy, xx = np.mgrid[0:grid_n, 0:grid_n].astype(np.float32)
    cx = (xx + 0.5 + dx_mod) * S + pad_px
    cy = (yy + 0.5 + dy_mod) * S + pad_px
    acc = np.zeros((grid_n, grid_n, 3), dtype=np.float32)
    for oy in (-0.18 * S, 0.18 * S):
        for ox in (-0.18 * S, 0.18 * S):
            acc += cv2.remap(canon_lin, (cx + ox).astype(np.float32), (cy + oy).astype(np.float32),
                             interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc * 0.25


def _extract_modules_bayer_direct(
    bayer_rggb: np.ndarray,
    H_init: np.ndarray,
    grid_n: int,
    dx_mod: np.ndarray,
    dy_mod: np.ndarray,
) -> np.ndarray:
    """Bayer-direct super-sampled module integrator (Milestone M3).

    Projects each module's refined 2x2 sub-module integration footprint directly through
    H_init^{-1} onto the native un-demosaiced RGGB sensor sub-planes (R, G1, G2, B),
    eliminating both Bayer demosaic colour-fringing and intermediate perspective-warp blur.
    """
    S = CANON_SCALE
    pad_px = CANON_PAD * S
    H_inv = np.linalg.inv(H_init.astype(np.float64))

    r_plane = np.ascontiguousarray(bayer_rggb[0::2, 0::2], dtype=np.float32)
    g1_plane = np.ascontiguousarray(bayer_rggb[0::2, 1::2], dtype=np.float32)
    g2_plane = np.ascontiguousarray(bayer_rggb[1::2, 0::2], dtype=np.float32)
    b_plane = np.ascontiguousarray(bayer_rggb[1::2, 1::2], dtype=np.float32)

    yy, xx = np.mgrid[0:grid_n, 0:grid_n].astype(np.float64)
    cx0 = (xx + 0.5 + dx_mod.astype(np.float64)) * S + pad_px
    cy0 = (yy + 0.5 + dy_mod.astype(np.float64)) * S + pad_px

    acc = np.zeros((grid_n, grid_n, 3), dtype=np.float32)
    taps = (-0.18 * S, 0.18 * S)
    for oy in taps:
        for ox in taps:
            X = cx0 + ox
            Y = cy0 + oy
            w = H_inv[2, 0] * X + H_inv[2, 1] * Y + H_inv[2, 2]
            u = ((H_inv[0, 0] * X + H_inv[0, 1] * Y + H_inv[0, 2]) / w).astype(np.float32)
            v = ((H_inv[1, 0] * X + H_inv[1, 1] * Y + H_inv[1, 2]) / w).astype(np.float32)

            u_e = u * 0.5
            v_e = v * 0.5
            u_o = (u - 1.0) * 0.5
            v_o = (v - 1.0) * 0.5

            acc[:, :, 0] += cv2.remap(r_plane, u_e, v_e, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            g1 = cv2.remap(g1_plane, u_o, v_e, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            g2 = cv2.remap(g2_plane, u_e, v_o, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            acc[:, :, 1] += 0.5 * (g1 + g2)
            acc[:, :, 2] += cv2.remap(b_plane, u_o, v_o, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    return acc * 0.25


def _mmse31_equalize(
    obs: np.ndarray,
    gt_cal: np.ndarray,
    cal_mask: np.ndarray,
    quadrant_blend: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Fit 31-feature 2D Spatial-Chromatic MMSE equalizer on cal_mask and apply to full grid.

    When quadrant_blend=True, fits 4 quadrant-localized equalizers (TL, TR, BL, BR) on the
    4-edge calibration ring (excluding severely clipped/occluded calibration modules) and
    bilinearly blends them across the grid to cancel diagonal glare gradients, vignetting,
    and off-axis viewing-angle colour/PSF drift.
    """
    H, W, _ = obs.shape
    pad = np.pad(obs, ((1, 1), (1, 1), (0, 0)), mode="edge")
    feats = [np.ones((H, W, 1), dtype=np.float32)]
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            feats.append(pad[1 + dr:1 + dr + H, 1 + dc:1 + dc + W, :])
    feats.append(obs * obs)
    F_mat = np.concatenate(feats, axis=-1)  # (H, W, 31)

    # Reject saturated/occluded calibration pixels from fitting
    clean_cal = cal_mask & ~((obs[:, :, 0] > 0.96) & (obs[:, :, 1] > 0.96) & (obs[:, :, 2] > 0.96))
    if clean_cal.sum() < 200:
        clean_cal = cal_mask

    def fit_w(mask: np.ndarray) -> np.ndarray:
        X = F_mat[mask].astype(np.float64)
        Y = gt_cal[mask].astype(np.float64)
        reg = 1e-4 * X.shape[0] * np.eye(31, dtype=np.float64)
        reg[0, 0] = 0.0
        return np.linalg.solve(X.T @ X + reg, X.T @ Y).astype(np.float32)

    W_global = fit_w(clean_cal)
    if not quadrant_blend:
        est = np.tensordot(F_mat, W_global, axes=([2], [0])).astype(np.float32)
        sigma_rgb = np.std(est[clean_cal] - gt_cal[clean_cal], axis=0).astype(np.float32)
        return est, sigma_rgb

    mid_r, mid_c = H // 2, W // 2
    q_masks = [
        clean_cal.copy(), clean_cal.copy(), clean_cal.copy(), clean_cal.copy(),
    ]
    q_masks[0][mid_r:, :] = False; q_masks[0][:, mid_c:] = False  # TL
    q_masks[1][mid_r:, :] = False; q_masks[1][:, :mid_c] = False  # TR
    q_masks[2][:mid_r, :] = False; q_masks[2][:, mid_c:] = False  # BL
    q_masks[3][:mid_r, :] = False; q_masks[3][:, :mid_c] = False  # BR

    W_q = [fit_w(m) if m.sum() >= 300 else W_global for m in q_masks]
    est_q = [np.tensordot(F_mat, w, axes=([2], [0])).astype(np.float32) for w in W_q]

    # Smooth bilinear spatial weights between quadrant centers (0.25..0.75 normalized)
    ry = np.clip((np.linspace(0.0, 1.0, H, dtype=np.float32) - 0.25) / 0.5, 0.0, 1.0)[:, None, None]
    rx = np.clip((np.linspace(0.0, 1.0, W, dtype=np.float32) - 0.25) / 0.5, 0.0, 1.0)[None, :, None]
    est = (
        (1.0 - ry) * (1.0 - rx) * est_q[0]
        + (1.0 - ry) * rx * est_q[1]
        + ry * (1.0 - rx) * est_q[2]
        + ry * rx * est_q[3]
    ).astype(np.float32)

    sigma_rgb = np.std(est[clean_cal] - gt_cal[clean_cal], axis=0).astype(np.float32)
    return est, sigma_rgb


def decode_image(
    img: np.ndarray,
    profile_name: str = "M1_25KB_8ARY",
    is_linear: bool = False,
    quadrant_blend: bool = True,
) -> tuple[bytes, dict]:
    """Full end-to-end offline optical decoder: photo (sRGB, linear RGB, or 2D RGGB Bayer mosaic) -> verified payload."""
    t0 = time.perf_counter()
    p = PROFILES[profile_name]
    N = p["grid_n"]
    spec = CONSTELLATIONS[p["constellation"]]
    grid_struct, zones, pilots = _build_layout(profile_name)

    is_bayer_direct = (img.ndim == 2)
    if is_bayer_direct:
        bayer_lin = np.clip(img.astype(np.float32), 0.0, 1.0)
        # Fast luminance image for geometry tracking only; colour readout uses native un-demosaiced RGGB planes
        bayer_u16 = np.round(bayer_lin * 65535.0).astype(np.uint16)
        g_lin = cv2.cvtColor(bayer_u16, cv2.COLOR_BAYER_BG2GRAY).astype(np.float32) / 65535.0
        img_gray = np.clip(np.round(np.power(np.clip(g_lin, 0.0, 1.0), 1.0 / 2.2) * 255.0), 0, 255).astype(np.uint8)
        img_lin = None
    elif is_linear:
        img_lin = np.clip(img.astype(np.float32), 0.0, 1.0)
        img_gray = np.clip(np.round(np.power(np.clip(img_lin[:, :, 1], 0, 1), 1.0 / 2.2) * 255.0), 0, 255).astype(np.uint8)
    else:
        img_u8 = img.astype(np.uint8)
        img_lin = srgb_u8_to_linear(img_u8)
        img_gray = cv2.cvtColor(img_u8, cv2.COLOR_RGB2GRAY)

    corners = _detect_corners(img_gray, N)
    S = CANON_SCALE
    pad = CANON_PAD
    c_off = FINDER_SIZE * 0.5
    dst_pts = np.array([
        [(c_off + pad) * S, (c_off + pad) * S],
        [(N - c_off + pad) * S, (c_off + pad) * S],
        [(N - c_off + pad) * S, (N - c_off + pad) * S],
        [(c_off + pad) * S, (N - c_off + pad) * S],
    ], dtype=np.float32)
    H_init = cv2.getPerspectiveTransform(corners, dst_pts)
    canon_size = (N + 2 * pad) * S
    canon_gray = cv2.warpPerspective(img_gray, H_init, (canon_size, canon_size), flags=cv2.INTER_LINEAR)

    dx_mod, dy_mod, mesh_stats = _refine_mesh_4x4(canon_gray, N, pilots)
    if is_bayer_direct:
        obs = _extract_modules_bayer_direct(bayer_lin, H_init, N, dx_mod, dy_mod)
    else:
        canon_lin = cv2.warpPerspective(img_lin, H_init, (canon_size, canon_size), flags=cv2.INTER_LINEAR)
        obs = _extract_modules(canon_lin, N, dx_mod, dy_mod)

    cal_mask = (zones == 1)
    data_mask = (zones == 2)
    est, sigma_rgb = _mmse31_equalize(obs, grid_struct, cal_mask, quadrant_blend=quadrant_blend)

    llrs = _linear_rgb_to_llrs(est[data_mask], obs[data_mask], sigma_rgb, spec)
    payload, fec_stats = decode_llrs_to_payload(llrs, p["target_bytes"])

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    A = 0.92
    snr_db = [round(float(10.0 * math.log10((A * A / 12.0) / max(1e-9, s * s))), 2) for s in sigma_rgb]
    return payload, {
        "profile": profile_name,
        "bayer_direct": is_bayer_direct,
        "quadrant_blend": quadrant_blend,
        "decode_ms": elapsed_ms,
        "mesh_stats": mesh_stats,
        "cal_sigma_rgb": [round(float(s), 4) for s in sigma_rgb],
        "cal_snr_db_rgb": snr_db,
        **fec_stats,
    }


if __name__ == "__main__":
    import json
    import sys
    from PIL import Image
    if len(sys.argv) < 3:
        print("Usage: python3 bitzy_lattice.py decode <photo_path> [PROFILE_NAME] [out_file]")
        print("Profiles:", ", ".join(PROFILES.keys()))
        sys.exit(1)
    cmd, photo_path = sys.argv[1], sys.argv[2]
    profile = sys.argv[3] if len(sys.argv) > 3 else "M1_25KB_8ARY"
    out_file = sys.argv[4] if len(sys.argv) > 4 else None
    if cmd == "decode":
        img = np.asarray(Image.open(photo_path).convert("RGB"))
        payload, stats = decode_image(img, profile_name=profile, is_linear=False)
        print(json.dumps(stats, indent=2))
        if out_file and stats.get("sha256_match"):
            with open(out_file, "wb") as f:
                f.write(payload)
            print(f"Wrote verified {len(payload)} bytes to {out_file}")
