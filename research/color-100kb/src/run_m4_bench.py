#!/usr/bin/env python3
"""Run Milestone M4 (100,000-byte arbitrary binary, 520x520 = 1072x1072 px <= 1080p) Tier-1 Benchmark Suite.

Evaluates:
  1. Primary Benchmark: 100,000 bytes incompressible CSPRNG binary on M4_100KB_32ARY (Bayer-Direct) across 11 scenarios.
  2. Ablation B: Encoder 2D Laplacian Pre-Emphasis (alpha = 0.0 vs 0.15 vs 0.25) on nominal, blur 0.45, and blur 0.55.
  3. Competitor Bake-Off: Bitzy-NeuroPHY (2,691-param pure-NumPy residual MLP) vs Bitzy-Lattice (Linear Quadrant-MMSE31).
  4. Secondary Benchmark: Real Bitzy mini-app bundle (uncompressed real HTML apps from apps/, ~100,000 B raw) exact SHA-256 recovery.

Generates:
  - targets/m4_100kb_1072px.png + targets/m4_100kb_payload.bin + targets/m4_viewer.html
  - outputs/m4_tier1_results.json
"""
import glob
import hashlib
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bitzy_lattice import encode_image, decode_image
from bitzy_neurophy import decode_neurophy_image
from cal_target import write_viewer_html
from channel_sim import simulate_capture

SCENARIOS = [
    ("1_raw_nominal",      dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=501)),
    ("2_isp_jpeg444_q95",  dict(mode="isp_jpeg444",  code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=95, seed=501)),
    ("3_isp_jpeg420_q85",  dict(mode="isp_jpeg420",  code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, jpeg_quality=85, seed=501)),
    ("4_raw_blur_045",     dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.45, glare_strength=0.06, noise_iso_scale=1.0, seed=502)),
    ("5_raw_blur_055",     dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.55, glare_strength=0.06, noise_iso_scale=1.0, seed=503)),
    ("6_raw_tilt15_rot97", dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=15.0, rot_deg=97.0, k1_lens=-0.020, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=504)),
    ("7_raw_glare_ev",     dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=10.0, rot_deg=-6.0, k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.20, ev_shift=-0.5, gamma_shift=0.15, noise_iso_scale=1.0, seed=505)),
    ("8_raw_iso400",       dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=4.0, seed=506)),
    ("9_raw_far_1800px",   dict(mode="bayer_mosaic", code_cam_px=1800, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, seed=507)),
    ("10_raw_occl_4pct",   dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, glare_strength=0.06, noise_iso_scale=1.0, obstruction_frac=0.04, seed=508)),
    ("11_raw_motion_3px",  dict(mode="bayer_mosaic", code_cam_px=2600, tilt_deg=8.0,  rot_deg=4.0,  k1_lens=-0.015, psf_sigma_mod=0.35, motion_px=3.0, glare_strength=0.06, noise_iso_scale=1.0, seed=509)),
]

NEURO_SCENARIOS = {"1_raw_nominal", "2_isp_jpeg444_q95", "4_raw_blur_045", "5_raw_blur_055", "7_raw_glare_ev"}


