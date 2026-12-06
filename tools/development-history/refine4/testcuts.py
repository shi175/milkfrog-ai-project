import bpy, bmesh, json, math, sys, os
from pathlib import Path
import numpy as np
from mathutils import Vector as V, Quaternion as Q, Euler, Matrix, kdtree
from math import sin, cos, pi, sqrt, exp

W=Path(__file__).resolve().parent
OUT=W/'build'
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
        if (name=='arm' or name.startswith(('digit','thumb'))):
            x+=.015*(1-smooth(.91,1.19,z))+.010*exp(-((z-1.01)/.10)**2);a*=.91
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
    r-=.033*exp(-((nz-1.0)/.17)**2)*abs(cos(theta))**4
    v.co=(r*cos(theta),c+d*sin(theta),nz)
bm.to_mesh(body.data);bm.free();body.data.materials.clear();body.name='MilkFrog | skin'
parts=[(body,'body')]
for s in (-1,1):
    def add(kind,rows,axis='z'): parts.append((loft(kind,rows,axis,s),kind+('.L' if s==1 else '.R')))
    add('arm',[(.235,.012,1.385,.016,.034),(.268,.021,1.318,.067,.095),(.301,.031,1.251,.081,.123),(.337,.036,1.18,.096,.137),(.389,.025,1.055,.091,.13),(.447,.005,.93,.083,.118),(.481,-.023,.813,.078,.099),(.486,-.057,.72,.071,.084),(.478,-.075,.66,.058,.075),(.469,-.089,.622,.045,.066),(.469,-.090,.606,.021,.045)])
    for j,(xx,yy,l) in enumerate([(.488,-.14,.005),(.497,-.08,0),(.490,-.020,.014)]):
        add('digit'+str(j),[(xx,yy,.674,.036,.034),(xx+.005,yy,.632,.033,.031),(xx-.003,yy-.005,.6,.030,.026),(xx-.021,yy-.012,.574+l,.026,.023),(xx-.035,yy-.019,.558+l,.018,.018),(xx-.04,yy-.021,.554+l,.006,.007)])
    add('thumb',[(.462,-.119,.725,.038,.037),(.451,-.144,.693,.033,.032),(.429,-.163,.658,.023,.024),(.424,-.171,.644,.014,.017),(.419,-.179,.637,.006,.008)])
    add('leg',[(.168,.052,.661,.074,.115),(.190,.043,.565,.141,.15),(.197,.023,.467,.141,.15),(.208,.012,.375,.124,.135),(.206,.012,.287,.099,.108),(.192,.008,.204,.070,.08),(.175,.006,.151,.044,.058),(.174,.002,.112,.040,.051),(.181,-.006,.078,.060,.069),(.18,-.014,.055,.049,.059)])
    add('foot',[(.174,.104,.049,.015,.022),(.174,.081,.054,.064,.043),(.175,.035,.062,.083,.056),(.189,-.034,.058,.096,.053),(.207,-.12,.048,.105,.044),(.228,-.194,.042,.109,.039),(.233,-.23,.039,.096,.035),(.233,-.231,.036,.057,.024)],'y')
    for j,dx in enumerate([-.077,0,.077]):
        y=-.334+(.024 if j!=1 else 0)
        add('toe'+str(j),[(.219+dx*.75,-.166,.05,.043,.039),(.229+dx,-.218,.041,.045,.038),(.241+dx*1.07,-.263,.035,.042,.032),(.248+dx*1.13,y+.015,.033,.036,.030),(.25+dx*1.15,y,.03,.017,.021),(.25+dx*1.15,y-.004,.03,.005,.009)],'y')

# Record which surface generated each sample before welding. This prevents a hand
# near the belly from borrowing torso weights simply because their heights match.
tags=[k for o,k in parts]
def isarm(k):return k.startswith(('arm','thumb','digit'))
clusters=[[(i,o,k) for i,(o,k) in enumerate(parts) if not isarm(k)],[(i,o,k) for i,(o,k) in enumerate(parts) if isarm(k) and k.endswith('.L')],[(i,o,k) for i,(o,k) in enumerate(parts) if isarm(k) and k.endswith('.R')]]
# Make a single continuous shoulder cap. Below the anatomical armpit the limbs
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
for cut in np.arange(.58,1.26,.025):
 todo=set(np.flatnonzero(xyz[:,2]<cut));sects=[]
 while todo:
    a=todo.pop();p=[a];stack=[a]
    while stack:
        for k in nb[stack.pop()]:
            if k in todo:todo.remove(k);p.append(k);stack.append(k)
    if len(p)>15:sects.append((round(xyz[p,0].mean(),2),len(p)))
 print('CUT',round(cut,3),sects)
print(body.matrix_world)
