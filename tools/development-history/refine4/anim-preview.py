import bpy
from pathlib import Path
from mathutils import Vector
w=Path(__file__).parent;s=bpy.context.scene;c=s.camera;r=bpy.data.objects['MilkFrog_Rig'];ad=r.animation_data
for o in bpy.data.collections['Studio | render only'].objects:o.hide_set(False)
s.render.resolution_x=282;s.render.resolution_y=320;s.cycles.samples=6
for name,end,step,az in [('Walk',24,2,2.4),('LotusSway',76,3,.4),('Laugh',66,3,.8),('CheekPoint',58,3,.6)]:
 ad.action=bpy.data.actions[name];c.location=(az,-6,1.56);c.rotation_euler=(Vector((0,-.045,.94))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=2.15 if name!='LotusSway' else 2.26
 for f in range(1,end+1,step):
    s.frame_set(f);s.render.filepath=str(w/'animation'/(name+'-%02d.png'%f));bpy.ops.render.render(write_still=True)
