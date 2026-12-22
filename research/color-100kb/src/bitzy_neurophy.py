#!/usr/bin/env python3
"""Bitzy-NeuroPHY: Lightweight Per-Capture Residual Micro-CNN / MLP Equalizer (Competitor Architecture #4).

Pure-NumPy implementation (~2,691 parameters, <2 MB RAM, 8 GB Mac friendly, zero external ML frameworks).
Uses a 3x3 spatial-chromatic patch + (y, x) spatial coordinates (29 features) to learn a
non-linear residual correction on top of the closed-form Quadrant-Blended 2D MMSE equalizer:

    y_hat(r, c) = y_mmse(r, c) + MLP_29_48_24_3(patch_3x3(r, c), r_norm, c_norm)

Self-calibrates online from the single photograph's known 4-edge calibration ring with an
85% / 15% train / held-out validation split and best-val checkpointing so it cannot overfit
or degrade linear channels, while capturing non-linear gamma/S-curve/crosstalk/vignetting
interactions that linear MMSE cannot invert.
"""
import math
import time
import numpy as np
import cv2

from cal_target import CONSTELLATIONS, srgb_u8_to_linear
from fec_codec import decode_llrs_to_payload
from bitzy_lattice import (
    PROFILES, FINDER_SIZE, CANON_SCALE, CANON_PAD,
    _build_layout, _detect_corners, _refine_mesh_4x4,
    _extract_modules, _extract_modules_bayer_direct,
    _mmse31_equalize, _linear_rgb_to_llrs,
)


def _build_neuro_features(obs: np.ndarray) -> np.ndarray:
    """Build (H, W, 29) centered 3x3 spatial-chromatic patch + normalized (y, x) coordinate features."""
    H, W, _ = obs.shape
    c_obs = (obs - 0.5).astype(np.float32)
    pad = np.pad(c_obs, ((1, 1), (1, 1), (0, 0)), mode="edge")
    feats = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            feats.append(pad[1 + dr:1 + dr + H, 1 + dc:1 + dc + W, :])
    yn = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None] * np.ones((1, W), dtype=np.float32)
    xn = np.ones((H, 1), dtype=np.float32) * np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    feats.append(yn[:, :, None])
    feats.append(xn[:, :, None])
    return np.concatenate(feats, axis=-1)  # (H, W, 29)


def _fit_residual_mlp(
    X_cal: np.ndarray,
    R_cal: np.ndarray,
    epochs: int = 28,
    batch_size: int = 512,
    lr0: float = 4e-3,
    weight_decay: float = 2e-4,
    seed: int = 1337,
) -> tuple[dict, float, float, np.ndarray]:
    """Train a 29 -> 48 -> 24 -> 3 tanh residual MLP with Adam on 85% cal, validating on held-out 15%."""
    rng = np.random.default_rng(seed)
    N = X_cal.shape[0]
    perm = rng.permutation(N)
    n_val = max(256, int(round(0.15 * N)))
    val_idx = perm[:n_val]
    tr_idx = perm[n_val:]

    X_tr, R_tr = X_cal[tr_idx], R_cal[tr_idx]
    X_va, R_va = X_cal[val_idx], R_cal[val_idx]

    D, H1, H2, O = X_cal.shape[1], 48, 24, 3
    params = {
        "W1": (rng.normal(0, math.sqrt(2.0 / (D + H1)), (D, H1))).astype(np.float32),
        "b1": np.zeros(H1, dtype=np.float32),
        "W2": (rng.normal(0, math.sqrt(2.0 / (H1 + H2)), (H1, H2))).astype(np.float32),
        "b2": np.zeros(H2, dtype=np.float32),
        "W3": (rng.normal(0, 1e-3, (H2, O))).astype(np.float32),
        "b3": np.zeros(O, dtype=np.float32),
    }
    m = {k: np.zeros_like(v) for k, v in params.items()}
    v = {k: np.zeros_like(v) for k, v in params.items()}

    def forward(X: np.ndarray, p: dict):
        h1 = np.tanh(X @ p["W1"] + p["b1"])
        h2 = np.tanh(h1 @ p["W2"] + p["b2"])
        out = h2 @ p["W3"] + p["b3"]
        return out, h1, h2

    base_val_mse = float(np.mean(R_va ** 2))
    best_val_mse = base_val_mse
    best_params = {k: val.copy() for k, val in params.items()}
    best_val_err = R_va.copy()

    t = 0
    b1_a, b2_a, eps = 0.9, 0.999, 1e-8
    n_tr = X_tr.shape[0]

    for ep in range(epochs):
        lr = lr0 * 0.5 * (1.0 + math.cos(math.pi * ep / epochs))
        order = rng.permutation(n_tr)
        for s in range(0, n_tr, batch_size):
            idx = order[s:s + batch_size]
            xb = X_tr[idx]
            rb = R_tr[idx]
            bsz = xb.shape[0]

            out, h1, h2 = forward(xb, params)
            d_out = (2.0 / (bsz * O)) * (out - rb)

            gW3 = h2.T @ d_out + weight_decay * params["W3"]
            gb3 = d_out.sum(axis=0)

            dh2 = (d_out @ params["W3"].T) * (1.0 - h2 * h2)
            gW2 = h1.T @ dh2 + weight_decay * params["W2"]
            gb2 = dh2.sum(axis=0)

            dh1 = (dh2 @ params["W2"].T) * (1.0 - h1 * h1)
            gW1 = xb.T @ dh1 + weight_decay * params["W1"]
            gb1 = dh1.sum(axis=0)

            grads = {"W1": gW1, "b1": gb1, "W2": gW2, "b2": gb2, "W3": gW3, "b3": gb3}
            t += 1
            bc1 = 1.0 - b1_a ** t
            bc2 = 1.0 - b2_a ** t
            for k in params:
                m[k] = b1_a * m[k] + (1.0 - b1_a) * grads[k]
                v[k] = b2_a * v[k] + (1.0 - b2_a) * (grads[k] * grads[k])
                params[k] -= lr * (m[k] / bc1) / (np.sqrt(v[k] / bc2) + eps)

        va_pred, _, _ = forward(X_va, params)
        va_err = va_pred - R_va
        va_mse = float(np.mean(va_err ** 2))
        if va_mse < best_val_mse:
            best_val_mse = va_mse
            best_params = {k: val.copy() for k, val in params.items()}
            best_val_err = va_err

    sigma_val_rgb = np.std(best_val_err, axis=0).astype(np.float32)
    return best_params, base_val_mse, best_val_mse, sigma_val_rgb


