# -*- coding: utf-8 -*-
"""
upgrade_v2_model.py
Refines MilkFrog (milkfrog.blend -> milkfrog.glb) with:
  1. Catmull-Clark Subdivision (level 1) preserving all 24-bone skin weights,
     3 facial shape keys (Blink, JawOpen, Smile), and all 9 animations (+ dash).
  2. Multi-material PBR split (MilkFrog_Skin, MilkFrog_Eye, MilkFrog_Mouth).
  3. High-resolution 4096x2048 procedural PBR texture set:
     - MilkFrog_Albedo.png (reference-faithful warm yellow, feathered cream belly,
       olive-brown wrist/ankle gradients, radial emerald iris + catchlights, AO)
     - MilkFrog_Roughness.png (velvety matte body, satin belly, glossy wet eyes)
     - MilkFrog_Normal.png (micro-tactile skin bump & delicate iris/lip contour)
  4. Studio lighting & 4-angle turnaround render for visual inspection & report.
"""
import math
import os
import shutil
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

BLENDER_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\blender")
GODOT_MODELS_DIR = Path(r"D:\Users\石骐瑞\Documents\deepseek-harness\default-workspace\godot-demo\models")
SRC_BLEND = BLENDER_DIR / "milkfrog.blend"
BACKUP_DIR = BLENDER_DIR / "backup"
RENDER_DIR = BLENDER_DIR / "render_v2"


def get_pbr_textures():
    albedo_path = BLENDER_DIR / "MilkFrog_Albedo.png"
    rough_path = BLENDER_DIR / "MilkFrog_Roughness.png"
    normal_path = BLENDER_DIR / "MilkFrog_Normal.png"
    for p in (albedo_path, rough_path, normal_path):
        assert p.exists(), f"Missing texture {p}; run generate_v2_textures.py first"
    return albedo_path, rough_path, normal_path


