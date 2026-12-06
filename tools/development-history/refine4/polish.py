from pathlib import Path
w=Path(__file__).parent
p=w/'build.py';s=p.read_text(encoding='utf-8-sig').replace('.033*exp(-((nz-1.0)', '.016*exp(-((nz-1.0)').replace('narrow=.033*exp','narrow=.016*exp').replace('margin=.028','margin=.021').replace('max(0,abs(y-cc)-b)','(y-cc)*.68');s=s.replace('body.data.validate();body.data.update()', '''body.data.validate();body.data.update()
# Remove tiny enclosed remesh fragments; keep the contiguous exterior.
bm=bmesh.new();bm.from_mesh(body.data);start=max(bm.verts,key=lambda v:v.co.z);stack=[start];connected={start}
while stack:
    for e in stack.pop().link_edges:
        for v in e.verts:
            if v not in connected:stack.append(v);connected.add(v)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in connected],context='VERTS');bm.to_mesh(body.data);bm.free();body.data.update()''');s=s.replace('cols=[]\nfor v in body.data.vertices:', '''# Shoulder ownership is the ratio of two shortest paths measured along the
# connected skin, not an interpolation through the empty armpit.
import heapq
adj=[[(j,math.dist(xyz[i],xyz[j])) for j in js] for i,js in enumerate(nb)]
def distance(seed):
    ds=np.full(len(xyz),np.inf);idx=np.flatnonzero(seed);q=[(0.,int(i)) for i in idx];ds[idx]=0
    while q:
        d,i=heapq.heappop(q)
        if ds[i]<d:continue
        for j,cost in adj[i]:
            v=d+cost
            if v<ds[j]:ds[j]=v;heapq.heappush(q,(v,j))
    return ds
x,y,z=xyz.T;da=distance((idsurf>0)&low);dc=distance(((idsurf==0)&low)|(z>1.4)|((z>1.14)&(abs(y-.02)>.224))|(abs(x)<.14));ph=dc/np.maximum(.00001,dc+da)
cols=[]
for v in body.data.vertices:''');a=s.index('    if 1.055<z<1.46:');b=s.index('    putweights(body,v.index,wd)',a);s=s[:a]+'''    if 1.055<z<1.46:
        side='.L' if x>0 else '.R';t=smooth(1.055,1.083,z);phi=float(ph[v.index]);armshare=phi*(1-.94*smooth(1.11,1.35,z));extra=.40*smooth(1.083,1.235,z)*(1-smooth(1.23,1.40,z))*smooth(.14,.32,abs(x))*exp(-((y-.02)/.20)**4);clshare=phi-armshare+(1-phi)*extra
        shape=torso_weights(z);shape={n:v*(1-armshare-clshare) for n,v in shape.items()};shape['Arm'+side]=armshare;shape['Collar'+side]=clshare
        wd={n:wd.get(n,0)*(1-t)+shape.get(n,0)*t for n in set(wd)|set(shape)}
'''+s[b:];p.write_text(s,'utf-8')
