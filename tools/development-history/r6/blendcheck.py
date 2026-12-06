import bpy,hashlib,struct,sys,json
from pathlib import Path
r=bpy.data.objects['MilkFrog_Rig'];o=bpy.data.objects['MilkFrog_Surface'];me=o.data;digest=hashlib.sha256();add=digest.update
for v in me.vertices:
 add(struct.pack('<3f',*v.co));add(struct.pack('<H',len(v.groups)))
 for g in v.groups:add(o.vertex_groups[g.group].name.encode()+b'\0'+struct.pack('<f',g.weight))
for p in me.polygons:add(struct.pack('<B',len(p.vertices))+struct.pack('<%dI'%len(p.vertices),*p.vertices))
for uv in me.uv_layers:
 for v in uv.uv:add(struct.pack('<ff',*v.vector))
for k in me.shape_keys.key_blocks:
 add(k.name.encode());
 for v in k.data:add(struct.pack('<fff',*v.co))
for b in r.data.bones:add(b.name.encode()+(b.parent.name if b.parent else '').encode()+struct.pack('<16f',*(n for row in b.matrix_local for n in row)))
print('MESH_RIG_DIGEST',digest.hexdigest());at=Path(sys.argv[-1]);at.write_text(digest.hexdigest());
if len(bpy.data.actions)==9:
 assert all(not len(b.constraints) for b in r.pose.bones);assert all(tr.mute for owner in [r,me.shape_keys] for tr in owner.animation_data.nla_tracks)
 assert all(act.layers[0].strips[0].channelbag(sl) and len(act.layers[0].strips[0].channelbag(sl).fcurves) for act in bpy.data.actions for sl in act.slots)
 image=next(n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE');assert image.filepath==image.packed_files[0].filepath=='//MilkFrog_Albedo.png';assert Path(bpy.path.abspath(image.filepath)).read_bytes()==bytes(image.packed_file.data);assert image.alpha_mode=='NONE';print('BLEND slots, NLA, constraints, packed and portable sidecar PASS')
