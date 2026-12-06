import bpy, bmesh, json, math, sys, os
from pathlib import Path
import numpy as np
from mathutils import Vector as V, Quaternion as Q, Euler, Matrix, kdtree
from math import sin, cos, pi, sqrt, exp

W=Path(__file__).resolve().parent
OUT=W.parent/'outputs'
S=bpy.context.scene
S.render.fps=24
P=np.array(json.loads((W/'profile.json').read_text()))
def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def rgb(s):
    a=np.array([int(s[i:i+2],16)/255 for i in (0,2,4)]);return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
def profile(z):return tuple(float(np.interp(z,P[:,0],P[:,j])) for j in (1,2,3))
def fy(x,z):
    r,c,d=profile(z); return c-d*sqrt(max(.001,1-(x/max(.002,r))**2))
def mat(name,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(.9,.65,.08,1);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=rough
    b.inputs['Specular IOR Level'].default_value=.24
    at=m.node_tree.nodes.new('ShaderNodeVertexColor');at.layer_name='Pigment'
    m.node_tree.links.new(at.outputs['Color'],b.inputs['Base Color']);return m
skinmat=mat('Skin | marigold to toasted olive',.62);eyemat=mat('Eyes | celadon',.35);lipmat=mat('Mouth | umber',.64)
def geom(name,vs,fs):
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update();o=bpy.data.objects.new(name,m);S.collection.objects.link(o)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free();return o
def active(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def ringsmesh(name,rings):
    n=len(rings[0]); flats=[p for r in rings for p in r];fs=[]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    fs.extend([tuple(reversed(range(n))),tuple(range(len(flats)-n,len(flats)))]);return geom(name,flats,fs)
def interp(rows,u):
    a=np.array(rows,float);i=min(int(u),len(a)-2);t=u-i
    p0,p1,p2,p3=a[max(0,i-1)],a[i],a[i+1],a[min(len(a)-1,i+2)]
    return .5*(2*p1+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)
def loft(name,rows,axis='z',sg=1):
    rs=[]
    for u in np.linspace(0,len(rows)-1,(len(rows)-1)*5+1):
        x,y,z,a,b=interp(rows,u);a=max(.001,a);b=max(.001,b)
        if name in ('arm','finger'):
            x+=.023*(1-smooth(.91,1.19,z));a*=.94
        rs.append([(sg*(x+a*cos(t)),y+(b*sin(t) if axis=='z' else 0),z+(b*sin(t) if axis=='y' else 0)) for t in np.arange(32)*2*pi/32])
    return ringsmesh(name,rs)

# Retarget the connected torso island of the supplied mesh to measured sections.
body=bpy.data.objects['MilkFrog'];bm=bmesh.new();bm.from_mesh(body.data)
top=max(bm.verts,key=lambda v:v.co.z);stack=[top];keep={top}
while stack:
    v=stack.pop()
    for e in v.link_edges:
        w=e.other_vert(v)
        if w not in keep:keep.add(w);stack.append(w)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS')
for v in bm.verts:
    x,y,z=v.co;oldc=(-.020 if z<.55 else -.020-.055*sin((z-.55)*pi/.5) if z<1.05 else -.020*(1-(z-1.05)/.72))
    theta=math.atan2((y-oldc)/.97,x);nz=P[0,0]+(z-.42)/(1.775-.42)*(P[-1,0]-P[0,0]);r,c,d=profile(nz)
    r-=.025*exp(-((nz-1.0)/.17)**2)*abs(cos(theta))**4
    v.co=(r*cos(theta),c+d*sin(theta),nz)
bm.to_mesh(body.data);bm.free();body.data.materials.clear();body.name='MilkFrog | skin'
parts=[(body,'body')]
for s in (-1,1):
    def add(kind,rows,axis='z'): parts.append((loft(kind,rows,axis,s),kind+('.L' if s==1 else '.R')))
    add('arm',[(.23,.023,1.34,.035,.05),(.279,.033,1.26,.088,.123),(.329,.036,1.18,.098,.139),(.389,.025,1.055,.091,.13),(.447,.005,.93,.083,.118),(.481,-.023,.813,.078,.099),(.486,-.057,.72,.071,.084),(.478,-.075,.66,.058,.075),(.469,-.089,.622,.045,.066),(.469,-.090,.606,.021,.045)])
    for j,(xx,yy,l) in enumerate([(.484,-.136,.007),(.492,-.087,0),(.491,-.038,.019)]):
        add('finger',[(xx,yy,.674,.036,.034),(xx+.005,yy,.632,.033,.031),(xx-.003,yy-.005,.6,.030,.026),(xx-.021,yy-.012,.574+l,.026,.023),(xx-.035,yy-.019,.558+l,.018,.018),(xx-.04,yy-.021,.554+l,.006,.007)])
    add('finger',[(.462,-.119,.725,.038,.037),(.451,-.144,.693,.033,.032),(.429,-.163,.658,.023,.024),(.424,-.171,.644,.014,.017),(.424,-.171,.640,.006,.008)])
    add('leg',[(.168,.052,.661,.074,.115),(.190,.043,.565,.141,.15),(.197,.023,.467,.141,.15),(.208,.012,.375,.124,.135),(.206,.012,.287,.099,.108),(.192,.008,.204,.070,.08),(.175,.006,.151,.044,.058),(.174,.002,.112,.040,.051),(.181,-.006,.078,.060,.069),(.18,-.014,.055,.049,.059)])
    add('foot',[(.174,.104,.049,.015,.022),(.174,.081,.054,.064,.043),(.175,.035,.062,.083,.056),(.189,-.034,.058,.096,.053),(.207,-.12,.048,.105,.044),(.228,-.194,.042,.109,.039),(.233,-.23,.039,.096,.035),(.236,-.255,.037,.061,.027)],'y')
    for j,dx in enumerate([-.068,0,.068]):
        y=-.323+(.021 if j!=1 else 0)
        add('foot',[(.219+dx*.75,-.166,.05,.043,.039),(.229+dx,-.218,.041,.045,.038),(.241+dx*1.07,-.263,.035,.042,.032),(.248+dx*1.13,y+.015,.033,.036,.030),(.25+dx*1.15,y,.03,.017,.021),(.25+dx*1.15,y-.004,.03,.005,.009)],'y')

# Record which surface generated each sample before welding. This prevents a hand
# near the belly from borrowing torso weights simply because their heights match.
tree=kdtree.KDTree(sum(len(o.data.vertices) for o,k in parts));tags=[k for o,k in parts]
for i,(o,k) in enumerate(parts):
    for v in o.data.vertices:tree.insert(v.co,i)
tree.balance();active(body)
for o,k in parts:o.select_set(True)
bpy.ops.object.join();body.data.remesh_voxel_size=.009;body.data.use_remesh_preserve_volume=True
bpy.ops.object.voxel_remesh()
sm=body.modifiers.new('Skin transitions','SMOOTH');sm.factor=.65;sm.iterations=5;bpy.ops.object.modifier_apply(modifier=sm.name)
dec=body.modifiers.new('Game topology','DECIMATE');dec.ratio=.20;bpy.ops.object.modifier_apply(modifier=dec.name)
body.data.materials.clear();body.data.materials.append(skinmat)
for p in body.data.polygons:p.use_smooth=True

def mix(a,b,t):return a*(1-t)+b*t
gold,headcol,cream,dark=map(rgb,['efb52a','ffe05d','ffe49c','66501d'])
def torso_weights(z):
    c=smooth(.68,1.10,z);h=smooth(1.19,1.47,z)
    return {'Pelvis':1-c,'Chest':c*(1-h),'Head':c*h}
def weights(tag,z):
    side=tag[-2:];kind=tag.split('.')[0]
    if kind=='body':return torso_weights(z)
    if kind in ('arm','finger'):
        e=smooth(.886,1.035,z);w=smooth(.66,.775,z);shoulder=smooth(1.105,1.31,z)
        return {'Chest':shoulder, 'Arm'+side:(1-shoulder)*e,'Forearm'+side:(1-e)*w,'Palm'+side:(1-e)*(1-w)}
    if kind=='foot':return {'Foot'+side:1}
    k=smooth(.27,.415,z);a=smooth(.085,.18,z);p=smooth(.49,.65,z)
    return {'Pelvis':p,'Thigh'+side:(1-p)*k,'Shin'+side:(1-k)*a,'Foot'+side:(1-k)*(1-a)}
def putweights(o,i,dic):
    ls=sorted(((n,w) for n,w in dic.items() if w>.0005),key=lambda q:-q[1])[:4];tot=sum(w for n,w in ls)
    for n,w in ls:
        g=o.vertex_groups.get(n) or o.vertex_groups.new(name=n);g.add([i],w/tot,'REPLACE')
def paint(o,colors):
    attr=o.data.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='POINT');o.data.color_attributes.active_color=attr
    attr.data.foreach_set('color',np.array(colors,dtype=np.float32).reshape(-1))
cols=[]
for v in body.data.vertices:
    x,y,z=v.co;near=tree.find_n(v.co,8);ds={};sw=0
    for pt,j,dist in near:
        w=1/(.003+dist)**2;sw+=w;tag=tags[j];ds[tag]=ds.get(tag,0)+w
    wd={};color=np.zeros(3);base=mix(gold,headcol,smooth(.65,1.75,z))
    for tag,val in ds.items():
        wt=val/sw
        for name,weight in weights(tag,z).items():wd[name]=wd.get(name,0)+wt*weight
        c=base
        if tag=='body':
            # Pear-shaped marking traced in the front plane; restrict to the face of the belly.
            zz=(z-.955)/.299;wide=.372*(1-.23*zz);r=sqrt((x/max(.10,wide))**2+zz**2)
            c=mix(c,cream,(1-smooth(.955,1.045,r))*(1-smooth(-.04,.02,y)))
        elif tag.startswith(('arm','finger')):c=mix(dark,c,smooth(.66,.805,z))
        elif tag.startswith(('foot','leg')):c=mix(dark,c,smooth(.093,.218,z))
        color+=c*wt
    putweights(body,v.index,wd);cols.append([*color,1])
paint(body,cols)

# Smooth weights along connected skin, not through the air gap between arm and rib cage.
groups=list(body.vertex_groups);nvert=len(body.data.vertices);ng=len(groups);arr=np.zeros((nvert,ng))
for v in body.data.vertices:
    for g in v.groups:arr[v.index,g.group]=g.weight
edges=np.array([list(e.vertices) for e in body.data.edges]);src=np.r_[edges[:,0],edges[:,1]];dst=np.r_[edges[:,1],edges[:,0]];degree=np.maximum(1,np.bincount(dst,minlength=nvert))[:,None]
for _ in range(18):
    acc=np.zeros_like(arr);np.add.at(acc,dst,arr[src]);arr=.45*arr+.55*acc/degree
ids=np.argsort(-arr,axis=1)[:,:4];arr[arr<.001]=0
for g in groups:g.remove(list(range(nvert)))
for i,idx in enumerate(ids):
    total=sum(arr[i,j] for j in idx)
    for j in idx:
        if arr[i,j]>0:groups[j].add([i],arr[i,j]/total,'REPLACE')

# Paint the belly in texture space so interpolation over decimated triangles
# cannot scallop its border. The same packed texture travels in the GLB.
belmat=bpy.data.materials.new('Skin | belly atlas');belmat.use_nodes=True
tex=belmat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(W/'skin.png'));tex.image.pack();bs=belmat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.70;bs.inputs['Specular IOR Level'].default_value=.14;belmat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);body.data.materials.append(belmat)
uv=body.data.uv_layers.active or body.data.uv_layers.new(name='Atlas');uv.name='Atlas'
for p in body.data.polygons:
    ctr=p.center;x,y,z=ctr
    if tags[tree.find(ctr)[1]]=='body':
        p.material_index=1
        for li in p.loop_indices:
            vx,vy,vz=body.data.vertices[body.data.loops[li].vertex_index].co
            uv.data[li].uv=((vx/1.14+.5)*.5 if y<-.035 else .75,max(.001,min(.999,vz/1.80)))
    else:p.material_index=0

