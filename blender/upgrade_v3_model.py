# -*- coding: utf-8 -*-
"""
upgrade_v3_model.py
V3.0 Complete Upgrade of MilkFrog (milkfrog_pre_v2.blend -> milkfrog.blend + milkfrog.glb):
  1. Geometry & Proportions (Plan 1 §5 + Video Plan 2):
     - Gentle tangential smoothing on base mesh (eliminates triangular decimation striping).
     - Eye sockets lowered 4.0 cm & rotated +22 deg forward (gazing straight ahead, not skyward).
     - Subtle 1.4 cm crown bump on head top matching reference turnaround.
     - Plumper plush-toy arms (1.28x radial) & slightly fuller hands (1.14x) matching video.
     - Added iconic short brown-tipped tail (from video 00:05-00:30) smoothly joined to rump.
     - Catmull-Clark Level-1 Subdivision preserving all shape keys, UVs, and weights.
  2. Rigging Upgrade (24 -> 27 bones):
     - Added Belly (spring/laugh jiggle), Tail_01, Tail_02 bones with smooth blended weights.
     - Enforced vertex_group_limit_total(limit=4) + normalize_all (ZERO >4 bone weights warnings).
  3. Facial Shape Keys (3 -> 8):
     - Basis, Blink, JawOpen (deepened), Smile
     - EyeSquintHappy (^ ^ crescent laugh eyes), EyeSquintSly (00:18 suspicious slit),
       EyeWide (00:10/00:13/00:15 wide-eyed laugh), MouthLaughWide (00:08 huge wide laugh),
       MouthGrinTeeth (00:13 clenched full-teeth pause grin).
  4. Animations (11 actions @ 24 fps, Blender 5.3 Slotted Actions bound on OBJECT & KEY):
     - Preserved idle, walk, run, jump, land, pickup, cheer, wave.
     - Rebuilt TRUE 'dash' (0.625s frog-leap forward lunge — no longer a copy of jump!).
     - Rebuilt 'laugh' (3.42s video-faithful manic laugh: sly squint -> head-back -> belly clutch -> hands-on-head climax).
     - Added 'laugh_flop' (5.83s video ultimate punchline: hands-on-head -> 00:13 clenched-teeth freeze
       -> 00:14 airborne backward tumble -> 00:15-00:16 flat-on-back kicking laugh -> roll-up recovery).
  5. Materials & Export:
     - Clean soft-vinyl 2K Albedo + 512 Roughness (NO noisy normal map!).
     - Cleans redundant 4K / .png.png / _Normal files from godot-demo/models/.
     - Renders Standard-color V3 4-view turnaround + 4-pose action/expression verification sheet.
"""
import math
import os
import shutil
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

BLENDER_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\blender")
GODOT_MODELS_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\godot-demo\models")
BACKUP_DIR = BLENDER_DIR / "backup"
SRC_PRE_V2 = BACKUP_DIR / "milkfrog_pre_v2.blend"
RENDER_DIR = BLENDER_DIR / "render_v3"


def ensure_object_mode():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def collect_uv_region_verts(me):
    uv_layer = me.uv_layers.active.data
    eye_v, mouth_v, body_v = set(), set(), set()
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uv_layer[li].uv
            vi = me.loops[li].vertex_index
            if u >= 0.74 and v > 0.50:
                eye_v.add(vi)
            elif u >= 0.74 and v <= 0.50:
                mouth_v.add(vi)
            else:
                body_v.add(vi)
    return eye_v, mouth_v, body_v


def refine_base_geometry(obj, arm):
    """Apply proportional & smoothness upgrades to base mesh BEFORE subdivision."""
    me = obj.data
    n = len(me.vertices)
    eye_v, mouth_v, body_v = collect_uv_region_verts(me)

    # Read Basis and existing shape key deltas so we preserve them cleanly
    basis_kb = me.shape_keys.key_blocks["Basis"]
    base_co = np.array([basis_kb.data[i].co[:] for i in range(n)], dtype=np.float64)
    sk_deltas = {}
    for kb in me.shape_keys.key_blocks[1:]:
        arr = np.array([kb.data[i].co[:] for i in range(n)], dtype=np.float64)
        sk_deltas[kb.name] = arr - base_co

    co = base_co.copy()

    # --- 1. Gentle tangential Laplacian smoothing on body/limbs (kills decimation striping) ---
    adj = [[] for _ in range(n)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)
    protected = eye_v | mouth_v
    for _ in range(2):
        new_co = co.copy()
        for i in range(n):
            if i in protected or co[i, 2] < 0.025 or not adj[i]:
                continue
            avg = co[adj[i]].mean(axis=0)
            # Keep volume: gentle blend 0.24
            new_co[i] = co[i] * 0.76 + avg * 0.24
        co = new_co

    # --- 2. Reposition & Rotate Eyes Forward (+22 deg around X, lower 4.0 cm) ---
    eye_l_idx = [i for i in eye_v if co[i, 0] > 0.0]
    eye_r_idx = [i for i in eye_v if co[i, 0] <= 0.0]
    rot_fwd = Matrix.Rotation(math.radians(22.0), 3, "X")
    eye_shift = np.array([0.0, -0.020, -0.038], dtype=np.float64)

    for cluster in (eye_l_idx, eye_r_idx):
        if not cluster:
            continue
        center = co[cluster].mean(axis=0)
        # Apply full transform to eye verts, Gaussian falloff to nearby skin socket
        for i in range(n):
            if i in mouth_v:
                continue
            d = np.linalg.norm(co[i] - center)
            if i in cluster:
                w = 1.0
            elif i not in eye_v and d < 0.095:
                w = float(math.exp(-((d / 0.052) ** 2))) * 0.85
            else:
                continue
            rel = Vector(co[i] - center)
            rot_rel = np.array(rot_fwd @ rel, dtype=np.float64)
            target = center + rot_rel + eye_shift
            co[i] = co[i] * (1.0 - w) + target * w
            # Rotate existing Blink delta along with eye
            if i in cluster and "Blink" in sk_deltas:
                sk_deltas["Blink"][i] = np.array(rot_fwd @ Vector(sk_deltas["Blink"][i]), dtype=np.float64)

    # --- 3. Subtle cute head-top crown bump (~1.4 cm per reference turnaround) ---
    head_top_r = np.sqrt(co[:, 0] ** 2 + (co[:, 1] + 0.08) ** 2)
    crown_w = np.exp(-((head_top_r / 0.13) ** 2)) * smoothstep(1.38, 1.49, co[:, 2])
    co[:, 2] += crown_w * 0.014

    # --- 4. Thicken arms (1.28x) & slightly fuller hands (1.14x) matching video ---
    vg_names = [vg.name for vg in obj.vertex_groups]
    arm_bones = {
        "LeftUpperArm": 0.28, "RightUpperArm": 0.28,
        "LeftLowerArm": 0.26, "RightLowerArm": 0.26,
        "LeftHand": 0.14, "RightHand": 0.14,
        "LeftIndexProximal": 0.10, "RightIndexProximal": 0.10,
    }
    bone_segs = {}
    for bname in arm_bones:
        if bname in arm.data.bones:
            b = arm.data.bones[bname]
            bone_segs[bname] = (
                np.array(b.head_local[:], dtype=np.float64),
                np.array(b.tail_local[:], dtype=np.float64),
            )

    for i, v in enumerate(me.vertices):
        best_b, best_w = None, 0.0
        for g in v.groups:
            gn = vg_names[g.group]
            if gn in bone_segs and g.weight > best_w:
                best_b, best_w = gn, g.weight
        if best_b is not None and best_w > 0.25:
            p0, p1 = bone_segs[best_b]
            seg = p1 - p0
            seg_len2 = float(np.dot(seg, seg)) + 1e-8
            t = float(np.clip(np.dot(co[i] - p0, seg) / seg_len2, 0.0, 1.0))
            proj = p0 + seg * t
            radial = co[i] - proj
            # Taper near shoulder root so armpit blends smoothly
            taper = smoothstep(0.05, 0.35, t) if "UpperArm" in best_b else 1.0
            scale_add = arm_bones[best_b] * best_w * taper
            co[i] = proj + radial * (1.0 + scale_add)

    # Write refined Basis + preserved shape keys back to mesh
    for i in range(n):
        basis_kb.data[i].co = tuple(co[i])
        me.vertices[i].co = tuple(co[i])
    for name, delta in sk_deltas.items():
        kb = me.shape_keys.key_blocks[name]
        for i in range(n):
            kb.data[i].co = tuple(co[i] + delta[i])
    me.update()
    print("OK Base geometry refined (smooth body, forward eyes, plump arms, crown bump).")