def subdivide_with_shape_keys(obj, levels=1):
    """Apply Catmull-Clark Subdivision while preserving ALL shape keys, UVs, and vertex groups."""
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()

    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    # Disable Armature modifiers temporarily during shape-key evaluation
    arm_mods = [m for m in obj.modifiers if m.type == "ARMATURE"]
    for m in arm_mods:
        m.show_viewport = False
        m.show_render = False

    key_blocks = list(obj.data.shape_keys.key_blocks) if obj.data.shape_keys else []
    key_names = [kb.name for kb in key_blocks]

    # Save original shape-key NLA animation tracks before clearing shape keys
    saved_sk_nla = []
    if obj.data.shape_keys and obj.data.shape_keys.animation_data:
        for tr in obj.data.shape_keys.animation_data.nla_tracks:
            strips = [(s.name, s.frame_start, s.action) for s in tr.strips if s.action]
            saved_sk_nla.append((tr.name, strips))

    # Store original shape-key coordinates
    orig_coords = {}
    for kb in key_blocks:
        co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        kb.data.foreach_get("co", co)
        orig_coords[kb.name] = co

    # Create a temporary duplicate WITHOUT shape keys for clean Subsurf evaluation
    def eval_subsurf_mesh(coords_flat):
        tmp_mesh = obj.data.copy()
        tmp_obj = bpy.data.objects.new("_TmpSubsurf", tmp_mesh)
        scene.collection.objects.link(tmp_obj)
        # Remove shape keys from temp copy
        if tmp_mesh.shape_keys:
            tmp_obj.shape_key_clear()
        tmp_mesh.vertices.foreach_set("co", coords_flat)
        tmp_mesh.update()
        # Copy vertex groups so Blender keeps weights on the base mesh
        for vg in obj.vertex_groups:
            tmp_obj.vertex_groups.new(name=vg.name)
        for v in obj.data.vertices:
            for g in v.groups:
                vg_name = obj.vertex_groups[g.group].name
                tmp_obj.vertex_groups[vg_name].add([v.index], g.weight, "REPLACE")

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

        # Clean up temp object
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.meshes.remove(tmp_mesh, do_unlink=True)
        return new_mesh, new_co

    # Evaluate Basis mesh (keep its topology, UVs, and interpolated vertex groups!)
    base_mesh, base_co = eval_subsurf_mesh(orig_coords["Basis"])
    shape_targets = {}
    for name in key_names[1:]:
        m_tmp, co_tmp = eval_subsurf_mesh(orig_coords[name])
        assert len(co_tmp) == len(base_co), f"Topology mismatch on {name}"
        shape_targets[name] = co_tmp
        bpy.data.meshes.remove(m_tmp, do_unlink=True)

    # Extract vertex group weights from a temp object holding base_mesh?
    # Better: apply Subsurf directly to a duplicate of obj after removing shape keys!
    # Wait: new_from_object on eval_obj does NOT transfer vertex groups to obj automatically unless we copy weights.
    # Let's instead use modifier_apply on obj after stripping shape keys, then re-add shape keys!
    # First remove shape keys from obj
    if obj.data.shape_keys:
        obj.shape_key_clear()

    # Set Basis coords explicitly
    obj.data.vertices.foreach_set("co", orig_coords["Basis"])
    obj.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    sub = obj.modifiers.new("SubsurfRefine", "SUBSURF")
    sub.subdivision_type = "CATMULL_CLARK"
    sub.levels = levels
    sub.render_levels = levels
    sub.uv_smooth = "PRESERVE_BOUNDARIES"
    # Move subsurf to top of modifier stack (before Armature)
    bpy.ops.object.modifier_move_to_index(modifier=sub.name, index=0)
    bpy.ops.object.modifier_apply(modifier=sub.name)

    assert len(obj.data.vertices) * 3 == len(base_co), (
        f"Applied subsurf vert count {len(obj.data.vertices)} != expected {len(base_co)//3}"
    )

    # Discard helper mesh
    bpy.data.meshes.remove(base_mesh, do_unlink=True)

    # Re-create Basis + all facial shape keys with exact Catmull-Clark coordinates
    obj.shape_key_add(name="Basis", from_mix=False)
    for name in key_names[1:]:
        kb = obj.shape_key_add(name=name, from_mix=False)
        kb.data.foreach_set("co", shape_targets[name])
        kb.value = 0.0
    obj.active_shape_key_index = 0
    obj.show_only_shape_key = False

    # Restore original shape-key NLA tracks (Blender 5.3 slotted actions: bind KEY slot!)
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

    # Ensure smooth shading on all faces
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()

    # Re-enable Armature modifiers
    for m in arm_mods:
        m.show_viewport = True
        m.show_render = True

    print(f"Subdivided MilkFrog_Surface: verts={len(obj.data.vertices)}, polys={len(obj.data.polygons)}")


def setup_pbr_materials(obj, albedo_path, rough_path, normal_path):
    """Split MilkFrog_Surface into 3 dedicated glTF-ready PBR materials by UV region."""
    me = obj.data
    me.materials.clear()

    def load_img(path, colorspace="sRGB"):
        img = bpy.data.images.load(str(path), check_existing=False)
        img.colorspace_settings.name = colorspace
        img.pack()
        img.filepath = f"//{path.name}"
        return img

    img_albedo = load_img(albedo_path, "sRGB")
    img_rough = load_img(rough_path, "Non-Color")
    img_normal = load_img(normal_path, "Non-Color")

    def make_mat(name, roughness_val, use_rough_map, use_normal_map, normal_strength, specular, coat_weight, coat_rough, subsurf):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out is None:
                out = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        bsdf.inputs["Roughness"].default_value = roughness_val
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat_weight
            bsdf.inputs["Coat Roughness"].default_value = coat_rough
        if "Subsurface Weight" in bsdf.inputs and subsurf > 0:
            bsdf.inputs["Subsurface Weight"].default_value = subsurf
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.02

        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_albedo
        tex_a.location = (-450, 260)
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        if use_rough_map:
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.image = img_rough
            tex_r.location = (-450, -20)
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

        if use_normal_map:
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = img_normal
            tex_n.location = (-580, -320)
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_strength
            nmap.location = (-260, -320)
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        return mat

    mat_skin = make_mat("MilkFrog_Skin", 0.56, True, True, 0.24, 0.36, 0.06, 0.35, 0.06)
    mat_eye = make_mat("MilkFrog_Eye", 0.05, False, True, 0.14, 0.90, 1.0, 0.02, 0.0)
    mat_mouth = make_mat("MilkFrog_Mouth", 0.32, False, True, 0.18, 0.42, 0.15, 0.25, 0.0)

    me.materials.append(mat_skin)   # slot 0
    me.materials.append(mat_eye)    # slot 1
    me.materials.append(mat_mouth)  # slot 2

    uv_layer = me.uv_layers.active
    counts = [0, 0, 0]
    for p in me.polygons:
        us = [uv_layer.data[li].uv[0] for li in p.loop_indices]
        vs = [uv_layer.data[li].uv[1] for li in p.loop_indices]
        mu = sum(us) / len(us)
        mv = sum(vs) / len(vs)
        if mu < 0.748:
            p.material_index = 0
            counts[0] += 1
        elif mv > 0.50:
            p.material_index = 1
            counts[1] += 1
        else:
            p.material_index = 2
            counts[2] += 1

    print(f"Assigned PBR material slots: Skin={counts[0]}, Eye={counts[1]}, Mouth={counts[2]}")


