import bpy
from mathutils import Vector
from pathlib import Path
w=Path(__file__).parent;r=bpy.data.objects['MilkFrog_Rig'];s=bpy.context.scene
ws=next(k for k in bpy.data.workspaces if any(sc.name=='Animation' for sc in k.screens));ws.name='骨骼检查';ws.object_mode='POSE'
r.data.display_type='OCTAHEDRAL';r.show_in_front=True
for b in r.data.bones:
    b.color.palette='CUSTOM';b.color.custom.normal=(.16,.65,.58) if b.name.endswith('.L') else (.91,.48,.26) if b.name.endswith('.R') else (.35,.54,.75);b.color.custom.select=(.98,.83,.3);b.color.custom.active=(1,1,.75)
for coll in r.data.collections:
    coll.name={'Torso':'01 · 躯干与头颈','Shoulders and arms':'02 · 肩带与手臂','Fingers':'03 · 手指','Legs and toes':'04 · 下肢与脚趾','Face controls':'05 · 表情控制'}[coll.name]
for sc in ws.screens:
    vs=sorted([a for a in sc.areas if a.type=='VIEW_3D'],key=lambda a:a.width)
    for i,a in enumerate(vs):
        sp=a.spaces.active;main=i==len(vs)-1;sp.overlay.show_overlays=main;sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False;sp.overlay.show_relationship_lines=False;sp.overlay.show_cursor=False
        sp.region_3d.view_perspective='ORTHO';sp.region_3d.view_distance=3.0;sp.region_3d.view_location=(0,0,.91);sp.region_3d.view_rotation=Vector((.12,-6,.62) if main else (3,-5,.55)).to_track_quat('Z','Y');sp.shading.type='MATERIAL'
    for a in sc.areas:
        if a.type=='DOPESHEET_EDITOR' and a.ui_type!='TIMELINE':a.spaces.active.ui_mode='ACTION'
bpy.data.images['skin.png'].filepath='//milkfrog_skin.png'
t=bpy.data.texts.new('奶蛙 · 使用说明');t.write('布局：看模型。骨骼检查：大视窗看骨架，小视窗看皮肤。\n动作编辑器内可以选择 Idle、Walk、Run、Jump、Land、Wave、LotusSway、Laugh、CheekPoint。\n骨架：45 根，其中 41 根参与蒙皮，Root 为整体控制，Lids、Jaw、Grin 为表情控制。\n肩部连续；腋下、手腕与两侧腹部分开分配权重。\n游戏：站定时 E 挥手，1 举手摆动，2 大笑，3 点脸；移动打断，滚轮拉近观察。\n')
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(w/'build/MilkFrog.blend'),compress=True)
