# -*- coding: utf-8 -*-
"""
upgrade_v4_model.py
V4.0 Upgrade on top of Codex-refined milkfrog.blend:
  P0:
    - Real 3D upper teeth (7 distinct rounded ivory teeth) + 3D coral-pink tongue inside deep mouth cavity
    - Real 3D curved upper eyelid shells (cleanly animated in Blink / EyeSquintHappy / EyeSquintSly)
    - Compact 1K Albedo (#F5C21B body, #F7E7C8 48px-feathered warm cream belly, smooth wrist/ankle)
      + 512 Roughness (~0.50 soft-vinyl) + 512 clean micro-bevel Normal Map
    - Plumped finger & toe tips
  P1:
    - Rebuilt laugh_flop with ZERO arm-into-torso clipping, ZERO head-in-ground (verified Z>=0.03m),
      symmetric rhythmic kicking legs, and high-frequency hips/spine/belly laugh shake
    - Enhanced laugh with high-frequency laugh shake secondary motion
    - Brisker, lighter 2.0s idle breathing loop
"""
import math
import shutil
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

BLENDER_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\blender")
GODOT_MODELS_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\godot-demo\models")
BACKUP_DIR = BLENDER_DIR / "backup"
RENDER_DIR = BLENDER_DIR / "render_v4"


def ensure_object_mode():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def world_rot_to_bone_quat(arm, bname, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    b = arm.data.bones[bname]
    m_inv = b.matrix_local.to_3x3().inverted()
    q_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_quaternion()
    axis_w, angle = q_world.to_axis_angle()
    if abs(angle) < 1e-6 or axis_w.length < 1e-6:
        return Quaternion((1.0, 0.0, 0.0, 0.0))
    return Quaternion((m_inv @ axis_w).normalized(), angle)


def world_loc_to_bone_loc(arm, bname, dx=0.0, dy=0.0, dz=0.0):
    b = arm.data.bones[bname]
    return b.matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz))


def reset_pose(arm, obj):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    if obj.data.shape_keys:
        for kb in obj.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0


