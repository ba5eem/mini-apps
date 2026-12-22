#!/usr/bin/env python3
"""Bitzy-Walsh: Isolated 2D Walsh-Hadamard Frequency-Domain Optical Codec (Competitor Architecture #2).

Modulates data in non-overlapping 2x2 spatial blocks using orthonormal 2D Walsh-Hadamard
basis functions (W0=DC, W1=Horizontal, W2=Vertical, W3=Diagonal) with optical-MTF water-filling:
  - Red   (8 bits / 2x2 block): W0=8-PAM (3b), W1=4-PAM (2b), W2=4-PAM (2b), W3=2-PAM (1b)
  - Green (8 bits / 2x2 block): W0=8-PAM (3b), W1=4-PAM (2b), W2=4-PAM (2b), W3=2-PAM (1b)
  - Blue  (4 bits / 2x2 block): W0=4-PAM (2b), W1=2-PAM (1b), W2=2-PAM (1b), W3=DROPPED (0b)
Total: 20 bits per 2x2 block = 5.0 bits/module (identical spectral efficiency to Bitzy-Lattice 32-ary),
strictly box-constrained inside linear radiance [0.04, 0.96] with zero clipping.

Shares the exact same grid geometry, pilot mesh, Bayer-direct readout, 2D MMSE equalizer,
and Concatenated QC-LDPC + RS(255,239) FEC as Bitzy-Lattice for a controlled A/B comparison.
"""
import math
import time
import numpy as np
import cv2

from cal_target import linear_to_srgb_u8, srgb_u8_to_linear
from fec_codec import encode_payload_to_bits, decode_llrs_to_payload
from bitzy_lattice import (
    PROFILES, FINDER_SIZE, CANON_SCALE, CANON_PAD,
    _build_layout, _detect_corners, _refine_mesh_4x4,
    _extract_modules, _extract_modules_bayer_direct, _mmse31_equalize,
)

# 2D Walsh-Hadamard transform matrix (orthonormal: H4 @ H4 = I)
H4 = 0.5 * np.array([
    [1.0,  1.0,  1.0,  1.0],  # W0: DC
    [1.0, -1.0,  1.0, -1.0],  # W1: Horizontal
    [1.0,  1.0, -1.0, -1.0],  # W2: Vertical
    [1.0, -1.0, -1.0,  1.0],  # W3: Diagonal checkerboard
], dtype=np.float32)

# Per-channel Walsh mode specification: (levels_per_mode, amplitude_budget_per_mode)
# Sum of amplitudes per channel == 0.46 -> pixel values stay strictly in [0.04, 0.96].
WALSH_SPEC = {
    0: {"levels": (8, 4, 4, 2), "amps": (0.185, 0.110, 0.110, 0.055)},  # Red:   8 bits / 2x2
    1: {"levels": (8, 4, 4, 2), "amps": (0.185, 0.110, 0.110, 0.055)},  # Green: 8 bits / 2x2
    2: {"levels": (4, 2, 2, 0), "amps": (0.210, 0.125, 0.125, 0.000)},  # Blue:  4 bits / 2x2 (W3 dropped)
}
BITS_PER_BLOCK = 20

# Gray-coded normalized PAM levels in [-1, +1]
GRAY_PAM = {
    2: np.array([-1.0, 1.0], dtype=np.float32),
    4: np.array([-1.0, -1.0 / 3.0, 1.0 / 3.0, 1.0], dtype=np.float32),
    8: np.linspace(-1.0, 1.0, 8, dtype=np.float32),
}
# Gray-8 mapping: 3-bit integer -> level index
# Binary: 000->0, 001->1, 011->2, 010->3, 110->4, 111->5, 101->6, 100->7
_GRAY8_TO_IDX = np.array([0, 1, 3, 2, 7, 6, 4, 5], dtype=np.int32)
# Bit masks for Gray-8 LLR marginalization (which level indices have bit_k == 0 vs 1)
_GRAY8_BIT0_Z = [0, 1, 2, 3]; _GRAY8_BIT0_O = [4, 5, 6, 7]
_GRAY8_BIT1_Z = [0, 1, 6, 7]; _GRAY8_BIT1_O = [2, 3, 4, 5]
_GRAY8_BIT2_Z = [0, 3, 4, 7]; _GRAY8_BIT2_O = [1, 2, 5, 6]


