from pathlib import Path
W=Path(__file__).parent;p=W/'build.py';s=p.read_text('utf-8-sig');a=s.index('tree=kdtree.KDTree');b=s.index('body.data.materials.clear();body.data.materials.append(skinmat)',a)
s=s[:a]+'''tags=[k for o,k in parts]
def isarm(k):return k.startswith(('arm','thumb','digit'))
clusters=[[(i,o,k) for i,(o,k) in enumerate(parts) if not isarm(k)],[(i,o,k) for i,(o,k) in enumerate(parts) if isarm(k) and k.endswith('.L')],[(i,o,k) for i,(o,k) in enumerate(parts) if isarm(k) and k.endswith('.R')]]
trees=[];objs=[]
for j,cl in enumerate(clusters):
    tree=kdtree.KDTree(sum(len(o.data.vertices) for i,o,k in cl))
    for i,o,k in cl:
        for v in o.data.vertices:tree.insert(v.co,i)
    tree.balance();trees.append(tree);ob=cl[0][1];active(ob)
    for i,o,k in cl:o.select_set(True)
    bpy.ops.object.join();ob.data.remesh_voxel_size=.0065;ob.data.use_remesh_preserve_volume=True;bpy.ops.object.voxel_remesh()
    sm=ob.modifiers.new('Skin transitions','SMOOTH');sm.factor=.68;sm.iterations=13 if j==0 else 8;bpy.ops.object.modifier_apply(modifier=sm.name)
    dec=ob.modifiers.new('Game topology','DECIMATE');dec.ratio=.14;bpy.ops.object.modifier_apply(modifier=dec.name)
    ob.vertex_groups.new(name='SurfaceID'+str(j)).add(list(range(len(ob.data.vertices))),1,'REPLACE');objs.append(ob)
active(body)
for o in objs:o.select_set(True)
bpy.ops.object.join();idsurf=np.array([next(int(body.vertex_groups[g.group].name[-1]) for g in v.groups if body.vertex_groups[g.group].name.startswith('SurfaceID')) for v in body.data.vertices]);
for g in list(body.vertex_groups):body.vertex_groups.remove(g)
''' +s[b:];s=s.replace("x,y,z=v.co;near=tree.find_n(v.co,8)","x,y,z=v.co;near=trees[idsurf[v.index]].find_n(v.co,8)").replace("tag=tags[tree.find(p.center)[1]]", "tag=tags[trees[idsurf[p.vertices[0]]].find(p.center)[1]]")
s=s.replace("(.23,.023,1.34,.035,.05),(.279,.033,1.26,.088,.123)","(.245,.023,1.295,.025,.048),(.279,.033,1.255,.082,.112)");s=s.replace('shoulder=smooth(1.105,1.31,z)','shoulder=.48*smooth(1.15,1.29,z)');p.write_text(s,'utf-8')
p=W/'motion.py';s=p.read_text('utf-8-sig');s=s.replace('V((.207,-.245,.23))','V((.289,-.215,.185))').replace('V((-.58,-.16,.65))','V((-.70,-.34,.43))');s=s.replace("if clip=='Laugh':\n                cl=-s*(5+4*sin(ang*2))*env;rotE('Arm'+side,-19*env,-s*9*env,0);rotE('Forearm'+side,-(24+15*sin(ang*2))*env,-s*7*env,0)","if clip=='Laugh':\n                cl=-s*(4+2*sin(ang*2))*env;rotE('Arm'+side,-11*env,s*3*env,0);rotE('Forearm'+side,-(26+11*sin(ang*2))*env,s*6*env,0)");p.write_text(s,'utf-8')
p=W/'studio.py';s=p.read_text('utf-8-sig').replace("S.cycles.samples=10", "S.cycles.samples=24");p.write_text(s,'utf-8')
