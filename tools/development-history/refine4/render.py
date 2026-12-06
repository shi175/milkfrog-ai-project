import bpy,sys,math
from mathutils import Vector
from pathlib import Path
W=Path(__file__).resolve().parent;S=bpy.context.scene;c=S.camera;rig=bpy.data.objects['MilkFrog_Rig'];ad=rig.animation_data
for o in bpy.data.collections['Studio | render only'].objects:o.hide_set(False)
def render(clip,f,name,xyz=(.45,-6,1.21),height=2.04,aim=.90):
    ad.action=bpy.data.actions[clip];S.frame_set(f);c.location=xyz;c.rotation_euler=(Vector((0,-.045,aim))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=height;S.render.filepath=str(W/'render'/(name+'.png'));bpy.ops.render.render(write_still=True)
if 'stills' in sys.argv:
    S.render.resolution_x=530;S.render.resolution_y=602;S.cycles.samples=18
    render('Idle',1,'front',(0,-7,1.63));render('Idle',1,'side',(6,-.52,1.30));render('Idle',1,'back',(3.3,5.6,1.73));render('Idle',1,'three',(-5.4,-3.0,1.5));render('LotusSway',27,'sway',(.45,-6,1.21),2.20,.96);render('Laugh',24,'laugh');render('CheekPoint',29,'point');render('Walk',8,'walk',(2.4,-5,1.35))
if 'movie' in sys.argv:
    S.render.resolution_x=340;S.render.resolution_y=380;S.cycles.samples=10
    for clip,n in [('LotusSway',76),('Laugh',66),('CheekPoint',58)]:
        for f in range(1,n+1,3):render(clip,f,clip+'_%03d'%f,(1.0,-6,1.18),2.20,.96)

