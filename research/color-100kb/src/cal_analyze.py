#!/usr/bin/env python3
"""Milestone M0 Optical Calibration Target Detector & Channel Analyzer.

Accepts either:
  - A Tier-1 simulated image (float32 linear Bayer RAW or uint8 sRGB JPEG), OR
  - A Tier-2 real iPhone photograph (.jpg, .png, .tif, .heic if PIL supports, or 16-bit linear TIFF/DNG)

Pipeline:
  1. Automatic 4-corner concentric bullseye detection (rotation/perspective invariant)
  2. Initial 8-DOF homography warp into canonical oversampled space (4 px/module)
  3. Sub-pixel refinement of all 19x19 interior pilot anchors -> piecewise local mesh unwarp
  4. Module-core linear RGB extraction across all 480x480 modules
  5. Fit TWO equalizers strictly on Zone A (calibration bands):
       (a) Baseline Per-Module 3x3 Linear Unmixer + Bias (4 features)
       (b) Proposed 2D Spatial-Chromatic MMSE Equalizer (31 features: 3x3 neighbourhood + quadratic gamma + bias)
  6. Score held-out Zones B (8-ary), C (16-ary), D (32-ary), E (64-ary) for:
       - Per-channel residual noise std (sigma_eff) & effective SNR (dB)
       - Gray-coded pre-FEC Bit Error Rate (BER)
       - Implied net binary capacity (KB) on a 480x480 grid at rate-0.75 soft LDPC+RS.
"""
import json
import math
import os
import sys
import time
import numpy as np
import cv2
from PIL import Image

from cal_target import (
    GRID_N, FINDER_SIZE, PILOT_STRIDE, CONSTELLATIONS,
    GRAY_2, GRAY_4, srgb_u8_to_linear,
)

CANON_SCALE = 4  # canonical pixels per module during unwarp (480 * 4 = 1920 px)
CANON_PAD = 12   # padding in modules around canonical warp