faces=[]
def finishface(o,m,c):
    o.data.materials.append(m);paint(o,c)
    for p in o.data.polygons:p.use_smooth=True
    g=o.vertex_groups.new(name='Head');g.add(list(range(len(o.data.vertices))),1,'REPLACE');faces.append(o)
for s in [-1,1]:
    vs=[];fc=[];cs=[];cx=.105*s;cz=1.655
    for j,r in enumerate(np.linspace(.0005,1.0,25)):
        for i in range(72):
            t=i*2*pi/72;lx=r*.046*cos(t);lz=r*.053*sin(t);x=cx+lx+lz*(-.28*s);z=cz+lz
            y=fy(x,z)-.003-.023*(1-r*r);vs.append((x,y,z))
            b=mix(rgb('9db75f'),rgb('82a14e'),smooth(.42,.91,r));b=mix(b,rgb('516632'),smooth(.82,.94,r));b=mix(b,rgb('e3db88'),smooth(.94,1,r))
            pupil=sqrt(((lx-.006*s)/.025)**2+((lz+.005)/.031)**2)
            b=mix(rgb('0c130d'),b,smooth(.965,1.035,pupil));cs.append([*b,1])
        if j:
            for i in range(72):
                a=(j-1)*72+i;b=(j-1)*72+(i+1)%72;fc.append((a,a+72,b+72,b))
    eye=geom('Iris.L' if s>0 else 'Iris.R',vs,fc);finishface(eye,eyemat,cs)
vs=[];fs=[]
for i in range(49):
    t=i/48;x=(2*t-1)*.071;z=1.558+.004*sin(pi*t);rad=.00065+.0029*sin(pi*t)**.65
    for j in range(10):
        a=j*2*pi/10;vs.append((x,fy(x,z)-.009+rad*cos(a),z+rad*sin(a)))
    if i:
        for j in range(10):
            a=(i-1)*10+j;b=(i-1)*10+(j+1)%10;fs.append((a,b,b+10,a+10))
o=geom('Mouth | resting line',vs,fs);finishface(o,lipmat,[[*rgb('322315'),1]]*len(vs))

exec(compile((W/'motion.py').read_text(encoding='utf-8'),str(W/'motion.py'),'exec'))