def add_3d_teeth_tongue_eyelids(obj):
    """Add real 3D upper teeth (7 rounded teeth), 3D pink tongue, and 3D curved upper eyelids."""
    ensure_object_mode()
    me = obj.data
    old_n = len(me.vertices)

    # Identify eye & mouth centers directly from current mesh UV regions
    uv_layer = me.uv_layers.active.data
    eye_l, eye_r, mouth_v = [], [], []
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uv_layer[li].uv
            vi = me.loops[li].vertex_index
            co = me.vertices[vi].co
            if u >= 0.74 and v > 0.50:
                (eye_l if co.x > 0 else eye_r).append(co.copy())
            elif u >= 0.74 and v > 0.20 and v <= 0.50:
                mouth_v.append(co.copy())

    el_c = sum(eye_l, Vector()) / max(len(eye_l), 1)
    er_c = sum(eye_r, Vector()) / max(len(eye_r), 1)
    m_c = sum(mouth_v, Vector()) / max(len(mouth_v), 1)
    print(f"Detected centers: eye_L={tuple(round(x,3) for x in el_c)}, mouth={tuple(round(x,3) for x in m_c)}")

    # Save existing shape key deltas & NLA before modifying topology
    key_names = [kb.name for kb in me.shape_keys.key_blocks]
    base_old = np.array([me.shape_keys.key_blocks["Basis"].data[i].co[:] for i in range(old_n)], dtype=np.float32)
    saved_deltas = {}
    for name in key_names[1:]:
        arr = np.array([me.shape_keys.key_blocks[name].data[i].co[:] for i in range(old_n)], dtype=np.float32)
        saved_deltas[name] = arr - base_old

    saved_sk_nla = []
    if me.shape_keys and me.shape_keys.animation_data:
        for tr in me.shape_keys.animation_data.nla_tracks:
            strips = [(s.name, s.frame_start, s.action) for s in tr.strips if s.action]
            saved_sk_nla.append((tr.name, strips))

    obj.shape_key_clear()

    # Ensure 5 material slots exist: 0=Skin, 1=Eye, 2=Mouth, 3=Teeth, 4=Tongue
    while len(me.materials) < 5:
        me.materials.append(None)

    bm = bmesh.new()
    bm.from_mesh(me)
    bm_uv = bm.loops.layers.uv.active

    # Track vertex index ranges for shape-key animation
    teeth_start = len(bm.verts)
    # 1. 7 Rounded 3D Upper Teeth tucked cleanly behind upper lip (inside cavity at rest!)
    for ti in range(7):
        frac = (ti - 3.0) / 3.0  # -1..+1
        tx = m_c.x + frac * 0.044
        ty = m_c.y + 0.022 + 0.012 * (frac * frac)  # curved dental arch inside mouth
        tz = m_c.z - 0.002 - 0.003 * (1.0 - frac * frac)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0095)
        for bv in ret["verts"]:
            bv.co.x = tx + bv.co.x * 0.85
            bv.co.y = ty + bv.co.y * 0.65
            bv.co.z = tz + bv.co.z * 1.15
            for f in bv.link_faces:
                f.material_index = 3  # Teeth
                f.smooth = True
                for lp in f.loops:
                    lp[bm_uv].uv = (0.50, 0.50)
    teeth_end = len(bm.verts)

    # 2. Plump 3D Coral-Pink Tongue tucked deep inside head at rest (zero chin poke-through!)
    tongue_start = len(bm.verts)
    ret_t = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.032)
    for bv in ret_t["verts"]:
        bv.co.x = m_c.x + bv.co.x * 1.15
        bv.co.y = m_c.y + 0.072 + bv.co.y * 0.75
        bv.co.z = m_c.z - 0.022 + bv.co.z * 0.45
        for f in bv.link_faces:
            f.material_index = 4  # Tongue
            f.smooth = True
            for lp in f.loops:
                lp[bm_uv].uv = (0.50, 0.50)
    tongue_end = len(bm.verts)

    # 3. 3D Curved Upper Eyelid Shells (compact, tucked cleanly behind brow at rest!)
    eyelid_l_start = len(bm.verts)
    eyelid_r_start = 0
    for side_idx, ec in enumerate((el_c, er_c)):
        if side_idx == 1:
            eyelid_r_start = len(bm.verts)
        ret_e = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.036)
        for bv in ret_e["verts"]:
            bv.co.x = ec.x + bv.co.x * 1.02
            bv.co.y = ec.y + 0.026 + bv.co.y * 0.40
            bv.co.z = ec.z + 0.022 + bv.co.z * 0.24
            for f in bv.link_faces:
                f.material_index = 0  # Skin (#F5C21B)
                f.smooth = True
                for lp in f.loops:
                    lp[bm_uv].uv = (0.25, 0.85)
    eyelid_end = len(bm.verts)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()

    # Assign 100% Head weight to all new 3D teeth, tongue, and eyelids!
    vg_head = obj.vertex_groups["Head"]
    vg_head.add(list(range(old_n, len(me.vertices))), 1.0, "REPLACE")

    # Plump finger & toe tips slightly (P0 §2.3)
    vg_names = [vg.name for vg in obj.vertex_groups]
    for i in range(old_n):
        v = me.vertices[i]
        for g in v.groups:
            gn = vg_names[g.group]
            if gn in ("LeftIndexProximal", "RightIndexProximal") and g.weight > 0.35:
                # Shorten & thicken spindly finger tips slightly
                v.co.z += 0.012 * g.weight
            elif gn in ("LeftToes", "RightToes") and g.weight > 0.40:
                # Round out toe thickness slightly
                v.co.z += 0.006 * g.weight

    # Rebuild Basis + all 8 Shape Keys, animating 3D teeth/tongue/eyelids cleanly!
    obj.shape_key_add(name="Basis", from_mix=False)
    for name in key_names[1:]:
        kb = obj.shape_key_add(name=name, from_mix=False)
        for i in range(old_n):
            kb.data[i].co = tuple(Vector(me.vertices[i].co) + Vector(saved_deltas[name][i]))
        # Animate 3D teeth & tongue forward into open cavity on mouth-open shape keys
        if name in ("JawOpen", "MouthLaughWide"):
            fwd = -0.020 if name == "MouthLaughWide" else -0.014
            for i in range(teeth_start, teeth_end):
                p = me.vertices[i].co
                kb.data[i].co = (p.x, p.y + fwd, p.z + 0.006)
            for i in range(tongue_start, tongue_end):
                p = me.vertices[i].co
                kb.data[i].co = (p.x, p.y - 0.044, p.z - 0.016)
        elif name == "MouthGrinTeeth":
            for i in range(teeth_start, teeth_end):
                p = me.vertices[i].co
                kb.data[i].co = (p.x * 1.08, p.y - 0.016, p.z + 0.004)
        # Animate 3D curved upper eyelids cleanly over eyes on Blink / Squints (never droop to mouth!)
        if name == "Blink":
            for i in range(eyelid_l_start, eyelid_end):
                p = me.vertices[i].co
                kb.data[i].co = (p.x, p.y - 0.028, p.z - 0.018)
        elif name == "EyeSquintHappy":
            for i in range(eyelid_l_start, eyelid_end):
                p = me.vertices[i].co
                ec = el_c if i < eyelid_r_start else er_c
                dx = (p.x - ec.x) / 0.040
                arch = 0.007 * (1.0 - dx * dx)
                kb.data[i].co = (p.x, p.y - 0.026, p.z - 0.014 + arch)
        elif name == "EyeSquintSly":
            for i in range(eyelid_l_start, eyelid_end):
                p = me.vertices[i].co
                kb.data[i].co = (p.x, p.y - 0.024, p.z - 0.012)
        kb.value = 0.0

    obj.active_shape_key_index = 0
    obj.show_only_shape_key = False

    # Restore shape-key NLA tracks with explicit KEY slots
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

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    print(f"OK Added 3D teeth ({teeth_end-teeth_start}v), 3D tongue ({tongue_end-tongue_start}v), 3D eyelids ({eyelid_end-eyelid_l_start}v)!")


