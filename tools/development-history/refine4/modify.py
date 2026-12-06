from pathlib import Path
import json, numpy as np
w=Path(__file__).parent
p=np.array(json.loads((w/'profile.json').read_text()));z=p[:,0];p[:,1]-=.014*np.exp(-((z-1.30)/.094)**2);(w/'profile.json').write_text(json.dumps(p.tolist()))
def edit(n,pairs):
 f=w/n;s=f.read_text(encoding='utf-8-sig');
 for old,new in pairs:
  assert old in s,old;s=s.replace(old,new)
 f.write_text(s,encoding='utf-8')
f=w/'build.py';s=f.read_text(encoding='utf-8-sig');i=s.index('trees=[];objs=[]');j=s.index('body.data.materials.clear();body.data.materials.append(skinmat)',i)
s=s[:i]+'''# Make a single continuous shoulder cap. Below the anatomical armpit the limbs
# remain discrete cross-sections, including where fingertips approach the hip.
trees=[]
for cl in clusters:
    tree=kdtree.KDTree(sum(len(o.data.vertices) for i,o,k in cl))
    for i,o,k in cl:
        for v in o.data.vertices:tree.insert(v.co,i)
    tree.balance();trees.append(tree)
active(body)
for o,k in parts:o.select_set(True)
bpy.ops.object.join();body.data.remesh_voxel_size=.0058;body.data.use_remesh_preserve_volume=True;bpy.ops.object.voxel_remesh()
sm=body.modifiers.new('Continuous deltoid and inguinal transitions','SMOOTH');sm.factor=.72;sm.iterations=18;bpy.ops.object.modifier_apply(modifier=sm.name)
dec=body.modifiers.new('Contour-adaptive surface','DECIMATE');dec.ratio=.175;bpy.ops.object.modifier_apply(modifier=dec.name)
for g in list(body.vertex_groups):body.vertex_groups.remove(g)
vs=body.data.vertices; xyz=np.array([v.co[:] for v in vs]);idsurf=np.array([np.argmin([tree.find(v.co)[2] for tree in trees]) for v in vs]);
# Find connected cross-sections below the armpit. Do not assign by distance
# between hands, thighs and the tummy, even when their silhouettes approach.
nb=[[] for v in vs]
for e in body.data.edges:
    a,b=e.vertices;nb[a].append(b);nb[b].append(a)
low=xyz[:,2]<1.035;todo=set(np.flatnonzero(low));sections=[]
while todo:
    a=todo.pop();part=[a];stack=[a]
    while stack:
        for j in nb[stack.pop()]:
            if j in todo:todo.remove(j);part.append(j);stack.append(j)
    av=xyz[part,0].mean();rid=0 if abs(av)<.25 else (1 if av>0 else 2);idsurf[part]=rid;sections.append((rid,len(part)))
print('Subaxillary sections',sections,flush=True);assert sorted([s for s,n in sections if n>70])==[0,1,2],sections
''' + s[j:];f.write_text(s,encoding='utf-8')
edit('build.py',[
('(.245,.023,1.295,.025,.048),(.279,.033,1.255,.082,.112),(.329,.036,1.18,.098,.139)', '(.235,.012,1.385,.016,.034),(.268,.021,1.318,.067,.095),(.301,.031,1.251,.081,.123),(.337,.036,1.18,.096,.137)'),
('x+=.015*(1-smooth(.91,1.19,z));a*=.91','x+=.015*(1-smooth(.91,1.19,z))+.010*exp(-((z-1.01)/.10)**2);a*=.91'),
('c=smooth(.68,1.10,z);h=smooth(1.19,1.47,z)\n    return {\'Pelvis\':1-c,\'Chest\':c*(1-h),\'Head\':c*h}',"s=smooth(.66,.86,z);c=smooth(.84,1.06,z);n=smooth(1.15,1.34,z);h=smooth(1.265,1.46,z)\n    return {'Pelvis':1-s,'Spine':s*(1-c),'Chest':s*c*(1-n),'Neck':s*c*n*(1-h),'Head':s*c*n*h}"),
("t=1-smooth(.594,.657,z) if kind!='thumb' else 1-smooth(.656,.707,z)\n        n=('Finger'+kind[-1] if kind!='thumb' else 'Thumb')+side;return {n:t,'Palm'+side:1-t}","t=1-smooth(.621,.664,z) if kind!='thumb' else 1-smooth(.675,.708,z)\n        j=int(kind[-1]) if kind!='thumb' else 0; lift=(.005,0,.014)[j];tip=1-smooth(.583+lift,.613+lift,z) if kind!='thumb' else 1-smooth(.655,.679,z)\n        n='Finger'+str(j) if kind!='thumb' else 'Thumb';return {n+side:t*(1-tip),n+'Tip'+side:t*tip,'Palm'+side:1-t}"),
("return {'Collar'+side:shoulder, 'Arm'+side:(1-shoulder)*e,'Forearm'+side:(1-e)*w,'Palm'+side:(1-e)*(1-w)}", "shoulder=smooth(1.13,1.32,z)*.68; chest=.52*smooth(1.23,1.37,z);return {'Chest':chest,'Collar'+side:(1-chest)*shoulder, 'Arm'+side:(1-chest)*(1-shoulder)*e,'Forearm'+side:(1-e)*w,'Palm'+side:(1-e)*(1-w)}"),
('ids=np.argsort(-arr,axis=1)[:,:4];arr[arr<.001]=0', '''# Impose hard side/limb exclusions below the shoulder blending band after
# smoothing. Every vertex still receives at most four normalized influences.
for j,g in enumerate(groups):
    n=g.name
    if n.startswith(('Arm','Forearm','Palm','Thumb','Finger','Collar')):
        side=1 if n.endswith('.L') else 2;arr[(idsurf!=side)&(xyz[:,2]<1.036),j]=0
    elif n in ('Spine','Pelvis','Chest','Neck','Head') or n.startswith(('Toe','Thigh','Shin','Foot')):arr[(idsurf!=0)&(xyz[:,2]<1.036),j]=0
ids=np.argsort(-arr,axis=1)[:,:4];arr[arr<.001]=0''')]);
edit('motion.py',[
("if p:b.parent=rigdata.edit_bones[p]","if p:\n        b.parent=rigdata.edit_bones[p]\n        if (b.head-b.parent.tail).length < .00001:b.use_connect=True"),
("bone('Pelvis',(0,.025,.59),(0,.018,.91),'Root');bone('Chest',(0,.018,.91),(0,.014,1.35),'Pelvis');bone('Head',(0,.014,1.35),(0,-.105,1.74),'Chest')","bone('Pelvis',(0,.025,.59),(0,.020,.78),'Root');bone('Spine',(0,.020,.78),(0,.016,.965),'Pelvis');bone('Chest',(0,.016,.965),(0,.014,1.236),'Spine');bone('Neck',(0,.014,1.236),(0,.014,1.35),'Chest');bone('Head',(0,.014,1.35),(0,-.105,1.74),'Neck')"),
("chain(['Finger'+str(j)],[(x+.012,y,.644),(x-.027,y-.020,.559)],'Palm'+side)","k='Finger'+str(j);lift=(.005,0,.014)[j];chain([k,k+'Tip'],[(x+.012,y,.646),(x+.008,y-.006,.597+lift),(x-.024,y-.021,.558+lift)],'Palm'+side)"),
("chain(['Thumb'],[(.469,-.129,.698),(.432,-.179,.64)],'Palm'+side)","chain(['Thumb','ThumbTip'],[(.469,-.129,.698),(.449,-.16,.666),(.434,-.179,.64)],'Palm'+side)"),
("rotE('Chest',lean*.73,-tilt*.55,ch);rotE('Head',-lean*.55,-tilt*.3,look-ch*.38)","rotE('Spine',lean*.26,-tilt*.18,ch*.32);rotE('Chest',lean*.47,-tilt*.37,ch*.68);rotE('Neck',-lean*.21,-tilt*.12,(look-ch*.38)*.36);rotE('Head',-lean*.34,-tilt*.18,(look-ch*.38)*.64)"),
("rotE('Finger'+str(j)+side,0,s*curl,0);","rotE('Finger'+str(j)+side,0,s*curl*.76,0);rotE('Finger'+str(j)+'Tip'+side,0,s*curl*.63,0);"),
("rotE('Thumb'+side,-fcurl*.50,s*fcurl*.24,0)","rotE('Thumb'+side,-fcurl*.42,s*fcurl*.22,0);rotE('ThumbTip'+side,-fcurl*.37,s*fcurl*.22,0)")]);
edit('publish.py',[("'Pelvis','Chest','Head'","'Pelvis','Spine','Chest','Neck','Head'"),("'Portrait / 03'","'Portrait / 04 - continuous shoulders, isolated underarms'"),("rig.animation_data.action=bpy.data.actions['Idle'];", "rig.show_in_front=True\nrig.animation_data.action=bpy.data.actions['Idle'];")]);
edit('atlas.py', [('231,163,26','228,168,45'),('252,213,60','248,215,78'),('235,194,113','230,195,121'),('255,227,155','249,227,163'),('z-.955','z-.965'),('.371*(1-.23*zz)','.379*(1-.22*zz)'),('sm(.972,1.031,f)','sm(.89,1.105,f)'),('80,61,24','68,63,29'),('125,89,29','117,98,43')]);
edit('test-special.gd',[('!=35','!=45')]);
edit('studio.py',[("floor.is_shadow_catcher=True","floor.is_shadow_catcher=False;m.use_nodes=True;fp=m.node_tree.nodes.get('Principled BSDF');fp.inputs['Base Color'].default_value=(.51,.445,.375,1);fp.inputs['Roughness'].default_value=.94"),("bg.inputs[1].default_value=.48","bg.inputs[1].default_value=.54;S.view_settings.exposure=-.08"),('(-3,-4,5),220,3.8','(-3,-4,5),240,4.0'),('(1.5,2.4,4.2),140,3','(1.5,2.4,4.2),85,3.2')]);
edit('render.py',[("render('Idle',1,'side',(6,-1.3,1.28));","render('Idle',1,'side',(6,-.52,1.30));render('Idle',1,'back',(-3.3,5.6,1.73));render('Idle',1,'three',(-5.4,-3.0,1.5));")]);
