#!/usr/bin/env python3
"""Run Milestone M3 (75,000-byte arbitrary binary, 456x456 = 944x944 px) Tier-1 Benchmark Suite.

Evaluates:
  1. Bitzy-Lattice M3_75KB_32ARY with Bayer-Direct super-sampled module readout across 11 distortion scenarios.
  2. Ablation A: Bayer-Direct (bayer_mosaic) vs. Demosaiced+Warped (bayer_raw) across nominal, defocus, and far capture.
  3. Head-to-Head Competitor Bake-Off: Bitzy-Lattice (spatial 32-ary PAM) vs. Bitzy-Walsh (2D Hadamard water-filling)
     on the exact same 75,000-byte random binary payload and identical optical channel captures.

Generates:
  - targets/m3_75kb_944px.png + targets/m3_75kb_payload.bin + targets/m3_viewer.html
  - targets/m3_walsh_75kb_944px.png
  - outputs/m3_tier1_results.json
"""
import hashlib
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bitzy_lattice import encode_image, decode_image
from bitzy_walsh import encode_walsh_image, decode_walsh_image
from cal_target import write_viewer_html
from channel_sim import simulate_capture

SCENARIOS = [
    ("1_raw_nominal",      dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=401)),
    ("2_isp_jpeg444_q95",  dict(mode="isp_jpeg444",  code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=95, seed=401)),
    ("3_isp_jpeg420_q85",  dict(mode="isp_jpeg420",  code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=85, seed=401)),
    ("4_raw_blur_045",     dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.45, glare_strength=0.06, noise_iso_scale=1.0, seed=402)),
    ("5_raw_blur_055",     dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.55, glare_strength=0.06, noise_iso_scale=1.0, seed=403)),
    ("6_raw_tilt15_rot97", dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=15.0, rot_deg=97.0, k1_lens=-0.020, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=404)),
    ("7_raw_glare_ev",     dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=10.0, rot_deg=-6.0, k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.20, ev_shift=-0.5, gamma_shift=0.15, noise_iso_scale=1.0, seed=405)),
    ("8_raw_iso400",       dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=4.0, seed=406)),
    ("9_raw_far_1600px",   dict(mode="bayer_mosaic", code_cam_px=1600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=407)),
    ("10_raw_occl_4pct",   dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, obstruction_frac=0.04, seed=408)),
    ("11_raw_motion_3px",  dict(mode="bayer_mosaic", code_cam_px=2400, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, motion_px=3.0, glare_strength=0.06, noise_iso_scale=1.0, seed=409)),
]

