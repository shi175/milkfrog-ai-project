import bpy,sys,math
from mathutils import Vector
from pathlib import Path
W=Path(__file__).resolve().parent;S=bpy.context.scene;c=S.camera;rig=bpy.data.objects['MilkFrog_Rig'];ad=rig.animation_data
for o in bpy.data.collections['Studio | render only'].objects:o.hide_set(False)
def camera(xyz,aim,scale):
    c.location=xyz;c.rotation_euler=(Vector(aim)-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=scale
def shot(n):
    S.render.filepath=str(W/'render'/(n+'.png'));bpy.ops.render.render(write_still=True)
ad.action=None
for b in rig.pose.bones:b.matrix_basis.identity();b.location=(0,0,0);b.rotation_quaternion=(1,0,0,0);b.scale=(1,1,1)
S.frame_set(1)
if 'still' in sys.argv:
    for name,xyz in [('front',(0,-7,1.00)),('side',(7,-.85,1.11)),('portrait',(2.95,-6,1.40))]:
        camera(xyz,(0,-.035,.89),1.99);shot(name)
if 'anim' in sys.argv:
    S.render.resolution_x=330;S.render.resolution_y=368;S.cycles.samples=6
    for clip in ['Walk','Run','Wave']:
        ad.action=bpy.data.actions[clip];frames=int(ad.action.frame_range[1])-1
        camera((3.45,-4.8,1.55) if clip!='Wave' else (1.35,-5.7,1.34),(0,-.03,.86),2.12)
        for i in range(0,frames,2):
            S.frame_set(i+1);shot(clip+'_%03d'%i)
