from pathlib import Path
r=Path(__file__).parent;p=r/'project'
f=p/'scripts/PondKit.gd';t=f.read_text('utf8');a=t.index(' for layer in 2:',t.index('func shore():'));t=t[:a]+' # Outer mountains belong to ScenicAtlas, not to the garden collision map.\n flush()\n';f.write_text(t,'utf8')
f=p/'scripts/PondLevel.gd';t=f.read_text('utf8').replace('var water_mat:',"var atlas\nvar water_mat:");t=t.replace('func scenery():', '''func _build_tiers() -> void:
 var count=get_child_count()
 super._build_tiers()
 var grout=ShaderMaterial.new();grout.shader=preload("res://shaders/courtyard.gdshader")
 for child in get_children().slice(count):
  if child is MeshInstance3D and ((child.mesh is BoxMesh and child.mesh.size.x>4. and child.mesh.size.z>4. and child.mesh.size.y<.6) or child.mesh is CylinderMesh):child.material_override=grout

func scenery():
 atlas=preload("res://scripts/ScenicAtlas.gd").new();add_child(atlas);atlas.build()''');t=t.replace('func lighting(night):','func lighting(night):\n if atlas:atlas.set_night(night)').replace('env.fog_density=.006','env.fog_density=.0028').replace('env.volumetric_fog_density=.014','env.volumetric_fog_density=.0105').replace('env.adjustment_contrast=1.09','env.adjustment_contrast=1.035').replace('env.glow_bloom=.10','env.glow_bloom=.045');f.write_text(t,'utf8')
f=p/'project.godot';t=f.read_text('utf-8-sig').replace('scaling_3d/scale=0.83','scaling_3d/scale=1.0');f.write_text(t,'utf8')
