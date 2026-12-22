#!/usr/bin/env python3
"""Export cross-language golden test vectors for BitzyLatticeKit (Milestone M5 Swift / Accelerate CLI).

Generates `outputs/m5_golden_m4_100kb/` containing:
  - meta.json  (profile, target_bytes, expected SHA-256)
  - obs.f32    (observed 520x520x3 linear RGB modules from Tier-1 Bayer-Direct nominal capture)
  - gt_cal.f32 (ground-truth 520x520x3 calibration layout)
  - perm.i32   (exact BICM bit-interleaver permutation indices)

Verify on macOS / Xcode with:
  cd research/color-100kb/ios/BitzyLatticeKit
  swift run -c release bitzy-decode verify-vector ../../outputs/m5_golden_m4_100kb
"""
import hashlib
import json
import math
import os
import sys
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bitzy_lattice import (
    PROFILES, FINDER_SIZE, CANON_SCALE, CANON_PAD,
    encode_image, _build_layout, _detect_corners,
    _refine_mesh_4x4, _extract_modules_bayer_direct,
)
from fec_codec import HEADER_SIZE, SHA256_SIZE, RS_K, RS_N, LDPC_K, LDPC_N, _interleave_perm
from channel_sim import simulate_capture


def export_vector(profile_name: str = "M4_100KB_32ARY", seed: int = 20260404):
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(base_dir, "outputs", f"m5_golden_{profile_name.lower()}")
    os.makedirs(out_dir, exist_ok=True)

    p = PROFILES[profile_name]
    N = p["grid_n"]
    payload = np.random.default_rng(seed).integers(0, 256, size=p["target_bytes"], dtype=np.uint8).tobytes()
    sha = hashlib.sha256(payload).hexdigest()

    img_u8, tx_meta = encode_image(payload, profile_name=profile_name)
    bayer_q, _ = simulate_capture(
        img_u8, mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0, rot_deg=4.0,
        k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0,
        total_mods=tx_meta["total_mods_with_quiet"], seed=501,
    )

    grid_struct, zones, pilots = _build_layout(profile_name)
    bayer_u16 = np.round(bayer_q * 65535.0).astype(np.uint16)
    g_lin = cv2.cvtColor(bayer_u16, cv2.COLOR_BAYER_BG2GRAY).astype(np.float32) / 65535.0
    img_gray = np.clip(np.round(np.power(np.clip(g_lin, 0.0, 1.0), 1.0 / 2.2) * 255.0), 0, 255).astype(np.uint8)

    corners = _detect_corners(img_gray, N)
    S, pad, c_off = CANON_SCALE, CANON_PAD, FINDER_SIZE * 0.5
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
    obs = _extract_modules_bayer_direct(bayer_q, H_init, N, dx_mod, dy_mod)

    container_len = HEADER_SIZE + p["target_bytes"] + SHA256_SIZE
    rs_blocks = math.ceil(container_len / RS_K)
    n_ldpc = math.ceil((rs_blocks * RS_N * 8) / LDPC_K)
    n_coded = n_ldpc * LDPC_N
    perm = _interleave_perm(n_coded).astype(np.int32)

    obs.astype(np.float32).tofile(os.path.join(out_dir, "obs.f32"))
    grid_struct.astype(np.float32).tofile(os.path.join(out_dir, "gt_cal.f32"))
    perm.tofile(os.path.join(out_dir, "perm.i32"))
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({
            "profile": profile_name,
            "target_bytes": p["target_bytes"],
            "grid_n": N,
            "sha256": sha,
            "pilots_locked": mesh_stats["pilots_locked"],
            "n_coded_bits": n_coded,
        }, f, indent=2)
    print(f"Exported M5 Swift golden vector -> {out_dir} (SHA={sha[:16]}..., pilots={mesh_stats['pilots_locked']}/{mesh_stats['pilots_total']})")


if __name__ == "__main__":
    export_vector()