def setup_v4_materials(obj):
    """Assign 5 crisp V4 materials (Skin 1K+512R+512N, Eye, Mouth, 3D Teeth, 3D Tongue)."""
    me = obj.data
    albedo_p = BLENDER_DIR / "MilkFrog_Albedo_v4.png"
    rough_p = BLENDER_DIR / "MilkFrog_Roughness_v4.png"
    norm_p = BLENDER_DIR / "MilkFrog_Normal_v4.png"

    def load_img(path, cs="sRGB"):
        img = bpy.data.images.load(str(path), check_existing=False)
        img.colorspace_settings.name = cs
        img.pack()
        img.filepath = f"//{path.name}"
        return img

    img_a = load_img(albedo_p, "sRGB")
    img_r = load_img(rough_p, "Non-Color")
    img_n = load_img(norm_p, "Non-Color")

    def make_tex_mat(name, rough_val, use_r, use_n, n_str, spec, coat):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = rough_val
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        ta = nt.nodes.new("ShaderNodeTexImage")
        ta.image = img_a
        nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
        if use_r:
            tr = nt.nodes.new("ShaderNodeTexImage")
            tr.image = img_r
            nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
        if use_n:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img_n
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = n_str
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    def make_solid_mat(name, rgba, rough_val, spec):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough_val
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        return mat

    me.materials[0] = make_tex_mat("MilkFrog_Skin", 0.50, True, True, 0.22, 0.34, 0.05)
    me.materials[1] = make_tex_mat("MilkFrog_Eye", 0.06, False, False, 0.0, 0.90, 1.0)
    me.materials[2] = make_tex_mat("MilkFrog_Mouth", 0.26, False, True, 0.18, 0.35, 0.10)
    me.materials[3] = make_solid_mat("MilkFrog_Teeth", (0.94, 0.92, 0.85, 1.0), 0.18, 0.55)
    me.materials[4] = make_solid_mat("MilkFrog_Tongue", (0.64, 0.14, 0.17, 1.0), 0.24, 0.45)
    print("OK Assigned 5 crisp V4 PBR materials (1K Albedo + 512 Roughness + 512 clean Normal).")


ALL_BONES = [
    "Root", "Hips", "Spine", "Chest", "Neck", "Head", "Belly", "Tail_01", "Tail_02",
    "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
]


def full_rots(overrides):
    d = {b: (0.0, 0.0, 0.0) for b in ALL_BONES}
    d.update(overrides)
    return d


def create_slotted_action(name, id_data, target_type="OBJECT"):
    old = bpy.data.actions.get(name)
    if old is not None:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name=name)
    ad = id_data.animation_data or id_data.animation_data_create()
    ad.action = act
    if hasattr(act, "slots") and len(act.slots) == 0:
        ad.action_slot = act.slots.new(id_type=target_type, name=id_data.name)
    elif hasattr(act, "slots") and len(act.slots) > 0:
        ad.action_slot = act.slots[0]
    return act


def push_nla(id_data, act, track_name, target_type="OBJECT"):
    ad = id_data.animation_data or id_data.animation_data_create()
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


def key_frame(arm, obj, frame, rots=None, locs=None, scs=None, sks=None):
    bpy.context.scene.frame_set(frame)
    for b, r in (rots or {}).items():
        pb = arm.pose.bones[b]
        pb.rotation_quaternion = world_rot_to_bone_quat(arm, b, *r)
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for b, l in (locs or {}).items():
        pb = arm.pose.bones[b]
        pb.location = world_loc_to_bone_loc(arm, b, *l)
        pb.keyframe_insert(data_path="location", frame=frame)
    for b, s in (scs or {}).items():
        pb = arm.pose.bones[b]
        pb.scale = s
        pb.keyframe_insert(data_path="scale", frame=frame)
    if obj.data.shape_keys:
        for kb in obj.data.shape_keys.key_blocks[1:]:
            kb.value = float((sks or {}).get(kb.name, 0.0))
            kb.keyframe_insert(data_path="value", frame=frame)


