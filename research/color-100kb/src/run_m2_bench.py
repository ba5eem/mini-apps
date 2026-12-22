#!/usr/bin/env python3
"""Run Milestone M2 (50,000-byte arbitrary binary, 32-ary 4R x 4G x 2B) Tier-1 Benchmark Suite.

Generates:
  - targets/m2_50kb_800px.png (50,000 bytes incompressible CSPRNG binary)
  - targets/m2_50kb_payload.bin + SHA-256 ground truth
  - targets/m2_viewer.html (pixel-locked 1:1 viewer for real iPhone Tier-2 testing)
  - outputs/m2_tier1_results.json (full 11-distortion + Global vs Quadrant MMSE ablation)
"""
import hashlib
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bitzy_lattice import encode_image, decode_image
from cal_target import write_viewer_html
from channel_sim import simulate_capture

SCENARIOS = [
    ("1_raw_nominal",      dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=301)),
    ("2_isp_jpeg444_q95",  dict(mode="isp_jpeg444", code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=95, seed=301)),
    ("3_isp_jpeg420_q85",  dict(mode="isp_jpeg420", code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=85, seed=301)),
    ("4_raw_blur_045",     dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.45, glare_strength=0.06, noise_iso_scale=1.0, seed=302)),
    ("5_raw_blur_055",     dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.55, glare_strength=0.06, noise_iso_scale=1.0, seed=303)),
    ("6_raw_tilt15_rot97", dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=15.0, rot_deg=97.0, k1_lens=-0.020, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=304)),
    ("7_raw_glare_ev",     dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=10.0, rot_deg=-6.0, k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.20, ev_shift=-0.5, gamma_shift=0.15, noise_iso_scale=1.0, seed=305)),
    ("8_raw_iso400",       dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=4.0, seed=306)),
    ("9_raw_far_1600px",   dict(mode="bayer_raw",   code_cam_px=1600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=307)),
    ("10_raw_occl_4pct",   dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, obstruction_frac=0.04, seed=308)),
    ("11_raw_motion_3px",  dict(mode="bayer_raw",   code_cam_px=2200, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, motion_px=3.0, glare_strength=0.06, noise_iso_scale=1.0, seed=309)),
]


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    targets_dir = os.path.join(base_dir, "targets")
    outputs_dir = os.path.join(base_dir, "outputs")
    os.makedirs(targets_dir, exist_ok=True)
    os.makedirs(outputs_dir, exist_ok=True)

    payload = np.random.default_rng(20260202).integers(0, 256, size=50000, dtype=np.uint8).tobytes()
    expected_sha = hashlib.sha256(payload).hexdigest()

    img_u8, tx_meta = encode_image(payload, profile_name="M2_50KB_32ARY")
    png_name = f"m2_50kb_{img_u8.shape[0]}px.png"
    png_path = os.path.join(targets_dir, png_name)
    Image.fromarray(img_u8).save(png_path, compress_level=9)
    with open(os.path.join(targets_dir, "m2_50kb_payload.bin"), "wb") as f:
        f.write(payload)
    write_viewer_html(os.path.join(targets_dir, "m2_viewer.html"), png_name, img_u8.shape[0])

    print(f"Encoded M2 50,000 B -> {png_path} ({img_u8.shape[1]}x{img_u8.shape[0]} px, 32-ary 4Rx4Gx2B, rate={tx_meta['overall_code_rate']})")
    print(f"Source SHA-256: {expected_sha}")
    print("\n=== MILESTONE M2 (50,000 B RAW BINARY, 32-ARY): TIER-1 SIMULATED BENCHMARK ===")
    print(f"{'Scenario':20s} | {'Pilots':7s} | {'LDPC':7s} | {'RS':7s} | {'Exact Bytes':11s} | {'SHA-256':7s} | {'SNR(R,G,B) dB':18s} | {'Time':6s}")
    print("-" * 107)

    results = []
    passed = 0
    for name, kwargs in SCENARIOS:
        cap, sim_info = simulate_capture(img_u8, total_mods=tx_meta["total_mods_with_quiet"], **kwargs)
        is_lin = (kwargs["mode"] == "bayer_raw")
        try:
            rec, rx = decode_image(cap, profile_name="M2_50KB_32ARY", is_linear=is_lin, quadrant_blend=True)
            sha_ok = bool(rx.get("sha256_match")) and (rec == payload)
            exact_pct = 100.0 if rec == payload else (
                100.0 * sum(a == b for a, b in zip(rec, payload)) / len(payload) if len(rec) == len(payload) else 0.0
            )
            if sha_ok:
                passed += 1
            pil = f"{rx['mesh_stats']['pilots_locked']}/{rx['mesh_stats']['pilots_total']}"
            ldpc = f"{rx['ldpc_blocks_converged']}/{rx['ldpc_blocks_total']}"
            rs = f"{rx['rs_blocks_ok']}/{rx['rs_blocks_total']}"
            snr = rx["cal_snr_db_rgb"]
            print(f"{name:20s} | {pil:7s} | {ldpc:7s} | {rs:7s} | {exact_pct:10.2f}% | {'PASS' if sha_ok else 'FAIL':7s} | {snr[0]:5.1f},{snr[1]:5.1f},{snr[2]:5.1f} | {rx['decode_ms']:5.0f}ms")
            results.append({
                "scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info,
                "sha256_match": sha_ok, "exact_byte_pct": round(exact_pct, 4), "metrics": rx,
            })
        except Exception as e:
            print(f"{name:20s} | FAILED: {e}")
            results.append({"scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info, "sha256_match": False, "error": str(e)})

    # A/B ablation on 7_raw_glare_ev: Global MMSE31 vs Quadrant-Blended MMSE31
    cap_g, _ = simulate_capture(img_u8, total_mods=tx_meta["total_mods_with_quiet"], **dict(SCENARIOS[6][1]))
    _, rx_glob = decode_image(cap_g, profile_name="M2_50KB_32ARY", is_linear=True, quadrant_blend=False)
    _, rx_quad = decode_image(cap_g, profile_name="M2_50KB_32ARY", is_linear=True, quadrant_blend=True)
    ablation = {
        "scenario": "7_raw_glare_ev",
        "global_mmse31": {"snr_db_rgb": rx_glob["cal_snr_db_rgb"], "sha256_match": rx_glob["sha256_match"], "ldpc_ok": rx_glob["ldpc_blocks_converged"]},
        "quadrant_mmse31": {"snr_db_rgb": rx_quad["cal_snr_db_rgb"], "sha256_match": rx_quad["sha256_match"], "ldpc_ok": rx_quad["ldpc_blocks_converged"]},
    }
    print(f"\nAblation (20% Glare + EV-0.5): Global MMSE SNR={rx_glob['cal_snr_db_rgb']} (SHA={rx_glob['sha256_match']}) vs Quadrant MMSE SNR={rx_quad['cal_snr_db_rgb']} (SHA={rx_quad['sha256_match']})")
    print(f"M2 Tier-1 Summary: {passed}/{len(SCENARIOS)} scenarios passed exact 50,000-byte SHA-256 recovery.")

    out_json = os.path.join(outputs_dir, "m2_tier1_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"tx_meta": tx_meta, "scenarios": results, "ablation": ablation}, f, indent=2)
    print(f"Saved results to {out_json}")


if __name__ == "__main__":
    main()