def add_tail_mesh(obj):
    """Append a smooth quad-mesh short brown-tipped tail (from video 00:05-00:30) into MilkFrog_Surface."""
    ensure_object_mode()
    me = obj.data
    # Save shape key offsets before modifying topology via bmesh
    key_names = [kb.name for kb in me.shape_keys.key_blocks]
    old_n = len(me.vertices)
    saved_deltas = {}
    base_old = np.array([me.shape_keys.key_blocks["Basis"].data[i].co[:] for i in range(old_n)], dtype=np.float32)
    for name in key_names[1:]:
        arr = np.array([me.shape_keys.key_blocks[name].data[i].co[:] for i in range(old_n)], dtype=np.float32)
        saved_deltas[name] = arr - base_old

    # Save shape-key NLA tracks
    saved_sk_nla = []
    if me.shape_keys and me.shape_keys.animation_data:
        for tr in me.shape_keys.animation_data.nla_tracks:
            strips = [(s.name, s.frame_start, s.action) for s in tr.strips if s.action]
            saved_sk_nla.append((tr.name, strips))

    obj.shape_key_clear()

    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active
    # Tail spine points: starts tucked inside lower rump (0, 0.16, 0.48), curves back-down to stubby rounded tip
    spine = [
        (Vector((0.0, 0.155, 0.485)), 0.095, 0.00),
        (Vector((0.0, 0.210, 0.462)), 0.082, 0.24),
        (Vector((0.0, 0.260, 0.436)), 0.068, 0.48),
        (Vector((0.0, 0.305, 0.412)), 0.054, 0.72),
        (Vector((0.0, 0.342, 0.392)), 0.040, 0.89),
        (Vector((0.0, 0.365, 0.380)), 0.024, 0.98),
    ]
    segs = 12
    rings = []
    tail_vert_indices = []
    for idx_r, (pt, rad, tval) in enumerate(spine):
        if idx_r == 0:
            tang = (spine[1][0] - spine[0][0]).normalized()
        elif idx_r == len(spine) - 1:
            tang = (spine[-1][0] - spine[-2][0]).normalized()
        else:
            tang = (spine[idx_r + 1][0] - spine[idx_r - 1][0]).normalized()
        side = Vector((1.0, 0.0, 0.0))
        up = tang.cross(side).normalized()
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            # Slightly flatter vertically for cute plump frog-stub tail
            vpos = pt + side * (math.cos(ang) * rad) + up * (math.sin(ang) * rad * 0.88)
            bv = bm.verts.new(vpos)
            ring.append((bv, s / float(segs), tval))
        rings.append(ring)

    # Tip cap center vertex
    tip_v = bm.verts.new(Vector((0.0, 0.376, 0.374)))

    # Map tail UV into dedicated bottom-right atlas patch: u in [0.775, 0.960], v in [0.025, 0.170]
    def tail_uv(tval, s_frac):
        u = 0.775 + tval * (0.960 - 0.775)
        v = 0.025 + s_frac * (0.170 - 0.025)
        return (u, v)

    for r_i in range(len(rings) - 1):
        ra, rb = rings[r_i], rings[r_i + 1]
        for s in range(segs):
            s2 = (s + 1) % segs
            va0, sf0, ta = ra[s]
            va1, sf1, _ = ra[s2]
            vb1, _, tb = rb[s2]
            vb0, _, _ = rb[s]
            f = bm.faces.new((va0, va1, vb1, vb0))
            f.smooth = True
            uvs = [tail_uv(ta, sf0), tail_uv(ta, sf1), tail_uv(tb, sf1), tail_uv(tb, sf0)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    # Close tip cap with triangles
    last_ring = rings[-1]
    for s in range(segs):
        s2 = (s + 1) % segs
        va0, sf0, ta = last_ring[s]
        va1, sf1, _ = last_ring[s2]
        f = bm.faces.new((va0, va1, tip_v))
        f.smooth = True
        uvs = [tail_uv(ta, sf0), tail_uv(ta, sf1), tail_uv(1.0, 0.5)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()

    new_n = len(me.vertices)
    print(f"OK Added short brown-tipped tail: verts {old_n} -> {new_n} (+{new_n - old_n})")

    # Restore Basis + existing shape keys (new tail vertices stay at Basis delta=0)
    obj.shape_key_add(name="Basis", from_mix=False)
    for name in key_names[1:]:
        kb = obj.shape_key_add(name=name, from_mix=False)
        for i in range(old_n):
            kb.data[i].co = tuple(Vector(me.vertices[i].co) + Vector(saved_deltas[name][i]))
        kb.value = 0.0
    obj.active_shape_key_index = 0

    return saved_sk_nla, old_n


def subdivide_preserving_all(obj, saved_sk_nla, levels=1):
    """Apply Catmull-Clark Subdivision level 1 preserving shape keys, UVs, weights & NLA."""
    ensure_object_mode()
    scene = bpy.context.scene
    arm_mods = [m for m in obj.modifiers if m.type == "ARMATURE"]
    for m in arm_mods:
        m.show_viewport = False
        m.show_render = False

    key_names = [kb.name for kb in obj.data.shape_keys.key_blocks]
    orig_coords = {}
    for kb in obj.data.shape_keys.key_blocks:
        co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        kb.data.foreach_get("co", co)
        orig_coords[kb.name] = co

    def eval_subsurf(coords_flat):
        tmp_mesh = obj.data.copy()
        tmp_obj = bpy.data.objects.new("_TmpSubV3", tmp_mesh)
        scene.collection.objects.link(tmp_obj)
        if tmp_mesh.shape_keys:
            tmp_obj.shape_key_clear()
        tmp_mesh.vertices.foreach_set("co", coords_flat)
        tmp_mesh.update()
        sub = tmp_obj.modifiers.new("Subsurf", "SUBSURF")
        sub.subdivision_type = "CATMULL_CLARK"
        sub.levels = levels
        sub.render_levels = levels
        sub.uv_smooth = "PRESERVE_BOUNDARIES"
        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = tmp_obj.evaluated_get(dg)
        new_mesh = bpy.data.meshes.new_from_object(eval_obj, preserve_all_data_layers=True, depsgraph=dg)
        new_co = np.empty(len(new_mesh.vertices) * 3, dtype=np.float32)
        new_mesh.vertices.foreach_get("co", new_co)
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.meshes.remove(tmp_mesh, do_unlink=True)
        bpy.data.meshes.remove(new_mesh, do_unlink=True)
        return new_co

    shape_targets = {name: eval_subsurf(orig_coords[name]) for name in key_names[1:]}

    obj.shape_key_clear()
    obj.data.vertices.foreach_set("co", orig_coords["Basis"])
    obj.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    sub = obj.modifiers.new("SubsurfV3", "SUBSURF")
    sub.subdivision_type = "CATMULL_CLARK"
    sub.levels = levels
    sub.render_levels = levels
    sub.uv_smooth = "PRESERVE_BOUNDARIES"
    bpy.ops.object.modifier_move_to_index(modifier=sub.name, index=0)
    bpy.ops.object.modifier_apply(modifier=sub.name)

    obj.shape_key_add(name="Basis", from_mix=False)
    for name in key_names[1:]:
        kb = obj.shape_key_add(name=name, from_mix=False)
        kb.data.foreach_set("co", shape_targets[name])
        kb.value = 0.0
    obj.active_shape_key_index = 0
    obj.show_only_shape_key = False

    if saved_sk_nla and obj.data.shape_keys:
        ad = obj.data.shape_keys.animation_data_create()
        ad.action = None
        for tr_name, strips in saved_sk_nla:
            tr = ad.nla_tracks.new()
            tr.name = tr_name
            for s_name, f_start, act in strips:
                st = tr.strips.new(s_name, int(f_start), act)
                st.name = s_name
                if hasattr(act, "slots"):
                    key_slot = next((sl for sl in act.slots if sl.target_id_type == "KEY"), None)
                    if key_slot is not None:
                        st.action_slot = key_slot

    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()
    for m in arm_mods:
        m.show_viewport = True
        m.show_render = True
    print(f"OK Subdivided V3 mesh: verts={len(obj.data.vertices)}, polys={len(obj.data.polygons)}")


def add_v3_bones_and_weights(obj, arm):
    """Add Belly, Tail_01, Tail_02 bones to MilkFrog_Rig & clean weights <= 4 per vertex."""
    ensure_object_mode()
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones

    if "Belly" not in eb:
        b = eb.new("Belly")
        b.parent = eb["Spine"]
        b.head = Vector((0.0, -0.14, 0.74))
        b.tail = Vector((0.0, -0.39, 0.70))
        b.use_deform = True

    if "Tail_01" not in eb:
        t1 = eb.new("Tail_01")
        t1.parent = eb["Hips"]
        t1.head = Vector((0.0, 0.20, 0.485))
        t1.tail = Vector((0.0, 0.31, 0.425))
        t1.use_deform = True

    if "Tail_02" not in eb:
        t2 = eb.new("Tail_02")
        t2.parent = eb["Tail_01"]
        t2.head = Vector((0.0, 0.31, 0.425))
        t2.tail = Vector((0.0, 0.415, 0.362))
        t2.use_deform = True

    bpy.ops.object.mode_set(mode="OBJECT")
    for bname in ("Belly", "Tail_01", "Tail_02"):
        arm.pose.bones[bname].rotation_mode = "QUATERNION"

    # Assign weights on obj
    me = obj.data
    vg_belly = obj.vertex_groups.get("Belly") or obj.vertex_groups.new(name="Belly")
    vg_t1 = obj.vertex_groups.get("Tail_01") or obj.vertex_groups.new(name="Tail_01")
    vg_t2 = obj.vertex_groups.get("Tail_02") or obj.vertex_groups.new(name="Tail_02")
    vg_hips = obj.vertex_groups["Hips"]

    # Identify tail vertices by UV patch (u >= 0.76, v <= 0.20)
    uv_layer = me.uv_layers.active.data
    tail_verts = set()
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uv_layer[li].uv
            if u >= 0.76 and v <= 0.20:
                tail_verts.add(me.loops[li].vertex_index)

    for i, v in enumerate(me.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        if i in tail_verts:
            # Remove any stray weights, assign clean Hips -> Tail_01 -> Tail_02 blend along Y
            for vg in obj.vertex_groups:
                vg.remove([i])
            t = float(np.clip((y - 0.185) / (0.415 - 0.185), 0.0, 1.0))
            w_hips = float(max(0.0, 1.0 - t * 2.4))
            w_t2 = float(smoothstep(0.40, 0.85, t))
            w_t1 = max(0.0, 1.0 - w_hips - w_t2)
            if w_hips > 0.01:
                vg_hips.add([i], w_hips, "REPLACE")
            if w_t1 > 0.01:
                vg_t1.add([i], w_t1, "REPLACE")
            if w_t2 > 0.01:
                vg_t2.add([i], w_t2, "REPLACE")
        elif y < -0.20 and 0.44 < z < 1.04 and abs(x) < 0.28:
            # Soft radial Belly weight blended with Spine/Hips
            d = math.sqrt((x / 0.24) ** 2 + ((z - 0.72) / 0.26) ** 2 + ((y + 0.37) / 0.16) ** 2)
            wb = float(smoothstep(1.05, 0.15, d)) * 0.42
            if wb > 0.02:
                # Scale down existing weights by (1 - wb)
                for g in list(v.groups):
                    vg_existing = obj.vertex_groups[g.group]
                    vg_existing.add([i], g.weight * (1.0 - wb), "REPLACE")
                vg_belly.add([i], wb, "REPLACE")

    # Enforce <= 4 bone weights per vertex & normalize (eliminates Godot export warning!)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    print(f"OK Rig upgraded to {len(arm.data.bones)} bones (+Belly, +Tail_01, +Tail_02); weights <= 4 normalized.")


def build_v3_shape_keys(obj):
    """Build 8 expressive facial shape keys matching video '奶蛙狂笑'."""
    me = obj.data
    n = len(me.vertices)
    basis_co = np.array([me.shape_keys.key_blocks["Basis"].data[i].co[:] for i in range(n)], dtype=np.float64)

    uv_layer = me.uv_layers.active.data
    eye_v, mouth_v = set(), set()
    mouth_uv_v = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uv_layer[li].uv
            vi = me.loops[li].vertex_index
            if u >= 0.74 and v > 0.50:
                eye_v.add(vi)
            elif u >= 0.74 and v > 0.20 and v <= 0.50:
                mouth_v.add(vi)
                mouth_uv_v[vi] = (u, v)

    eye_l = [i for i in eye_v if basis_co[i, 0] > 0.0]
    eye_r = [i for i in eye_v if basis_co[i, 0] <= 0.0]
    mouth_list = list(mouth_v)
    m_center = basis_co[mouth_list].mean(axis=0)
    m_half_w = max(0.03, float(np.abs(basis_co[mouth_list, 0]).max()))

    def add_or_replace_sk(name, target_co):
        kb = me.shape_keys.key_blocks.get(name)
        if kb is None:
            kb = obj.shape_key_add(name=name, from_mix=False)
        kb.data.foreach_set("co", target_co.astype(np.float32).ravel())
        kb.value = 0.0
        return kb

    # 1. Refine JawOpen: deeper, cleaner comedic open mouth
    jaw_kb = me.shape_keys.key_blocks["JawOpen"]
    jaw_co = np.array([jaw_kb.data[i].co[:] for i in range(n)], dtype=np.float64)
    jaw_delta = jaw_co - basis_co
    # Amplify jaw drop slightly and widen corners smoothly
    jaw_co = basis_co + jaw_delta * 1.15
    add_or_replace_sk("JawOpen", jaw_co)

    # 2. EyeSquintHappy (^ ^ crescent laugh eyes, video 00:03-00:08 & 00:28)
    sq_happy = basis_co.copy()
    for cluster in (eye_l, eye_r):
        pts = basis_co[cluster]
        c = pts.mean(axis=0)
        rx = max(0.02, float(np.abs(pts[:, 0] - c[0]).max()))
        rz = max(0.02, float(np.abs(pts[:, 2] - c[2]).max()))
        for i in cluster:
            dx = (basis_co[i, 0] - c[0]) / rx
            dz = (basis_co[i, 2] - c[2]) / rz
            # Collapse vertically into an upward-curved crescent arc (^ ^)
            arch_z = c[2] + 0.015 * (1.0 - dx * dx) - 0.004
            sq_happy[i, 2] = arch_z + (basis_co[i, 2] - c[2]) * 0.14
            sq_happy[i, 0] = c[0] + (basis_co[i, 0] - c[0]) * 1.12
            # Tuck eyeball slightly inward under squint fold
            sq_happy[i, 1] += 0.007 * (1.0 - min(1.0, abs(dx)))
        # Push lower cheek slightly upward under the crescent eye
        for i in range(n):
            if i in eye_v or i in mouth_v:
                continue
            d = np.linalg.norm(basis_co[i] - (c + np.array([0.0, -0.01, -0.032])))
            if d < 0.075:
                w = math.exp(-((d / 0.042) ** 2))
                sq_happy[i, 2] += 0.014 * w
                sq_happy[i, 1] -= 0.006 * w
    add_or_replace_sk("EyeSquintHappy", sq_happy)

    # 3. EyeSquintSly (00:18 suspicious horizontal side-eye slit)
    sq_sly = basis_co.copy()
    for cluster in (eye_l, eye_r):
        pts = basis_co[cluster]
        c = pts.mean(axis=0)
        rx = max(0.02, float(np.abs(pts[:, 0] - c[0]).max()))
        for i in cluster:
            dx = (basis_co[i, 0] - c[0]) / rx
            # Flat narrow sly horizontal slit slightly tilted at outer edge
            tilt = 0.005 * dx * (1.0 if c[0] > 0 else -1.0)
            sq_sly[i, 2] = c[2] + tilt + (basis_co[i, 2] - c[2]) * 0.24
            sq_sly[i, 0] = c[0] + (basis_co[i, 0] - c[0]) * 1.15
    add_or_replace_sk("EyeSquintSly", sq_sly)

    # 4. EyeWide (00:10, 00:13, 00:15 wide-eyed manic laugh!)
    eye_wide = basis_co.copy()
    for cluster in (eye_l, eye_r):
        pts = basis_co[cluster]
        c = pts.mean(axis=0)
        for i in cluster:
            rel = basis_co[i] - c
            eye_wide[i] = c + rel * np.array([1.16, 1.08, 1.22]) + np.array([0.0, -0.008, 0.004])
    add_or_replace_sk("EyeWide", eye_wide)

    # 5. MouthLaughWide (00:08, 00:28 huge comedic bean-shaped laugh — self-contained, do NOT add JawOpen on top!)
    m_wide = basis_co + (jaw_co - basis_co) * 0.95
    for i in mouth_list:
        rel = m_wide[i] - m_center
        m_wide[i, 0] = m_center[0] + rel[0] * 1.26
        if basis_co[i, 2] >= m_center[2]:
            nx = min(1.0, abs(basis_co[i, 0]) / m_half_w)
            m_wide[i, 2] += 0.014 * (1.0 - 0.55 * nx * nx)
        else:
            m_wide[i, 2] -= 0.016
            m_wide[i, 1] -= 0.006
    for i in range(n):
        if i in mouth_v or i in eye_v:
            continue
        p = basis_co[i]
        d_chin = np.linalg.norm(p - (m_center + np.array([0.0, 0.0, -0.045])))
        if d_chin < 0.085 and p[2] < m_center[2] + 0.01:
            w = math.exp(-((d_chin / 0.048) ** 2))
            m_wide[i, 2] -= 0.022 * w
        for sx in (-1.0, 1.0):
            corner = m_center + np.array([sx * m_half_w * 1.12, 0.0, 0.004])
            dc = np.linalg.norm(p - corner)
            if dc < 0.075:
                w = math.exp(-((dc / 0.040) ** 2))
                m_wide[i, 0] += sx * 0.012 * w
                m_wide[i, 2] += 0.008 * w
    add_or_replace_sk("MouthLaughWide", m_wide)

    # 6. MouthGrinTeeth (00:13 clenched wide full-teeth freeze-grin before flopping!)
    m_grin = basis_co + (jaw_co - basis_co) * 0.24
    for i in mouth_list:
        rel = m_grin[i] - m_center
        nx = min(1.0, abs(basis_co[i, 0]) / m_half_w)
        m_grin[i, 0] = m_center[0] + rel[0] * 1.32
        if basis_co[i, 2] >= m_center[2]:
            m_grin[i, 2] += 0.009 + 0.005 * (nx * nx)
        else:
            m_grin[i, 2] -= 0.009 * (1.0 - 0.35 * nx * nx)
    add_or_replace_sk("MouthGrinTeeth", m_grin)

    print("OK Built 8 facial shape keys:", [kb.name for kb in me.shape_keys.key_blocks[1:]])


# ==============================================================================
# World-Axis Bone Posing & Animation Helpers (Blender 5.3 Slotted Actions)
# ==============================================================================

def world_rot_to_bone_quat(arm, bname, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    """
    Convert intuitive world-space rotations (degrees) to bone local pose quaternion.
      rx_deg > 0: pitch FORWARD (head bows toward -Y front); rx_deg < 0: lean/tilt BACKWARD (+Y)
      ry_deg > 0: roll right-down / left-up around +Y
      rz_deg > 0: turn left (CCW from above) around +Z
    """
    b = arm.data.bones[bname]
    m_inv = b.matrix_local.to_3x3().inverted()
    q_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_quaternion()
    axis_w, angle = q_world.to_axis_angle()
    if abs(angle) < 1e-6 or axis_w.length < 1e-6:
        return Quaternion((1.0, 0.0, 0.0, 0.0))
    axis_local = (m_inv @ axis_w).normalized()
    return Quaternion(axis_local, angle)


def world_loc_to_bone_loc(arm, bname, dx=0.0, dy=0.0, dz=0.0):
    b = arm.data.bones[bname]
    m_inv = b.matrix_local.to_3x3().inverted()
    return m_inv @ Vector((dx, dy, dz))


def reset_pose(arm, obj):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    if obj.data.shape_keys:
        for kb in obj.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0


def push_action_to_nla(id_data, act, track_name, target_type="OBJECT"):
    ad = id_data.animation_data or id_data.animation_data_create()
    # Remove any existing track with same name
    for tr in list(ad.nla_tracks):
        if tr.name == track_name or any(s.action and s.action.name == act.name for s in tr.strips):
            ad.nla_tracks.remove(tr)
    tr = ad.nla_tracks.new()
    tr.name = track_name
    st = tr.strips.new(act.name, int(act.frame_range[0]), act)
    st.name = act.name
    if hasattr(act, "slots"):
        slot = next((sl for sl in act.slots if sl.target_id_type == target_type), None)
        if slot is not None:
            st.action_slot = slot
    ad.action = None


def create_slotted_action(name, id_data, target_type="OBJECT"):
    # Reuse or recreate cleanly
    old = bpy.data.actions.get(name)
    if old is not None:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name=name)
    ad = id_data.animation_data or id_data.animation_data_create()
    ad.action = act
    if hasattr(act, "slots") and len(act.slots) == 0:
        slot = act.slots.new(id_type=target_type, name=id_data.name)
        ad.action_slot = slot
    elif hasattr(act, "slots") and len(act.slots) > 0:
        ad.action_slot = act.slots[0]
    return act


def key_pose_frame(arm, obj, frame, bone_rots=None, bone_locs=None, bone_scales=None, sk_vals=None):
    """Keyframe all specified bones (plus neutral defaults for animated subset) & shape keys."""
    bpy.context.scene.frame_set(frame)
    bone_rots = bone_rots or {}
    bone_locs = bone_locs or {}
    bone_scales = bone_scales or {}
    sk_vals = sk_vals or {}

    for bname, rot in bone_rots.items():
        pb = arm.pose.bones[bname]
        pb.rotation_quaternion = world_rot_to_bone_quat(arm, bname, *rot)
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    for bname, loc in bone_locs.items():
        pb = arm.pose.bones[bname]
        pb.location = world_loc_to_bone_loc(arm, bname, *loc)
        pb.keyframe_insert(data_path="location", frame=frame)

    for bname, sc in bone_scales.items():
        pb = arm.pose.bones[bname]
        pb.scale = sc
        pb.keyframe_insert(data_path="scale", frame=frame)

    if obj.data.shape_keys:
        for kb in obj.data.shape_keys.key_blocks[1:]:
            kb.value = float(sk_vals.get(kb.name, 0.0))
            kb.keyframe_insert(data_path="value", frame=frame)


ALL_ANIM_BONES = [
    "Root", "Hips", "Spine", "Chest", "Neck", "Head", "Belly", "Tail_01", "Tail_02",
    "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
]


def full_rots(overrides):
    d = {b: (0.0, 0.0, 0.0) for b in ALL_ANIM_BONES}
    d.update(overrides)
    return d


def build_v3_animations(obj, arm):
    """Build true 'dash', upgraded 'laugh' (3.42s), and new 'laugh_flop' (5.83s) @ 24 fps."""
    ensure_object_mode()
    bpy.context.scene.render.fps = 24
    # Temporarily disable NLA evaluation while authoring actions
    if arm.animation_data:
        arm.animation_data.use_nla = False
    if obj.data.shape_keys.animation_data:
        obj.data.shape_keys.animation_data.use_nla = False

    # ==========================================================================
    # 1. TRUE 'dash' (0..15 frames = 0.625s): Frog-leap horizontal lunge!
    # ==========================================================================
    reset_pose(arm, obj)
    act_dash = create_slotted_action("dash", arm, "OBJECT")
    act_dash_sk = create_slotted_action("dash_sk", obj.data.shape_keys, "KEY")

    dash_frames = [
        # F0: Rest entry
        (0, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
        # F3: Deep frog crouch anticipation
        (3, {
            "Hips": (18, 0, 0), "Spine": (18, 0, 0), "Chest": (14, 0, 0), "Head": (-22, 0, 0),
            "LeftUpperArm": (30, -20, -10), "RightUpperArm": (30, 20, 10),
            "LeftLowerArm": (-28, 0, 0), "RightLowerArm": (-28, 0, 0),
            "LeftUpperLeg": (-46, -10, 0), "RightUpperLeg": (-46, 10, 0),
            "LeftLowerLeg": (76, 0, 0), "RightLowerLeg": (76, 0, 0),
            "LeftFoot": (-32, 0, 0), "RightFoot": (-32, 0, 0),
            "Tail_01": (25, 0, 0), "Tail_02": (18, 0, 0),
        }, {"Hips": (0, 0.04, -0.14)}, {"Belly": (1.06, 0.92, 1.06)}, {"EyeSquintSly": 0.45, "Smile": 0.35}),
        # F7: Explosive forward frog-leap lunge (body streamlined horizontal, arms swept BACK!)
        (7, {
            "Hips": (46, 0, 0), "Spine": (14, 0, 0), "Chest": (8, 0, 0), "Neck": (-20, 0, 0), "Head": (-34, 0, 0),
            "LeftShoulder": (0, 0, 14), "RightShoulder": (0, 0, -14),
            "LeftUpperArm": (52, -26, 12), "RightUpperArm": (52, 26, -12),
            "LeftLowerArm": (14, 0, 0), "RightLowerArm": (14, 0, 0),
            "LeftUpperLeg": (34, -8, 0), "RightUpperLeg": (34, 8, 0),
            "LeftLowerLeg": (12, 0, 0), "RightLowerLeg": (12, 0, 0),
            "LeftFoot": (38, 0, 0), "RightFoot": (38, 0, 0),
            "Tail_01": (-28, 0, 0), "Tail_02": (-22, 0, 0),
        }, {"Hips": (0, -0.10, 0.14)}, {"Belly": (0.94, 1.12, 0.95)}, {"EyeWide": 0.65, "JawOpen": 0.35, "Smile": 0.6}),
        # F11: Glide tuck preparing to land
        (11, {
            "Hips": (26, 0, 0), "Spine": (10, 0, 0), "Chest": (6, 0, 0), "Head": (-18, 0, 0),
            "LeftUpperArm": (14, -18, 0), "RightUpperArm": (14, 18, 0),
            "LeftLowerArm": (-24, 0, 0), "RightLowerArm": (-24, 0, 0),
            "LeftUpperLeg": (-22, -6, 0), "RightUpperLeg": (-22, 6, 0),
            "LeftLowerLeg": (32, 0, 0), "RightLowerLeg": (32, 0, 0),
            "Tail_01": (12, 0, 0),
        }, {"Hips": (0, -0.04, 0.04)}, {"Belly": (1.02, 0.98, 1.02)}, {"Smile": 0.4}),
        # F13: Landing squash
        (13, {
            "Hips": (10, 0, 0), "Spine": (10, 0, 0), "Head": (-8, 0, 0),
            "LeftUpperLeg": (-24, -6, 0), "RightUpperLeg": (-24, 6, 0),
            "LeftLowerLeg": (42, 0, 0), "RightLowerLeg": (42, 0, 0),
            "LeftFoot": (-18, 0, 0), "RightFoot": (-18, 0, 0),
        }, {"Hips": (0, 0, -0.07)}, {"Belly": (1.08, 0.90, 1.08)}, {"Blink": 0.6}),
        # F15: Clean return to rest
        (15, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
    ]
    for f, rots, locs, scs, sks in dash_frames:
        key_pose_frame(arm, obj, f, full_rots(rots), locs, scs, sks)
    push_action_to_nla(arm, act_dash, "dash", "OBJECT")
    push_action_to_nla(obj.data.shape_keys, act_dash_sk, "dash", "KEY")

    # Shared helper poses for Video '奶蛙狂笑'
    # NOTE on arm world-axis signs (arms point down -Z in rest pose):
    #   rx < 0 swings arm FORWARD (-Y, onto belly!); rx > 0 swings arm BACKWARD (+Y)
    #   For Left arm (+X side): ry < 0 lifts arm OUT & UP (+X -> +Z); rz < 0 swings forward hand INWARD toward midline!
    def pose_belly_hug(head=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), knee=0.0, arm_pat=0.0):
        return {
            "Hips": (knee * 0.25, 0, 0),
            "Spine": spine,
            "Chest": chest,
            "Neck": (head[0] * 0.30, head[1] * 0.25, head[2] * 0.30),
            "Head": (head[0] * 0.70, head[1] * 0.75, head[2] * 0.70),
            "LeftShoulder": (-4, -6, -8), "RightShoulder": (-4, 6, 8),
            "LeftUpperArm": (-28 - arm_pat * 6, -16 - arm_pat * 10, -10),
            "RightUpperArm": (-28 - arm_pat * 6, 16 + arm_pat * 10, 10),
            "LeftLowerArm": (-42, 18, -36 + arm_pat * 10),
            "RightLowerArm": (-42, -18, 36 - arm_pat * 10),
            "LeftHand": (-10, 0, -14), "RightHand": (-10, 0, 14),
            "LeftUpperLeg": (-knee, -knee * 0.30, 0), "RightUpperLeg": (-knee, knee * 0.30, 0),
            "LeftLowerLeg": (knee * 1.65, 0, 0), "RightLowerLeg": (knee * 1.65, 0, 0),
            "LeftFoot": (-knee * 0.65, 0, 0), "RightFoot": (-knee * 0.65, 0, 0),
            "Tail_01": (-10 - spine[0] * 0.3, 0, math.sin(knee) * 8),
            "Tail_02": (-8, 0, math.sin(knee) * 12),
        }

    def pose_hands_on_head(roll=0.0, bounce=0.0):
        # Iconic video 00:08 & 00:28 pose: elbows flared wide out, hands framing left & right temples (face 100% visible!)
        return {
            "Hips": (4, roll * 0.3, 0),
            "Spine": (-3 + bounce * 3, roll * 0.4, 0),
            "Chest": (-8 + bounce * 4, roll * 0.6, 0),
            "Neck": (-5, roll * 0.3, 0),
            "Head": (-10 + bounce * 5, roll * 0.5, roll * 0.4),
            "LeftShoulder": (0, -24, 0), "RightShoulder": (0, 24, 0),
            # Lift LeftUpperArm (+X) wide OUT & UP (ry=-104), elbows slightly back (rx=+8), forearms curved cleanly to temples!
            "LeftUpperArm": (8, -104, 0), "RightUpperArm": (8, 104, 0),
            "LeftLowerArm": (-18, -56, -24), "RightLowerArm": (-18, 56, 24),
            "LeftHand": (0, -22, -10), "RightHand": (0, 22, 10),
            "LeftUpperLeg": (-20, -10, 0), "RightUpperLeg": (-20, 10, 0),
            "LeftLowerLeg": (34, 0, 0), "RightLowerLeg": (34, 0, 0),
            "LeftFoot": (-14, 0, 0), "RightFoot": (-14, 0, 0),
            "Tail_01": (-12, 0, roll * 2.0), "Tail_02": (-8, 0, roll * 2.8),
        }

    # ==========================================================================
    # 2. UPGRADED 'laugh' (0..82 frames = 3.42s): Video-faithful Manic Laugh!
    # ==========================================================================
    reset_pose(arm, obj)
    act_laugh = create_slotted_action("laugh", arm, "OBJECT")
    act_laugh_sk = create_slotted_action("laugh_sk", obj.data.shape_keys, "KEY")

    laugh_frames = [
        # F0: Rest
        (0, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
        # F6-F10: 00:18 Sly side-eye squint anticipation, hands on belly
        (6, pose_belly_hug(head=(6, 0, 14), spine=(2, 0, 0), knee=4),
         {"Hips": (0, 0, -0.01)}, {"Belly": (1.02, 0.98, 1.02)},
         {"EyeSquintSly": 0.95, "Smile": 0.28}),
        (10, pose_belly_hug(head=(7, 0, 15), spine=(3, 0, 0), knee=5),
         {"Hips": (0, 0, -0.015)}, {"Belly": (1.03, 0.97, 1.03)},
         {"EyeSquintSly": 0.95, "Smile": 0.35}),
        # F14-F18: 00:03-00:04 EXPLOSIVE throw-head-back roar!
        (14, pose_belly_hug(head=(-40, 0, -4), spine=(-10, 0, 0), chest=(-14, 0, 0), knee=16, arm_pat=1.0),
         {"Hips": (0, 0.02, -0.055)}, {"Belly": (1.10, 0.90, 1.12)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.95}),
        (18, pose_belly_hug(head=(-44, 0, 3), spine=(-12, 0, 0), chest=(-16, 0, 0), knee=14, arm_pat=0.5),
         {"Hips": (0, 0.02, -0.04)}, {"Belly": (0.95, 1.06, 0.96)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        # F24-F31: 00:05 Bend sharply forward clutching belly with rhythmic heave!
        (24, pose_belly_hug(head=(22, 0, -5), spine=(18, 0, 0), chest=(18, 0, 0), knee=20, arm_pat=0.0),
         {"Hips": (0, -0.02, -0.075)}, {"Belly": (1.09, 0.88, 1.08)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.85}),
        (28, pose_belly_hug(head=(16, 0, 4), spine=(14, 0, 0), chest=(14, 0, 0), knee=17, arm_pat=0.4),
         {"Hips": (0, -0.01, -0.055)}, {"Belly": (0.96, 1.05, 0.96)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.72}),
        (31, pose_belly_hug(head=(24, 0, -3), spine=(19, 0, 0), chest=(19, 0, 0), knee=21, arm_pat=0.0),
         {"Hips": (0, -0.02, -0.08)}, {"Belly": (1.08, 0.89, 1.08)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.90}),
        # F37: 00:10 Wide-eyed wheeze-laugh + arms swinging wide out to wind up (00:27)
        (37, {
            "Hips": (5, 0, 0), "Spine": (8, 0, 0), "Chest": (6, 0, 0), "Head": (8, 0, 0),
            "LeftUpperArm": (-10, -78, -10), "RightUpperArm": (-10, 78, 10),
            "LeftLowerArm": (-15, -35, -10), "RightLowerArm": (-15, 35, 10),
            "LeftUpperLeg": (-18, -10, 0), "RightUpperLeg": (-18, 10, 0),
            "LeftLowerLeg": (32, 0, 0), "RightLowerLeg": (32, 0, 0),
            "LeftFoot": (-14, 0, 0), "RightFoot": (-14, 0, 0),
            "Tail_01": (-12, 0, 12), "Tail_02": (-8, 0, 18),
        }, {"Hips": (0, 0, -0.06)}, {"Belly": (1.04, 0.96, 1.04)},
         {"EyeWide": 0.92, "MouthLaughWide": 0.88}),
        # F43-F62: 00:08 & 00:28 HANDS-ON-HEAD MANIC LAUGH CLIMAX (rhythmic bounce & sway!)
        (43, pose_hands_on_head(roll=-5.0, bounce=-1.0),
         {"Hips": (0, 0.01, -0.09)}, {"Belly": (1.12, 0.88, 1.12)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (48, pose_hands_on_head(roll=5.5, bounce=1.0),
         {"Hips": (0, 0.01, -0.055)}, {"Belly": (0.94, 1.07, 0.95)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.88}),
        (53, pose_hands_on_head(roll=-6.0, bounce=-1.2),
         {"Hips": (0, 0.01, -0.095)}, {"Belly": (1.13, 0.87, 1.13)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (58, pose_hands_on_head(roll=5.0, bounce=0.9),
         {"Hips": (0, 0.01, -0.055)}, {"Belly": (0.95, 1.06, 0.96)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.90}),
        (62, pose_hands_on_head(roll=-3.0, bounce=-0.8),
         {"Hips": (0, 0.01, -0.08)}, {"Belly": (1.08, 0.91, 1.08)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.95}),
        # F70: Hands return to belly, one last head-back chuckle
        (70, pose_belly_hug(head=(-24, 0, 0), spine=(-5, 0, 0), chest=(-8, 0, 0), knee=8, arm_pat=0.6),
         {"Hips": (0, 0, -0.025)}, {"Belly": (1.03, 0.97, 1.03)},
         {"EyeSquintHappy": 0.65, "JawOpen": 0.45, "Smile": 0.6}),
        # F77: Blink settle
        (77, pose_belly_hug(head=(2, 0, 0), knee=2),
         {"Hips": (0, 0, -0.005)}, {"Belly": (1, 1, 1)},
         {"Blink": 0.95, "Smile": 0.25}),
        # F82: Clean return to rest
        (82, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
    ]
    for f, rots, locs, scs, sks in laugh_frames:
        key_pose_frame(arm, obj, f, full_rots(rots), locs, scs, sks)
    push_action_to_nla(arm, act_laugh, "laugh", "OBJECT")
    push_action_to_nla(obj.data.shape_keys, act_laugh_sk, "laugh", "KEY")

    # ==========================================================================
    # 3. NEW 'laugh_flop' (0..140 frames = 5.83s): Ultimate Video Punchline!
    #    Manic laugh -> Hands-on-head -> 00:13 Clenched-teeth freeze ->
    #    00:14 Airborne backward tumble -> 00:15-00:16 Flat on back kicking laugh ->
    #    Roll-up recovery!
    # ==========================================================================
    reset_pose(arm, obj)
    act_flop = create_slotted_action("laugh_flop", arm, "OBJECT")
    act_flop_sk = create_slotted_action("laugh_flop_sk", obj.data.shape_keys, "KEY")

    def pose_flat_back(kick_phase=0.0, head_yaw=10.0):
        # MilkFrog lying flat on its back (Hips pitched -88 deg backward -> belly faces +Z sky!)
        lk = math.sin(kick_phase) * 20.0
        rk = -math.sin(kick_phase) * 20.0
        la = math.cos(kick_phase) * 12.0
        return {
            "Hips": (-88, 0, 0),
            "Spine": (4, 0, 0),
            "Chest": (6, 0, 0),
            "Neck": (8, 0, head_yaw * 0.4),
            "Head": (12, 0, head_yaw * 0.6),
            # Hands resting/patting on upturned belly (rx < 0 brings arms forward onto belly!)
            "LeftShoulder": (-4, -8, -10), "RightShoulder": (-4, 8, 10),
            "LeftUpperArm": (-30 + la, -20, -14), "RightUpperArm": (-30 - la, 20, 14),
            "LeftLowerArm": (-36, 16, -34), "RightLowerArm": (-36, -16, 34),
            "LeftHand": (-10, 0, -12), "RightHand": (-10, 0, 12),
            # Legs kicked up in the air gently without groin crease!
            "LeftUpperLeg": (-34 + lk, -14, 0), "RightUpperLeg": (-34 + rk, 14, 0),
            "LeftLowerLeg": (28 - lk * 0.5, 0, 0), "RightLowerLeg": (28 - rk * 0.5, 0, 0),
            "LeftFoot": (16, 0, 0), "RightFoot": (16, 0, 0),
            "Tail_01": (30, 0, 0), "Tail_02": (20, 0, 0),
        }

    flop_frames = [
        # F0: Rest
        (0, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
        # F8: Explosive throw-head-back roar
        (8, pose_belly_hug(head=(-40, 0, 0), spine=(-10, 0, 0), chest=(-15, 0, 0), knee=16, arm_pat=1.0),
         {"Hips": (0, 0.02, -0.055)}, {"Belly": (1.10, 0.90, 1.10)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.95}),
        # F18: Bend forward clutching belly
        (18, pose_belly_hug(head=(22, 0, 0), spine=(18, 0, 0), chest=(18, 0, 0), knee=20, arm_pat=0.0),
         {"Hips": (0, -0.02, -0.075)}, {"Belly": (1.08, 0.89, 1.08)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.86}),
        # F28-F44: HANDS-ON-HEAD MANIC CLIMAX
        (28, pose_hands_on_head(roll=-6.0, bounce=-1.0),
         {"Hips": (0, 0.01, -0.09)}, {"Belly": (1.12, 0.88, 1.12)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (36, pose_hands_on_head(roll=6.0, bounce=1.0),
         {"Hips": (0, 0.01, -0.055)}, {"Belly": (0.94, 1.07, 0.95)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.90}),
        (44, pose_hands_on_head(roll=-5.0, bounce=-1.0),
         {"Hips": (0, 0.01, -0.09)}, {"Belly": (1.12, 0.88, 1.12)},
         {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        # F52-F64: 00:13 SUDDEN FREEZE — Clenched-teeth wide-eyed awkward pause!
        (52, pose_belly_hug(head=(2, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), knee=2),
         {"Hips": (0, 0, -0.005)}, {"Belly": (1.01, 0.99, 1.01)},
         {"EyeWide": 0.95, "MouthGrinTeeth": 1.0}),
        (58, pose_belly_hug(head=(2, 2, 0), spine=(0, -1, 0), chest=(0, 2, 0), knee=3),
         {"Hips": (0, 0, -0.008)}, {"Belly": (1.02, 0.98, 1.02)},
         {"EyeWide": 1.0, "MouthGrinTeeth": 1.0}),
        (64, pose_belly_hug(head=(1, -2, 0), spine=(0, 1, 0), chest=(0, -2, 0), knee=2),
         {"Hips": (0, 0, -0.005)}, {"Belly": (1.01, 0.99, 1.01)},
         {"EyeWide": 1.0, "MouthGrinTeeth": 1.0}),
        # F68: Quick downward crouch anticipation before backward flop
        (68, pose_belly_hug(head=(-18, 0, 0), spine=(-8, 0, 0), knee=24, arm_pat=0.8),
         {"Hips": (0, 0.04, -0.10)}, {"Belly": (1.08, 0.92, 1.08)},
         {"EyeWide": 1.0, "MouthLaughWide": 0.78}),
        # F74: 00:14 AIRBORNE BACKWARD TUMBLE! (arms & legs flailing up, mouth wide open!)
        (74, {
            "Hips": (-62, 0, 0), "Spine": (-8, 0, 0), "Chest": (-6, 0, 0), "Head": (-10, 0, 0),
            "LeftUpperArm": (-72, -48, -16), "RightUpperArm": (-72, 48, 16),
            "LeftLowerArm": (-20, -20, -10), "RightLowerArm": (-20, 20, 10),
            "LeftUpperLeg": (-46, -14, 0), "RightUpperLeg": (-34, 14, 0),
            "LeftLowerLeg": (42, 0, 0), "RightLowerLeg": (28, 0, 0),
            "Tail_01": (26, 0, 0),
        }, {"Hips": (0, 0.24, 0.12)}, {"Belly": (0.94, 1.12, 0.94)},
         {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        # F79: Back hits the ground
        (79, pose_flat_back(kick_phase=0.0, head_yaw=6.0),
         {"Hips": (0, 0.32, -0.20)}, {"Belly": (1.14, 0.84, 1.14)},
         {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        # F83: Rubbery bounce up slightly after landing!
        (83, pose_flat_back(kick_phase=1.2, head_yaw=14.0),
         {"Hips": (0, 0.34, -0.14)}, {"Belly": (0.93, 1.10, 0.94)},
         {"EyeWide": 1.0, "MouthLaughWide": 0.92}),
        # F87-F111: 00:15-00:16 Flat on back roaring with laughter, legs kicking & belly bouncing!
        (87, pose_flat_back(kick_phase=2.5, head_yaw=16.0),
         {"Hips": (0, 0.34, -0.19)}, {"Belly": (1.10, 0.89, 1.10)},
         {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        (93, pose_flat_back(kick_phase=4.2, head_yaw=-10.0),
         {"Hips": (0, 0.34, -0.19)}, {"Belly": (0.95, 1.06, 0.95)},
         {"EyeSquintHappy": 0.95, "MouthLaughWide": 0.90}),
        (99, pose_flat_back(kick_phase=5.8, head_yaw=14.0),
         {"Hips": (0, 0.34, -0.19)}, {"Belly": (1.10, 0.89, 1.10)},
         {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        (105, pose_flat_back(kick_phase=7.4, head_yaw=-8.0),
         {"Hips": (0, 0.34, -0.19)}, {"Belly": (0.96, 1.05, 0.96)},
         {"EyeSquintHappy": 0.90, "MouthLaughWide": 0.85}),
        (111, pose_flat_back(kick_phase=8.8, head_yaw=8.0),
         {"Hips": (0, 0.34, -0.19)}, {"Belly": (1.06, 0.93, 1.06)},
         {"EyeWide": 0.90, "MouthLaughWide": 0.78}),
        # F120: Tuck legs & rock forward to sit up
        (120, {
            "Hips": (-32, 0, 0), "Spine": (24, 0, 0), "Chest": (22, 0, 0), "Head": (18, 0, 0),
            "LeftUpperArm": (45, -20, 15), "RightUpperArm": (45, 20, -15),
            "LeftLowerArm": (20, 0, 0), "RightLowerArm": (20, 0, 0),
            "LeftUpperLeg": (-62, -16, 0), "RightUpperLeg": (-62, 16, 0),
            "LeftLowerLeg": (75, 0, 0), "RightLowerLeg": (75, 0, 0),
            "Tail_01": (15, 0, 0),
        }, {"Hips": (0, 0.16, -0.16)}, {"Belly": (1.05, 0.94, 1.05)},
         {"Smile": 0.75, "JawOpen": 0.30}),
        # F130: Push up from squat to standing
        (130, pose_belly_hug(head=(10, 0, 0), spine=(14, 0, 0), chest=(10, 0, 0), knee=26),
         {"Hips": (0, 0.04, -0.09)}, {"Belly": (1.04, 0.96, 1.04)},
         {"Smile": 0.50, "Blink": 0.85}),
        # F140: Clean return to exact origin & idle pose
        (140, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
    ]
    for f, rots, locs, scs, sks in flop_frames:
        key_pose_frame(arm, obj, f, full_rots(rots), locs, scs, sks)
    push_action_to_nla(arm, act_flop, "laugh_flop", "OBJECT")
    push_action_to_nla(obj.data.shape_keys, act_flop_sk, "laugh_flop", "KEY")

    # Verify floor clearance of laugh_flop flat-on-back frame F87!
    bpy.context.scene.frame_set(87)
    arm.animation_data.use_nla = True
    obj.data.shape_keys.animation_data.use_nla = True
    # Temporarily isolate laugh_flop for floor check
    for tr in arm.animation_data.nla_tracks:
        tr.mute = (tr.name != "laugh_flop")
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(dg)
    eval_me = eval_obj.to_mesh()
    min_z = min((obj.matrix_world @ v.co).z for v in eval_me.vertices)
    eval_obj.to_mesh_clear()
    print(f"CHECK laugh_flop F87 min_z = {min_z:.4f} m")
    if min_z < 0.0:
        lift = -min_z + 0.015
        print(f"  Lifting flat-back Hips Z by +{lift:.4f} m so back never clips floor!")
        arm.animation_data.use_nla = False
        arm.animation_data.action = act_flop
        if hasattr(act_flop, "slots") and len(act_flop.slots) > 0:
            arm.animation_data.action_slot = act_flop.slots[0]
        # Shift local location for F79..F111
        for f, rots, locs, scs, sks in flop_frames:
            if 79 <= f <= 111:
                dx, dy, dz = locs["Hips"]
                pb = arm.pose.bones["Hips"]
                pb.location = world_loc_to_bone_loc(arm, "Hips", dx, dy, dz + lift)
                pb.keyframe_insert(data_path="location", frame=f)
        arm.animation_data.action = None
    for tr in arm.animation_data.nla_tracks:
        tr.mute = False

    reset_pose(arm, obj)
    bpy.context.scene.frame_set(0)
    print("OK Built TRUE 'dash', upgraded 'laugh', and new 'laugh_flop' animations!")


def setup_v3_materials(obj):
    """Setup clean soft-vinyl PBR materials: 2K Albedo + 512 Roughness, NO noisy normal map."""
    me = obj.data
    me.materials.clear()

    albedo_path = BLENDER_DIR / "MilkFrog_Albedo_2k.png"
    rough_path = BLENDER_DIR / "MilkFrog_Roughness_512.png"
    assert albedo_path.exists() and rough_path.exists(), "Run generate_v3_textures.py first!"

    def load_img(path, colorspace="sRGB"):
        img = bpy.data.images.load(str(path), check_existing=False)
        img.colorspace_settings.name = colorspace
        img.pack()
        img.filepath = f"//{path.name}"
        return img

    img_albedo = load_img(albedo_path, "sRGB")
    img_rough = load_img(rough_path, "Non-Color")

    def make_mat(name, rough_val, use_rough_map, specular, coat_w, coat_r, subsurf):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = rough_val
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat_w
            bsdf.inputs["Coat Roughness"].default_value = coat_r
        if "Subsurface Weight" in bsdf.inputs and subsurf > 0:
            bsdf.inputs["Subsurface Weight"].default_value = subsurf
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.025

        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_albedo
        tex_a.location = (-420, 240)
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        if use_rough_map:
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.image = img_rough
            tex_r.location = (-420, -40)
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
        return mat

    mat_skin = make_mat("MilkFrog_Skin", 0.64, True, 0.28, 0.04, 0.40, 0.08)
    mat_eye = make_mat("MilkFrog_Eye", 0.05, False, 0.92, 1.0, 0.02, 0.0)
    mat_mouth = make_mat("MilkFrog_Mouth", 0.30, False, 0.36, 0.12, 0.25, 0.0)

    me.materials.append(mat_skin)   # 0
    me.materials.append(mat_eye)    # 1
    me.materials.append(mat_mouth)  # 2

    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        us = [uv_layer[li].uv[0] for li in poly.loop_indices]
        vs = [uv_layer[li].uv[1] for li in poly.loop_indices]
        au = sum(us) / len(us)
        av = sum(vs) / len(vs)
        if au >= 0.74 and av > 0.50:
            poly.material_index = 1  # Eye
        elif au >= 0.74 and av > 0.20 and av <= 0.50:
            poly.material_index = 2  # Mouth
        else:
            poly.material_index = 0  # Skin + Tail
    me.update()
    print("OK Clean V3 PBR materials assigned (Skin/Eye/Mouth, NO normal map).")


def setup_studio_and_render(obj, arm):
    """Render Standard-color 4-view turnaround + 4 action/expression verification shots."""
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = "PNG"
    # Plan 1 §1.3: Standard color management so studio renders match sRGB #F7C21E faithfully!
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.15

    # Clean old lights/cameras
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA") and o.name.startswith("_V3_"):
            bpy.data.objects.remove(o, do_unlink=True)

    # Neutral bright studio world
    world = scene.world or bpy.data.worlds.new("StudioV3")
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.78, 0.79, 1.0)
        bg.inputs["Strength"].default_value = 0.72

    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    target_c = Vector((0.0, 0.0, 0.76))
    add_area("_V3_Key", (-2.2, -3.2, 2.8), target_c, 220.0, 2.4, (1.0, 0.98, 0.94))
    add_area("_V3_Fill", (2.8, -2.2, 1.9), target_c, 105.0, 3.0, (0.94, 0.97, 1.0))
    add_area("_V3_Rim", (0.4, 3.0, 2.4), target_c, 130.0, 2.0, (1.0, 0.99, 0.95))

    cd = bpy.data.cameras.new("_V3_Cam")
    cd.lens = 58.0
    cam = bpy.data.objects.new("_V3_Cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(loc, aim):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    # 1. Static rest-pose 4-view turnaround (disable NLA so rest pose is 100% pure)
    arm.animation_data.use_nla = False
    obj.data.shape_keys.animation_data.use_nla = False
    reset_pose(arm, obj)
    views = [
        ("front", (0.0, -3.55, 0.86), (0.0, 0.0, 0.74)),
        ("three_quarter", (-2.25, -2.75, 0.90), (0.0, 0.0, 0.74)),
        ("side", (-3.55, 0.0, 0.86), (0.0, 0.0, 0.74)),
        ("back", (0.0, 3.55, 0.86), (0.0, 0.0, 0.74)),
    ]
    for vname, cloc, caim in views:
        aim_cam(cloc, caim)
        scene.render.filepath = str(RENDER_DIR / f"v3_{vname}.png")
        bpy.ops.render.render(write_still=True)

    # 2. Action & Expression Verification Shots!
    arm.animation_data.use_nla = True
    obj.data.shape_keys.animation_data.use_nla = True

    def render_action_frame(act_name, frame, out_name, cloc, caim):
        for tr in arm.animation_data.nla_tracks:
            tr.mute = (tr.name != act_name)
        for tr in obj.data.shape_keys.animation_data.nla_tracks:
            tr.mute = (tr.name != act_name)
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        aim_cam(cloc, caim)
        scene.render.filepath = str(RENDER_DIR / out_name)
        bpy.ops.render.render(write_still=True)

    render_action_frame("dash", 7, "pose_dash.png", (-2.6, -2.1, 0.95), (0.0, 0.0, 0.75))
    render_action_frame("laugh", 43, "pose_laugh_head.png", (-0.85, -2.65, 1.05), (0.0, 0.0, 0.86))
    render_action_frame("laugh_flop", 58, "pose_flop_teeth.png", (-0.75, -2.55, 1.08), (0.0, 0.0, 0.90))
    render_action_frame("laugh_flop", 87, "pose_flop_back.png", (-1.85, -2.35, 1.15), (0.0, 0.25, 0.42))

    # Unmute all NLA tracks and clean studio helper objects before saving
    for tr in arm.animation_data.nla_tracks:
        tr.mute = False
    for tr in obj.data.shape_keys.animation_data.nla_tracks:
        tr.mute = False
    for o in list(bpy.data.objects):
        if o.name.startswith("_V3_"):
            bpy.data.objects.remove(o, do_unlink=True)
    reset_pose(arm, obj)
    scene.frame_set(0)


def export_glb_and_clean_godot(obj, arm):
    """Export clean compact milkfrog.glb & remove legacy bloated 4K/Normal/duplicate textures."""
    ensure_object_mode()
    arm.animation_data.use_nla = True
    obj.data.shape_keys.animation_data.use_nla = True
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = arm

    out_blender_glb = BLENDER_DIR / "milkfrog.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_blender_glb),
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_skins=True,
        export_morph=True,
        export_morph_normal=False,
        export_yup=True,
    )
    print(f"OK Exported {out_blender_glb} ({out_blender_glb.stat().st_size / (1024*1024):.2f} MB)")

    # Save updated milkfrog.blend
    bpy.ops.wm.save_as_mainfile(filepath=str(BLENDER_DIR / "milkfrog.blend"))

    # Copy to godot-demo/models/ and clean bloated legacy textures (Plan 1 §5.4 P1!)
    shutil.copy2(out_blender_glb, GODOT_MODELS_DIR / "milkfrog.glb")
    garbage_globs = [
        "milkfrog_MilkFrog_Albedo.png*",
        "milkfrog_MilkFrog_Albedo_2k.png*",
        "milkfrog_MilkFrog_Normal*.png*",
        "milkfrog_MilkFrog_Roughness*.png*",
        "milkfrog_skin.png*",
    ]
    removed = 0
    for pat in garbage_globs:
        for f in GODOT_MODELS_DIR.glob(pat):
            f.unlink(missing_ok=True)
            removed += 1
    print(f"OK Synced milkfrog.glb to godot-demo/models/ & removed {removed} legacy redundant files.")


def main():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    cur_blend = BLENDER_DIR / "milkfrog.blend"
    bak_v2 = BACKUP_DIR / "milkfrog_v2.blend"
    if cur_blend.exists() and not bak_v2.exists():
        shutil.copy2(cur_blend, bak_v2)

    assert SRC_PRE_V2.exists(), f"Missing clean base file {SRC_PRE_V2}"
    bpy.ops.wm.open_mainfile(filepath=str(SRC_PRE_V2))

    obj = bpy.data.objects["MilkFrog_Surface"]
    arm = bpy.data.objects["MilkFrog_Rig"]

    # Ensure MilkFrog_Surface object transform is clean identity (parented to MilkFrog_Rig)
    # Note: keep obj.matrix_world as-is if animations rely on it; inspect confirms obj is deformed by Armature
    refine_base_geometry(obj, arm)
    saved_sk_nla, _ = add_tail_mesh(obj)
    subdivide_preserving_all(obj, saved_sk_nla, levels=1)
    add_v3_bones_and_weights(obj, arm)
    build_v3_shape_keys(obj)
    build_v3_animations(obj, arm)
    setup_v3_materials(obj)
    setup_studio_and_render(obj, arm)
    export_glb_and_clean_godot(obj, arm)
    print("ALL V3 MODEL & ANIMATION STEPS COMPLETE!")


if __name__ == "__main__":
    main()