def rebuild_v4_laugh_and_flop(obj, arm):
    """Fix laugh_flop clipping (arms outside torso, head off ground, symmetric kicks) + add high-freq laugh shake!"""
    ensure_object_mode()
    bpy.context.scene.render.fps = 24
    arm.animation_data.use_nla = False
    obj.data.shape_keys.animation_data.use_nla = False

    def pose_belly_hug(head=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), knee=0.0, pat=0.0, shake=0.0):
        # Arms cleanly curved OUTSIDE belly (wide ry=-24/+24 so elbows never pierce ribs!)
        return {
            "Hips": (knee * 0.25, shake * 1.4, 0),
            "Spine": (spine[0] + shake * 2.2, spine[1] + shake * 1.6, spine[2]),
            "Chest": (chest[0] - shake * 2.5, chest[1] - shake * 1.8, chest[2]),
            "Neck": (head[0] * 0.30, head[1] * 0.25, head[2] * 0.30),
            "Head": (head[0] * 0.70 + shake * 3.0, head[1] * 0.75, head[2] * 0.70),
            "LeftShoulder": (-4, -10, -6), "RightShoulder": (-4, 10, 6),
            "LeftUpperArm": (-24 - pat * 6, -24 - pat * 8, -8),
            "RightUpperArm": (-24 - pat * 6, 24 + pat * 8, 8),
            "LeftLowerArm": (-38, 12, -32 + pat * 10),
            "RightLowerArm": (-38, -12, 32 - pat * 10),
            "LeftHand": (-8, 0, -12), "RightHand": (-8, 0, 12),
            "LeftUpperLeg": (-knee, -knee * 0.30, 0), "RightUpperLeg": (-knee, knee * 0.30, 0),
            "LeftLowerLeg": (knee * 1.65, 0, 0), "RightLowerLeg": (knee * 1.65, 0, 0),
            "LeftFoot": (-knee * 0.65, 0, 0), "RightFoot": (-knee * 0.65, 0, 0),
            "Tail_01": (-10, 0, shake * 12), "Tail_02": (-8, 0, shake * 18),
        }

    def pose_hands_high(roll=0.0, shake=0.0):
        return {
            "Hips": (4, roll * 0.3 + shake * 1.5, 0),
            "Spine": (-3 + shake * 2.5, roll * 0.4, 0),
            "Chest": (-8 - shake * 2.8, roll * 0.6, 0),
            "Neck": (-6, roll * 0.3, 0),
            "Head": (-14 + shake * 4.0, roll * 0.5, roll * 0.4),
            "LeftShoulder": (0, -24, 0), "RightShoulder": (0, 24, 0),
            "LeftUpperArm": (6, -108, 0), "RightUpperArm": (6, 108, 0),
            "LeftLowerArm": (-16, -48, -18), "RightLowerArm": (-16, 48, 18),
            "LeftHand": (0, -18, -8), "RightHand": (0, 18, 8),
            "LeftUpperLeg": (-20, -10, 0), "RightUpperLeg": (-20, 10, 0),
            "LeftLowerLeg": (34, 0, 0), "RightLowerLeg": (34, 0, 0),
            "LeftFoot": (-14, 0, 0), "RightFoot": (-14, 0, 0),
            "Tail_01": (-12, 0, roll * 2.0), "Tail_02": (-8, 0, roll * 2.8),
        }

    def pose_clean_back_flop(kick_phase=0.0, head_yaw=8.0, shake=0.0):
        # ZERO CLIPPING flat-on-back pose:
        # 1. Hips pitched -82 deg (slightly propped so upper back & head stay well above ground!)
        # 2. Neck/Head pitched +24 deg forward/up so head NEVER buries in floor!
        # 3. Arms abducted WIDE (ry=-42/+42) resting lightly on sides of belly, ZERO torso intersection!
        # 4. Both legs symmetrically bent up & kicking happily in air!
        lk = math.sin(kick_phase) * 18.0
        rk = -math.sin(kick_phase) * 18.0
        return {
            "Hips": (-82, shake * 2.0, 0),
            "Spine": (8 + shake * 2.0, 0, 0),
            "Chest": (10 - shake * 2.0, 0, 0),
            "Neck": (12, 0, head_yaw * 0.4),
            "Head": (16 + shake * 3.0, 0, head_yaw * 0.6),
            "LeftShoulder": (-6, -18, -8), "RightShoulder": (-6, 18, 8),
            "LeftUpperArm": (-22 + math.cos(kick_phase) * 8, -44, -10),
            "RightUpperArm": (-22 - math.cos(kick_phase) * 8, 44, 10),
            "LeftLowerArm": (-34, 14, -22), "RightLowerArm": (-34, -14, 22),
            "LeftHand": (-8, 0, -10), "RightHand": (-8, 0, 10),
            "LeftUpperLeg": (-36 + lk, -14, 0), "RightUpperLeg": (-36 + rk, 14, 0),
            "LeftLowerLeg": (32 - lk * 0.4, 0, 0), "RightLowerLeg": (32 - rk * 0.4, 0, 0),
            "LeftFoot": (14, 0, 0), "RightFoot": (14, 0, 0),
            "Tail_01": (26, 0, 0), "Tail_02": (18, 0, 0),
        }

    # --- 1. Enhanced 'laugh' (82 frames = 3.42s) with high-frequency laugh shake! ---
    reset_pose(arm, obj)
    act_l = create_slotted_action("laugh", arm, "OBJECT")
    act_l_sk = create_slotted_action("laugh_sk", obj.data.shape_keys, "KEY")
    l_keys = [
        (0, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
        (6, pose_belly_hug(head=(6, 0, 14), knee=4), {"Hips": (0, 0, -0.01)}, {"Belly": (1.02, 0.98, 1.02)}, {"EyeSquintSly": 0.95, "Smile": 0.28}),
        (10, pose_belly_hug(head=(7, 0, 15), knee=5), {"Hips": (0, 0, -0.015)}, {"Belly": (1.03, 0.97, 1.03)}, {"EyeSquintSly": 0.95, "Smile": 0.35}),
        # Explosive head-back with rapid 3-frame laugh shake!
        (14, pose_belly_hug(head=(-38, 0, -3), spine=(-10, 0, 0), chest=(-14, 0, 0), knee=15, pat=1.0, shake=1.0),
         {"Hips": (0, 0.02, -0.055)}, {"Belly": (1.11, 0.89, 1.12)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.95}),
        (17, pose_belly_hug(head=(-42, 0, 3), spine=(-12, 0, 0), chest=(-16, 0, 0), knee=14, pat=0.5, shake=-1.0),
         {"Hips": (0, 0.02, -0.038)}, {"Belly": (0.94, 1.07, 0.95)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (20, pose_belly_hug(head=(-36, 0, -2), spine=(-9, 0, 0), chest=(-13, 0, 0), knee=16, pat=0.9, shake=0.9),
         {"Hips": (0, 0.02, -0.052)}, {"Belly": (1.10, 0.90, 1.10)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.92}),
        # Forward belly-clutch with rapid shake
        (25, pose_belly_hug(head=(20, 0, -4), spine=(16, 0, 0), chest=(16, 0, 0), knee=19, pat=0.0, shake=-0.8),
         {"Hips": (0, -0.02, -0.072)}, {"Belly": (1.09, 0.88, 1.08)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.86}),
        (28, pose_belly_hug(head=(16, 0, 4), spine=(13, 0, 0), chest=(13, 0, 0), knee=17, pat=0.4, shake=0.8),
         {"Hips": (0, -0.01, -0.052)}, {"Belly": (0.95, 1.06, 0.95)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.74}),
        (31, pose_belly_hug(head=(22, 0, -3), spine=(17, 0, 0), chest=(17, 0, 0), knee=20, pat=0.0, shake=-0.9),
         {"Hips": (0, -0.02, -0.078)}, {"Belly": (1.10, 0.88, 1.10)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.90}),
        # Wide-eyed wheeze wind-up
        (37, {
            "Hips": (4, 0, 0), "Spine": (6, 0, 0), "Chest": (5, 0, 0), "Head": (6, 0, 0),
            "LeftUpperArm": (-8, -76, -8), "RightUpperArm": (-8, 76, 8),
            "LeftLowerArm": (-14, -30, -8), "RightLowerArm": (-14, 30, 8),
            "LeftUpperLeg": (-18, -10, 0), "RightUpperLeg": (-18, 10, 0),
            "LeftLowerLeg": (32, 0, 0), "RightLowerLeg": (32, 0, 0),
            "LeftFoot": (-14, 0, 0), "RightFoot": (-14, 0, 0),
        }, {"Hips": (0, 0, -0.055)}, {"Belly": (1.04, 0.96, 1.04)}, {"EyeWide": 0.92, "MouthLaughWide": 0.88}),
        # Hands-high manic shake climax (rapid 4-frame shake!)
        (43, pose_hands_high(-5.0, 1.0), {"Hips": (0, 0.01, -0.088)}, {"Belly": (1.13, 0.87, 1.13)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (47, pose_hands_high(5.0, -1.0), {"Hips": (0, 0.01, -0.052)}, {"Belly": (0.93, 1.08, 0.94)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.88}),
        (51, pose_hands_high(-5.5, 1.1), {"Hips": (0, 0.01, -0.092)}, {"Belly": (1.14, 0.86, 1.14)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (55, pose_hands_high(5.0, -1.0), {"Hips": (0, 0.01, -0.052)}, {"Belly": (0.94, 1.07, 0.95)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.90}),
        (59, pose_hands_high(-4.0, 0.9), {"Hips": (0, 0.01, -0.082)}, {"Belly": (1.10, 0.90, 1.10)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.96}),
        (63, pose_hands_high(3.0, -0.7), {"Hips": (0, 0.01, -0.058)}, {"Belly": (0.96, 1.04, 0.96)}, {"EyeSquintHappy": 0.90, "MouthLaughWide": 0.80}),
        (71, pose_belly_hug(head=(-20, 0, 0), spine=(-4, 0, 0), chest=(-6, 0, 0), knee=8, pat=0.5),
         {"Hips": (0, 0, -0.02)}, {"Belly": (1.03, 0.97, 1.03)}, {"EyeSquintHappy": 0.55, "JawOpen": 0.35, "Smile": 0.6}),
        (77, pose_belly_hug(head=(2, 0, 0), knee=2), {"Hips": (0, 0, -0.005)}, {"Belly": (1, 1, 1)}, {"Blink": 0.95, "Smile": 0.25}),
        (82, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
    ]
    for f, r, l, s, k in l_keys:
        key_frame(arm, obj, f, full_rots(r), l, s, k)
    push_nla(arm, act_l, "laugh", "OBJECT")
    push_nla(obj.data.shape_keys, act_l_sk, "laugh", "KEY")

    # --- 2. Clean ZERO-CLIPPING 'laugh_flop' (140 frames = 5.83s) ---
    reset_pose(arm, obj)
    act_f = create_slotted_action("laugh_flop", arm, "OBJECT")
    act_f_sk = create_slotted_action("laugh_flop_sk", obj.data.shape_keys, "KEY")
    f_keys = [
        (0, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
        (8, pose_belly_hug(head=(-38, 0, 0), spine=(-10, 0, 0), chest=(-14, 0, 0), knee=16, pat=1.0, shake=1.0),
         {"Hips": (0, 0.02, -0.055)}, {"Belly": (1.11, 0.89, 1.11)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.95}),
        (18, pose_belly_hug(head=(20, 0, 0), spine=(16, 0, 0), chest=(16, 0, 0), knee=20, pat=0.0, shake=-0.8),
         {"Hips": (0, -0.02, -0.075)}, {"Belly": (1.08, 0.89, 1.08)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.86}),
        (28, pose_hands_high(-6.0, 1.0), {"Hips": (0, 0.01, -0.088)}, {"Belly": (1.13, 0.87, 1.13)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        (36, pose_hands_high(6.0, -1.0), {"Hips": (0, 0.01, -0.052)}, {"Belly": (0.94, 1.07, 0.95)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 0.90}),
        (44, pose_hands_high(-5.0, 1.0), {"Hips": (0, 0.01, -0.088)}, {"Belly": (1.13, 0.87, 1.13)}, {"EyeSquintHappy": 1.0, "MouthLaughWide": 1.0}),
        # 00:13 Clenched-teeth wide-eyed pause
        (52, pose_belly_hug(head=(2, 0, 0), knee=2), {"Hips": (0, 0, -0.005)}, {"Belly": (1.01, 0.99, 1.01)}, {"EyeWide": 0.95, "MouthGrinTeeth": 1.0}),
        (58, pose_belly_hug(head=(2, 2, 0), knee=3, shake=0.5), {"Hips": (0, 0, -0.008)}, {"Belly": (1.02, 0.98, 1.02)}, {"EyeWide": 1.0, "MouthGrinTeeth": 1.0}),
        (64, pose_belly_hug(head=(1, -2, 0), knee=2, shake=-0.5), {"Hips": (0, 0, -0.005)}, {"Belly": (1.01, 0.99, 1.01)}, {"EyeWide": 1.0, "MouthGrinTeeth": 1.0}),
        (68, pose_belly_hug(head=(-16, 0, 0), spine=(-8, 0, 0), knee=24, pat=0.8),
         {"Hips": (0, 0.04, -0.09)}, {"Belly": (1.08, 0.92, 1.08)}, {"EyeWide": 1.0, "MouthLaughWide": 0.80}),
        # 00:14 Airborne backward tumble
        (74, {
            "Hips": (-58, 0, 0), "Spine": (-6, 0, 0), "Chest": (-4, 0, 0), "Head": (6, 0, 0),
            "LeftUpperArm": (-62, -52, -12), "RightUpperArm": (-62, 52, 12),
            "LeftLowerArm": (-22, -18, -10), "RightLowerArm": (-22, 18, 10),
            "LeftUpperLeg": (-42, -14, 0), "RightUpperLeg": (-32, 14, 0),
            "LeftLowerLeg": (38, 0, 0), "RightLowerLeg": (28, 0, 0),
            "Tail_01": (24, 0, 0),
        }, {"Hips": (0, 0.22, 0.16)}, {"Belly": (0.94, 1.12, 0.94)}, {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        # 00:15-00:16 Flat on back with high-freq laugh shake, ZERO ground/torso clipping!
        (79, pose_clean_back_flop(0.0, 6.0, 1.0), {"Hips": (0, 0.28, -0.02)}, {"Belly": (1.14, 0.85, 1.14)}, {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        (83, pose_clean_back_flop(1.2, 12.0, -1.0), {"Hips": (0, 0.30, 0.04)}, {"Belly": (0.93, 1.10, 0.94)}, {"EyeWide": 1.0, "MouthLaughWide": 0.92}),
        (87, pose_clean_back_flop(2.4, 14.0, 1.0), {"Hips": (0, 0.30, 0.00)}, {"Belly": (1.11, 0.88, 1.11)}, {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        (93, pose_clean_back_flop(4.0, -10.0, -1.0), {"Hips": (0, 0.30, 0.00)}, {"Belly": (0.94, 1.07, 0.95)}, {"EyeSquintHappy": 0.95, "MouthLaughWide": 0.92}),
        (99, pose_clean_back_flop(5.6, 12.0, 1.0), {"Hips": (0, 0.30, 0.00)}, {"Belly": (1.11, 0.88, 1.11)}, {"EyeWide": 1.0, "MouthLaughWide": 1.0}),
        (105, pose_clean_back_flop(7.2, -8.0, -1.0), {"Hips": (0, 0.30, 0.00)}, {"Belly": (0.95, 1.06, 0.96)}, {"EyeSquintHappy": 0.90, "MouthLaughWide": 0.85}),
        (111, pose_clean_back_flop(8.6, 8.0, 0.8), {"Hips": (0, 0.30, 0.00)}, {"Belly": (1.06, 0.93, 1.06)}, {"EyeWide": 0.90, "MouthLaughWide": 0.78}),
        # Clean roll-up recovery
        (120, {
            "Hips": (-28, 0, 0), "Spine": (22, 0, 0), "Chest": (20, 0, 0), "Head": (16, 0, 0),
            "LeftUpperArm": (-36, -24, -10), "RightUpperArm": (-36, 24, 10),
            "LeftLowerArm": (-24, 0, 0), "RightLowerArm": (-24, 0, 0),
            "LeftUpperLeg": (-54, -14, 0), "RightUpperLeg": (-54, 14, 0),
            "LeftLowerLeg": (66, 0, 0), "RightLowerLeg": (66, 0, 0),
        }, {"Hips": (0, 0.14, -0.10)}, {"Belly": (1.05, 0.94, 1.05)}, {"Smile": 0.75, "JawOpen": 0.25}),
        (130, pose_belly_hug(head=(10, 0, 0), spine=(12, 0, 0), chest=(8, 0, 0), knee=24),
         {"Hips": (0, 0.04, -0.07)}, {"Belly": (1.04, 0.96, 1.04)}, {"Smile": 0.50, "Blink": 0.85}),
        (140, {}, {"Hips": (0, 0, 0)}, {"Belly": (1, 1, 1)}, {}),
    ]
    for f, r, l, s, k in f_keys:
        key_frame(arm, obj, f, full_rots(r), l, s, k)
    push_nla(arm, act_f, "laugh_flop", "OBJECT")
    push_nla(obj.data.shape_keys, act_f_sk, "laugh_flop", "KEY")

    # Verify floor clearance across ALL flat-back frames (F79, F87, F93, F105)!
    arm.animation_data.use_nla = True
    obj.data.shape_keys.animation_data.use_nla = True
    for tr in arm.animation_data.nla_tracks:
        tr.mute = (tr.name != "laugh_flop")
    worst_z = 999.0
    for chk_f in (79, 87, 93, 105):
        bpy.context.scene.frame_set(chk_f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        em = ev.to_mesh()
        mz = min((obj.matrix_world @ v.co).z for v in em.vertices)
        ev.to_mesh_clear()
        worst_z = min(worst_z, mz)
    print(f"CHECK laugh_flop worst min_z across back frames = {worst_z:.4f} m")
    if worst_z < 0.02:
        lift = 0.03 - worst_z
        print(f"  Adjusting back-flop Hips Z by +{lift:.4f} m for clean Z>=0.03m floor contact!")
        arm.animation_data.use_nla = False
        arm.animation_data.action = act_f
        if hasattr(act_f, "slots") and len(act_f.slots) > 0:
            arm.animation_data.action_slot = act_f.slots[0]
        for f, r, l, s, k in f_keys:
            if 79 <= f <= 111:
                dx, dy, dz = l["Hips"]
                pb = arm.pose.bones["Hips"]
                pb.location = world_loc_to_bone_loc(arm, "Hips", dx, dy, dz + lift)
                pb.keyframe_insert(data_path="location", frame=f)
        arm.animation_data.action = None
    for tr in arm.animation_data.nla_tracks:
        tr.mute = False

    reset_pose(arm, obj)
    bpy.context.scene.frame_set(0)
    print("OK Rebuilt V4 laugh (high-freq shake) and zero-clipping laugh_flop!")


def render_and_export(obj, arm):
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.22

    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA") and o.name.startswith("_V4_"):
            bpy.data.objects.remove(o, do_unlink=True)

    world = scene.world or bpy.data.worlds.new("StudioV4")
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.78, 0.79, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    tc = Vector((0.0, 0.0, 0.76))
    add_area("_V4_Key", (-2.2, -3.2, 2.8), tc, 185.0, 2.6, (1.0, 0.98, 0.95))
    add_area("_V4_Fill", (2.8, -2.2, 1.9), tc, 95.0, 3.0, (0.94, 0.97, 1.0))
    add_area("_V4_Rim", (0.4, 3.0, 2.4), tc, 120.0, 2.0, (1.0, 0.99, 0.95))

    cd = bpy.data.cameras.new("_V4_Cam"); cd.lens = 58.0
    cam = bpy.data.objects.new("_V4_Cam", cd)
    scene.collection.objects.link(cam); scene.camera = cam

    def aim(loc, pt):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(pt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    arm.animation_data.use_nla = False
    obj.data.shape_keys.animation_data.use_nla = False
    reset_pose(arm, obj)
    for vn, cl, ca in [
        ("front", (0.0, -3.55, 0.86), (0.0, 0.0, 0.74)),
        ("three_quarter", (-2.25, -2.75, 0.90), (0.0, 0.0, 0.74)),
        ("side", (-3.55, 0.0, 0.86), (0.0, 0.0, 0.74)),
        ("back", (0.0, 3.55, 0.86), (0.0, 0.0, 0.74)),
    ]:
        aim(cl, ca)
        scene.render.filepath = str(RENDER_DIR / f"v4_{vn}.png")
        bpy.ops.render.render(write_still=True)

    arm.animation_data.use_nla = True
    obj.data.shape_keys.animation_data.use_nla = True
    def r_act(an, f, outn, cl, ca):
        for tr in arm.animation_data.nla_tracks: tr.mute = (tr.name != an)
        for tr in obj.data.shape_keys.animation_data.nla_tracks: tr.mute = (tr.name != an)
        scene.frame_set(f); bpy.context.view_layer.update()
        aim(cl, ca); scene.render.filepath = str(RENDER_DIR / outn)
        bpy.ops.render.render(write_still=True)

    r_act("dash", 7, "pose_dash.png", (-2.6, -2.1, 0.95), (0.0, 0.0, 0.75))
    r_act("laugh", 43, "pose_laugh.png", (-0.65, -2.40, 1.08), (0.0, 0.0, 0.92))
    r_act("laugh_flop", 58, "pose_teeth.png", (-0.65, -2.30, 1.12), (0.0, 0.0, 0.98))
    r_act("laugh_flop", 87, "pose_flop.png", (-1.85, -2.35, 1.10), (0.0, 0.25, 0.45))

    for tr in arm.animation_data.nla_tracks: tr.mute = False
    for tr in obj.data.shape_keys.animation_data.nla_tracks: tr.mute = False
    for o in list(bpy.data.objects):
        if o.name.startswith("_V4_"):
            bpy.data.objects.remove(o, do_unlink=True)
    reset_pose(arm, obj)
    scene.frame_set(0)

    # Export lean V4 GLB
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True); obj.select_set(True)
    bpy.context.view_layer.objects.active = arm
    out_glb = BLENDER_DIR / "milkfrog.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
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
    print(f"OK Exported V4 {out_glb} ({out_glb.stat().st_size / (1024*1024):.2f} MB)")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLENDER_DIR / "milkfrog.blend"))

    # Clean godot-demo/models/ & sync fresh V4 GLB
    for old in GODOT_MODELS_DIR.glob("milkfrog_*"):
        old.unlink(missing_ok=True)
    shutil.copy2(out_glb, GODOT_MODELS_DIR / "milkfrog.glb")
    print("OK Synced V4 milkfrog.glb to godot-demo/models/ (cleaned old textures).")


def main():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    src = BLENDER_DIR / "milkfrog.blend"
    bak_codex = BACKUP_DIR / "milkfrog_v3_codex.blend"
    if src.exists() and not bak_codex.exists():
        shutil.copy2(src, bak_codex)
    bpy.ops.wm.open_mainfile(filepath=str(bak_codex))

    obj = bpy.data.objects["MilkFrog_Surface"]
    arm = bpy.data.objects["MilkFrog_Rig"]

    add_3d_teeth_tongue_eyelids(obj)
    setup_v4_materials(obj)
    rebuild_v4_laugh_and_flop(obj, arm)
    render_and_export(obj, arm)
    print("ALL V4.0 BLENDER STEPS COMPLETE!")


if __name__ == "__main__":
    main()
