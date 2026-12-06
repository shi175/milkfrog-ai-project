"""
奶蛙（Milk Frog）角色建模 + 绑骨 + 动画脚本 —— Blender 5.3 无头运行
用法:
    blender --background --python build_frog.py -- <out.glb> <render_dir> [poses]

v2 相对 v1 的改动（对应"优化颜色 + 骨骼"）：
  · 配色改成参考图的高饱和黄 + 奶白肚皮 + 四肢末端深棕渐变（新增 Frog_LimbMid 材质做过渡带）
  · 四肢根部往身体里多插进去一点、脚掌抬高，消灭"悬空"的接缝
  · 新增 15 根骨骼的骨架 MilkFrogRig + 逐部件权重（无自动权重，避免碎块热扩散失败）
  · 6 段动画：Idle / Walk / Run / Jump / Land / Wave —— 正好对上 godot-demo 里 Player.gd 的调用
  · 渲染改用 Standard 视图变换，颜色不被 AgX 压灰

建模仍然全部由代码生成：
  · 身体 = 旋转体（车削）+ 前后偏移，做成梨形蛋身
  · 肚皮 = 贴合身体表面的独立椭圆补片
  · 四肢 = 沿折线生成的管状体
  · 眼睛 = 眼球 + 虹膜 + 瞳孔 + 高光 分层球
单位：米，总高 1.8，脚底 z=0，朝向 -Y。
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_GLB = argv[0] if len(argv) > 0 else "milkfrog.glb"
RENDER_DIR = argv[1] if len(argv) > 1 else ""
DO_RENDER = len(argv) > 1 and argv[1] != ""
DO_POSES = len(argv) > 2 and argv[2] == "poses"

# ---------------------------------------------------------------- 配色
# 参考图（桌面\奶蛙图片 四视图）：身体是偏橙的高饱和黄，肚皮奶白偏暖，
# 四肢从手腕/脚踝开始压深成棕灰，指头再更深一档。
C_BODY = "#F5C21B"      # 主体黄（原来是 #F0BE10，但被 AgX 压成了奶黄）
C_BELLY = "#F7E7C8"     # 肚皮奶白
C_LIMB_MID = "#9A7530"  # 手腕/脚踝过渡带
C_LIMB = "#4A3A22"      # 手掌脚掌深棕
C_WHITE = "#FCF9F0"     # 眼白
C_IRIS = "#7FB04A"      # 虹膜绿
C_IRIS2 = "#46662E"     # 虹膜外圈
C_PUPIL = "#14120E"     # 瞳孔
C_MOUTH = "#2A2418"     # 嘴角线


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), a)


# ---------------------------------------------------------------- 清理

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
              bpy.data.cameras, bpy.data.armatures, bpy.data.actions):
    for item in list(block):
        block.remove(item)


def make_mat(name, hexcolor, rough=0.42, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = hex_rgba(hexcolor)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


MAT_BODY = make_mat("Frog_Body", C_BODY, 0.40)
MAT_BELLY = make_mat("Frog_Belly", C_BELLY, 0.55)
MAT_LIMB_MID = make_mat("Frog_LimbMid", C_LIMB_MID, 0.52)
MAT_LIMB = make_mat("Frog_Limb", C_LIMB, 0.50)
MAT_WHITE = make_mat("Frog_EyeWhite", C_WHITE, 0.15)
MAT_IRIS = make_mat("Frog_Iris", C_IRIS, 0.20)
MAT_IRIS2 = make_mat("Frog_IrisRim", C_IRIS2, 0.25)
MAT_PUPIL = make_mat("Frog_Pupil", C_PUPIL, 0.10)
MAT_MOUTH = make_mat("Frog_Mouth", C_MOUTH, 0.55)


# ---------------------------------------------------------------- 基础工具

def smoothstep(a, b, x):
    if abs(b - a) < 1e-9:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def new_object(name, verts, faces, mats, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def catmull_rom(points, samples_per_seg=8):
    pts = [Vector(p) for p in points]
    ext = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            v = 0.5 * ((2 * p1) + (-p0 + p2) * t +
                       (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(v)
    out.append(pts[-1])
    return out


def assign_weights(obj, weight_fn, tvals=None):
    """按 weight_fn(co, t) 返回的 {骨骼名: 权重} 写顶点组。"""
    cache = {}
    for i, v in enumerate(obj.data.vertices):
        t = tvals[i] if tvals is not None else 0.0
        w = {k: val for k, val in weight_fn(v.co, t).items() if val > 1e-4}
        if not w:
            w = {"hips": 1.0}
        total = sum(w.values())
        for name, val in w.items():
            vg = cache.get(name)
            if vg is None:
                vg = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                cache[name] = vg
            vg.add([i], val / total, "REPLACE")


def tube_geo(pts, radii, seg):
    """沿折线生成管体，返回 (verts, faces, tvals)。tvals = 每个顶点在管上的归一化位置。"""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    verts, faces, rings, tvals = [], [], [], []
    prev_side = None
    for i in range(n):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == n - 1:
            d = pts[-1] - pts[-2]
        else:
            d = pts[i + 1] - pts[i - 1]
        d.normalize()
        if prev_side is None:
            side_v = d.cross(Vector((0, 0, 1)))
            if side_v.length < 1e-6:
                side_v = d.cross(Vector((1, 0, 0)))
        else:
            side_v = prev_side - d * prev_side.dot(d)
        side_v.normalize()
        prev_side = side_v
        fwd = d.cross(side_v).normalized()
        idx = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / seg
            idx.append(len(verts))
            verts.append(pts[i] + side_v * (math.cos(ang) * radii[i]) + fwd * (math.sin(ang) * radii[i]))
            tvals.append(i / (n - 1.0))
        rings.append(idx)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append([a[k], a[k2], b[k2], b[k]])
    return verts, faces, tvals


# ---------------------------------------------------------------- 身体轮廓

# (z, 半径) —— 最宽 0.470，最宽处在 z≈0.86；底部在 0.42，留给腿露出来
BODY_PROFILE = [
    (0.420, 0.000), (0.435, 0.180), (0.470, 0.280), (0.520, 0.345),
    (0.580, 0.395), (0.660, 0.435), (0.750, 0.460), (0.850, 0.470),
    (0.950, 0.468), (1.050, 0.456), (1.150, 0.436), (1.250, 0.408),
    (1.340, 0.372), (1.430, 0.330), (1.510, 0.285), (1.580, 0.236),
    (1.640, 0.186), (1.690, 0.135), (1.730, 0.082), (1.762, 0.036),
    (1.775, 0.000),
]

Y_SCALE = 0.97
PROFILE = catmull_rom(BODY_PROFILE, 6)


def radius_at(z):
    if z <= PROFILE[0].x:
        return PROFILE[0].y
    if z >= PROFILE[-1].x:
        return PROFILE[-1].y
    lo, hi = 0, len(PROFILE) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if PROFILE[mid].x <= z:
            lo = mid
        else:
            hi = mid
    a, b = PROFILE[lo], PROFILE[hi]
    t = (z - a.x) / max(b.x - a.x, 1e-9)
    return a.y + (b.y - a.y) * t


def y_shift(z):
    if z < 0.55:
        return -0.020
    if z < 1.05:
        t = (z - 0.55) / 0.50
        return -0.020 - 0.055 * math.sin(t * math.pi)
    return -0.020 * (1.0 - (z - 1.05) / 0.72)


def surface_point(theta, z, offset=0.0):
    r = radius_at(z) + offset
    return Vector((r * math.cos(theta), r * math.sin(theta) * Y_SCALE + y_shift(z), z))


# ---------------------------------------------------------------- 权重函数
# 躯干按高度在 hips / spine / head 之间平滑过渡
def w_body(co, t=0.0):
    z = co.z
    wh = smoothstep(1.30, 1.54, z)
    ws = smoothstep(0.92, 1.20, z) * (1.0 - wh)
    wp = max(0.0, 1.0 - wh - ws)
    return {"hips": wp, "spine": ws, "head": wh}


def w_head(co, t=0.0):
    return {"head": 1.0}


def w_arm(side):
    s = "L" if side > 0 else "R"

    def fn(co, t):
        root = 0.55 * (1.0 - smoothstep(0.0, 0.28, t))   # 肩窝留在躯干上
        upper = (1.0 - smoothstep(0.30, 0.70, t)) * (1.0 - root)
        fore = max(0.0, 1.0 - root - upper)
        return {"spine": root, "arm_" + s: upper, "forearm_" + s: fore}
    return fn


def w_hand(side):
    s = "L" if side > 0 else "R"
    return lambda co, t=0.0: {"hand_" + s: 1.0}


def w_leg(side):
    s = "L" if side > 0 else "R"

    def fn(co, t):
        root = 0.50 * (1.0 - smoothstep(0.0, 0.30, t))
        thigh = (1.0 - smoothstep(0.35, 0.75, t)) * (1.0 - root)
        shin = max(0.0, 1.0 - root - thigh)
        return {"hips": root, "thigh_" + s: thigh, "shin_" + s: shin}
    return fn


def w_foot(side):
    s = "L" if side > 0 else "R"
    return lambda co, t=0.0: {"foot_" + s: 1.0}


# ---------------------------------------------------------------- 身体网格

SEG = 96
body_rings = [p for p in PROFILE if p.x > 0.4201]
verts, faces, rings = [], [], []
for p in body_rings:
    z = p.x
    idx = []
    for k in range(SEG):
        theta = 2.0 * math.pi * k / SEG
        idx.append(len(verts))
        verts.append(surface_point(theta, z))
    rings.append(idx)

for i in range(len(rings) - 1):
    a, b = rings[i], rings[i + 1]
    for k in range(SEG):
        k2 = (k + 1) % SEG
        faces.append([a[k], a[k2], b[k2], b[k]])

bottom = len(verts)
verts.append(Vector((0, y_shift(0.42), 0.42)))
for k in range(SEG):
    faces.append([rings[0][(k + 1) % SEG], rings[0][k], bottom])

top = len(verts)
verts.append(Vector((0, y_shift(1.775), 1.775)))
for k in range(SEG):
    faces.append([rings[-1][k], rings[-1][(k + 1) % SEG], top])

body = new_object("Body", verts, faces, [MAT_BODY, MAT_BELLY])
assign_weights(body, w_body)

# ---------------------------------------------------------------- 肚皮补片

belly_verts, belly_faces = [], []
BELLY_THETA = -math.pi / 2.0
BELLY_Z = 0.95
BELLY_DTH = 0.88
BELLY_DZ = 0.275
RAD_STEPS = 16
PHI_STEPS = 64
BELLY_LIFT = 0.008      # 原来是 0.013，贴太厚在侧面看像贴了块板

center_idx = len(belly_verts)
belly_verts.append(surface_point(BELLY_THETA, BELLY_Z, BELLY_LIFT))
for si in range(1, RAD_STEPS + 1):
    s = si / RAD_STEPS
    for pi in range(PHI_STEPS):
        phi = 2.0 * math.pi * pi / PHI_STEPS
        dth = s * BELLY_DTH * math.cos(phi)
        dz = s * BELLY_DZ * math.sin(phi)
        belly_verts.append(surface_point(BELLY_THETA + dth, BELLY_Z + dz, BELLY_LIFT))

for pi in range(PHI_STEPS):
    p2 = (pi + 1) % PHI_STEPS
    belly_faces.append([center_idx, 1 + pi, 1 + p2])

for si in range(RAD_STEPS - 1):
    base0 = 1 + si * PHI_STEPS
    base1 = 1 + (si + 1) * PHI_STEPS
    for pi in range(PHI_STEPS):
        p2 = (pi + 1) % PHI_STEPS
        belly_faces.append([base0 + pi, base1 + pi, base1 + p2, base0 + p2])

belly = new_object("Belly", belly_verts, belly_faces, [MAT_BELLY])
assign_weights(belly, w_body)

# ---------------------------------------------------------------- 眼睛

EYE_X = 0.163
EYE_Z = 1.607
EYE_Y = -0.150
EYE_R = 0.097


def spherical_cap(name, center, radius, axis, half_angle, mat, rings=10, seg=40):
    axis = Vector(axis).normalized()
    helper = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(helper).normalized()
    v = axis.cross(u).normalized()

    verts = [Vector(center) + axis * radius]
    faces = []
    ring_start = []
    for i in range(1, rings + 1):
        ang = half_angle * i / rings
        ca, sa = math.cos(ang), math.sin(ang)
        ring_start.append(len(verts))
        for k in range(seg):
            phi = 2.0 * math.pi * k / seg
            d = axis * ca + (u * math.cos(phi) + v * math.sin(phi)) * sa
            verts.append(Vector(center) + d * radius)

    for k in range(seg):
        k2 = (k + 1) % seg
        faces.append([0, ring_start[0] + k, ring_start[0] + k2])

    for i in range(rings - 1):
        a = ring_start[i]
        b = ring_start[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append([a + k, b + k, b + k2, a + k2])

    return new_object(name, verts, faces, [mat])


for side in (-1, 1):
    base = Vector((EYE_X * side, EYE_Y, EYE_Z))
    dirv = Vector((side * 0.26, -1.0, 0.10)).normalized()

    bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=28, radius=1.0, location=base)
    eye_white = bpy.context.active_object
    eye_white.name = "EyeWhite_%d" % side
    eye_white.scale = (EYE_R, EYE_R, EYE_R)
    eye_white.data.materials.append(MAT_WHITE)
    for poly in eye_white.data.polygons:
        poly.use_smooth = True
    assign_weights(eye_white, w_head)

    iris = spherical_cap("Iris_%d" % side, base, EYE_R * 1.010, dirv, math.radians(45.0), MAT_IRIS, rings=10, seg=44)
    pupil = spherical_cap("Pupil_%d" % side, base, EYE_R * 1.016, dirv, math.radians(20.0), MAT_PUPIL, rings=8, seg=36)
    hl = spherical_cap("EyeHL_%d" % side, base, EYE_R * 1.022,
                       (dirv + Vector((side * -0.55, 0.0, 0.85))).normalized(),
                       math.radians(7.0), MAT_WHITE, rings=5, seg=24)
    for eye_part in (iris, pupil, hl):
        assign_weights(eye_part, w_head)

# ---------------------------------------------------------------- 嘴巴

MOUTH_Z = 1.452
mouth_pts, mouth_r = [], []
for i in range(11):
    x = -0.083 + 0.0166 * i
    t = x / 0.083
    z = MOUTH_Z - 0.020 * (1.0 - t * t)
    r = radius_at(z)
    y = -math.sqrt(max(r * r - x * x, 1e-6)) * Y_SCALE + y_shift(z) - 0.004
    mouth_pts.append(Vector((x, y, z)))
    mouth_r.append(0.0058 - 0.0012 * abs(t))

mv, mf, mrings = [], [], []
seg = 12
prev_side = None
mp = mouth_pts
mr = mouth_r
for i in range(len(mp)):
    if i == 0:
        d = mp[1] - mp[0]
    elif i == len(mp) - 1:
        d = mp[-1] - mp[-2]
    else:
        d = mp[i + 1] - mp[i - 1]
    d.normalize()
    if prev_side is None:
        side_v = d.cross(Vector((0, 0, 1)))
    else:
        side_v = prev_side - d * prev_side.dot(d)
    side_v.normalize()
    prev_side = side_v
    fwd = d.cross(side_v).normalized()
    idx = []
    for k in range(seg):
        ang = 2.0 * math.pi * k / seg
        idx.append(len(mv))
        mv.append(mp[i] + side_v * (math.cos(ang) * mr[i]) + fwd * (math.sin(ang) * mr[i]))
    mrings.append(idx)
for i in range(len(mrings) - 1):
    a, b = mrings[i], mrings[i + 1]
    for k in range(seg):
        k2 = (k + 1) % seg
        mf.append([a[k], a[k2], b[k2], b[k]])
c0 = len(mv)
mv.append(mp[0])
for k in range(seg):
    mf.append([mrings[0][(k + 1) % seg], mrings[0][k], c0])
c1 = len(mv)
mv.append(mp[-1])
for k in range(seg):
    mf.append([mrings[-1][k], mrings[-1][(k + 1) % seg], c1])
mouth = new_object("Mouth", mv, mf, [MAT_MOUTH])
assign_weights(mouth, w_head)

# ---------------------------------------------------------------- 手臂 + 手
# 起点往躯干里插深一点（x 0.430 -> 0.395），根部权重大部分留给 spine，抬胳膊不会漏缝

ARM_BAND_T = 0.62        # 这个位置以后换成深一档的过渡色

for side in (-1, 1):
    sx = side
    pts = [
        (0.330 * sx, 0.010, 1.300),   # 起点埋进躯干，管口不外露（原来起点在体外，正面看像贴了片鳍）
        (0.430 * sx, 0.000, 1.150),
        (0.510 * sx, -0.030, 0.950),
        (0.545 * sx, -0.058, 0.780),
        (0.548 * sx, -0.070, 0.700),
    ]
    radii = [0.055, 0.095, 0.086, 0.072, 0.068]
    av, af, at = tube_geo(pts, radii, 24)
    arm = new_object("Arm_%d" % side, av, af, [MAT_BODY, MAT_LIMB_MID])
    nseg = len(pts) - 1
    for poly in arm.data.polygons:
        i = poly.index // 24
        if nseg > 0 and (i / float(nseg)) >= ARM_BAND_T - 1e-6:
            poly.material_index = 1
    assign_weights(arm, w_arm(side), at)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0,
                                         location=(0.548 * sx, -0.082, 0.640))
    hand = bpy.context.active_object
    hand.name = "Hand_%d" % side
    hand.scale = (0.094, 0.080, 0.112)
    hand.data.materials.append(MAT_LIMB)
    for poly in hand.data.polygons:
        poly.use_smooth = True
    assign_weights(hand, w_hand(side))

    for fi, dx in enumerate((-0.040, 0.0, 0.040)):
        fx = 0.548 * sx + dx
        fp = [
            (fx, -0.100, 0.575),
            (fx + dx * 0.30, -0.112, 0.520),
            (fx + dx * 0.50, -0.116, 0.485),
        ]
        fr = [0.030, 0.027, 0.022]
        fv, ff, _ = tube_geo(fp, fr, 12)
        finger = new_object("Finger_%d_%d" % (side, fi), fv, ff, [MAT_LIMB])
        assign_weights(finger, w_hand(side))

# ---------------------------------------------------------------- 腿 + 脚

LEG_BAND_T = 0.66

for side in (-1, 1):
    sx = side
    lp = [
        Vector((0.180 * sx, 0.000, 0.560)),
        Vector((0.198 * sx, -0.010, 0.400)),
        Vector((0.206 * sx, -0.016, 0.260)),
        Vector((0.210 * sx, -0.020, 0.130)),
    ]
    lr = [0.162, 0.142, 0.122, 0.108]
    lv, lf, lt = tube_geo(lp, lr, 24)
    leg = new_object("Leg_%d" % side, lv, lf, [MAT_BODY, MAT_LIMB_MID])
    nseg = len(lp) - 1
    for poly in leg.data.polygons:
        i = poly.index // 24
        if nseg > 0 and (i / float(nseg)) >= LEG_BAND_T - 1e-6:
            poly.material_index = 1
    assign_weights(leg, w_leg(side), lt)

    # 脚掌抬高 25mm，跟小腿末端接上（原来悬空）
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0,
                                         location=(0.214 * sx, -0.105, 0.072))
    foot = bpy.context.active_object
    foot.name = "Foot_%d" % side
    foot.scale = (0.130, 0.210, 0.062)
    foot.data.materials.append(MAT_LIMB)
    for poly in foot.data.polygons:
        poly.use_smooth = True
    assign_weights(foot, w_foot(side))

    for ti, dx in enumerate((-0.062, 0.0, 0.062)):
        tx = 0.215 * sx + dx
        tp = [
            Vector((tx, -0.205, 0.066)),
            Vector((tx + dx * 0.35, -0.252, 0.060)),
            Vector((tx + dx * 0.60, -0.285, 0.055)),
        ]
        tr = [0.044, 0.038, 0.030]
        tv, tf, _ = tube_geo(tp, tr, 12)
        toe = new_object("Toe_%d_%d" % (side, ti), tv, tf, [MAT_LIMB])
        assign_weights(toe, w_foot(side))

# ---------------------------------------------------------------- 合并

bpy.ops.object.select_all(action="DESELECT")
parts = [o for o in bpy.data.objects if o.type == "MESH"]
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()

frog = bpy.context.active_object
frog.name = "MilkFrog"
frog.data.name = "MilkFrogMesh"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
frog.location = (0, 0, 0)

tris = sum(len(p.vertices) - 2 for p in frog.data.polygons)
print("FROG_STATS verts=%d polys=%d tris=%d groups=%d"
      % (len(frog.data.vertices), len(frog.data.polygons), tris, len(frog.vertex_groups)))

# ---------------------------------------------------------------- 骨架

# name, head, tail, parent, connected
BONES = [
    ("root", (0, 0, 0.00), (0, 0, 0.35), None, False),
    ("hips", (0, 0, 0.62), (0, 0, 0.98), "root", False),
    ("spine", (0, 0, 0.98), (0, 0, 1.30), "hips", True),
    ("head", (0, 0, 1.30), (0, 0, 1.80), "spine", True),
]
for s, sx in (("L", 1.0), ("R", -1.0)):
    BONES += [
        ("arm_" + s, (0.400 * sx, 0.005, 1.220), (0.505 * sx, -0.030, 0.960), "spine", False),
        ("forearm_" + s, (0.505 * sx, -0.030, 0.960), (0.548 * sx, -0.070, 0.720), "arm_" + s, True),
        ("hand_" + s, (0.548 * sx, -0.070, 0.720), (0.548 * sx, -0.110, 0.520), "forearm_" + s, True),
        ("thigh_" + s, (0.180 * sx, 0.000, 0.560), (0.200 * sx, -0.012, 0.320), "hips", False),
        ("shin_" + s, (0.200 * sx, -0.012, 0.320), (0.210 * sx, -0.020, 0.130), "thigh_" + s, True),
        ("foot_" + s, (0.210 * sx, -0.020, 0.130), (0.215 * sx, -0.250, 0.055), "shin_" + s, True),
    ]

arm_data = bpy.data.armatures.new("MilkFrogArmature")
rig = bpy.data.objects.new("MilkFrogRig", arm_data)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, head, tail, parent, connect in BONES:
    eb = arm_data.edit_bones.new(name)
    eb.head = Vector(head)
    eb.tail = Vector(tail)
    if parent:
        eb.parent = arm_data.edit_bones[parent]
        eb.use_connect = connect
bpy.ops.object.mode_set(mode="OBJECT")

frog.parent = rig
mod = frog.modifiers.new("Armature", "ARMATURE")
mod.object = rig
mod.use_vertex_groups = True
mod.use_bone_envelopes = False

print("RIG_STATS bones=%d" % len(rig.pose.bones))

# ---------------------------------------------------------------- 动画工具


def pose_reset():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def bone_axis(pb, world_axis):
    """把世界坐标轴换算到骨骼 rest 局部坐标，保证旋转方向可预期。"""
    m = pb.bone.matrix_local.to_3x3()
    return (m.inverted() @ Vector(world_axis)).normalized()


def key_rot(pb, frame, world_axis, deg):
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = Quaternion(bone_axis(pb, world_axis), math.radians(deg))
    pb.keyframe_insert("rotation_quaternion", frame=frame)


def key_loc_z(pb, frame, dz):
    m = pb.bone.matrix_local.to_3x3()
    pb.location = m.inverted() @ Vector((0, 0, dz))
    pb.keyframe_insert("location", frame=frame)


def key_scale(pb, frame, sx, sy, sz):
    pb.scale = (sx, sy, sz)
    pb.keyframe_insert("scale", frame=frame)


def new_action(name):
    if rig.animation_data is None:
        rig.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    # Blender 4.4+ 的 action slot：不显式建也能自动生成，这里显式兜一层
    try:
        if getattr(act, "slots", None) is not None and len(act.slots) == 0:
            slot = act.slots.new(id_type="OBJECT", name=rig.name)
            rig.animation_data.action_slot = slot
    except Exception as exc:
        print("SLOT_WARN", exc)
    return act


B = rig.pose.bones
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# ---- Idle：呼吸起伏 + 轻微点头（60 帧 / 2.5 秒）
pose_reset()
new_action("Idle")
for f, dz, lean, nod in ((1, 0.0, 0.0, 0.0), (16, 0.014, 1.6, -1.2),
                         (31, 0.0, 0.0, 0.6), (46, 0.012, 1.2, -0.8), (61, 0.0, 0.0, 0.0)):
    key_loc_z(B["hips"], f, dz)
    key_rot(B["spine"], f, X, lean)
    key_rot(B["head"], f, X, nod)
    for s, sg in (("L", 1), ("R", -1)):
        key_rot(B["arm_" + s], f, X, -2.0 + lean * 0.5)
        key_rot(B["forearm_" + s], f, X, 2.0)

# ---- Walk：24 帧循环
pose_reset()
new_action("Walk")
WALK = [
    (1, 22, -8, -16, 0.0),
    (7, 4, -30, 2, 0.030),
    (13, -20, -4, 16, 0.0),
    (19, 4, -2, -2, 0.030),
    (25, 22, -8, -16, 0.0),
]
for f, thL, shL, armL, dz in WALK:
    # 腿：负角度 = 往前迈（角色朝 -Y）
    key_rot(B["thigh_L"], f, X, -thL)
    key_rot(B["thigh_R"], f, X, thL * 0.9)
    key_rot(B["shin_L"], f, X, -shL)
    key_rot(B["shin_R"], f, X, -shL * 0.6 - 12)
    key_rot(B["foot_L"], f, X, thL * 0.25)
    key_rot(B["foot_R"], f, X, -thL * 0.2)
    key_rot(B["arm_L"], f, X, armL)
    key_rot(B["arm_R"], f, X, -armL)
    key_rot(B["forearm_L"], f, X, -8)
    key_rot(B["forearm_R"], f, X, -8)
    key_rot(B["spine"], f, X, 3.0)
    key_rot(B["head"], f, X, -1.5)
    key_loc_z(B["hips"], f, dz)

# ---- Run：18 帧，摆幅更大、身体前倾
pose_reset()
new_action("Run")
RUN = [
    (1, 38, -18, -34, 0.0),
    (5, 6, -52, 6, 0.055),
    (10, -34, -8, 30, 0.0),
    (14, 6, -50, -6, 0.055),
    (19, 38, -18, -34, 0.0),
]
for f, thL, shL, armL, dz in RUN:
    key_rot(B["thigh_L"], f, X, -thL)
    key_rot(B["thigh_R"], f, X, thL * 0.9)
    key_rot(B["shin_L"], f, X, -shL)
    key_rot(B["shin_R"], f, X, -shL * 0.55 - 22)
    key_rot(B["foot_L"], f, X, thL * 0.3)
    key_rot(B["foot_R"], f, X, -thL * 0.22)
    key_rot(B["arm_L"], f, X, armL)
    key_rot(B["arm_R"], f, X, -armL)
    key_rot(B["forearm_L"], f, X, -26)
    key_rot(B["forearm_R"], f, X, -26)
    key_rot(B["spine"], f, X, 11.0)
    key_rot(B["head"], f, X, -6.0)
    key_loc_z(B["hips"], f, dz)

# ---- Jump：蹲 -> 起 -> 收腿 -> 伸腿
pose_reset()
new_action("Jump")
for f, dz, th, sh, arm, spine in (
        (1, 0.0, 6, -6, 0, 2),
        (5, -0.075, 26, -40, 30, 10),
        (10, 0.060, -12, -6, -70, -4),
        (16, 0.030, 34, -55, -50, 6),
        (25, 0.0, 8, -10, -10, 2)):
    key_loc_z(B["hips"], f, dz)
    for s in ("L", "R"):
        key_rot(B["thigh_" + s], f, X, -th)
        key_rot(B["shin_" + s], f, X, -sh)
        key_rot(B["foot_" + s], f, X, th * 0.3)
        key_rot(B["arm_" + s], f, X, arm)
        key_rot(B["forearm_" + s], f, X, -12)
    key_rot(B["spine"], f, X, spine)
    key_rot(B["head"], f, X, -spine * 0.5)

# ---- Land：落地压扁再回弹
pose_reset()
new_action("Land")
for f, dz, th, sh, spine, sy in (
        (1, -0.105, 30, -46, 14, 0.86),
        (6, -0.030, 16, -24, 7, 0.95),
        (11, 0.012, 4, -8, 1, 1.02),
        (17, 0.0, 2, -4, 0, 1.0)):
    key_loc_z(B["hips"], f, dz)
    key_rot(B["spine"], f, X, spine)
    key_rot(B["head"], f, X, -spine * 0.6)
    for s in ("L", "R"):
        key_rot(B["thigh_" + s], f, X, -th)
        key_rot(B["shin_" + s], f, X, -sh)
        key_rot(B["foot_" + s], f, X, th * 0.3)
        key_rot(B["arm_" + s], f, X, 14)
    key_scale(B["hips"], f, 1.0 / sy ** 0.5, sy, 1.0 / sy ** 0.5)

# ---- Wave：右手抬起挥三下
pose_reset()
new_action("Wave")
for f, raise_deg, flap, head_tilt in (
        (1, 0, 0, 0), (10, 100, 0, -6), (18, 100, 26, -6),
        (26, 100, -12, -6), (34, 100, 26, -6), (42, 100, 0, -6), (49, 0, 0, 0)):
    # 实测：右臂绕世界 +Y 转才会向外抬起（见 debug_axes.py 的测量）
    key_rot(B["arm_R"], f, Y, raise_deg)
    key_rot(B["forearm_R"], f, X, flap)
    key_rot(B["head"], f, Y, head_tilt)
    key_rot(B["arm_L"], f, X, 4)
    key_loc_z(B["hips"], f, 0.0)

pose_reset()
rig.animation_data.action = bpy.data.actions["Idle"]
try:
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
except Exception:
    pass

print("ACTIONS", [a.name for a in bpy.data.actions])

# ---------------------------------------------------------------- 导出

os.makedirs(os.path.dirname(os.path.abspath(OUT_GLB)), exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
frog.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(OUT_GLB),
    export_format="GLB",
    use_selection=True,
    export_apply=True,          # 注意：glTF 导出器不会把 armature 修改器烘掉
    export_yup=True,
    export_animations=True,
    export_animation_mode="ACTIONS",
    export_skins=True,
    export_def_bones=False,
    export_anim_single_armature=True,
    export_optimize_animation_size=False,
)
print("EXPORTED", os.path.abspath(OUT_GLB), os.path.getsize(OUT_GLB), "bytes")

blend_path = os.path.splitext(os.path.abspath(OUT_GLB))[0] + ".blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("SAVED_BLEND", blend_path)

# ---------------------------------------------------------------- 渲染

if DO_RENDER:
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 620
    scene.render.resolution_y = 800
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = "Standard"   # 不再被 AgX 压灰
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.95             # 实测这档曝光的黄色最接近参考图 #F0CC3C
    except Exception as exc:
        print("VIEW_WARN", exc)

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.86, 0.86, 0.86, 1.0)
    bg.inputs[1].default_value = 1.0

    def add_area(loc, rot, energy, size=3.0):
        lamp = bpy.data.lights.new("L", type="AREA")
        lamp.energy = energy
        lamp.size = size
        ob = bpy.data.objects.new("L", lamp)
        ob.location = loc
        ob.rotation_euler = rot
        scene.collection.objects.link(ob)

    add_area((-2.6, -3.4, 3.6), (math.radians(52), 0, math.radians(-36)), 280)
    add_area((3.4, -2.4, 2.2), (math.radians(66), 0, math.radians(52)), 100)
    add_area((0.0, 3.6, 3.0), (math.radians(126), 0, 0), 120)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 62
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    target = Vector((0, 0, 0.92))
    views = {
        "front": Vector((0.0, -4.5, 1.05)),
        "left": Vector((-4.5, 0.0, 1.05)),
        "back": Vector((0.0, 4.5, 1.05)),
        "three_quarter": Vector((-3.0, -3.2, 1.55)),
    }
    rig.animation_data.action = bpy.data.actions["Idle"]
    scene.frame_set(1)
    for name, loc in views.items():
        cam.location = loc
        cam.rotation_euler = (target - loc).normalized().to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDER_DIR, "frog_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)

    if DO_POSES:
        # 检查骨骼摆动方向 / 权重有没有撕裂
        loc = Vector((-2.6, -3.4, 1.55))
        cam.location = loc
        cam.rotation_euler = (target - loc).normalized().to_track_quat("-Z", "Y").to_euler()
        checks = [("Walk", 1), ("Walk", 7), ("Walk", 13), ("Walk", 19),
                  ("Jump", 10), ("Land", 1), ("Wave", 18), ("Run", 5)]
        for act_name, f in checks:
            rig.animation_data.action = bpy.data.actions[act_name]
            scene.frame_set(f)
            scene.render.filepath = os.path.join(RENDER_DIR, "pose_%s_%02d.png" % (act_name.lower(), f))
            bpy.ops.render.render(write_still=True)
            print("RENDERED pose", act_name, f)