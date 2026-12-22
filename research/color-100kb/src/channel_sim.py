#!/usr/bin/env python3
"""Tier-1 Calibrated Physical Screen-to-Camera Channel Simulator (Milestone M0).

Models the physical optical cascade from a 1920x1080 display to an ordinary iPhone camera:
  1. sRGB EOTF (display gamma + slight panel gamma perturbation)
  2. Spectral crosstalk matrix H_c (screen primaries -> camera Bayer filters)
  3. 3D perspective tilt (pitch/yaw) + in-plane rotation + radial barrel/pincushion lens distortion
  4. Wavelength-dependent optical PSF blur (sigma_B > sigma_R > sigma_G) + optional linear motion blur
  5. Ambient specular glare gradient + cos^4 lens vignetting + exposure shift (EV) + highlight clipping
  6. RGGB Bayer CFA mosaic subsampling + Poisson photon shot noise + Gaussian read noise
  7. Two capture modes:
       - 'bayer_raw': 12-bit linear Bayer RAW (AVCapturePhotoOutput) with bilinear Bayer demosaic / direct readout
       - 'isp_jpeg':  post-ISP sRGB tone curve + chroma bilateral smoothing + JPEG (4:4:4 Q=95 or 4:2:0 Q=85)
  8. Optional localized opaque/specular partial obstruction patches.

NOTE: All outputs from this module are strictly Tier-1 SIMULATED and must never be
reported as Tier-2 real-world iPhone captures.
"""
import io
import math
import numpy as np
import cv2
from PIL import Image
from cal_target import srgb_u8_to_linear, linear_to_srgb_u8

# Default empirical screen-to-camera spectral mixing matrix (matching Bitzy tools/color-sim.py)
DEFAULT_H_C = np.array([
    [0.80, 0.14, 0.03],
    [0.12, 0.78, 0.12],
    [0.03, 0.14, 0.80],
], dtype=np.float32)


def _perspective_matrix(src_size: int, dst_size: int, code_px: int,
                        tilt_deg: float, rot_deg: float, rng: np.random.Generator) -> np.ndarray:
    """Build 3x3 homography projecting [0, src_size]^2 into a dst_size x dst_size camera frame."""
    cx, cy = dst_size * 0.5, dst_size * 0.5
    half = code_px * 0.5
    # 3D planar coordinates of the 4 screen corners centered at origin
    pts3d = np.array([
        [-half, -half, 0.0],
        [ half, -half, 0.0],
        [ half,  half, 0.0],
        [-half,  half, 0.0],
    ], dtype=np.float64)

    # Random in-plane rotation
    rz = math.radians(rot_deg)
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0],
                   [math.sin(rz),  math.cos(rz), 0],
                   [0, 0, 1]], dtype=np.float64)

    # Split total tilt angle into random pitch/yaw direction
    az = rng.uniform(0, 2 * math.pi)
    rx = math.radians(tilt_deg * math.cos(az))
    ry = math.radians(tilt_deg * math.sin(az))
    Rx = np.array([[1, 0, 0],
                   [0, math.cos(rx), -math.sin(rx)],
                   [0, math.sin(rx),  math.cos(rx)]], dtype=np.float64)
    Ry = np.array([[ math.cos(ry), 0, math.sin(ry)],
                   [0, 1, 0],
                   [-math.sin(ry), 0, math.cos(ry)]], dtype=np.float64)

    rotated = pts3d @ (Ry @ Rx @ Rz).T
    # Virtual focal length (~24mm equiv on iPhone wide: f ~ 1.15 * dst_size)
    f = 1.15 * dst_size
    z_dist = f
    proj = np.zeros((4, 2), dtype=np.float32)
    for i in range(4):
        x, y, z = rotated[i]
        scale = f / (z_dist + z)
        proj[i, 0] = cx + x * scale
        proj[i, 1] = cy + y * scale

    src = np.array([
        [0, 0],
        [src_size, 0],
        [src_size, src_size],
        [0, src_size],
    ], dtype=np.float32)
    return cv2.getPerspectiveTransform(src, proj)


