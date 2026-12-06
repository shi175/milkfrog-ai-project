import bpy
from pathlib import Path
w=Path(__file__).parent;r=bpy.data.objects['MilkFrog_Rig'];o=bpy.data.objects['MilkFrog_Surface'];s=bpy.context.scene
for ob in [r,o.data.shape_keys]:ob.animation_data.action=None
for mode,kw in [('actions',dict(export_animation_mode='ACTIONS',export_anim_single_armature=False,export_merge_animation='ACTION')),('nla',dict(export_animation_mode='NLA_TRACKS'))]:
 bpy.ops.export_scene.gltf(filepath=str(w/(mode+'.glb')),export_format='GLB',use_selection=False,export_animations=True,export_morph_animation=True,export_frame_range=False,export_anim_slide_to_zero=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,**kw)
