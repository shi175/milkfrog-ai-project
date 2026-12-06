import bpy,json,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
w=Path(__file__).parent;s=bpy.context.scene;c=s.camera;r=bpy.data.objects['MilkFrog_Rig'];r.animation_data.action=bpy.data.actions['Idle'];s.frame_set(1)
c.location=(0,-7,1.63);c.rotation_euler=(Vector((0,-.045,.90))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=2.04;s.render.resolution_x=530;s.render.resolution_y=602;bpy.context.view_layer.update()
def xy(v):
 p=world_to_camera_view(s,c,r.matrix_world@v);return [round(p.x*530),round((1-p.y)*602)]
d={b.name:[xy(b.head),xy(b.tail)] for b in r.pose.bones};(w/'bones.json').write_text(json.dumps(d))
