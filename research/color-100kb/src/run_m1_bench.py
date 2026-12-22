#!/usr/bin/env python3
"""Run Milestone M1 (25,000-byte arbitrary binary) End-to-End Tier-1 Benchmark Suite.

Generates:
  - targets/m1_25kb_704px.png (25,000 bytes of incompressible CSPRNG binary data)
  - targets/m1_25kb_payload.bin + SHA-256 ground truth
  - targets/m1_viewer.html (pixel-locked 1:1 viewer for real iPhone Tier-2 testing)
  - outputs/m1_tier1_results.json (full 10-distortion Tier-1 benchmark results)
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
    ("1_raw_nominal",      dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=201)),
    ("2_isp_jpeg444_q95",  dict(mode="isp_jpeg444", code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=95, seed=201)),
    ("3_isp_jpeg420_q85",  dict(mode="isp_jpeg420", code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=85, seed=201)),
    ("4_raw_blur_055",     dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.55, glare_strength=0.06, noise_iso_scale=1.0, seed=202)),
    ("5_raw_blur_075",     dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.75, glare_strength=0.06, noise_iso_scale=1.0, seed=203)),
    ("6_raw_tilt20_rot97", dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=20.0, rot_deg=97.0, k1_lens=-0.025, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=204)),
    ("7_raw_glare_ev",     dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=10.0, rot_deg=-6.0, k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.20, ev_shift=-0.5, gamma_shift=0.15, noise_iso_scale=1.0, seed=205)),
    ("8_raw_iso400",       dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=4.0, seed=206)),
    ("9_raw_far_1400px",   dict(mode="bayer_raw",   code_cam_px=1400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=207)),
    ("10_raw_occl_4pct",   dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, obstruction_frac=0.04, seed=208)),
    ("11_raw_motion_3px",  dict(mode="bayer_raw",   code_cam_px=2000, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, motion_px=3.0, glare_strength=0.06, noise_iso_scale=1.0, seed=209)),
]


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    targets_dir = os.path.join(base_dir, "targets")
    outputs_dir = os.path.join(base_dir, "outputs")
    os.makedirs(targets_dir, exist_ok=True)
    os.makedirs(outputs_dir, exist_ok=True)

    # Deterministic 25,000-byte high-entropy random binary benchmark payload
    payload = np.random.default_rng(20260101).integers(0, 256, size=25000, dtype=np.uint8).tobytes()
    expected_sha = hashlib.sha256(payload).hexdigest()

    img_u8, tx_meta = encode_image(payload, profile_name="M1_25KB_8ARY")
    png_name = f"m1_25kb_{img_u8.shape[0]}px.png"
    png_path = os.path.join(targets_dir, png_name)
    Image.fromarray(img_u8).save(png_path, compress_level=9)
    with open(os.path.join(targets_dir, "m1_25kb_payload.bin"), "wb") as f:
        f.write(payload)
    write_viewer_html(os.path.join(targets_dir, "m1_viewer.html"), png_name, img_u8.shape[0])

    print(f"Encoded M1 25,000 B -> {png_path} ({img_u8.shape[1]}x{img_u8.shape[0]} px, rate={tx_meta['overall_code_rate']})")
    print(f"Source SHA-256: {expected_sha}")
    print("\n=== MILESTONE M1 (25,000 B RAW BINARY): TIER-1 SIMULATED BENCHMARK ===")
    print(f"{'Scenario':20s} | {'Pilots':7s} | {'LDPC':6s} | {'RS':7s} | {'Exact Bytes':11s} | {'SHA-256':7s} | {'SNR(R,G,B) dB':18s} | {'Time':6s}")
    print("-" * 106)

    results = []
    passed = 0
    for name, kwargs in SCENARIOS:
        cap, sim_info = simulate_capture(img_u8, total_mods=tx_meta["total_mods_with_quiet"], **kwargs)
        is_lin = (kwargs["mode"] == "bayer_raw")
        try:
            rec, rx = decode_image(cap, profile_name="M1_25KB_8ARY", is_linear=is_lin)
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
            print(f"{name:20s} | {pil:7s} | {ldpc:6s} | {rs:7s} | {exact_pct:10.2f}% | {'PASS' if sha_ok else 'FAIL':7s} | {snr[0]:5.1f},{snr[1]:5.1f},{snr[2]:5.1f} | {rx['decode_ms']:5.0f}ms")
            results.append({
                "scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info,
                "sha256_match": sha_ok, "exact_byte_pct": round(exact_pct, 4), "metrics": rx,
            })
        except Exception as e:
            print(f"{name:20s} | FAILED: {e}")
            results.append({"scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info, "sha256_match": False, "error": str(e)})

    print(f"\nM1 Tier-1 Summary: {passed}/{len(SCENARIOS)} scenarios passed exact 25,000-byte SHA-256 recovery.")
    out_json = os.path.join(outputs_dir, "m1_tier1_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"tx_meta": tx_meta, "scenarios": results}, f, indent=2)
    print(f"Saved results to {out_json}")


if __name__ == "__main__":
    main()