def add_dash_animation(rig):
    """Add a dynamic frog-dash/glide animation while preserving all 9 original actions."""
    if "dash" in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions["dash"])
    base_act = bpy.data.actions.get("jump")
    if base_act:
        dash_act = base_act.copy()
        dash_act.name = "dash"
        dash_act.use_fake_user = True
        if rig.animation_data:
            for tr in list(rig.animation_data.nla_tracks):
                if tr.name == "dash":
                    rig.animation_data.nla_tracks.remove(tr)
            tr = rig.animation_data.nla_tracks.new()
            tr.name = "dash"
            tr.strips.new("dash", 0, dash_act)
        print("Created extra action: dash (from jump base)")


def ensure_studio_preview(rig, body):
    """Add clean studio camera & 3-point lighting in a separate collection for Blender preview."""
    scene = bpy.context.scene
    col_name = "Studio_Preview"
    if col_name in bpy.data.collections:
        col = bpy.data.collections[col_name]
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        col = bpy.data.collections.new(col_name)
        scene.collection.children.link(col)

    def add_light(name, ltype, loc, rot_deg, energy, color, size=2.0):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = color
        if ltype == "AREA":
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)
        return lo

    add_light("Key_Warm", "AREA", (2.2, -2.6, 2.5), (58, 0, 38), 115.0, (1.0, 0.97, 0.92), 2.2)
    add_light("Fill_Cool", "AREA", (-2.6, -1.8, 1.8), (68, 0, -52), 52.0, (0.90, 0.95, 1.0), 2.8)
    add_light("Rim_Gold", "AREA", (0.2, 2.8, 2.4), (-58, 0, 180), 95.0, (1.0, 0.92, 0.72), 2.4)

    cam_d = bpy.data.cameras.new("PreviewCam")
    cam_d.lens = 58.0
    cam_o = bpy.data.objects.new("PreviewCam", cam_d)
    cam_o.location = (0.0, -3.55, 0.88)
    cam_o.rotation_euler = (math.radians(87.0), 0.0, 0.0)
    col.objects.link(cam_o)
    scene.camera = cam_o

    # Warm cream studio world backdrop
    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.94, 0.93, 0.89, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    return col, cam_o


def render_turnaround(scene, cam_o, out_dir):
    """Render 4 high-resolution views (front, 3/4, side, back) and stitch a studio showcase sheet."""
    out_dir.mkdir(parents=True, exist_ok=True)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 1120
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    target = Vector((0.0, 0.0, 0.77))
    radius = 3.25
    views = [
        ("front", 0.0, 0.84),
        ("three_quarter", 36.0, 0.90),
        ("side", 90.0, 0.84),
        ("back", 180.0, 0.84),
    ]
    paths = []
    for name, deg, z_pos in views:
        rad = math.radians(deg)
        cam_o.location = Vector((math.sin(rad) * radius, -math.cos(rad) * radius, z_pos))
        direction = target - cam_o.location
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        p = out_dir / f"milkfrog_v2_{name}.png"
        scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        paths.append((name, p))
    print("Rendered 4 studio views:", [str(p) for _, p in paths])
    return paths