def _detect_corner_bullseyes(img_gray_u8: np.ndarray) -> np.ndarray:
    """Detect the 4 concentric 14x14 corner bullseyes and return centers ordered [TL, TR, BR, BL]."""
    h, w = img_gray_u8.shape
    # Adaptive threshold handles uneven ambient lighting & vignetting
    block = max(31, (min(h, w) // 20) | 1)
    bw = cv2.adaptiveThreshold(
        img_gray_u8, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, block, 5,
    )
    contours, hierarchy = cv2.findContours(bw, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None or len(contours) == 0:
        raise RuntimeError("No contours found in image.")
    hier = hierarchy[0]

    # Look for outer black square contours that contain at least one child (white ring)
    # and grandchild (black center), with square-ish bounding box.
    candidates = []
    min_area = (min(h, w) * 0.005) ** 2
    max_area = (min(h, w) * 0.14) ** 2

    for idx, cnt in enumerate(contours):
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_area:
            continue
        child = hier[idx][2]
        if child < 0:
            continue
        # Check if any child contour has a nested grandchild (depth >= 2)
        c = child
        has_grandchild = False
        while c >= 0:
            c_area = cv2.contourArea(contours[c])
            if 0.15 * area <= c_area <= 0.78 * area and hier[c][2] >= 0:
                gc = hier[c][2]
                while gc >= 0:
                    gc_area = cv2.contourArea(contours[gc])
                    if 0.02 * area <= gc_area <= 0.55 * area:
                        has_grandchild = True
                        break
                    gc = hier[gc][0]
            if has_grandchild:
                break
            c = hier[c][0]
        if not has_grandchild:
            continue

        rect = cv2.minAreaRect(cnt)
        rw, rh = rect[1]
        if rw < 5 or rh < 5:
            continue
        aspect = max(rw, rh) / min(rw, rh)
        if aspect > 2.2:
            continue
        fill = area / (rw * rh)
        if fill < 0.52:
            continue

        M = cv2.moments(cnt)
        if M["m00"] <= 0:
            continue
        cx, cy = M["m10"] / M["m00"], M["m01"] / M["m00"]
        candidates.append((cx, cy, area, rw, rh))

    if len(candidates) < 4:
        raise RuntimeError(f"Found only {len(candidates)} bullseye candidates (need 4).")

    # Merge duplicate concentric rings whose centers are within 0.6*size, keeping largest outer ring
    candidates.sort(key=lambda t: t[2], reverse=True)
    merged = []
    for cand in candidates:
        cx, cy, area, rw, rh = cand
        r_merge = 0.6 * max(rw, rh)
        if any(math.hypot(cx - m[0], cy - m[1]) < r_merge for m in merged):
            continue
        merged.append(cand)

    if len(merged) < 4:
        raise RuntimeError(f"Only {len(merged)} distinct bullseyes after merging.")

    # Select the 4 candidates forming the largest convex quadrilateral with consistent areas
    if len(merged) > 4:
        best_quad = None
        best_score = -1.0
        top = merged[:10]
        from itertools import combinations
        for quad in combinations(top, 4):
            q_areas = [p[2] for p in quad]
            if max(q_areas) / min(q_areas) > 3.2:
                continue
            pts = np.array([[p[0], p[1]] for p in quad], dtype=np.float32)
            hull = cv2.convexHull(pts)
            if len(hull) != 4:
                continue
            q_area = cv2.contourArea(hull)
            if q_area > best_score:
                best_score = q_area
                best_quad = quad
        if best_quad is None:
            raise RuntimeError("Could not form valid 4-corner quadrilateral from bullseyes.")
        merged = list(best_quad)

    pts = np.array([[m[0], m[1]] for m in merged], dtype=np.float32)

    # Order clockwise around centroid
    center = pts.mean(axis=0)
    angles = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0])
    pts = pts[np.argsort(angles)]

    # Identify Top-Left (TL) corner via the 6x6 orientation beacons:
    # In canonical grid, TL beacon center is (19, 7), TR is (GRID_N-7, 19), BR is (GRID_N-19, GRID_N-7), BL is (7, GRID_N-19).
    c_off = FINDER_SIZE * 0.5
    canon_corners = np.array([
        [c_off, c_off],
        [GRID_N - c_off, c_off],
        [GRID_N - c_off, GRID_N - c_off],
        [c_off, GRID_N - c_off],
    ], dtype=np.float32)
    H_inv = cv2.getPerspectiveTransform(canon_corners, pts)
    beacon_canon = np.array([[[19.0, 7.0]], [[GRID_N - 7.0, 19.0]], [[GRID_N - 19.0, GRID_N - 7.0]], [[7.0, GRID_N - 19.0]]], dtype=np.float32)
    beacon_img = cv2.perspectiveTransform(beacon_canon, H_inv).reshape(4, 2)
    beacon_vals = []
    for (bx, by) in beacon_img:
        ix, iy = int(round(bx)), int(round(by))
        patch = img_gray_u8[max(0, iy - 3):min(h, iy + 4), max(0, ix - 3):min(w, ix + 4)]
        beacon_vals.append(float(patch.mean()) if patch.size else 0.0)
    tl_idx = int(np.argmax(beacon_vals))
    ordered = np.roll(pts, -tl_idx, axis=0)
    return ordered  # [TL, TR, BR, BL]


def _poly3_design(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """10-term 2D cubic polynomial basis on normalized [-1, 1]^2 coordinates."""
    return np.column_stack([
        np.ones_like(x), x, y, x * x, x * y, y * y,
        x * x * x, x * x * y, x * y * y, y * y * y,
    ])


def _fit_robust_poly3(xs: np.ndarray, ys: np.ndarray, vals: np.ndarray) -> np.ndarray:
    """Iteratively reweighted least-squares (Huber-like) 2D cubic fit to reject occluded/false pilots."""
    A = _poly3_design(xs, ys).astype(np.float64)
    b = vals.astype(np.float64)
    w = np.ones_like(b)
    for _ in range(5):
        Aw = A * w[:, None]
        bw = b * w
        coef, _, _, _ = np.linalg.lstsq(Aw, bw, rcond=None)
        resid = np.abs(A @ coef - b)
        mad = max(0.05, float(np.median(resid)))
        w = 1.0 / np.maximum(1.0, resid / (2.0 * mad))
    return coef


def _match_pilots_pass(
    canon_gray: np.ndarray,
    p_coords: list[int],
    pilot_set: set[tuple[int, int]],
    tmpl: np.ndarray,
    search_r: int,
    init_dx: np.ndarray | None = None,
    init_dy: np.ndarray | None = None,
    min_corr: float = 0.45,
) -> tuple[np.ndarray, np.ndarray]:
    """Match 3x3 white-in-black pilot template around each pilot with optional initial offset."""
    S = CANON_SCALE
    pad_px = CANON_PAD * S
    h, w = canon_gray.shape
    half_t = (3 * S) // 2
    gn = len(p_coords)
    dx_grid = np.full((gn, gn), np.nan, dtype=np.float32)
    dy_grid = np.full((gn, gn), np.nan, dtype=np.float32)

    for gi, pr in enumerate(p_coords):
        for gj, pc in enumerate(p_coords):
            if (pr, pc) not in pilot_set:
                continue
            ox0 = float(init_dx[gi, gj]) if init_dx is not None else 0.0
            oy0 = float(init_dy[gi, gj]) if init_dy is not None else 0.0
            cx = (pc + 0.5 + ox0) * S + pad_px
            cy = (pr + 0.5 + oy0) * S + pad_px
            ix, iy = int(round(cx)), int(round(cy))
            x0 = ix - half_t - search_r
            y0 = iy - half_t - search_r
            x1 = x0 + 3 * S + 2 * search_r
            y1 = y0 + 3 * S + 2 * search_r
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

            # Exact center of matched template in canonical pixels: x0 + sub_x + half_t
            found_cx = x0 + sub_x + half_t
            found_cy = y0 + sub_y + half_t
            dx_grid[gi, gj] = (found_cx - pad_px) / S - (pc + 0.5)
            dy_grid[gi, gj] = (found_cy - pad_px) / S - (pr + 0.5)

    return dx_grid, dy_grid


def _refine_pilot_mesh(
    canon_gray: np.ndarray,
    pilots: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, dict]:
    """2-pass sub-pixel pilot mesh tracker:
      Pass 1: Wide (+/- 4.5 mod) search + robust 2D cubic polynomial fit (captures radial lens distortion).
      Pass 2: Tight (+/- 1.25 mod) local refinement around cubic surface + smooth residual interpolation.
    """
    S = CANON_SCALE
    tmpl = np.zeros((3 * S, 3 * S), dtype=np.float32)
    tmpl[S:2 * S, S:2 * S] = 1.0
    tmpl -= tmpl.mean()

    p_coords = list(range(PILOT_STRIDE, GRID_N - PILOT_STRIDE + 1, PILOT_STRIDE))
    gn = len(p_coords)
    pilot_set = set((int(r), int(c)) for r, c in pilots)

    # Normalized pilot grid coordinates in [-1, 1]
    p_norm = (np.array(p_coords, dtype=np.float32) / (GRID_N * 0.5)) - 1.0
    gy_norm, gx_norm = np.meshgrid(p_norm, p_norm, indexing="ij")

    # Pass 1: wide search for radial lens distortion up to ~4.5 modules
    dx1, dy1 = _match_pilots_pass(canon_gray, p_coords, pilot_set, tmpl, search_r=int(round(4.5 * S)), min_corr=0.45)
    valid1 = ~np.isnan(dx1)
    if valid1.sum() < 20:
        return np.zeros((GRID_N, GRID_N), dtype=np.float32), np.zeros((GRID_N, GRID_N), dtype=np.float32), {
            "pilots_locked": int(valid1.sum()), "pilots_total": int(len(pilots)), "pre_mesh_rmse_mod": float("nan"),
        }

    cx_poly = _fit_robust_poly3(gx_norm[valid1], gy_norm[valid1], dx1[valid1])
    cy_poly = _fit_robust_poly3(gx_norm[valid1], gy_norm[valid1], dy1[valid1])
    A_grid = _poly3_design(gx_norm.ravel(), gy_norm.ravel())
    dx_pred = (A_grid @ cx_poly).reshape(gn, gn).astype(np.float32)
    dy_pred = (A_grid @ cy_poly).reshape(gn, gn).astype(np.float32)

    # Pass 2: tight local refinement around the smooth cubic lens-distortion surface
    dx2, dy2 = _match_pilots_pass(
        canon_gray, p_coords, pilot_set, tmpl,
        search_r=int(round(1.25 * S)), init_dx=dx_pred, init_dy=dy_pred, min_corr=0.35,
    )
    valid2 = ~np.isnan(dx2)
    # Re-fit final cubic polynomial + tiny local residual smoothing
    if valid2.sum() >= 20:
        cx_poly = _fit_robust_poly3(gx_norm[valid2], gy_norm[valid2], dx2[valid2])
        cy_poly = _fit_robust_poly3(gx_norm[valid2], gy_norm[valid2], dy2[valid2])
        dx_pred = (A_grid @ cx_poly).reshape(gn, gn).astype(np.float32)
        dy_pred = (A_grid @ cy_poly).reshape(gn, gn).astype(np.float32)

    # Local residuals relative to cubic surface (clamped for occluded/bad pilots)
    res_x = np.where(valid2 & (np.abs(dx2 - dx_pred) < 0.45), dx2 - dx_pred, 0.0).astype(np.float32)
    res_y = np.where(valid2 & (np.abs(dy2 - dy_pred) < 0.45), dy2 - dy_pred, 0.0).astype(np.float32)
    res_x = cv2.GaussianBlur(res_x, (3, 3), 0.7, borderType=cv2.BORDER_REPLICATE)
    res_y = cv2.GaussianBlur(res_y, (3, 3), 0.7, borderType=cv2.BORDER_REPLICATE)

    # Evaluate exact cubic polynomial over all 480x480 modules + bilinearly interpolated local residual
    yy, xx = np.mgrid[0:GRID_N, 0:GRID_N].astype(np.float32)
    xn_full = (xx / (GRID_N * 0.5)) - 1.0
    yn_full = (yy / (GRID_N * 0.5)) - 1.0
    A_full = _poly3_design(xn_full.ravel(), yn_full.ravel())
    dx_poly_full = (A_full @ cx_poly).reshape(GRID_N, GRID_N).astype(np.float32)
    dy_poly_full = (A_full @ cy_poly).reshape(GRID_N, GRID_N).astype(np.float32)

    map_x = np.clip((xx - PILOT_STRIDE) / PILOT_STRIDE, 0.0, gn - 1.0)
    map_y = np.clip((yy - PILOT_STRIDE) / PILOT_STRIDE, 0.0, gn - 1.0)
    dx_full = dx_poly_full + cv2.remap(res_x, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    dy_full = dy_poly_full + cv2.remap(res_y, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    shifts = np.hypot(dx2[valid2], dy2[valid2])
    post_res = np.hypot((dx2 - dx_pred)[valid2], (dy2 - dy_pred)[valid2])
    stats = {
        "pilots_locked": int(valid2.sum()),
        "pilots_total": int(len(pilots)),
        "pre_mesh_rmse_mod": round(float(np.sqrt(np.mean(shifts ** 2))), 4),
        "post_poly_rmse_mod": round(float(np.sqrt(np.mean(post_res ** 2))), 4),
        "max_shift_mod": round(float(np.max(shifts)), 4),
    }
    return dx_full, dy_full, stats


def _extract_modules(canon_lin: np.ndarray, dx_mod: np.ndarray, dy_mod: np.ndarray) -> np.ndarray:
    """Extract linear RGB at each 480x480 module core using a 2x2 sub-pixel box inside CANON_SCALE=4."""
    S = CANON_SCALE
    pad_px = CANON_PAD * S
    yy, xx = np.mgrid[0:GRID_N, 0:GRID_N].astype(np.float32)
    cx = (xx + 0.5 + dx_mod) * S + pad_px
    cy = (yy + 0.5 + dy_mod) * S + pad_px

    # Average 4 symmetrically placed interior sub-samples at +/- 0.18 module offsets (central 36% core)
    acc = np.zeros((GRID_N, GRID_N, 3), dtype=np.float32)
    for oy in (-0.18 * S, 0.18 * S):
        for ox in (-0.18 * S, 0.18 * S):
            sample = cv2.remap(
                canon_lin, (cx + ox).astype(np.float32), (cy + oy).astype(np.float32),
                interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE,
            )
            acc += sample
    return acc * 0.25


def _build_features(obs: np.ndarray, mode: str = "mmse31") -> np.ndarray:
    """Build per-module feature matrix for equalization.

    - 'linear4': [1, R, G, B] (per-module 3x3 crosstalk + bias only)
    - 'mmse31':  [1, 3x3 neighborhood RGB (27), center R^2, G^2, B^2 (3)] (31 features)
    """
    H, W, _ = obs.shape
    if mode == "linear4":
        ones = np.ones((H, W, 1), dtype=np.float32)
        return np.concatenate([ones, obs], axis=-1)

    pad = np.pad(obs, ((1, 1), (1, 1), (0, 0)), mode="edge")
    feats = [np.ones((H, W, 1), dtype=np.float32)]
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            feats.append(pad[1 + dr:1 + dr + H, 1 + dc:1 + dc + W, :])
    feats.append(obs * obs)  # quadratic display gamma residual terms
    return np.concatenate(feats, axis=-1)  # (H, W, 31)


def _fit_equalizer(obs: np.ndarray, gt_lin: np.ndarray, cal_mask: np.ndarray, mode: str) -> np.ndarray:
    """Closed-form ridge-regression equalizer W (F x 3) fit strictly on cal_mask."""
    feats = _build_features(obs, mode)
    X = feats[cal_mask].astype(np.float64)    # (N_cal, F)
    Y = gt_lin[cal_mask].astype(np.float64)   # (N_cal, 3)
    F = X.shape[1]
    reg = 1e-4 * X.shape[0] * np.eye(F, dtype=np.float64)
    reg[0, 0] = 0.0  # don't penalize bias
    W = np.linalg.solve(X.T @ X + reg, X.T @ Y)
    return W.astype(np.float32)


def _apply_equalizer(obs: np.ndarray, W: np.ndarray, mode: str) -> np.ndarray:
    feats = _build_features(obs, mode)
    return np.tensordot(feats, W, axes=([2], [0])).astype(np.float32)


def _score_zone(est: np.ndarray, gt_lin: np.ndarray, gt_idx: np.ndarray, mask: np.ndarray, spec: dict) -> dict:
    """Compute held-out residual noise std, SNR (dB), and Gray-coded pre-FEC BER for one constellation zone."""
    e = est[mask]      # (M, 3)
    g = gt_lin[mask]   # (M, 3)
    idx = gt_idx[mask] # (M, 3)

    resid = e - g
    sigma_ch = np.std(resid, axis=0)
    # Signal power on [0.04, 0.96] -> swing A = 0.92
    A = 0.92
    snr_db = [round(float(10.0 * math.log10((A * A / 12.0) / max(1e-9, s * s))), 2) for s in sigma_ch]

    total_bits = 0
    bit_errors = 0
    ch_ber = []
    for ch, key in enumerate(("r", "g", "b")):
        levels = spec[key]
        L = len(levels)
        gray = GRAY_2 if L == 2 else GRAY_4
        # Nearest-level hard decision (Gray-coded)
        dists = np.abs(e[:, ch:ch + 1] - levels[None, :])
        pred_idx = np.argmin(dists, axis=1)
        gt_bits = gray[idx[:, ch]]
        pr_bits = gray[pred_idx]
        errs = int(np.sum(gt_bits != pr_bits))
        nbits = int(gt_bits.size)
        bit_errors += errs
        total_bits += nbits
        ch_ber.append(round(errs / max(1, nbits), 5))

    ber = bit_errors / max(1, total_bits)
    # Implied net capacity on 480x480 grid (224,439 data modules) at rate-0.75 LDPC+RS
    # Rate-0.75 soft LDPC+RS decodes reliably when Gray-coded pre-FEC BER <= 0.040
    net_kb = round((224439 * spec["bits"] * 0.75) / 8000.0, 1)
    return {
        "constellation": spec["name"],
        "bits_per_mod": spec["bits"],
        "sigma_rgb": [round(float(s), 4) for s in sigma_ch],
        "snr_db_rgb": snr_db,
        "ber_rgb": ch_ber,
        "ber_total": round(float(ber), 5),
        "ldpc_r075_feasible": bool(ber <= 0.040),
        "implied_net_kb_at_r075": net_kb if ber <= 0.040 else 0.0,
    }


def analyze_image(img: np.ndarray, gt_npz_path: str, is_linear: bool = False) -> dict:
    """Run full M0 channel characterization on one captured image (linear float32 or sRGB uint8)."""
    t0 = time.perf_counter()
    gt = np.load(gt_npz_path)
    grid_lin = gt["grid_lin"]
    zones = gt["zones"]
    level_idx = gt["level_idx"]
    pilots = gt["pilots"]

    if is_linear:
        img_lin = np.clip(img.astype(np.float32), 0.0, 1.0)
        # Gamma-encoded greyscale for robust bullseye/pilot contour detection
        img_gray = np.clip(np.round(np.power(np.clip(img_lin[:, :, 1], 0, 1), 1.0 / 2.2) * 255.0), 0, 255).astype(np.uint8)
    else:
        img_u8 = img.astype(np.uint8)
        img_lin = srgb_u8_to_linear(img_u8)
        img_gray = cv2.cvtColor(img_u8, cv2.COLOR_RGB2GRAY)

    # 1. Detect 4 corner bullseyes [TL, TR, BR, BL]
    corners = _detect_corner_bullseyes(img_gray)

    # Canonical coordinates of the 4 bullseye centers (7.0 modules inward from each grid corner)
    S = CANON_SCALE
    pad = CANON_PAD
    c_off = FINDER_SIZE * 0.5  # 7.0 modules
    dst_pts = np.array([
        [(c_off + pad) * S, (c_off + pad) * S],
        [(GRID_N - c_off + pad) * S, (c_off + pad) * S],
        [(GRID_N - c_off + pad) * S, (GRID_N - c_off + pad) * S],
        [(c_off + pad) * S, (GRID_N - c_off + pad) * S],
    ], dtype=np.float32)
    H_init = cv2.getPerspectiveTransform(corners, dst_pts)

    canon_size = (GRID_N + 2 * pad) * S
    canon_lin = cv2.warpPerspective(img_lin, H_init, (canon_size, canon_size), flags=cv2.INTER_LINEAR)
    canon_gray = cv2.warpPerspective(img_gray, H_init, (canon_size, canon_size), flags=cv2.INTER_LINEAR)

    # 2. Sub-pixel piecewise interior pilot mesh refinement
    dx_mod, dy_mod, mesh_stats = _refine_pilot_mesh(canon_gray, pilots)

    # 3. Extract module-core linear RGB (with and without mesh refinement to measure mesh gain)
    obs_mesh = _extract_modules(canon_lin, dx_mod, dy_mod)
    cal_mask = zones == 1

    # 4. Fit baseline (4-feature linear unmixer) and proposed (31-feature 2D MMSE equalizer) on Zone A
    W_lin4 = _fit_equalizer(obs_mesh, grid_lin, cal_mask, mode="linear4")
    W_mmse31 = _fit_equalizer(obs_mesh, grid_lin, cal_mask, mode="mmse31")
    est_lin4 = _apply_equalizer(obs_mesh, W_lin4, mode="linear4")
    est_mmse31 = _apply_equalizer(obs_mesh, W_mmse31, mode="mmse31")

    # Estimate empirical forward 3x3 spectral matrix H_c from Zone A
    X_gt = np.concatenate([np.ones((int(cal_mask.sum()), 1)), grid_lin[cal_mask]], axis=1)
    H_est = np.linalg.lstsq(X_gt, obs_mesh[cal_mask], rcond=None)[0][1:, :].T  # 3x3

    # 5. Evaluate held-out zones B, C, D, E
    zone_map = [(2, "8ary"), (3, "16ary"), (4, "32ary"), (5, "64ary")]
    results_lin4 = {}
    results_mmse31 = {}
    for zcode, cname in zone_map:
        m = zones == zcode
        spec = CONSTELLATIONS[cname]
        results_lin4[cname] = _score_zone(est_lin4, grid_lin, level_idx, m, spec)
        results_mmse31[cname] = _score_zone(est_mmse31, grid_lin, level_idx, m, spec)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    # Measured code width in pixels in input image
    w_top = float(np.linalg.norm(corners[1] - corners[0]))
    w_bot = float(np.linalg.norm(corners[2] - corners[3]))
    code_px_est = round(0.5 * (w_top + w_bot) * (GRID_N / (GRID_N - FINDER_SIZE)), 1)

    return {
        "decode_ms": elapsed_ms,
        "detected_code_px": code_px_est,
        "mesh_stats": mesh_stats,
        "estimated_H_c": [[round(float(v), 3) for v in row] for row in H_est],
        "baseline_linear4": results_lin4,
        "proposed_mmse31": results_mmse31,
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 cal_analyze.py <photo_path> [--linear]")
        sys.exit(1)
    photo_path = sys.argv[1]
    is_linear = "--linear" in sys.argv[2:]
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gt_path = os.path.join(base_dir, "targets", "m0_cal_ground_truth.npz")

    if photo_path.endswith(".npy"):
        img = np.load(photo_path)
        is_linear = True
    else:
        img = np.asarray(Image.open(photo_path).convert("RGB"))

    res = analyze_image(img, gt_path, is_linear=is_linear)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
