import bpy,numpy as np,math,json,sys
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from bpy_extras.object_utils import world_to_camera_view
w=Path(__file__).parent;s=bpy.context.scene;b=bpy.data.objects['MilkFrog | skin'];r=bpy.data.objects['MilkFrog_Rig'];p=r.pose.bones;mesh=b.data
assert not mesh.validate(), 'invalid input';assert len(p)==45 and len(bpy.data.actions)==9
assert set(k.name for k in r.data.bones if k.use_deform)==set(g.name for g in b.vertex_groups)
assert r.data.bones['Head'].parent.name=='Neck' and r.data.bones['Chest'].parent.name=='Spine';assert bpy.data.images['skin.png'].packed_file
wg=[[(b.vertex_groups[g.group].name,g.weight) for g in v.groups if g.weight>0] for v in mesh.vertices];assert max(len(q) for q in wg)<=4 and max(abs(sum(u for n,u in q)-1) for q in wg)<1e-5
xyz=np.array([v.co[:] for v in mesh.vertices]);nb=[[] for v in mesh.vertices]
for e in mesh.edges:
 i,j=e.vertices;nb[i].append(j);nb[j].append(i)
def comps(mask):
 todo=set(np.flatnonzero(mask));ls=[]
 while todo:
    a=todo.pop();cluster=[a];stack=[a]
    while stack:
        for k in nb[stack.pop()]:
            if k in todo:todo.remove(k);cluster.append(k);stack.append(k)
    ls.append(np.array(cluster))
 return ls
parts=sorted(comps(xyz[:,2]<1.085),key=lambda ids:xyz[ids,0].mean());assert len(parts)==3;right,base,left=parts
assert len(comps(np.ones(len(xyz),dtype=bool)))==1
prefix=('Arm','Forearm','Palm','Thumb','Finger','Collar');assert not any(n.startswith(prefix) for i in base for n,u in wg[i]);assert not any(n.endswith('.R') or n in ('Pelvis','Chest','Spine','Neck','Head') for i in left for n,u in wg[i]);assert not any(n.endswith('.L') or n in ('Pelvis','Chest','Spine','Neck','Head') for i in right for n,u in wg[i]);
for side in ('L','R'):
 for d in ('Finger0Tip','Finger1Tip','Finger2Tip','ThumbTip'):
    assert sum(1 for q in wg for n,u in q if n==d+'.'+side and u>.38)>8
r.animation_data.action=None
def reset():
 for bone in p:bone.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update()
def coordinates():
 bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;v=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',v);return v.reshape(-1,3)
def rotate(n,ax,deg):
 rest=r.data.bones[n].matrix_local.to_quaternion();p[n].rotation_quaternion=rest.inverted()@Quaternion(Vector(ax),math.radians(deg))@rest
reset();neutral=coordinates();D={}
rotate('Arm.L',(0,1,0),-72);q=coordinates();
for zz in [1.32,1.28,1.24,1.2,1.16,1.12,1.08,1.04,1.0,.95,.90]:
 sub=np.where((abs(xyz[:,1]-.02)<.025)&(abs(xyz[:,2]-zz)<.017)&(xyz[:,0]>.25))[0]
 print('Z',zz,[(np.round(xyz[i,[0,2]],2).tolist(),[(n,round(u,2)) for n,u in wg[i] if u>.08],np.round(q[i,[0,2]],2).tolist()) for i in [sub[np.argmin(xyz[sub,0])],sub[np.argmax(xyz[sub,0])]]])
