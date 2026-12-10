# -*- coding: utf-8 -*-
"""Generate 4096x2048 PBR texture set (Albedo, Roughness, Normal) for MilkFrog v2."""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

BLENDER_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\blender")
BACKUP_DIR = BLENDER_DIR / "backup"


def main():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    bak_albedo = BACKUP_DIR / "MilkFrog_Albedo_pre_v2.png"
    if not bak_albedo.exists() and (BLENDER_DIR / "MilkFrog_Albedo.png").exists():
        shutil.copy2(BLENDER_DIR / "MilkFrog_Albedo.png", bak_albedo)

    W, H = 4096, 2048
    old_img = Image.open(bak_albedo).convert("RGB").resize((W, H), Image.BICUBIC)
    old_arr = np.asarray(old_img, dtype=np.float32) / 255.0

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / float(W)
    v = 1.0 - yy / float(H)

    body_mask = (u < 0.75)
    lum = 0.299 * old_arr[..., 0] + 0.587 * old_arr[..., 1] + 0.114 * old_arr[..., 2]
    sat = (old_arr.max(axis=2) - old_arr.min(axis=2)) / (old_arr.max(axis=2) + 1e-5)

    # Smooth feathered pear belly mask aligned with original UV atlas
    belly_region = ((u > 0.08) & (u < 0.48) & (v > 0.28) & (v < 0.80)).astype(np.float32)
    raw_belly = np.clip((0.62 - sat) / 0.28, 0.0, 1.0) * belly_region
    belly_img = Image.fromarray((raw_belly * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=42))
    belly_mask = np.asarray(belly_img, dtype=np.float32) / 255.0
    belly_mask = np.clip((belly_mask - 0.06) / 0.84, 0.0, 1.0)
    belly_mask = belly_mask * belly_mask * (3.0 - 2.0 * belly_mask)

    # Smooth olive-brown hands/feet gradient aligned with original UV atlas
    limb_region = ((u > 0.57) & (u < 0.75) & (v < 0.52)).astype(np.float32)
    raw_brown = np.clip((0.60 - lum) / 0.34, 0.0, 1.0) * limb_region
    brown_img = Image.fromarray((raw_brown * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=30))
    brown_mask = np.asarray(brown_img, dtype=np.float32) / 255.0
    brown_mask = np.clip(brown_mask * 1.15, 0.0, 1.0)
    brown_mask = brown_mask * brown_mask * (3.0 - 2.0 * brown_mask)

    # Multi-frequency organic velvety noise
    rng = np.random.default_rng(202612)
    low_noise = Image.fromarray((rng.random((256, 512)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    low_noise = np.asarray(low_noise, dtype=np.float32) / 255.0 - 0.5
    mid_noise = Image.fromarray((rng.random((1024, 2048)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    mid_noise = np.asarray(mid_noise, dtype=np.float32) / 255.0 - 0.5

    # Reference-faithful rich sunny yellow gradient
    top_yellow = np.array([1.00, 0.845, 0.135], dtype=np.float32)
    mid_yellow = np.array([0.99, 0.745, 0.080], dtype=np.float32)
    bot_yellow = np.array([0.90, 0.585, 0.045], dtype=np.float32)

    t_top = np.clip((v - 0.45) / 0.55, 0.0, 1.0)[..., None]
    t_bot = np.clip((0.45 - v) / 0.45, 0.0, 1.0)[..., None]
    base_col = mid_yellow * (1.0 - t_top) + top_yellow * t_top
    base_col = base_col * (1.0 - t_bot) + bot_yellow * t_bot

    base_col += low_noise[..., None] * np.array([0.024, 0.020, 0.010], dtype=np.float32)
    base_col += mid_noise[..., None] * np.array([0.010, 0.008, 0.005], dtype=np.float32)

    # Creamy pastel belly
    belly_center = np.array([1.00, 0.945, 0.695], dtype=np.float32)
    belly_edge = np.array([0.99, 0.865, 0.495], dtype=np.float32)
    belly_col = belly_edge * (1.0 - belly_mask[..., None]) + belly_center * belly_mask[..., None]
    albedo = base_col * (1.0 - belly_mask[..., None]) + belly_col * belly_mask[..., None]

    # Warm olive-brown hands & feet
    brown_mid = np.array([0.46, 0.36, 0.14], dtype=np.float32)
    brown_tip = np.array([0.28, 0.22, 0.095], dtype=np.float32)
    tip_factor = np.clip((0.18 - v) / 0.18, 0.0, 1.0)[..., None]
    brown_col = brown_mid * (1.0 - tip_factor) + brown_tip * tip_factor
    brown_col += low_noise[..., None] * 0.022
    albedo = albedo * (1.0 - brown_mask[..., None]) + brown_col * brown_mask[..., None]

    # Fill right-side atlas background
    right_bg = np.array([0.99, 0.80, 0.12], dtype=np.float32)
    albedo = np.where(body_mask[..., None], albedo, right_bg)

    # High-Definition Eye Atlas (center cx=3436, cy=396, r=222)
    ecx, ecy, er = 3436.0, 396.0, 222.0
    dx = (xx - ecx) / er
    dy = (yy - ecy) / er
    er_dist = np.sqrt(dx * dx + dy * dy)
    e_angle = np.arctan2(dy, dx)
    eye_box = (xx >= 3120) & (xx <= 3752) & (yy >= 80) & (yy <= 712)

    socket_col = np.array([0.98, 0.80, 0.14], dtype=np.float32)
    striation = (
        0.5
        + 0.22 * np.sin(e_angle * 28.0 + er_dist * 6.0)
        + 0.16 * np.cos(e_angle * 45.0 - er_dist * 4.0)
        + 0.12 * np.sin(e_angle * 13.0)
    )
    iris_inner = np.array([0.66, 0.89, 0.44], dtype=np.float32)
    iris_mid = np.array([0.42, 0.73, 0.34], dtype=np.float32)
    iris_outer = np.array([0.23, 0.45, 0.21], dtype=np.float32)
    iris_limbal = np.array([0.14, 0.26, 0.13], dtype=np.float32)

    t_mid = np.clip((er_dist - 0.50) / 0.34, 0.0, 1.0)[..., None]
    iris_col = iris_inner * (1.0 - t_mid) + iris_mid * t_mid
    t_out = np.clip((er_dist - 0.80) / 0.15, 0.0, 1.0)[..., None]
    iris_col = iris_col * (1.0 - t_out) + iris_outer * t_out
    t_limb = np.clip((er_dist - 0.91) / 0.08, 0.0, 1.0)[..., None]
    iris_col = iris_col * (1.0 - t_limb) + iris_limbal * t_limb

    iris_col *= (0.90 + 0.16 * striation[..., None])
    iris_col *= (0.86 + 0.18 * np.clip(dy + 0.5, 0.0, 1.0)[..., None])
    upper_sheen = np.exp(-(((dx + 0.22) / 0.42) ** 2 + ((dy + 0.28) / 0.35) ** 2)) * 0.22
    iris_col = np.clip(iris_col + upper_sheen[..., None] * np.array([0.35, 0.45, 0.30], dtype=np.float32), 0.0, 1.0)

    px = (dx - 0.03) / 0.52
    py = (dy - 0.02) / 0.56
    p_dist = np.sqrt(px * px + py * py)
    pupil_mask = np.clip((1.0 - p_dist) / 0.055, 0.0, 1.0)[..., None]
    pupil_col = np.array([0.025, 0.030, 0.028], dtype=np.float32)
    eye_col = iris_col * (1.0 - pupil_mask) + pupil_col * pupil_mask

    c1 = np.exp(-(((dx + 0.23) / 0.125) ** 2 + ((dy + 0.24) / 0.125) ** 2) * 2.2)
    c1 = np.clip((c1 - 0.22) / 0.45, 0.0, 1.0)[..., None]
    c2 = np.exp(-(((dx - 0.26) / 0.075) ** 2 + ((dy - 0.26) / 0.075) ** 2) * 2.4)
    c2 = np.clip((c2 - 0.30) / 0.50, 0.0, 1.0)[..., None] * 0.55
    eye_col = np.clip(eye_col * (1.0 - c1) + np.array([1.0, 1.0, 0.98]) * c1 + c2 * np.array([0.85, 0.96, 0.82]), 0.0, 1.0)

    disc_mask = np.clip((1.02 - er_dist) / 0.05, 0.0, 1.0)[..., None]
    eye_patch = socket_col * (1.0 - disc_mask) + eye_col * disc_mask
    albedo = np.where(eye_box[..., None], eye_patch, albedo)

    # High-Definition Mouth Atlas (x in [3136, 3998], y in [1088, 1566])
    mx0, mx1, my0, my1 = 3110.0, 4020.0, 1068.0, 1590.0
    mouth_box = (xx >= mx0) & (xx <= mx1) & (yy >= my0) & (yy <= my1)
    mu = (xx - 3136.0) / (3998.0 - 3136.0)
    mv = (yy - 1088.0) / (1566.0 - 1088.0)

    mouth_deep = np.array([0.14, 0.045, 0.055], dtype=np.float32)
    mouth_mid = np.array([0.28, 0.085, 0.105], dtype=np.float32)
    lip_rim = np.array([0.24, 0.16, 0.07], dtype=np.float32)

    m_col = mouth_deep * (1.0 - np.clip(mv, 0.0, 1.0)[..., None]) + mouth_mid * np.clip(mv, 0.0, 1.0)[..., None]
    tongue_d = ((mu - 0.5) / 0.36) ** 2 + ((mv - 0.88) / 0.24) ** 2
    tongue_mask = np.clip((1.0 - tongue_d) * 2.5, 0.0, 1.0)[..., None]
    tongue_col = np.array([0.84, 0.38, 0.40], dtype=np.float32)
    m_col = m_col * (1.0 - tongue_mask) + tongue_col * tongue_mask

    gum_mask = np.clip((0.18 - mv) / 0.12, 0.0, 1.0)[..., None] * np.clip(1.0 - ((mu - 0.5) / 0.46) ** 4, 0.0, 1.0)[..., None]
    m_col = m_col * (1.0 - gum_mask * 0.45) + np.array([0.55, 0.24, 0.22], dtype=np.float32) * (gum_mask * 0.45)

    border_edge = np.clip((0.08 - np.minimum(np.minimum(mv, 1.0 - mv), np.minimum(mu, 1.0 - mu))) / 0.08, 0.0, 1.0)[..., None]
    m_col = m_col * (1.0 - border_edge * 0.7) + lip_rim * (border_edge * 0.7)
    albedo = np.where(mouth_box[..., None], m_col, albedo)

    # Roughness Map
    rough = np.full((H, W), 0.58, dtype=np.float32)
    rough += low_noise * 0.05 + mid_noise * 0.025
    rough = rough * (1.0 - belly_mask) + 0.49 * belly_mask
    rough = rough * (1.0 - brown_mask) + 0.70 * brown_mask
    rough = np.where(eye_box & (er_dist < 1.02), 0.06, rough)
    rough = np.where(mouth_box, 0.32, rough)
    rough = np.clip(rough, 0.04, 0.92)

    # Micro-detail Normal Map
    height_field = low_noise * 0.35 + mid_noise * 0.18
    iris_ring = np.exp(-((er_dist - 0.94) / 0.04) ** 2) * 0.55
    height_field = np.where(eye_box, iris_ring, height_field)
    mouth_bevel = np.clip(1.0 - np.abs(mv - 0.5) * 2.0, 0.0, 1.0) * -0.45
    height_field = np.where(mouth_box, mouth_bevel, height_field)

    gx = np.gradient(height_field, axis=1) * 2.2
    gy = np.gradient(height_field, axis=0) * 2.2
    nz = np.ones_like(gx)
    norm_len = np.sqrt(gx * gx + gy * gy + nz * nz)
    nx = (-gx / norm_len) * 0.5 + 0.5
    ny = (gy / norm_len) * 0.5 + 0.5
    nz = (nz / norm_len) * 0.5 + 0.5
    normal_rgb = np.stack([nx, ny, nz], axis=-1)

    albedo_path = BLENDER_DIR / "MilkFrog_Albedo.png"
    rough_path = BLENDER_DIR / "MilkFrog_Roughness.png"
    normal_path = BLENDER_DIR / "MilkFrog_Normal.png"

    albedo_img = Image.fromarray((np.clip(albedo, 0.0, 1.0) * 255).astype(np.uint8))
    rough_img = Image.fromarray((rough * 255).astype(np.uint8))
    normal_img = Image.fromarray((np.clip(normal_rgb, 0.0, 1.0) * 255).astype(np.uint8))

    # Save 4K studio master maps + 2K runtime maps (for compact crisp GLB)
    albedo_img.save(albedo_path, optimize=True)
    rough_img.save(rough_path, optimize=True)
    normal_img.save(normal_path, optimize=True)

    albedo_img.resize((2048, 1024), Image.LANCZOS).save(BLENDER_DIR / "MilkFrog_Albedo_2k.png", optimize=True)
    rough_img.resize((2048, 1024), Image.LANCZOS).save(BLENDER_DIR / "MilkFrog_Roughness_2k.png", optimize=True)
    normal_img.resize((2048, 1024), Image.LANCZOS).save(BLENDER_DIR / "MilkFrog_Normal_2k.png", optimize=True)
    print("OK 4K studio & 2K runtime PBR textures saved:", albedo_path, rough_path, normal_path)


if __name__ == "__main__":
    main()