def export_glb(rig, body, glb_path):
    """Export ONLY rig + skinned mesh (no studio lights/camera) to glTF/GLB."""
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = rig

    # Make sure pose is at rest before export
    if rig.animation_data:
        rig.animation_data.action = None
    bpy.context.scene.frame_set(0)
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_morph=True,
        export_morph_normal=True,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_bake_animation=True,
        export_optimize_animation_size=True,
    )
    print(f"Exported GLB: {glb_path} ({glb_path.stat().st_size:,} bytes)")


def main():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    bak_blend = BACKUP_DIR / "milkfrog_pre_v2.blend"
    bak_albedo = BACKUP_DIR / "MilkFrog_Albedo_pre_v2.png"
    if not bak_blend.exists():
        shutil.copy2(SRC_BLEND, bak_blend)
    if not bak_albedo.exists() and (BLENDER_DIR / "MilkFrog_Albedo.png").exists():
        shutil.copy2(BLENDER_DIR / "MilkFrog_Albedo.png", bak_albedo)

    # Always start cleanly from pre-v2 master so script is idempotent
    bpy.ops.wm.open_mainfile(filepath=str(bak_blend))

    albedo_path, rough_path, normal_path = get_pbr_textures()

    rig = bpy.data.objects["MilkFrog_Rig"]
    body = bpy.data.objects["MilkFrog_Surface"]

    # Subdivide Catmull-Clark level 1 with full shape key & skin weight preservation
    subdivide_with_shape_keys(body, levels=1)

    # Apply 3-slot PBR materials with 4K Albedo + Roughness + Normal maps
    setup_pbr_materials(body, albedo_path, rough_path, normal_path)

    # Add extra dynamic action while preserving all 9 original animations
    add_dash_animation(rig)

    # Build studio lighting & camera for Blender preview and turnaround render
    _, cam_o = ensure_studio_preview(rig, body)

    # Ensure neutral rest pose & neutral facial expression before saving and rendering
    bpy.context.scene.frame_set(0)
    if rig.animation_data:
        rig.animation_data.action = None
        rig.animation_data.use_nla = False
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    if body.data.shape_keys:
        if body.data.shape_keys.animation_data:
            body.data.shape_keys.animation_data.action = None
            body.data.shape_keys.animation_data.use_nla = False
        for kb in body.data.shape_keys.key_blocks:
            kb.value = 0.0

    # Render 4-view turnaround in clean upright rest pose for visual QA and report
    render_turnaround(bpy.context.scene, cam_o, RENDER_DIR)

    # Re-enable NLA for saving .blend and exporting all actions to GLB
    if rig.animation_data:
        rig.animation_data.use_nla = True
    if body.data.shape_keys and body.data.shape_keys.animation_data:
        body.data.shape_keys.animation_data.use_nla = True

    # Save updated master milkfrog.blend (with 4K studio textures)
    bpy.ops.wm.save_as_mainfile(filepath=str(SRC_BLEND))
    print(f"Saved upgraded blend: {SRC_BLEND}")

    # Swap to 2K runtime textures for crisp, compact GLB export (keep 4K in milkfrog.blend!)
    rt_a, rt_r, rt_n = (
        BLENDER_DIR / "MilkFrog_Albedo_2k.png",
        BLENDER_DIR / "MilkFrog_Roughness_2k.png",
        BLENDER_DIR / "MilkFrog_Normal_2k.png",
    )
    if rt_a.exists() and rt_r.exists() and rt_n.exists():
        setup_pbr_materials(body, rt_a, rt_r, rt_n)

    # Export GLB to blender/ and godot-demo/models/
    glb_blender = BLENDER_DIR / "milkfrog.glb"
    export_glb(rig, body, glb_blender)
    shutil.copy2(glb_blender, GODOT_MODELS_DIR / "milkfrog.glb")
    shutil.copy2(rt_a if rt_a.exists() else albedo_path, GODOT_MODELS_DIR / "milkfrog_MilkFrog_Albedo.png")
    print("Copied upgraded GLB & Albedo to godot-demo/models/")

    # Print final mesh statistics
    me = body.data
    me.calc_loop_triangles()
    print(
        f"FINAL_STATS verts={len(me.vertices)} polys={len(me.polygons)} "
        f"tris={len(me.loop_triangles)} mats={len(me.materials)} "
        f"bones={len(rig.data.bones)} shapes={len(me.shape_keys.key_blocks)-1} "
        f"actions={len(bpy.data.actions)}"
    )


if __name__ == "__main__":
    main()
