# -*- coding: utf-8 -*-
"""
generate_v3_textures.py
Generates clean, soft-vinyl PBR textures for MilkFrog V3:
  - MilkFrog_Albedo_v3.png (4096x2048 studio master)
  - MilkFrog_Albedo_2k.png (2048x1024 runtime — saturated lemon-yellow #F7C21E,
    clean lower feathered cream belly #F6E7B8, olive-brown limbs/tail #7A6426->#4E3F18,
    mint-green iris #8DBF4A + #121212 pupil, deep burgundy mouth + arched white teeth + coral tongue)
  - MilkFrog_Roughness_512.png (512x256 clean matte vinyl 0.64 skin / 0.56 belly / 0.05 eye / 0.30 mouth)
NO noisy normal map (root cause of V2 leg/back striping eliminated).
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

BLENDER_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\blender")
BACKUP_DIR = BLENDER_DIR / "backup"


def hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def main():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    bak_albedo = BACKUP_DIR / "MilkFrog_Albedo_pre_v2.png"
    assert bak_albedo.exists(), f"Missing {bak_albedo}"

    W, H = 4096, 2048
    old_img = Image.open(bak_albedo).convert("RGB").resize((W, H), Image.BICUBIC)
    old_arr = np.asarray(old_img, dtype=np.float32) / 255.0

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / float(W)
    v = 1.0 - yy / float(H)

    body_mask = (u < 0.75)
    lum = 0.299 * old_arr[..., 0] + 0.587 * old_arr[..., 1] + 0.114 * old_arr[..., 2]
    sat = (old_arr.max(axis=2) - old_arr.min(axis=2)) / (old_arr.max(axis=2) + 1e-5)

    # 1. Clean lower-positioned cream belly mask (crisp 4% feathering, no blotchy halo)
    belly_region = ((u > 0.09) & (u < 0.47) & (v > 0.25) & (v < 0.76)).astype(np.float32)
    raw_belly = np.clip((0.58 - sat) / 0.24, 0.0, 1.0) * belly_region
    # Slight downward shift in UV space so belly sits naturally lower on torso
    shift_px = int(0.028 * H)
    shifted_belly = np.zeros_like(raw_belly)
    shifted_belly[shift_px:, :] = raw_belly[:-shift_px, :]
    belly_img = Image.fromarray((shifted_belly * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=24))
    belly_mask = np.asarray(belly_img, dtype=np.float32) / 255.0
    belly_mask = smoothstep(0.18, 0.72, belly_mask)

    # 2. Smooth olive-brown hands / feet / tail gradient
    limb_region = ((u > 0.57) & (u < 0.75) & (v < 0.52)).astype(np.float32)
    raw_brown = np.clip((0.58 - lum) / 0.34, 0.0, 1.0) * limb_region
    brown_img = Image.fromarray((raw_brown * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=26))
    brown_mask = np.asarray(brown_img, dtype=np.float32) / 255.0
    brown_mask = smoothstep(0.08, 0.78, brown_mask * 1.15)

    # 3. Clean soft-vinyl palette (Plan 1 §1.2 + Video calibration)
    c_body_top = hex_rgb("#FFD13B")    # bright crown lemon-yellow
    c_body_mid = hex_rgb("#F7C21E")    # signature MilkFrog lemon-mango yellow
    c_body_bot = hex_rgb("#E3A610")    # warm underside shadow
    c_belly_in = hex_rgb("#F6E7B8")    # creamy pastel belly
    c_belly_rim = hex_rgb("#F9D97A")   # clean transitional edge
    c_limb_mid = hex_rgb("#7A6426")    # wrist/ankle olive transition
    c_limb_tip = hex_rgb("#4E3F18")    # dark olive-brown fingers/toes/tail tip

    t_top = np.clip((v - 0.50) / 0.50, 0.0, 1.0)[..., None]
    t_bot = np.clip((0.50 - v) / 0.50, 0.0, 1.0)[..., None]
    base_col = c_body_mid * (1.0 - t_top) + c_body_top * t_top
    base_col = base_col * (1.0 - t_bot) + c_body_bot * t_bot

    # Apply belly
    belly_col = c_belly_rim * (1.0 - belly_mask[..., None]) + c_belly_in * belly_mask[..., None]
    albedo = base_col * (1.0 - belly_mask[..., None]) + belly_col * belly_mask[..., None]

    # Apply limbs (hands/feet/tail)
    tip_factor = np.clip((0.20 - v) / 0.20, 0.0, 1.0)[..., None]
    brown_col = c_limb_mid * (1.0 - tip_factor) + c_limb_tip * tip_factor
    albedo = albedo * (1.0 - brown_mask[..., None]) + brown_col * brown_mask[..., None]

    # Fill right atlas background with body yellow
    albedo = np.where(body_mask[..., None], albedo, c_body_mid)

    # 4. Crisp Mint-Green Eye Atlas (center cx=3436, cy=396, r=222)
    ecx, ecy, er = 3436.0, 396.0, 222.0
    dx = (xx - ecx) / er
    dy = (yy - ecy) / er
    er_dist = np.sqrt(dx * dx + dy * dy)
    e_angle = np.arctan2(dy, dx)
    eye_box = (xx >= 3120) & (xx <= 3752) & (yy >= 80) & (yy <= 712)

    iris_inner = hex_rgb("#A6D468")
    iris_mid = hex_rgb("#8DBF4A")
    iris_outer = hex_rgb("#4C7830")
    iris_limbal = hex_rgb("#263D19")

    striation = 0.5 + 0.16 * np.sin(e_angle * 24.0) + 0.10 * np.cos(e_angle * 39.0)
    t_m = smoothstep(0.45, 0.80, er_dist)[..., None]
    t_o = smoothstep(0.76, 0.94, er_dist)[..., None]
    t_l = smoothstep(0.90, 0.99, er_dist)[..., None]
    iris_col = iris_inner * (1.0 - t_m) + iris_mid * t_m
    iris_col = iris_col * (1.0 - t_o) + iris_outer * t_o
    iris_col = iris_col * (1.0 - t_l) + iris_limbal * t_l
    iris_col *= (0.93 + 0.10 * striation[..., None])

    # Large expressive glossy pupil (~60% of iris diameter per reference & video)
    px = (dx - 0.01) / 0.58
    py = (dy - 0.01) / 0.60
    p_dist = np.sqrt(px * px + py * py)
    pupil_mask = smoothstep(1.03, 0.94, p_dist)[..., None]
    pupil_col = hex_rgb("#121212")
    eye_col = iris_col * (1.0 - pupil_mask) + pupil_col * pupil_mask

    # Clean anime-plush dual specular catchlights
    c1 = np.exp(-(((dx + 0.22) / 0.13) ** 2 + ((dy + 0.24) / 0.13) ** 2) * 2.5)
    c1 = smoothstep(0.28, 0.68, c1)[..., None]
    c2 = np.exp(-(((dx - 0.26) / 0.07) ** 2 + ((dy - 0.24) / 0.07) ** 2) * 2.6)
    c2 = smoothstep(0.32, 0.72, c2)[..., None] * 0.6
    eye_col = np.clip(eye_col * (1.0 - c1) + np.array([1.0, 1.0, 0.98]) * c1 + c2 * np.array([0.88, 0.98, 0.86]), 0.0, 1.0)

    disc_mask = smoothstep(1.03, 0.97, er_dist)[..., None]
    eye_patch = c_body_mid * (1.0 - disc_mask) + eye_col * disc_mask
    albedo = np.where(eye_box[..., None], eye_patch, albedo)

    # 5. Deep Burgundy Mouth Atlas with Arched White Upper Teeth & Pink Tongue (Video-faithful!)
    mx0, mx1, my0, my1 = 3110.0, 4020.0, 1068.0, 1590.0
    mouth_box = (xx >= mx0) & (xx <= mx1) & (yy >= my0) & (yy <= my1)
    mu = (xx - 3136.0) / (3998.0 - 3136.0)  # 0..1 left-right
    mv = (yy - 1088.0) / (1566.0 - 1088.0)  # 0=top(upper lip), 1=bottom(lower lip)

    c_cavity_deep = hex_rgb("#24060A")
    c_cavity_mid = hex_rgb("#4A1219")
    c_tongue = hex_rgb("#C9656F")
    c_tongue_hi = hex_rgb("#DF858D")
    c_teeth = hex_rgb("#F7F4EC")
    c_lip = hex_rgb("#351D0E")

    m_col = c_cavity_deep * (1.0 - np.clip(mv, 0.0, 1.0)[..., None]) + c_cavity_mid * np.clip(mv, 0.0, 1.0)[..., None]

    # Plump coral-pink tongue along lower cavity
    tongue_d = ((mu - 0.50) / 0.38) ** 2 + ((mv - 0.86) / 0.25) ** 2
    tongue_mask = smoothstep(1.05, 0.65, tongue_d)[..., None]
    t_hi = smoothstep(0.95, 0.55, ((mu - 0.50) / 0.24) ** 2 + ((mv - 0.80) / 0.14) ** 2)[..., None] * 0.45
    t_col = c_tongue * (1.0 - t_hi) + c_tongue_hi * t_hi
    m_col = m_col * (1.0 - tongue_mask) + t_col * tongue_mask

    # Arched white upper tooth strip (matching video 00:03, 00:06, 00:08, 00:13, 00:28)
    # Curved smile arch along top (mv in [0.07, 0.24]) with subtle tooth scallops
    tooth_arch_y = 0.21 - 0.07 * ((mu - 0.5) * 2.0) ** 2
    tooth_scallop = 0.014 * np.cos((mu - 0.5) * 26.0)
    in_upper_teeth = (
        smoothstep(0.05, 0.09, mv)
        * smoothstep(tooth_arch_y + tooth_scallop + 0.025, tooth_arch_y + tooth_scallop - 0.015, mv)
        * smoothstep(0.11, 0.17, mu)
        * smoothstep(0.89, 0.83, mu)
    )[..., None]
    m_col = m_col * (1.0 - in_upper_teeth) + c_teeth * in_upper_teeth

    # Clean dark lip border
    edge_dist = np.minimum(np.minimum(mv, 1.0 - mv), np.minimum(mu, 1.0 - mu))
    border_edge = smoothstep(0.06, 0.0, edge_dist)[..., None]
    m_col = m_col * (1.0 - border_edge * 0.72) + c_lip * (border_edge * 0.72)
    albedo = np.where(mouth_box[..., None], m_col, albedo)

    # 6. Tail Dedicated UV Patch (unused bottom-right corner x in [3150, 3950], y in [1680, 1980])
    tail_box = (xx >= 3140) & (xx <= 3980) & (yy >= 1660) & (yy <= 2010)
    tu = np.clip((xx - 3160.0) / 800.0, 0.0, 1.0)  # 0=base(yellow), 1=tip(dark brown)
    t_blend = smoothstep(0.32, 0.88, tu)[..., None]
    tail_col = c_body_mid * (1.0 - t_blend) + c_limb_tip * t_blend
    albedo = np.where(tail_box[..., None], tail_col, albedo)

    # 7. Clean Soft-Vinyl Roughness Map (NO blotchy noise!)
    rough = np.full((H, W), 0.64, dtype=np.float32)
    rough = rough * (1.0 - belly_mask) + 0.58 * belly_mask
    rough = rough * (1.0 - brown_mask) + 0.72 * brown_mask
    rough = np.where(eye_box & (er_dist < 1.02), 0.05, rough)
    rough = np.where(mouth_box, 0.30, rough)
    rough = np.where(tail_box, 0.64 + 0.08 * t_blend[..., 0], rough)
    rough = np.clip(rough, 0.04, 0.88)

    # Save 4K master in blender/ + 2K runtime Albedo + 512 Roughness
    albedo_img = Image.fromarray((np.clip(albedo, 0.0, 1.0) * 255).astype(np.uint8))
    rough_img = Image.fromarray((rough * 255).astype(np.uint8))

    albedo_img.save(BLENDER_DIR / "MilkFrog_Albedo.png", optimize=True)
    albedo_img.resize((2048, 1024), Image.LANCZOS).save(BLENDER_DIR / "MilkFrog_Albedo_2k.png", optimize=True)
    rough_img.resize((512, 256), Image.LANCZOS).save(BLENDER_DIR / "MilkFrog_Roughness_512.png", optimize=True)
    rough_img.resize((2048, 1024), Image.LANCZOS).save(BLENDER_DIR / "MilkFrog_Roughness_2k.png", optimize=True)

    print("OK V3 clean soft-vinyl textures generated (NO noise normal map).")


if __name__ == "__main__":
    main()