def _apply_residual_mlp(X: np.ndarray, params: dict, chunk: int = 65536) -> np.ndarray:
    """Chunked vectorized inference on (M, 29) -> (M, 3) keeping peak RAM under ~20 MB."""
    M = X.shape[0]
    out = np.empty((M, 3), dtype=np.float32)
    W1, b1 = params["W1"], params["b1"]
    W2, b2 = params["W2"], params["b2"]
    W3, b3 = params["W3"], params["b3"]
    for s in range(0, M, chunk):
        xb = X[s:s + chunk]
        h1 = np.tanh(xb @ W1 + b1)
        h2 = np.tanh(h1 @ W2 + b2)
        out[s:s + chunk] = h2 @ W3 + b3
    return out


def decode_neurophy_image(
    img: np.ndarray,
    profile_name: str = "M4_100KB_32ARY",
    is_linear: bool = False,
    quadrant_blend: bool = True,
) -> tuple[bytes, dict]:
    """Decode using Quadrant-MMSE31 + Per-Capture Self-Calibrating Residual NeuroPHY MLP."""
    t0 = time.perf_counter()
    p = PROFILES[profile_name]
    N = p["grid_n"]
    spec = CONSTELLATIONS[p["constellation"]]
    grid_struct, zones, pilots = _build_layout(profile_name)

    is_bayer_direct = (img.ndim == 2)
    if is_bayer_direct:
        bayer_lin = np.clip(img.astype(np.float32), 0.0, 1.0)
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
    est_mmse, _ = _mmse31_equalize(obs, grid_struct, cal_mask, quadrant_blend=quadrant_blend)

    # Fit Residual NeuroPHY MLP on non-clipped calibration pixels
    t_nn = time.perf_counter()
    F_nn = _build_neuro_features(obs)
    clean_cal = cal_mask & ~((obs[:, :, 0] > 0.96) & (obs[:, :, 1] > 0.96) & (obs[:, :, 2] > 0.96))
    if clean_cal.sum() < 500:
        clean_cal = cal_mask

    X_cal = F_nn[clean_cal]
    R_cal = (grid_struct[clean_cal] - est_mmse[clean_cal]).astype(np.float32)
    params, base_mse, best_mse, sigma_val_rgb = _fit_residual_mlp(X_cal, R_cal)

    # Apply residual neural correction to payload modules
    est_data = est_mmse[data_mask] + _apply_residual_mlp(F_nn[data_mask], params)
    nn_ms = round((time.perf_counter() - t_nn) * 1000.0, 1)

    llrs = _linear_rgb_to_llrs(est_data, obs[data_mask], sigma_val_rgb, spec)
    payload, fec_stats = decode_llrs_to_payload(llrs, p["target_bytes"])

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    A = 0.92
    snr_db = [round(float(10.0 * math.log10((A * A / 12.0) / max(1e-9, s * s))), 2) for s in sigma_val_rgb]
    gain_db = round(float(10.0 * math.log10(max(1e-9, base_mse) / max(1e-9, best_mse))), 3)

    return payload, {
        "architecture": "Bitzy-NeuroPHY",
        "profile": profile_name,
        "bayer_direct": is_bayer_direct,
        "quadrant_blend": quadrant_blend,
        "decode_ms": elapsed_ms,
        "neurophy_train_infer_ms": nn_ms,
        "neurophy_val_gain_db": gain_db,
        "mesh_stats": mesh_stats,
        "cal_sigma_rgb": [round(float(s), 4) for s in sigma_val_rgb],
        "cal_snr_db_rgb": snr_db,
        **fec_stats,
    }