def _get_block_masks(zones: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return boolean masks over (N//2, N//2) for complete 2x2 calibration and data blocks."""
    N = zones.shape[0]
    z2 = zones.reshape(N // 2, 2, N // 2, 2)
    cal_blk = np.all(z2 == 1, axis=(1, 3))
    data_blk = np.all(z2 == 2, axis=(1, 3))
    return cal_blk, data_blk


def _bits_to_walsh_blocks(bits: np.ndarray, n_blocks: int) -> np.ndarray:
    """Map coded bitstream into (n_blocks, 4, 3) linear RGB values for 2x2 Walsh blocks."""
    total_slots = n_blocks * BITS_PER_BLOCK
    if len(bits) < total_slots:
        pad = np.random.default_rng(9191).integers(0, 2, size=total_slots - len(bits), dtype=np.uint8)
        bits = np.concatenate([bits, pad])
    B = bits[:total_slots].reshape(n_blocks, BITS_PER_BLOCK)

    # Pixel offsets per block: (n_blocks, 4, 3)
    blocks_rgb = np.full((n_blocks, 4, 3), 0.50, dtype=np.float32)
    off = 0
    for ch in range(3):
        levels_tup = WALSH_SPEC[ch]["levels"]
        amps_tup = WALSH_SPEC[ch]["amps"]
        # Scaled Walsh coefficients c_k = 2 * a_k * u_k so H4 @ c has pixel amplitude a_k * u_k
        C = np.zeros((n_blocks, 4), dtype=np.float32)
        for mode_idx, (L, amp) in enumerate(zip(levels_tup, amps_tup)):
            if L == 0:
                continue
            elif L == 2:
                idx = B[:, off]
                off += 1
            elif L == 4:
                b0, b1 = B[:, off], B[:, off + 1]
                idx = (b0 << 1) | (b0 ^ b1)
                off += 2
            elif L == 8:
                g = (B[:, off].astype(np.int32) << 2) | (B[:, off + 1].astype(np.int32) << 1) | B[:, off + 2].astype(np.int32)
                idx = _GRAY8_TO_IDX[g]
                off += 3
            else:
                raise ValueError(f"Unsupported PAM order {L}")
            C[:, mode_idx] = 2.0 * amp * GRAY_PAM[L][idx]
        # Inverse 2D WHT: x = 0.50 + C @ H4.T
        blocks_rgb[:, :, ch] = 0.50 + (C @ H4.T)

    return np.clip(blocks_rgb, 0.04, 0.96)


def _walsh_blocks_to_llrs(
    est_blocks: np.ndarray,
    raw_blocks: np.ndarray,
    sigma_walsh: np.ndarray,
) -> np.ndarray:
    """Demap equalized (n_blocks, 4, 3) 2x2 blocks in the 2D Walsh domain to calibrated soft bit LLRs."""
    n_blocks = est_blocks.shape[0]
    llrs = np.empty((n_blocks, BITS_PER_BLOCK), dtype=np.float32)

    # Specular clipping erasure per 2x2 block
    clipped = np.any((raw_blocks[:, :, 0] > 0.96) & (raw_blocks[:, :, 1] > 0.96) & (raw_blocks[:, :, 2] > 0.96), axis=1)
    erasure_scale = np.where(clipped, 0.05, 1.0).astype(np.float32)

    off = 0
    for ch in range(3):
        # Forward 2D WHT: c = (x - 0.50) @ H4
        C_est = (est_blocks[:, :, ch] - 0.50) @ H4  # (n_blocks, 4)
        levels_tup = WALSH_SPEC[ch]["levels"]
        amps_tup = WALSH_SPEC[ch]["amps"]
        for mode_idx, (L, amp) in enumerate(zip(levels_tup, amps_tup)):
            if L == 0:
                continue
            sig = max(0.015, float(sigma_walsh[mode_idx, ch]))
            inv2v = 1.0 / (2.0 * sig * sig)
            x = C_est[:, mode_idx]
            s_vals = 2.0 * amp * GRAY_PAM[L]  # exact Walsh-domain constellation centers

            if L == 2:
                s0, s1 = float(s_vals[0]), float(s_vals[1])
                llrs[:, off] = ((x - s1) ** 2 - (x - s0) ** 2) * inv2v * erasure_scale
                off += 1
            elif L == 4:
                d = -((x[:, None] - s_vals[None, :]) ** 2) * inv2v
                l0 = np.logaddexp(d[:, 0], d[:, 1]) - np.logaddexp(d[:, 2], d[:, 3])
                l1 = np.logaddexp(d[:, 0], d[:, 3]) - np.logaddexp(d[:, 1], d[:, 2])
                llrs[:, off] = l0 * erasure_scale
                llrs[:, off + 1] = l1 * erasure_scale
                off += 2
            elif L == 8:
                d = -((x[:, None] - s_vals[None, :]) ** 2) * inv2v
                l0 = np.logaddexp.reduce(d[:, _GRAY8_BIT0_Z], axis=1) - np.logaddexp.reduce(d[:, _GRAY8_BIT0_O], axis=1)
                l1 = np.logaddexp.reduce(d[:, _GRAY8_BIT1_Z], axis=1) - np.logaddexp.reduce(d[:, _GRAY8_BIT1_O], axis=1)
                l2 = np.logaddexp.reduce(d[:, _GRAY8_BIT2_Z], axis=1) - np.logaddexp.reduce(d[:, _GRAY8_BIT2_O], axis=1)
                llrs[:, off] = l0 * erasure_scale
                llrs[:, off + 1] = l1 * erasure_scale
                llrs[:, off + 2] = l2 * erasure_scale
                off += 3

    return np.clip(llrs.ravel(), -20.0, 20.0)


def encode_walsh_image(payload: bytes, profile_name: str = "M3_75KB_32ARY") -> tuple[np.ndarray, dict]:
    """Encode arbitrary binary payload into a static Bitzy-Walsh sRGB uint8 image."""
    t0 = time.perf_counter()
    p = PROFILES[profile_name]
    N = p["grid_n"]
    grid, zones, _ = _build_layout(profile_name)

    cal_blk, data_blk = _get_block_masks(zones)
    n_data_blocks = int(data_blk.sum())
    max_coded_bits = n_data_blocks * BITS_PER_BLOCK

    coded_bits, fec_meta = encode_payload_to_bits(payload, profile_id=p["profile_id"] + 100)
    if len(coded_bits) > max_coded_bits:
        raise ValueError(f"Payload needs {len(coded_bits)} coded bits, but Bitzy-Walsh has {max_coded_bits}.")

    blocks_rgb = _bits_to_walsh_blocks(coded_bits, n_data_blocks)  # (n_data_blocks, 4, 3)

    # Scatter 2x2 blocks back into grid (N, N, 3)
    g4 = grid.reshape(N // 2, 2, N // 2, 2, 3).transpose(0, 2, 1, 3, 4).reshape(N // 2, N // 2, 4, 3)
    g4[data_blk] = blocks_rgb
    grid = g4.reshape(N // 2, N // 2, 2, 2, 3).transpose(0, 2, 1, 3, 4).reshape(N, N, 3)

    srgb = linear_to_srgb_u8(grid)
    q = p["quiet_mods"]
    px = p["px_per_mod"]
    padded = np.pad(srgb, ((q, q), (q, q), (0, 0)), constant_values=255)
    img_u8 = np.repeat(np.repeat(padded, px, axis=0), px, axis=1)

    meta = {
        "architecture": "Bitzy-Walsh",
        "profile": profile_name,
        "grid_n": N,
        "image_px": int(img_u8.shape[0]),
        "total_mods_with_quiet": N + 2 * q,
        "data_blocks_2x2": n_data_blocks,
        "available_coded_bits": max_coded_bits,
        "encode_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        **fec_meta,
    }
    return img_u8, meta


def decode_walsh_image(
    img: np.ndarray,
    profile_name: str = "M3_75KB_32ARY",
    is_linear: bool = False,
    quadrant_blend: bool = True,
) -> tuple[bytes, dict]:
    """Decode a Bitzy-Walsh photograph (sRGB, linear RGB, or 2D RGGB Bayer mosaic) -> verified payload."""
    t0 = time.perf_counter()
    p = PROFILES[profile_name]
    N = p["grid_n"]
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
    est, sigma_rgb = _mmse31_equalize(obs, grid_struct, cal_mask, quadrant_blend=quadrant_blend)

    # Group into 2x2 blocks and measure empirical per-mode Walsh residual noise on clean calibration blocks
    cal_blk, data_blk = _get_block_masks(zones)
    est4 = est.reshape(N // 2, 2, N // 2, 2, 3).transpose(0, 2, 1, 3, 4).reshape(N // 2, N // 2, 4, 3)
    obs4 = obs.reshape(N // 2, 2, N // 2, 2, 3).transpose(0, 2, 1, 3, 4).reshape(N // 2, N // 2, 4, 3)
    gt4 = grid_struct.reshape(N // 2, 2, N // 2, 2, 3).transpose(0, 2, 1, 3, 4).reshape(N // 2, N // 2, 4, 3)

    clean_cal_blk = cal_blk & ~np.any((obs4[:, :, :, 0] > 0.96) & (obs4[:, :, :, 1] > 0.96) & (obs4[:, :, :, 2] > 0.96), axis=2)
    if clean_cal_blk.sum() < 100:
        clean_cal_blk = cal_blk

    # Compute per-mode Walsh-domain residual std (4 modes x 3 channels)
    sigma_walsh = np.zeros((4, 3), dtype=np.float32)
    for ch in range(3):
        err_w = (est4[clean_cal_blk, :, ch] - gt4[clean_cal_blk, :, ch]) @ H4
        sigma_walsh[:, ch] = np.std(err_w, axis=0).astype(np.float32)

    llrs = _walsh_blocks_to_llrs(est4[data_blk], obs4[data_blk], sigma_walsh)
    payload, fec_stats = decode_llrs_to_payload(llrs, p["target_bytes"])

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    A = 0.92
    snr_db = [round(float(10.0 * math.log10((A * A / 12.0) / max(1e-9, s * s))), 2) for s in sigma_rgb]
    return payload, {
        "architecture": "Bitzy-Walsh",
        "profile": profile_name,
        "bayer_direct": is_bayer_direct,
        "quadrant_blend": quadrant_blend,
        "decode_ms": elapsed_ms,
        "mesh_stats": mesh_stats,
        "cal_sigma_rgb": [round(float(s), 4) for s in sigma_rgb],
        "cal_snr_db_rgb": snr_db,
        "walsh_sigma_w0_w3_g": [round(float(s), 4) for s in sigma_walsh[:, 1]],
        **fec_stats,
    }