WALSH_SCENARIO_NAMES = {
    "1_raw_nominal", "2_isp_jpeg444_q95", "4_raw_blur_045",
    "5_raw_blur_055", "7_raw_glare_ev", "9_raw_far_1600px",
}


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    targets_dir = os.path.join(base_dir, "targets")
    outputs_dir = os.path.join(base_dir, "outputs")
    os.makedirs(targets_dir, exist_ok=True)
    os.makedirs(outputs_dir, exist_ok=True)

    payload = np.random.default_rng(20260303).integers(0, 256, size=75000, dtype=np.uint8).tobytes()
    expected_sha = hashlib.sha256(payload).hexdigest()

    # --- 1. Bitzy-Lattice M3 (75,000 B) ---
    img_lat, tx_meta = encode_image(payload, profile_name="M3_75KB_32ARY")
    png_name = f"m3_75kb_{img_lat.shape[0]}px.png"
    png_path = os.path.join(targets_dir, png_name)
    Image.fromarray(img_lat).save(png_path, compress_level=9)
    with open(os.path.join(targets_dir, "m3_75kb_payload.bin"), "wb") as f:
        f.write(payload)
    write_viewer_html(os.path.join(targets_dir, "m3_viewer.html"), png_name, img_lat.shape[0])

    print(f"Encoded M3 Bitzy-Lattice 75,000 B -> {png_path} ({img_lat.shape[1]}x{img_lat.shape[0]} px, 32-ary, rate={tx_meta['overall_code_rate']})")
    print(f"Source SHA-256: {expected_sha}")
    print("\n=== MILESTONE M3 (75,000 B RAW BINARY, BAYER-DIRECT): TIER-1 SIMULATED BENCHMARK ===")
    print(f"{'Scenario':20s} | {'Pilots':7s} | {'LDPC':7s} | {'RS':7s} | {'Exact Bytes':11s} | {'SHA-256':7s} | {'SNR(R,G,B) dB':18s} | {'Time':6s}")
    print("-" * 107)

    results = []
    passed = 0
    for name, kwargs in SCENARIOS:
        cap, sim_info = simulate_capture(img_lat, total_mods=tx_meta["total_mods_with_quiet"], **kwargs)
        is_lin = kwargs["mode"] in ("bayer_mosaic", "bayer_raw")
        try:
            rec, rx = decode_image(cap, profile_name="M3_75KB_32ARY", is_linear=is_lin, quadrant_blend=True)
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

    print(f"\nM3 Bitzy-Lattice Tier-1 Summary: {passed}/{len(SCENARIOS)} scenarios passed exact 75,000-byte SHA-256 recovery.")

    # --- 2. Ablation: Bayer-Direct vs Demosaiced RAW ---
    print("\n=== ABLATION A: BAYER-DIRECT VS. DEMOSAICED RAW (M3 75 KB) ===")
    bayer_ablation = []
    for sc_name in ("1_raw_nominal", "4_raw_blur_045", "9_raw_far_1600px"):
        kw_bd = dict(dict(SCENARIOS)[sc_name])
        kw_dm = dict(kw_bd, mode="bayer_raw")
        cap_dm, _ = simulate_capture(img_lat, total_mods=tx_meta["total_mods_with_quiet"], **kw_dm)
        cap_bd, _ = simulate_capture(img_lat, total_mods=tx_meta["total_mods_with_quiet"], **kw_bd)
        _, rx_dm = decode_image(cap_dm, profile_name="M3_75KB_32ARY", is_linear=True, quadrant_blend=True)
        _, rx_bd = decode_image(cap_bd, profile_name="M3_75KB_32ARY", is_linear=True, quadrant_blend=True)
        delta_snr = [round(b - d, 2) for b, d in zip(rx_bd["cal_snr_db_rgb"], rx_dm["cal_snr_db_rgb"])]
        print(f"  {sc_name:18s} | Demosaic SNR={rx_dm['cal_snr_db_rgb']} ({rx_dm['decode_ms']:.0f}ms, SHA={rx_dm['sha256_match']}) vs Bayer-Direct SNR={rx_bd['cal_snr_db_rgb']} ({rx_bd['decode_ms']:.0f}ms, SHA={rx_bd['sha256_match']}) | Delta={delta_snr} dB")
        bayer_ablation.append({
            "scenario": sc_name,
            "demosaiced_raw": {"snr_db_rgb": rx_dm["cal_snr_db_rgb"], "sha256_match": rx_dm["sha256_match"], "ldpc_ok": rx_dm["ldpc_blocks_converged"], "decode_ms": rx_dm["decode_ms"]},
            "bayer_direct":   {"snr_db_rgb": rx_bd["cal_snr_db_rgb"], "sha256_match": rx_bd["sha256_match"], "ldpc_ok": rx_bd["ldpc_blocks_converged"], "decode_ms": rx_bd["decode_ms"]},
            "delta_snr_db": delta_snr,
        })

    # --- 3. Head-to-Head Competitor Bake-Off: Bitzy-Walsh (2D Hadamard) ---
    img_walsh, walsh_tx_meta = encode_walsh_image(payload, profile_name="M3_75KB_32ARY")
    walsh_png = os.path.join(targets_dir, f"m3_walsh_75kb_{img_walsh.shape[0]}px.png")
    Image.fromarray(img_walsh).save(walsh_png, compress_level=9)

    print(f"\n=== COMPETITOR BAKE-OFF: BITZY-WALSH (2D HADAMARD, 75,000 B, {img_walsh.shape[0]}px) ===")
    print(f"{'Scenario':20s} | {'LDPC':7s} | {'RS':7s} | {'SHA-256':7s} | {'SNR(R,G,B) dB':18s} | {'Time':6s}")
    print("-" * 80)
    walsh_results = []
    walsh_passed = 0
    for name, kwargs in SCENARIOS:
        if name not in WALSH_SCENARIO_NAMES:
            continue
        cap, sim_info = simulate_capture(img_walsh, total_mods=walsh_tx_meta["total_mods_with_quiet"], **kwargs)
        is_lin = kwargs["mode"] in ("bayer_mosaic", "bayer_raw")
        rec_w, rx_w = decode_walsh_image(cap, profile_name="M3_75KB_32ARY", is_linear=is_lin, quadrant_blend=True)
        sha_ok = bool(rx_w.get("sha256_match")) and (rec_w == payload)
        if sha_ok:
            walsh_passed += 1
        ldpc = f"{rx_w['ldpc_blocks_converged']}/{rx_w['ldpc_blocks_total']}"
        rs = f"{rx_w['rs_blocks_ok']}/{rx_w['rs_blocks_total']}"
        snr = rx_w["cal_snr_db_rgb"]
        print(f"{name:20s} | {ldpc:7s} | {rs:7s} | {'PASS' if sha_ok else 'FAIL':7s} | {snr[0]:5.1f},{snr[1]:5.1f},{snr[2]:5.1f} | {rx_w['decode_ms']:5.0f}ms")
        walsh_results.append({
            "scenario": name, "tier": "Tier-1 Simulated", "sha256_match": sha_ok, "metrics": rx_w,
        })
    print(f"Bitzy-Walsh Summary: {walsh_passed}/{len(walsh_results)} scenarios passed exact 75,000-byte SHA-256 recovery.")

    out_json = os.path.join(outputs_dir, "m3_tier1_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({
            "tx_meta": tx_meta,
            "scenarios": results,
            "bayer_direct_ablation": bayer_ablation,
            "walsh_tx_meta": walsh_tx_meta,
            "walsh_bakeoff": walsh_results,
        }, f, indent=2)
    print(f"Saved results to {out_json}")


if __name__ == "__main__":
    main()
