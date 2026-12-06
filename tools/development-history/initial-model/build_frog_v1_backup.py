"""
奶蛙（Milk Frog）角色建模脚本 —— Blender 5.3 无头运行
用法:
    blender --background --python build_frog.py -- <out.glb> <render_dir>

建模全部由代码生成：
  · 身体 = 旋转体（车削）+ 前后偏移，做成梨形蛋身
  · 肚皮 = 贴合身体表面的独立椭圆补片（边界平滑，不是逐面染色）
  · 四肢 = 沿折线生成的管状体 + 球体关节
  · 眼睛 = 眼球 + 虹膜 + 瞳孔 + 高光 分层球
单位：米，总高 1.8，脚底 z=0，朝向 -Y（Blender 正面视图方向）。
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_GLB = argv[0] if len(argv) > 0 else "milkfrog.glb"
RENDER_DIR = argv[1] if len(argv) > 1 else ""
DO_RENDER = len(argv) > 1 and argv[1] != ""

C_BODY = "#F0BE10"
C_BELLY = "#EAD8B6"
C_LIMB = "#5C5630"
C_WHITE = "#F6F6F1"
C_IRIS = "#6F9E4D"
C_IRIS2 = "#43662F"
C_PUPIL = "#0D0D0B"
C_MOUTH = "#22211A"


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), a)


# ---------------------------------------------------------------- 清理

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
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


MAT_BODY = make_mat("Frog_Body", C_BODY, 0.38)
MAT_BELLY = make_mat("Frog_Belly", C_BELLY, 0.55)
MAT_LIMB = make_mat("Frog_Limb", C_LIMB, 0.50)
MAT_WHITE = make_mat("Frog_EyeWhite", C_WHITE, 0.15)
MAT_IRIS = make_mat("Frog_Iris", C_IRIS, 0.20)
MAT_IRIS2 = make_mat("Frog_IrisRim", C_IRIS2, 0.25)
MAT_PUPIL = make_mat("Frog_Pupil", C_PUPIL, 0.10)
MAT_MOUTH = make_mat("Frog_Mouth", C_MOUTH, 0.55)


# ---------------------------------------------------------------- 基础工具

def new_object(name, verts, faces, mats):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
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


# ---------------------------------------------------------------- 身体轮廓

# (z, 半径)  —— 最宽 0.470，最宽处在 z≈0.86；底部在 0.42，留给腿露出来
BODY_PROFILE = [
    (0.420, 0.000),
    (0.435, 0.180),
    (0.470, 0.280),
    (0.520, 0.345),
    (0.580, 0.395),
    (0.660, 0.435),
    (0.750, 0.460),
    (0.850, 0.470),
    (0.950, 0.468),
    (1.050, 0.456),
    (1.150, 0.436),
    (1.250, 0.408),
    (1.340, 0.372),
    (1.430, 0.330),
    (1.510, 0.285),
    (1.580, 0.236),
    (1.640, 0.186),
    (1.690, 0.135),
    (1.730, 0.082),
    (1.762, 0.036),
    (1.775, 0.000),
]

Y_SCALE = 0.97          # 前后略微压扁

PROFILE = catmull_rom(BODY_PROFILE, 6)


def radius_at(z):
    # 线性插值查表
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
    """让肚子往前凸一点，背略平。"""
    if z < 0.55:
        return -0.020
    if z < 1.05:
        t = (z - 0.55) / 0.50
        return -0.020 - 0.055 * math.sin(t * math.pi)
    return -0.020 * (1.0 - (z - 1.05) / 0.72)


def surface_point(theta, z, offset=0.0):
    r = radius_at(z) + offset
    return Vector((r * math.cos(theta), r * math.sin(theta) * Y_SCALE + y_shift(z), z))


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

# ---------------------------------------------------------------- 肚皮补片

belly_verts, belly_faces = [], []
BELLY_THETA = -math.pi / 2.0      # 正前方
BELLY_Z = 0.95
BELLY_DTH = 0.88                  # 半张角
BELLY_DZ = 0.275                  # 半高度
RAD_STEPS = 16
PHI_STEPS = 64

center_idx = len(belly_verts)
belly_verts.append(surface_point(BELLY_THETA, BELLY_Z, 0.013))
for si in range(1, RAD_STEPS + 1):
    s = si / RAD_STEPS
    for pi in range(PHI_STEPS):
        phi = 2.0 * math.pi * pi / PHI_STEPS
        dth = s * BELLY_DTH * math.cos(phi)
        dz = s * BELLY_DZ * math.sin(phi)
        belly_verts.append(surface_point(BELLY_THETA + dth, BELLY_Z + dz, 0.013))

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

# ---------------------------------------------------------------- 眼睛

EYE_X = 0.163
EYE_Z = 1.607
EYE_Y = -0.150
EYE_R = 0.097


def spherical_cap(name, center, radius, axis, half_angle, mat, rings=10, seg=40):
    """以 center 为球心、axis 为极轴的球冠（贴在眼球表面的虹膜/瞳孔）。"""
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

    spherical_cap("Iris_%d" % side, base, EYE_R * 1.010, dirv, math.radians(45.0), MAT_IRIS, rings=10, seg=44)
    spherical_cap("Pupil_%d" % side, base, EYE_R * 1.016, dirv, math.radians(20.0), MAT_PUPIL, rings=8, seg=36)

    hl_axis = (dirv + Vector((side * -0.55, 0.0, 0.85))).normalized()
    spherical_cap("EyeHL_%d" % side, base, EYE_R * 1.022, hl_axis, math.radians(7.0), MAT_WHITE, rings=5, seg=24)

# ---------------------------------------------------------------- 嘴巴（贴着面部曲面）

MOUTH_Z = 1.452
mouth_pts, mouth_r = [], []
for i in range(11):
    x = -0.083 + 0.0166 * i
    t = x / 0.083
    z = MOUTH_Z - 0.020 * (1.0 - t * t)      # 中间略低 = 微笑
    r = radius_at(z)
    y = -math.sqrt(max(r * r - x * x, 1e-6)) * Y_SCALE + y_shift(z) - 0.004
    mouth_pts.append(Vector((x, y, z)))
    mouth_r.append(0.0058 - 0.0012 * abs(t))

mouth = None
mp = [Vector(p) for p in mouth_pts]
mr = mouth_r
seg = 12
mv, mf, mrings = [], [], []
prev_side = None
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

# ---------------------------------------------------------------- 手臂 + 手

for side in (-1, 1):
    sx = side
    pts = [
        (0.430 * sx, 0.010, 1.225),
        (0.508 * sx, -0.015, 1.055),
        (0.540 * sx, -0.045, 0.885),
        (0.548 * sx, -0.062, 0.755),
        (0.548 * sx, -0.070, 0.700),
    ]
    radii = [0.106, 0.092, 0.080, 0.072, 0.068]
    tube_v, tube_f, tube_r = [], [], []
    prev_side2 = None
    pp = [Vector(p) for p in pts]
    for i in range(len(pp)):
        d = (pp[1] - pp[0]) if i == 0 else (pp[-1] - pp[-2]) if i == len(pp) - 1 else (pp[i + 1] - pp[i - 1])
        d.normalize()
        side_v2 = d.cross(Vector((0, 0, 1))) if prev_side2 is None else (prev_side2 - d * prev_side2.dot(d))
        side_v2.normalize()
        prev_side2 = side_v2
        fwd2 = d.cross(side_v2).normalized()
        idx = []
        for k in range(24):
            ang = 2.0 * math.pi * k / 24
            idx.append(len(tube_v))
            tube_v.append(pp[i] + side_v2 * (math.cos(ang) * radii[i]) + fwd2 * (math.sin(ang) * radii[i]))
        tube_r.append(idx)
    for i in range(len(tube_r) - 1):
        a, b = tube_r[i], tube_r[i + 1]
        for k in range(24):
            k2 = (k + 1) % 24
            tube_f.append([a[k], a[k2], b[k2], b[k]])
    new_object("Arm_%d" % side, tube_v, tube_f, [MAT_BODY])

    # 手掌
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0,
                                         location=(0.548 * sx, -0.082, 0.640))
    hand = bpy.context.active_object
    hand.name = "Hand_%d" % side
    hand.scale = (0.094, 0.080, 0.112)
    hand.data.materials.append(MAT_LIMB)
    for poly in hand.data.polygons:
        poly.use_smooth = True

    # 三根手指
    for fi, dx in enumerate((-0.040, 0.0, 0.040)):
        fx = 0.548 * sx + dx
        fp = [
            (fx, -0.100, 0.575),
            (fx + dx * 0.30, -0.112, 0.520),
            (fx + dx * 0.50, -0.116, 0.485),
        ]
        fr = [0.030, 0.027, 0.022]
        fv, ff, frings = [], [], []
        prev_s = None
        for i in range(len(fp)):
            d = (Vector(fp[1]) - Vector(fp[0])) if i == 0 else (Vector(fp[-1]) - Vector(fp[-2])) if i == len(fp) - 1 else (Vector(fp[i + 1]) - Vector(fp[i - 1]))
            d.normalize()
            sv = d.cross(Vector((0, 0, 1))) if prev_s is None else (prev_s - d * prev_s.dot(d))
            sv.normalize()
            prev_s = sv
            fw = d.cross(sv).normalized()
            idx = []
            for k in range(12):
                ang = 2.0 * math.pi * k / 12
                idx.append(len(fv))
                fv.append(Vector(fp[i]) + sv * (math.cos(ang) * fr[i]) + fw * (math.sin(ang) * fr[i]))
            frings.append(idx)
        for i in range(len(frings) - 1):
            a, b = frings[i], frings[i + 1]
            for k in range(12):
                k2 = (k + 1) % 12
                ff.append([a[k], a[k2], b[k2], b[k]])
        new_object("Finger_%d_%d" % (side, fi), fv, ff, [MAT_LIMB])

# ---------------------------------------------------------------- 腿 + 脚

for side in (-1, 1):
    sx = side
    lv, lf, lrings = [], [], []
    lp = [
        Vector((0.180 * sx, 0.000, 0.545)),
        Vector((0.198 * sx, -0.010, 0.400)),
        Vector((0.206 * sx, -0.016, 0.260)),
        Vector((0.210 * sx, -0.020, 0.140)),
    ]
    lr = [0.162, 0.142, 0.122, 0.106]
    prev_s = None
    for i in range(len(lp)):
        d = (lp[1] - lp[0]) if i == 0 else (lp[-1] - lp[-2]) if i == len(lp) - 1 else (lp[i + 1] - lp[i - 1])
        d.normalize()
        sv = d.cross(Vector((0, 0, 1))) if prev_s is None else (prev_s - d * prev_s.dot(d))
        sv.normalize()
        prev_s = sv
        fw = d.cross(sv).normalized()
        idx = []
        for k in range(24):
            ang = 2.0 * math.pi * k / 24
            idx.append(len(lv))
            lv.append(lp[i] + sv * (math.cos(ang) * lr[i]) + fw * (math.sin(ang) * lr[i]))
        lrings.append(idx)
    for i in range(len(lrings) - 1):
        a, b = lrings[i], lrings[i + 1]
        for k in range(24):
            k2 = (k + 1) % 24
            lf.append([a[k], a[k2], b[k2], b[k]])
    new_object("Leg_%d" % side, lv, lf, [MAT_BODY])

    # 脚掌
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0,
                                         location=(0.214 * sx, -0.105, 0.050))
    foot = bpy.context.active_object
    foot.name = "Foot_%d" % side
    foot.scale = (0.130, 0.210, 0.050)
    foot.data.materials.append(MAT_LIMB)
    for poly in foot.data.polygons:
        poly.use_smooth = True

    for ti, dx in enumerate((-0.062, 0.0, 0.062)):
        tx = 0.215 * sx + dx
        tp = [
            Vector((tx, -0.205, 0.050)),
            Vector((tx + dx * 0.35, -0.252, 0.046)),
            Vector((tx + dx * 0.60, -0.285, 0.043)),
        ]
        tr = [0.044, 0.038, 0.030]
        tv, tf, trings = [], [], []
        prev_s2 = None
        for i in range(len(tp)):
            d = (tp[1] - tp[0]) if i == 0 else (tp[-1] - tp[-2]) if i == len(tp) - 1 else (tp[i + 1] - tp[i - 1])
            d.normalize()
            sv = d.cross(Vector((0, 0, 1))) if prev_s2 is None else (prev_s2 - d * prev_s2.dot(d))
            sv.normalize()
            prev_s2 = sv
            fw = d.cross(sv).normalized()
            idx = []
            for k in range(12):
                ang = 2.0 * math.pi * k / 12
                idx.append(len(tv))
                tv.append(tp[i] + sv * (math.cos(ang) * tr[i]) + fw * (math.sin(ang) * tr[i]))
            trings.append(idx)
        for i in range(len(trings) - 1):
            a, b = trings[i], trings[i + 1]
            for k in range(12):
                k2 = (k + 1) % 12
                tf.append([a[k], a[k2], b[k2], b[k]])
        new_object("Toe_%d_%d" % (side, ti), tv, tf, [MAT_LIMB])

# ---------------------------------------------------------------- 合并 + 导出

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
print("FROG_STATS verts=%d polys=%d tris=%d" % (len(frog.data.vertices), len(frog.data.polygons), tris))

os.makedirs(os.path.dirname(os.path.abspath(OUT_GLB)), exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
frog.select_set(True)
bpy.context.view_layer.objects.active = frog
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(OUT_GLB),
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_yup=True,
)
print("EXPORTED", os.path.abspath(OUT_GLB), os.path.getsize(OUT_GLB), "bytes")

# 同时存一份 .blend，方便在 Blender 里打开继续改
blend_path = os.path.splitext(os.path.abspath(OUT_GLB))[0] + ".blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("SAVED_BLEND", blend_path)

# ---------------------------------------------------------------- 四视图

if DO_RENDER:
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 620
    scene.render.resolution_y = 800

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

    add_area((-2.6, -3.4, 3.6), (math.radians(52), 0, math.radians(-36)), 900)
    add_area((3.4, -2.4, 2.2), (math.radians(66), 0, math.radians(52)), 320)
    add_area((0.0, 3.6, 3.0), (math.radians(126), 0, 0), 380)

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
    for name, loc in views.items():
        cam.location = loc
        cam.rotation_euler = (target - loc).normalized().to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDER_DIR, "frog_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)