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
print('FULL',[(len(q),xyz[q].mean(axis=0)) for q in comps(np.ones(len(xyz),dtype=bool))])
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
for side,own,other,sg in [('L',left,right,1),('R',right,left,-1)]:
 for move,bone,ax,deg,ids in [('abduct','Arm',(0,1,0),-72*sg,own),('flex','Forearm',(1,0,0),-90,own),('wrist','Palm',(1,0,0),-35,own),('index','Finger0Tip',(0,1,0),40*sg,own)]:
    reset();rotate(bone+'.'+side,ax,deg);d=np.linalg.norm(coordinates()-neutral,axis=1);res=[float(d[q].max()) for q in (base,other,ids)];assert max(res[:2])<1e-6 and res[2]>.01,(move,res);D[side+'.'+move]=res
 reset();rotate('Shin.'+side,(1,0,0),80);d=np.linalg.norm(coordinates()-neutral,axis=1);opp=np.flatnonzero((xyz[:,0]*sg<0)&(xyz[:,2]<.42));ownk=np.flatnonzero((xyz[:,0]*sg>0)&(xyz[:,2]<.25));assert d[opp].max()<1e-6 and d[ownk].max()>.1;D[side+'.knee']=[float(d[opp].max()),float(d[ownk].max())]
print('RIG ISO',D,'components',list(map(len,parts)),'bones',len(p),flush=True);(w/'isolation.json').write_text(json.dumps({'tests':D,'sections':list(map(len,parts)),'verts':len(xyz),'bones':len(p),'deform_bones':sum(b.use_deform for b in r.data.bones)}))
if 'render' in sys.argv:
 for o in bpy.data.collections['Studio | render only'].objects:o.hide_set(False)
 c=s.camera;c.location=(0,-7,1.63);c.rotation_euler=(Vector((0,-.045,.90))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=2.24;s.render.resolution_x=530;s.render.resolution_y=602;s.cycles.samples=18
 for label,arm,el in [('rest',0,0),('abduct',-72,0),('flex',-52,-90)]:
    reset();rotate('Arm.L',(0,1,0),arm);rotate('Forearm.L',(1,0,0),el);bpy.context.view_layer.update();
    def xy(v):
        q=world_to_camera_view(s,c,r.matrix_world@v);return [round(q.x*530),round((1-q.y)*602)]
    (w/('bones-'+label+'.json')).write_text(json.dumps({bone.name:[xy(bone.head),xy(bone.tail)] for bone in p}));s.render.filepath=str(w/'render'/('test-'+label+'.png'));bpy.ops.render.render(write_still=True)

