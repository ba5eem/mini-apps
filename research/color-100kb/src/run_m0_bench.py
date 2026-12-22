#!/usr/bin/env python3
"""Run Milestone M0 Tier-1 Simulated Benchmark Suite and save reproducible JSON results."""
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cal_target
from channel_sim import simulate_capture
from cal_analyze import analyze_image


SCENARIOS = [
    ("1_raw_nominal",      dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=101)),
    ("2_isp_jpeg444_q95",  dict(mode="isp_jpeg444", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=95, seed=101)),
    ("3_isp_jpeg420_q85",  dict(mode="isp_jpeg420", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=85, seed=101)),
    ("4_raw_blur_055",     dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.55, glare_strength=0.06, noise_iso_scale=1.0, seed=102)),
    ("5_raw_blur_075",     dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.75, glare_strength=0.06, noise_iso_scale=1.0, seed=103)),
    ("6_raw_tilt20_rot97", dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=20.0, rot_deg=97.0, k1_lens=-0.025, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=104)),
    ("7_raw_glare_ev",     dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=10.0, rot_deg=-6.0, k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.20, ev_shift=-0.5, gamma_shift=0.15, noise_iso_scale=1.0, seed=105)),
    ("8_raw_iso400",       dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=4.0, seed=106)),
    ("9_raw_far_1600px",   dict(mode="bayer_raw",   code_cam_px=1600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=107)),
    ("10_raw_occl_4pct",   dict(mode="bayer_raw",   code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, obstruction_frac=0.04, seed=108)),
]


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    targets_dir = os.path.join(base_dir, "targets")
    outputs_dir = os.path.join(base_dir, "outputs")
    os.makedirs(outputs_dir, exist_ok=True)

    # Ensure target exists
    cal_target.main()
    png_path = os.path.join(targets_dir, "m0_cal_target_992px.png")
    gt_path = os.path.join(targets_dir, "m0_cal_ground_truth.npz")
    display_img = np.asarray(Image.open(png_path).convert("RGB"))

    all_results = []
    print("\n=== MILESTONE M0: TIER-1 SIMULATED CHANNEL BENCHMARK (480x480 GRID) ===")
    print(f"{'Scenario':20s} | {'Pilots':7s} | {'Lin4 32-ary BER':15s} | {'MMSE31 32-ary BER':17s} | {'MMSE31 64-ary BER':17s} | {'SNR(R,G,B) dB':18s} | {'Time':6s}")
    print("-" * 116)

    for name, kwargs in SCENARIOS:
        cap, sim_info = simulate_capture(display_img, **kwargs)
        is_lin = (kwargs["mode"] == "bayer_raw")
        try:
            res = analyze_image(cap, gt_path, is_linear=is_lin)
            b32_lin = res["baseline_linear4"]["32ary"]["ber_total"]
            b32_mmse = res["proposed_mmse31"]["32ary"]["ber_total"]
            b64_mmse = res["proposed_mmse31"]["64ary"]["ber_total"]
            snr = res["proposed_mmse31"]["32ary"]["snr_db_rgb"]
            pil = f"{res['mesh_stats']['pilots_locked']}/{res['mesh_stats']['pilots_total']}"
            print(f"{name:20s} | {pil:7s} | {b32_lin*100:14.3f}% | {b32_mmse*100:16.3f}% | {b64_mmse*100:16.3f}% | {snr[0]:5.1f},{snr[1]:5.1f},{snr[2]:5.1f} | {res['decode_ms']:5.0f}ms")
            all_results.append({"scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info, "metrics": res})
        except Exception as e:
            print(f"{name:20s} | FAILED: {e}")
            all_results.append({"scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info, "error": str(e)})

    out_json = os.path.join(outputs_dir, "m0_tier1_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)
    print(f"\nSaved full results to {out_json}")


if __name__ == "__main__":
    main()