def _build_real_bitzy_bundle(repo_root: str, target_bytes: int = 100000) -> tuple[bytes, list[str]]:
    """Pack real uncompressed Bitzy HTML mini-apps into an exact ~100,000-byte raw bundle (no compression)."""
    app_files = sorted(glob.glob(os.path.join(repo_root, "apps", "*.html")))
    chunks = []
    names = []
    total = 0
    for path in app_files:
        data = open(path, "rb").read()
        header = f"---BITZY:{os.path.basename(path)}:{len(data)}---\n".encode("utf-8")
        entry = header + data + b"\n"
        if total + len(entry) > target_bytes:
            continue
        chunks.append(entry)
        names.append(os.path.basename(path))
        total += len(entry)
        if target_bytes - total < 1800:
            break
    return b"".join(chunks), names


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    repo_root = os.path.dirname(os.path.dirname(base_dir))
    targets_dir = os.path.join(base_dir, "targets")
    outputs_dir = os.path.join(base_dir, "outputs")
    os.makedirs(targets_dir, exist_ok=True)
    os.makedirs(outputs_dir, exist_ok=True)

    payload = np.random.default_rng(20260404).integers(0, 256, size=100000, dtype=np.uint8).tobytes()
    expected_sha = hashlib.sha256(payload).hexdigest()

    # --- 1. Primary 100,000 B Benchmark (Bitzy-Lattice M4_100KB_32ARY) ---
    img_m4, tx_meta = encode_image(payload, profile_name="M4_100KB_32ARY", pre_emphasis=0.0)
    png_name = f"m4_100kb_{img_m4.shape[0]}px.png"
    png_path = os.path.join(targets_dir, png_name)
    Image.fromarray(img_m4).save(png_path, compress_level=9)
    with open(os.path.join(targets_dir, "m4_100kb_payload.bin"), "wb") as f:
        f.write(payload)
    write_viewer_html(os.path.join(targets_dir, "m4_viewer.html"), png_name, img_m4.shape[0])

    print(f"Encoded M4 Bitzy-Lattice 100,000 B -> {png_path} ({img_m4.shape[1]}x{img_m4.shape[0]} px <= 1080p, 32-ary, rate={tx_meta['overall_code_rate']})", flush=True)
    print(f"Data modules: {tx_meta['data_modules']} | Avail bits: {tx_meta['available_coded_bits']} | Used bits: {tx_meta['coded_bits']}", flush=True)
    print(f"Source SHA-256: {expected_sha}", flush=True)
    print("\n=== MILESTONE M4 (100,000 B RAW BINARY, 1072x1072 px, BAYER-DIRECT): TIER-1 SIMULATED BENCHMARK ===", flush=True)
    print(f"{'Scenario':20s} | {'Pilots':7s} | {'LDPC':7s} | {'RS':7s} | {'Exact Bytes':11s} | {'SHA-256':7s} | {'SNR(R,G,B) dB':18s} | {'Time':6s}", flush=True)
    print("-" * 107, flush=True)

    results = []
    passed = 0
    saved_caps = {}
    for name, kwargs in SCENARIOS:
        cap, sim_info = simulate_capture(img_m4, total_mods=tx_meta["total_mods_with_quiet"], **kwargs)
        if name in NEURO_SCENARIOS:
            saved_caps[name] = (cap, kwargs["mode"] in ("bayer_mosaic", "bayer_raw"))
        is_lin = kwargs["mode"] in ("bayer_mosaic", "bayer_raw")
        try:
            rec, rx = decode_image(cap, profile_name="M4_100KB_32ARY", is_linear=is_lin, quadrant_blend=True)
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
            print(f"{name:20s} | {pil:7s} | {ldpc:7s} | {rs:7s} | {exact_pct:10.2f}% | {'PASS' if sha_ok else 'FAIL':7s} | {snr[0]:5.1f},{snr[1]:5.1f},{snr[2]:5.1f} | {rx['decode_ms']:5.0f}ms", flush=True)
            results.append({
                "scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info,
                "sha256_match": sha_ok, "exact_byte_pct": round(exact_pct, 4), "metrics": rx,
            })
        except Exception as e:
            print(f"{name:20s} | FAILED: {e}", flush=True)
            results.append({"scenario": name, "tier": "Tier-1 Simulated", "sim_params": sim_info, "sha256_match": False, "error": str(e)})

    print(f"\nM4 Bitzy-Lattice Tier-1 Summary: {passed}/{len(SCENARIOS)} scenarios passed exact 100,000-byte SHA-256 recovery.", flush=True)

    # --- 2. Ablation B: Encoder Pre-Emphasis (alpha = 0.0 vs 0.15 vs 0.25) ---
    print("\n=== ABLATION B: ENCODER LINEAR PRE-EMPHASIS (M4 100 KB) ===", flush=True)
    preemph_results = []
    sc_map = dict(SCENARIOS)
    for alpha in (0.15, 0.25):
        img_pre, meta_pre = encode_image(payload, profile_name="M4_100KB_32ARY", pre_emphasis=alpha)
        for sc_name in ("1_raw_nominal", "4_raw_blur_045", "5_raw_blur_055"):
            cap_p, _ = simulate_capture(img_pre, total_mods=meta_pre["total_mods_with_quiet"], **sc_map[sc_name])
            rec_p, rx_p = decode_image(cap_p, profile_name="M4_100KB_32ARY", is_linear=True, quadrant_blend=True)
            sha_ok = bool(rx_p.get("sha256_match")) and (rec_p == payload)
            print(f"  alpha={alpha:.2f} | {sc_name:16s} | SHA={'PASS' if sha_ok else 'FAIL':4s} | LDPC={rx_p['ldpc_blocks_converged']:3d}/{rx_p['ldpc_blocks_total']} | SNR={rx_p['cal_snr_db_rgb']}", flush=True)
            preemph_results.append({
                "alpha": alpha, "scenario": sc_name, "sha256_match": sha_ok,
                "ldpc_ok": rx_p["ldpc_blocks_converged"], "snr_db_rgb": rx_p["cal_snr_db_rgb"],
            })

    # --- 3. Competitor Bake-Off: Bitzy-NeuroPHY (Residual MLP) vs Linear Quadrant-MMSE31 ---
    print("\n=== COMPETITOR BAKE-OFF: BITZY-NEUROPHY (2,691-PARAM RESIDUAL MLP, M4 100 KB) ===", flush=True)
    neuro_results = []
    neuro_passed = 0
    for sc_name in ("1_raw_nominal", "2_isp_jpeg444_q95", "4_raw_blur_045", "5_raw_blur_055", "7_raw_glare_ev"):
        cap_n, is_lin = saved_caps[sc_name]
        rec_n, rx_n = decode_neurophy_image(cap_n, profile_name="M4_100KB_32ARY", is_linear=is_lin, quadrant_blend=True)
        sha_ok = bool(rx_n.get("sha256_match")) and (rec_n == payload)
        if sha_ok:
            neuro_passed += 1
        print(f"  {sc_name:18s} | SHA={'PASS' if sha_ok else 'FAIL':4s} | LDPC={rx_n['ldpc_blocks_converged']:3d}/{rx_n['ldpc_blocks_total']} | SNR={rx_n['cal_snr_db_rgb']} | NN_Gain={rx_n['neurophy_val_gain_db']:+.3f} dB | NN_ms={rx_n['neurophy_train_infer_ms']:.0f}ms | Total={rx_n['decode_ms']:.0f}ms", flush=True)
        neuro_results.append({"scenario": sc_name, "tier": "Tier-1 Simulated", "sha256_match": sha_ok, "metrics": rx_n})
    print(f"Bitzy-NeuroPHY Summary: {neuro_passed}/{len(neuro_results)} passed exact 100,000-byte SHA-256 recovery.", flush=True)

    # --- 4. Secondary Benchmark: Real Bitzy Mini-App Bundle (~100,000 B raw uncompressed HTML apps) ---
    print("\n=== SECONDARY BENCHMARK: REAL BITZY MINI-APP BUNDLE (RAW UNCOMPRESSED) ===", flush=True)
    app_bundle, app_names = _build_real_bitzy_bundle(repo_root, target_bytes=100000)
    app_sha = hashlib.sha256(app_bundle).hexdigest()
    img_apps, meta_apps = encode_image(app_bundle, profile_name="M4_100KB_32ARY", pre_emphasis=0.0)
    cap_apps, _ = simulate_capture(img_apps, total_mods=meta_apps["total_mods_with_quiet"], **sc_map["1_raw_nominal"])
    rec_apps, rx_apps = decode_image(cap_apps, profile_name="M4_100KB_32ARY", is_linear=True, quadrant_blend=True)
    app_ok = bool(rx_apps.get("sha256_match")) and (rec_apps == app_bundle)
    print(f"  Bundled {len(app_names)} real Bitzy HTML apps ({len(app_bundle)} raw bytes, SHA={app_sha[:16]}...) -> {'PASS' if app_ok else 'FAIL'} (SNR={rx_apps['cal_snr_db_rgb']}, {rx_apps['decode_ms']:.0f}ms)", flush=True)

    app_bench = {
        "num_apps": len(app_names),
        "raw_bytes": len(app_bundle),
        "sha256": app_sha,
        "sha256_match": app_ok,
        "sample_apps": app_names[:8],
        "metrics": rx_apps,
    }

    out_json = os.path.join(outputs_dir, "m4_tier1_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({
            "tx_meta": tx_meta,
            "scenarios": results,
            "preemphasis_ablation": preemph_results,
            "neurophy_bakeoff": neuro_results,
            "real_bitzy_apps_bench": app_bench,
        }, f, indent=2)
    print(f"Saved results to {out_json}", flush=True)


if __name__ == "__main__":
    main()
