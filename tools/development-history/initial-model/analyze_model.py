import bpy, bmesh
from mathutils import Vector

def frange(l): return ", ".join(f"{v:.2f}" for v in l)

print("\n########## OBJECTS ##########")
for o in bpy.data.objects:
    print(f"[{o.type}] {o.name}  parent={o.parent.name if o.parent else '-'}"
          f"  loc={frange(o.location)} sca={frange(o.scale)} dims={frange(o.dimensions)}"
          f"  mods={[m.type for m in o.modifiers]}")

print("\n########## MESHES ##########")
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    me = o.data
    me.calc_loop_triangles()
    tris = len(me.loop_triangles)
    ngons = [p for p in me.polygons if p.loop_total > 4]
    quads = len([p for p in me.polygons if p.loop_total == 4])
    tris_p = len([p for p in me.polygons if p.loop_total == 3])
    bm = bmesh.new(); bm.from_mesh(me)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    loose_v = sum(1 for v in bm.verts if not v.link_edges)
    loose_e = sum(1 for e in bm.edges if not e.link_faces)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    # дубликаты вершин
    seen = {}
    dup = 0
    for v in bm.verts:
        k = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
        if k in seen: dup += 1
        else: seen[k] = 1
    # знаковый объём (инверсия нормалей)
    vol = 0.0
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        for i in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
    bm.free()

    print(f"\n--- {o.name} ---")
    print(f"  verts={len(me.vertices)} edges={len(me.edges)} faces={len(me.polygons)} tris={tris}")
    print(f"  quads={quads} tris_faces={tris_p} ngons={len(ngons)}")
    print(f"  non_manifold_edges={nonman} boundary_edges={boundary}")
    print(f"  loose_verts={loose_v} loose_edges={loose_e} degenerate_faces={degen} duplicate_verts={dup}")
    print(f"  signed_volume={vol:.6f} {'<-- 法线朝内!' if vol < 0 else ''}")
    print(f"  uv_layers={list(me.uv_layers.keys())}")
    print(f"  color_attrs={[c.name + ':' + c.data_type + '/' + c.domain for c in me.color_attributes]}")
    print(f"  shape_keys={me.shape_keys.key_blocks.keys() if me.shape_keys else None}")
    print(f"  vertex_groups={len(o.vertex_groups)}")
    print(f"  materials={[s.material.name if s.material else None for s in o.material_slots]}")
    for s in o.material_slots:
        m = s.material
        if not m or not m.use_nodes:
            print(f"    {m.name if m else '-'}: (no nodes)")
            continue
        nodes = [n.type for n in m.node_tree.nodes]
        imgs = [n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        base = tuple(round(v, 3) for v in bsdf.inputs['Base Color'].default_value) if bsdf else None
        rough = round(bsdf.inputs['Roughness'].default_value, 3) if bsdf else None
        print(f"    {m.name}: nodes={nodes} images={imgs} base={base} rough={rough}")

print("\n########## ARMATURE ##########")
for o in bpy.data.objects:
    if o.type != 'ARMATURE':
        continue
    print(f"[ARMATURE] {o.name} bones={len(o.data.bones)}")
    for b in o.data.bones:
        print(f"   - {b.name}  parent={b.parent.name if b.parent else '-'}  head={frange(b.head_local)} len={b.length:.3f}")

print("\n########## WEIGHTS ##########")
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.vertex_groups:
        continue
    unweighted = 0
    maxinf = 0
    for v in o.data.vertices:
        gs = [g for g in v.groups if g.weight > 1e-4]
        if not gs:
            unweighted += 1
        maxinf = max(maxinf, len(gs))
    print(f"  {o.name}: unweighted={unweighted}/{len(o.data.vertices)} max_influences={maxinf}")

print("\n########## ACTIONS ##########")
for a in bpy.data.actions:
    print(f"  {a.name}  range={frange(a.frame_range)} fcurves={len(a.fcurves)}")

print("\n########## IMAGES ##########")
for i in bpy.data.images:
    print(f"  {i.name} size={tuple(i.size)} packed={bool(i.packed_file)} path={i.filepath}")

print("\n########## SCENE ##########")
print(f"  fps={bpy.context.scene.render.fps} unit_scale={bpy.context.scene.unit_settings.scale_length}")
print("########## END ##########")