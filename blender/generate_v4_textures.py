# -*- coding: utf-8 -*-
"""
generate_v4_textures.py
Generates clean, reference-faithful V4.0 runtime textures for MilkFrog:
  - MilkFrog_Albedo_v4.png (1024x512 compact runtime — warm lemon-yellow #F5C21B,
    warm creamy belly #F7E7C8 with generous 48px soft feathering, smooth 10% axial
    wrist/ankle olive-brown gradient without hard L-edges, clean dark-burgundy mouth cavity).
  - MilkFrog_Roughness_v4.png (512x256 — soft-vinyl 0.50 skin, 0.52 belly, 0.58 limbs, 0.25 mouth).
  - MilkFrog_Normal_v4.png (512x256 — clean micro-bevel normal around eyelids/mouth ONLY,
    ZERO blotchy surface noise!).
Deletes lingering 10.9 MB legacy MilkFrog_Normal.png from blender/.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

BLENDER_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\blender")
BACKUP_DIR = BLENDER_DIR / "backup"


def hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def main():
    bak_albedo = BACKUP_DIR / "MilkFrog_Albedo_pre_v2.png"
    assert bak_albedo.exists(), f"Missing {bak_albedo}"

    # Remove bloated 10.9 MB legacy normal maps from blender/
    for old_n in ("MilkFrog_Normal.png", "MilkFrog_Normal_2k.png"):
        p = BLENDER_DIR / old_n
        if p.exists():
            p.unlink()
            print(f"Removed bloated legacy {old_n}")

    W, H = 2048, 1024
    old_img = Image.open(bak_albedo).convert("RGB").resize((W, H), Image.BICUBIC)
    old_arr = np.asarray(old_img, dtype=np.float32) / 255.0

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / float(W)
    v = 1.0 - yy / float(H)

    body_mask = (u < 0.75)
    lum = 0.299 * old_arr[..., 0] + 0.587 * old_arr[..., 1] + 0.114 * old_arr[..., 2]
    sat = (old_arr.max(axis=2) - old_arr.min(axis=2)) / (old_arr.max(axis=2) + 1e-5)

    # 1. Warm creamy belly (#F7E7C8) with wide 48px soft feathered edge (NO overexposed pure white, NO hard rim!)
    belly_region = ((u > 0.09) & (u < 0.47) & (v > 0.25) & (v < 0.75)).astype(np.float32)
    raw_belly = np.clip((0.56 - sat) / 0.25, 0.0, 1.0) * belly_region
    shift_px = int(0.025 * H)
    shifted = np.zeros_like(raw_belly)
    shifted[shift_px:, :] = raw_belly[:-shift_px, :]
    belly_img = Image.fromarray((shifted * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=36))
    belly_mask = np.asarray(belly_img, dtype=np.float32) / 255.0
    belly_mask = smoothstep(0.10, 0.85, belly_mask)

    # 2. Smooth axial wrist/ankle brown gradient (wide 42px blur removes hard L-shaped glove seam!)
    limb_region = ((u > 0.55) & (u < 0.75) & (v < 0.54)).astype(np.float32)
    raw_brown = np.clip((0.58 - lum) / 0.36, 0.0, 1.0) * limb_region
    brown_img = Image.fromarray((raw_brown * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=42))
    brown_mask = np.asarray(brown_img, dtype=np.float32) / 255.0
    brown_mask = smoothstep(0.04, 0.88, brown_mask * 1.18)

    # Reference palette (#F5C21B body, #F7E7C8 warm cream belly, #7A6426 -> #4E3F18 limbs)
    c_body_top = hex_rgb("#FAD036")
    c_body_mid = hex_rgb("#F5C21B")
    c_body_bot = hex_rgb("#DFA412")
    c_belly = hex_rgb("#F7E7C8")
    c_limb_mid = hex_rgb("#7A6426")
    c_limb_tip = hex_rgb("#4E3F18")

    t_top = np.clip((v - 0.50) / 0.50, 0.0, 1.0)[..., None]
    t_bot = np.clip((0.50 - v) / 0.50, 0.0, 1.0)[..., None]
    base_col = c_body_mid * (1.0 - t_top) + c_body_top * t_top
    base_col = base_col * (1.0 - t_bot) + c_body_bot * t_bot

    albedo = base_col * (1.0 - belly_mask[..., None]) + c_belly * belly_mask[..., None]

    tip_f = np.clip((0.22 - v) / 0.22, 0.0, 1.0)[..., None]
    brown_col = c_limb_mid * (1.0 - tip_f) + c_limb_tip * tip_f
    albedo = albedo * (1.0 - brown_mask[..., None]) + brown_col * brown_mask[..., None]
    albedo = np.where(body_mask[..., None], albedo, c_body_mid)

    # Clean fallback eye texture (actual runtime eyes use procedural smoothstep shader milkfrog_eye.gdshader!)
    ecx, ecy, er = 1718.0, 198.0, 111.0
    dx = (xx - ecx) / er
    dy = (yy - ecy) / er
    er_dist = np.sqrt(dx * dx + dy * dy)
    eye_box = (xx >= 1560) & (xx <= 1876) & (yy >= 40) & (yy <= 356)
    sclera = hex_rgb("#F2F5E8")
    iris = hex_rgb("#8DBF4A")
    iris_rim = hex_rgb("#3C6324")
    pupil = hex_rgb("#121212")
    m_scl = smoothstep(1.00, 0.94, er_dist)[..., None]
    m_ir = smoothstep(0.86, 0.78, er_dist)[..., None]
    m_rim = smoothstep(0.86, 0.79, er_dist) * smoothstep(0.68, 0.76, er_dist)
    m_pup = smoothstep(0.56, 0.49, er_dist)[..., None]
    e_col = c_body_mid * (1.0 - m_scl) + sclera * m_scl
    e_col = e_col * (1.0 - m_ir) + iris * m_ir
    e_col = e_col * (1.0 - m_rim[..., None] * 0.55) + iris_rim * (m_rim[..., None] * 0.55)
    e_col = e_col * (1.0 - m_pup) + pupil * m_pup
    hl = smoothstep(0.20, 0.09, np.sqrt((dx + 0.22) ** 2 + (dy + 0.22) ** 2))[..., None]
    e_col = np.clip(e_col * (1.0 - hl) + np.array([1.0, 1.0, 0.98]) * hl, 0.0, 1.0)
    albedo = np.where(eye_box[..., None], e_col, albedo)

    # Deep clean dark-burgundy mouth cavity (teeth & tongue are now REAL 3D geometry!)
    mouth_box = (xx >= 1555) & (xx <= 2010) & (yy >= 534) & (yy <= 795)
    mv = np.clip((yy - 544.0) / 240.0, 0.0, 1.0)
    m_col = hex_rgb("#220509") * (1.0 - mv[..., None]) + hex_rgb("#481118") * mv[..., None]
    albedo = np.where(mouth_box[..., None], m_col, albedo)

    # Dedicated Tail patch (smooth yellow -> olive-brown tip)
    tail_box = (xx >= 1570) & (xx <= 1990) & (yy >= 830) & (yy <= 1005)
    tu = np.clip((xx - 1580.0) / 400.0, 0.0, 1.0)
    tb = smoothstep(0.30, 0.90, tu)[..., None]
    albedo = np.where(tail_box[..., None], c_body_mid * (1.0 - tb) + c_limb_tip * tb, albedo)

    # Soft-vinyl Roughness map (~0.50 body, 0.52 belly, 0.58 limbs, 0.06 eye, 0.26 mouth)
    rough = np.full((H, W), 0.50, dtype=np.float32)
    rough = rough * (1.0 - belly_mask) + 0.52 * belly_mask
    rough = rough * (1.0 - brown_mask) + 0.58 * brown_mask
    rough = np.where(eye_box & (er_dist < 1.0), 0.06, rough)
    rough = np.where(mouth_box, 0.26, rough)
    rough = np.where(tail_box, 0.52 + 0.06 * tb[..., 0], rough)

    # Clean 512x256 Normal Map (subtle lip & eye-socket contour ONLY, flat 128,128,255 everywhere else!)
    nh, nw = 256, 512
    nyy, nxx = np.mgrid[0:nh, 0:nw].astype(np.float32)
    # Eye socket bevel in 512x256 space
    edx = (nxx - 1718.0 * 0.25) / (111.0 * 0.25)
    edy = (nyy - 198.0 * 0.25) / (111.0 * 0.25)
    ed = np.sqrt(edx * edx + edy * edy)
    hfield = np.exp(-((ed - 0.98) / 0.08) ** 2) * 0.35
    # Mouth subtle rim bevel
    nmv = np.clip((nyy - 136.0) / 60.0, 0.0, 1.0)
    nmu = np.clip((nxx - 389.0) / 112.0, 0.0, 1.0)
    in_m = (nxx >= 389) & (nxx <= 501) & (nyy >= 136) & (nyy <= 196)
    hfield = np.where(in_m, -0.25 * np.sin(np.pi * nmv) * np.sin(np.pi * nmu), hfield)

    gx = np.gradient(hfield, axis=1) * 1.4
    gy = np.gradient(hfield, axis=0) * 1.4
    nz = np.ones_like(gx)
    nl = np.sqrt(gx * gx + gy * gy + nz * nz)
    nrgb = np.stack([(-gx / nl) * 0.5 + 0.5, (gy / nl) * 0.5 + 0.5, (nz / nl) * 0.5 + 0.5], axis=-1)

    # Save compact runtime maps (1024x512 Albedo + 512x256 Roughness + 512x256 clean Normal)
    Image.fromarray((np.clip(albedo, 0.0, 1.0) * 255).astype(np.uint8)).resize((1024, 512), Image.LANCZOS).save(
        BLENDER_DIR / "MilkFrog_Albedo_v4.png", optimize=True
    )
    Image.fromarray((np.clip(rough, 0.0, 1.0) * 255).astype(np.uint8)).resize((512, 256), Image.LANCZOS).save(
        BLENDER_DIR / "MilkFrog_Roughness_v4.png", optimize=True
    )
    Image.fromarray((np.clip(nrgb, 0.0, 1.0) * 255).astype(np.uint8)).save(
        BLENDER_DIR / "MilkFrog_Normal_v4.png", optimize=True
    )
    print("OK V4 compact textures generated: 1K Albedo + 512 Roughness + 512 clean Normal!")


if __name__ == "__main__":
    main()