def _apply_radial_distortion(img: np.ndarray, k1: float) -> np.ndarray:
    """Apply subtle barrel/pincushion radial lens distortion (k1 ~ -0.02 to +0.02)."""
    if abs(k1) < 1e-6:
        return img
    h, w = img.shape[:2]
    cx, cy = w * 0.5, h * 0.5
    norm = max(cx, cy)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = (xx - cx) / norm
    yn = (yy - cy) / norm
    r2 = xn * xn + yn * yn
    factor = 1.0 + k1 * r2
    map_x = (xn * factor * norm + cx).astype(np.float32)
    map_y = (yn * factor * norm + cy).astype(np.float32)
    return cv2.remap(img, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _apply_motion_blur(img: np.ndarray, length_px: float, angle_deg: float) -> np.ndarray:
    """Apply directional handheld motion blur."""
    if length_px < 1.0:
        return img
    ksize = max(3, int(round(length_px)) | 1)
    kernel = np.zeros((ksize, ksize), dtype=np.float32)
    kernel[ksize // 2, :] = 1.0
    M = cv2.getRotationMatrix2D((ksize / 2.0 - 0.5, ksize / 2.0 - 0.5), angle_deg, 1.0)
    kernel = cv2.warpAffine(kernel, M, (ksize, ksize))
    s = kernel.sum()
    if s > 0:
        kernel /= s
    return cv2.filter2D(img, -1, kernel, borderType=cv2.BORDER_REPLICATE)


def simulate_capture(
    display_srgb_u8: np.ndarray,
    *,
    mode: str = "bayer_raw",        # 'bayer_raw' | 'isp_jpeg444' | 'isp_jpeg420'
    code_cam_px: int = 2400,        # width of the code in the simulated camera frame
    tilt_deg: float = 8.0,
    rot_deg: float = 4.0,
    k1_lens: float = -0.015,        # radial lens barrel distortion
    psf_sigma_mod: float = 0.35,    # optical defocus sigma in *module* widths (green channel)
    motion_px: float = 0.0,         # linear motion blur length in camera px
    gamma_shift: float = 0.0,       # display EOTF perturbation (e.g., +/- 0.15)
    ev_shift: float = 0.0,          # exposure shift in stops (e.g., -0.5 to +0.5)
    glare_strength: float = 0.06,   # diagonal ambient reflection gradient amplitude
    vignette_strength: float = 0.08,
    noise_iso_scale: float = 1.0,   # 1.0 = ISO 100 equivalent; 4.0 = ISO 400
    jpeg_quality: int = 95,
    obstruction_frac: float = 0.0,  # localized opaque patch fraction of code area
    total_mods: int | None = None,  # total modules including quiet zone (default src_w // 2)
    H_c: np.ndarray = DEFAULT_H_C,
    seed: int = 42,
) -> tuple[np.ndarray, dict]:
    """Simulate a single handheld iPhone photograph of a static display image.

    Returns:
      (captured_image, info_dict)
      - If mode == 'bayer_raw': captured_image is float32 linear RGB [0, 1] reconstructed from
        12-bit quantized RGGB Bayer mosaic (using edge-preserving bilinear Bayer interpolation).
      - If mode starts with 'isp_jpeg': captured_image is uint8 sRGB JPEG-decoded RGB.
    """
    rng = np.random.default_rng(seed)
    src_h, src_w = display_srgb_u8.shape[:2]
    assert src_h == src_w, "Expected square target image"
    if total_mods is None:
        total_mods = src_w // 2

    # 1. Display EOTF (sRGB -> linear radiance, with optional viewing-angle gamma perturbation)
    lin = srgb_u8_to_linear(display_srgb_u8)
    if abs(gamma_shift) > 1e-4:
        lin = np.power(np.clip(lin, 1e-6, 1.0), 1.0 + gamma_shift / 2.2).astype(np.float32)

    # 2. Spectral crosstalk matrix H_c (screen RGB -> camera Bayer filter space)
    lin_cam = np.tensordot(lin, H_c.T, axes=([2], [0])).astype(np.float32)
    lin_cam = np.clip(lin_cam, 0.0, 1.0)

    # 3. Perspective homography into camera sensor frame (1.55x margin prevents clipping under 45/97 deg rot + 25 deg tilt)
    frame_size = int(round(code_cam_px * 1.55))
    frame_size += frame_size % 2
    P = _perspective_matrix(src_w, frame_size, code_cam_px, tilt_deg, rot_deg, rng)
    bg_val = 0.10  # dark room / monitor bezel surround
    warped = cv2.warpPerspective(
        lin_cam, P, (frame_size, frame_size),
        flags=cv2.INTER_AREA if code_cam_px < src_w else cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT, borderValue=(bg_val, bg_val, bg_val),
    )

    # 4. Radial lens distortion
    warped = _apply_radial_distortion(warped, k1_lens)

    # 5. Wavelength-dependent optical PSF blur (Blue suffers strongest chromatic aberration)
    cam_px_per_mod = code_cam_px / float(total_mods)
    sigma_g = max(0.3, psf_sigma_mod * cam_px_per_mod)
    sigma_r = sigma_g * 1.08
    sigma_b = sigma_g * 1.25
    warped[:, :, 0] = cv2.GaussianBlur(warped[:, :, 0], (0, 0), sigmaX=sigma_r, borderType=cv2.BORDER_REPLICATE)
    warped[:, :, 1] = cv2.GaussianBlur(warped[:, :, 1], (0, 0), sigmaX=sigma_g, borderType=cv2.BORDER_REPLICATE)
    warped[:, :, 2] = cv2.GaussianBlur(warped[:, :, 2], (0, 0), sigmaX=sigma_b, borderType=cv2.BORDER_REPLICATE)

    if motion_px >= 1.0:
        warped = _apply_motion_blur(warped, motion_px, rng.uniform(0, 180))

    # 6. Ambient glare gradient + lens vignetting + exposure gain
    yy, xx = np.mgrid[0:frame_size, 0:frame_size].astype(np.float32) / frame_size
    glare_angle = rng.uniform(0, 2 * math.pi)
    grad = np.clip((xx - 0.5) * math.cos(glare_angle) + (yy - 0.5) * math.sin(glare_angle) + 0.5, 0.0, 1.0)
    glare = 0.02 + glare_strength * (grad ** 1.5)
    r2 = (xx - 0.5) ** 2 + (yy - 0.5) ** 2
    vignette = 1.0 - vignette_strength * (r2 / 0.5)
    gain = float(2.0 ** ev_shift)

    irrad = gain * vignette[:, :, None] * (0.90 * warped + glare[:, :, None])

    # Optional localized partial obstruction patch
    if obstruction_frac > 0.0:
        side = int(round(code_cam_px * math.sqrt(obstruction_frac)))
        cx0 = rng.integers(frame_size // 4, 3 * frame_size // 4 - max(1, side))
        cy0 = rng.integers(frame_size // 4, 3 * frame_size // 4 - max(1, side))
        irrad[cy0:cy0 + side, cx0:cx0 + side, :] = 0.98  # bright specular reflection hotspot

    irrad = np.clip(irrad, 0.0, 1.0)

    # 7. RGGB Bayer CFA mosaic sampling + Poisson-Gaussian sensor noise + 12-bit ADC
    # Base sensor noise at ISO 100 on a bright monitor: shot_std ~ 0.012*sqrt(I), read_std ~ 0.003
    shot_k = 0.012 * math.sqrt(noise_iso_scale)
    read_s = 0.003 * math.sqrt(noise_iso_scale)
    bayer = np.empty((frame_size, frame_size), dtype=np.float32)
    bayer[0::2, 0::2] = irrad[0::2, 0::2, 0]  # R
    bayer[0::2, 1::2] = irrad[0::2, 1::2, 1]  # G1
    bayer[1::2, 0::2] = irrad[1::2, 0::2, 1]  # G2
    bayer[1::2, 1::2] = irrad[1::2, 1::2, 2]  # B

    noise = rng.normal(0.0, 1.0, size=bayer.shape).astype(np.float32) * np.sqrt(
        (shot_k ** 2) * np.clip(bayer, 0.0, 1.0) + read_s ** 2
    )
    bayer_q = np.clip(np.round(np.clip(bayer + noise, 0.0, 1.0) * 4095.0) / 4095.0, 0.0, 1.0)

    info = {
        "mode": mode,
        "frame_size": frame_size,
        "code_cam_px": code_cam_px,
        "cam_px_per_mod": round(cam_px_per_mod, 3),
        "tilt_deg": tilt_deg,
        "rot_deg": rot_deg,
        "psf_sigma_mod": psf_sigma_mod,
        "motion_px": motion_px,
        "ev_shift": ev_shift,
        "glare_strength": glare_strength,
        "noise_iso_scale": noise_iso_scale,
        "obstruction_frac": obstruction_frac,
    }

    if mode == "bayer_mosaic":
        return bayer_q, info

    # OpenCV Bayer demosaicing on 16-bit linear sensor data (keeps linear radiometry!)
    bayer_u16 = np.round(bayer_q * 65535.0).astype(np.uint16)
    # Note: OpenCV COLOR_BAYER_BG2RGB corresponds to RGGB top-left pixel convention
    lin_demosaic = cv2.cvtColor(bayer_u16, cv2.COLOR_BAYER_BG2RGB).astype(np.float32) / 65535.0

    if mode == "bayer_raw":
        return lin_demosaic, info

    # 8. Post-ISP JPEG/HEIC simulation: slight S-curve tone mapping + chroma denoising + JPEG
    # Mild photographic S-curve (Smart HDR style)
    s_rgb = linear_to_srgb_u8(lin_demosaic)
    # ISP chroma smoothing in YCrCb (common on smartphone ISPs)
    ycrcb = cv2.cvtColor(s_rgb, cv2.COLOR_RGB2YCrCb)
    ycrcb[:, :, 1] = cv2.GaussianBlur(ycrcb[:, :, 1], (0, 0), sigmaX=0.9)
    ycrcb[:, :, 2] = cv2.GaussianBlur(ycrcb[:, :, 2], (0, 0), sigmaX=0.9)
    isp_rgb = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2RGB)

    subsampling = 0 if mode == "isp_jpeg444" else 2
    buf = io.BytesIO()
    Image.fromarray(isp_rgb).save(buf, format="JPEG", quality=jpeg_quality, subsampling=subsampling)
    buf.seek(0)
    jpg_rgb = np.asarray(Image.open(buf).convert("RGB"))
    return jpg_rgb, info
