# Facial surface: one mesh, aligned morph targets for closed lids, smile and open mouth.
fv=[];ff=[];fc=[];cm=[];mt=[];bt=[];st=[]
def vert(p,colour,material=0,blink=None,jaw=None,smile=None):
    fv.append(p);fc.append([*colour,1]);mt.append(jaw if jaw is not None else p);bt.append(blink if blink is not None else p);st.append(smile if smile is not None else p);return len(fv)-1
def poly(loop,m):ff.append(loop);cm.append(m)
for side in [-1,1]:
    start=len(fv);cx=.108*side;cz=1.655;seg=80;nr=27
    for j in range(nr+1):
        r=.0006 if j==0 else j/nr
        for i in range(seg):
            a=i*2*pi/seg;lx=r*.046*cos(a);lz=r*.053*sin(a);x=cx+lx-lz*.26*side;z=cz+lz
            y=fy(x,z)-.0037-.019*(1-r*r)
            col=mix(rgb('aec170'),rgb('82a84e'),smooth(.23,.89,r));col=mix(col,rgb('61783d'),smooth(.86,.95,r));col=mix(col,rgb('e4cd68'),smooth(.933,1,r))
            d=sqrt(((lx-.006*side)/.0255)**2+((lz+.005)/.030)**2)
            col=mix(rgb('0c160e'),col,smooth(.945,1.055,d));gl=sqrt(((lx+.0008)/.0048)**2+((lz-.008)/.0052)**2);col=mix(col,rgb('859670'),.55*(1-smooth(.62,1.10,gl)))
            xb=cx+lx*1.04;zb=cz-.008+.012*(1-(lx/.048)**2)+lz*.061
            vert((x,y,z),col,blink=(xb,fy(xb,zb)-.010-.001*(1-r*r),zb))
    for j in range(nr):
        for i in range(seg):
            k=start+j*seg+i;b=start+j*seg+(i+1)%seg;poly((k,b,b+seg,k+seg),0)
# Rows trace the lip, teeth and tongue independently; at rest the teeth/tongue rows
# collapse rather than producing a white line. Every pose is projected to the snout.
nx=72;ny=24;start=len(fv)
for j in range(ny+1):
    v=j/ny
    for i in range(nx+1):
        u=i*2/nx-1;rad=pow(max(0.,1-u*u),.58);restv=.22*v+.78*min(1.,max(0.,(v-.25)/.47));x=.071*u
        z=1.555+.0031*(1-u*u)+(.5-restv)*.008*rad
        def pt(x,z,off):return (x,fy(x,z)-off,z)
        rest=pt(x,z,.0095+.0008*rad-.010*max(0.,1-v/.25,v/.28-2.57));xx=.126*u;zz=1.503+.034*u*u+(.5-v)*.192*rad
        opened=pt(xx,zz,.0108+.0012*rad)
        sx=.091*u;sz=1.554+.030*u*u+(.5-restv)*.011*rad;smiled=pt(sx,sz,.0106)
        toothline=.20+.018*cos(u*pi*5);show=(1-smooth(.68,.92,abs(u)))*(1-smooth(toothline-.013,toothline+.02,v))*smooth(.003,.060,v)
        col=mix(rgb('331619'),rgb('571e23'),smooth(.36,.86,v));col=mix(col,rgb('f4e3ba'),show)
        tongue=smooth(.74+.12*u*u,.83+.14*u*u,v)*(1-smooth(.63,.91,abs(u)));col=mix(col,rgb('ba635d'),tongue)
        col=mix(col,rgb('553422'),max(1-smooth(.006,.035,v),smooth(.966,1,v)))
        vert(rest,col,jaw=opened,smile=smiled)
for j in range(ny):
    for i in range(nx):
        k=start+j*(nx+1)+i;poly((k,k+nx+1,k+nx+2,k+1),1)
face=geom('Face • eyes and mouth',fv,ff);face.data.materials.append(eyemat);face.data.materials.append(lipmat);paint(face,fc)
for p,idx in zip(face.data.polygons,cm):p.material_index=idx;p.use_smooth=True
uvf=face.data.uv_layers.new(name='Surface');
for loop in face.data.loops:
    x,y,z=face.data.vertices[loop.vertex_index].co;uvf.data[loop.index].uv=(.5+x/.45,(z-1.25)/.5)
face.vertex_groups.new(name='Head').add(list(range(len(fv))),1.0,'REPLACE');faces=[face];face.shape_key_add(name='Basis')
for n,coords in [('Blink',bt),('JawOpen',mt),('Smile',st)]:
    sk=face.shape_key_add(name=n);sk.data.foreach_set('co',np.array(coords,dtype=np.float32).reshape(-1));sk.value=0.0

