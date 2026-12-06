from pathlib import Path
import numpy as np,json
w=Path(__file__).parent
p=np.array(json.loads((w/'profile.json').read_text()));z=p[:,0];h=np.maximum(0,z-z.min());ss=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1));t=(1-ss((z-.615)/.10));p[:,3]=p[:,3]*(1-t)+(.745-.025*h)*np.sqrt(h)*t;(w/'profile.json').write_text(json.dumps(p.tolist()))
def ed(name,reps):
 f=w/name;s=f.read_text(encoding='utf-8-sig');
 for a,b in reps:assert a in s,a;s=s.replace(a,b)
 f.write_text(s,'utf-8')
ed('build.py',[("vs=body.data.vertices; xyz=","body.data.validate();body.data.update()\nvs=body.data.vertices; xyz="),('    putweights(body,v.index,wd);', '''    if 1.055<z<1.46:
        side='.L' if x>0 else '.R';t=smooth(1.055,1.14,z)*(1-smooth(1.38,1.46,z));outside=smooth(.192,.378,abs(x))*exp(-((y-.02)/.23)**4);armshare=outside*(1-smooth(1.12,1.36,z));clshare=outside*(1-armshare)*.82
        shape=torso_weights(z);shape={n:v*(1-armshare-clshare) for n,v in shape.items()};shape['Arm'+side]=armshare;shape['Collar'+side]=clshare
        wd={n:wd.get(n,0)*(1-t)+shape.get(n,0)*t for n in set(wd)|set(shape)}
    putweights(body,v.index,wd);'''),('for _ in range(9):','for _ in range(16):')]);
ed('motion.py',[("cl=-s*15*liftarm","cl=-s*(29 if clip=='LotusSway' else 19)*liftarm"),('setabs(\'Arm\'+side,upper.rotation_difference(elbow-sh));setabs(\'Forearm\'+side,lower.rotation_difference(end-elbow));axis=V((-.03*s,-.06,-.12));q=axis.rotation_difference(aim);setabs(\'Palm\'+side,Q().slerp(q,liftarm))', '''qa=upper.rotation_difference(elbow-sh);qb=(qa@lower).rotation_difference(end-elbow)@qa;setabs('Arm'+side,qa);setabs('Forearm'+side,qb)
                axis=V((-.03*s,-.06,-.12));current=qb@axis;toaim=current.rotation_difference(aim);angle=min(toaim.angle,2*pi-toaim.angle);frac=liftarm*min(1.0,math.radians(67)/max(angle,.00001));setabs('Palm'+side,Q().slerp(toaim,frac)@qb)''')]);
ed('atlas.py',[('sm(.89,1.105,f)','sm(.936,1.074,f)')]);
ed('studio.py',[("floor.is_shadow_catcher=False;",'''# A continuous curved sweep presents the silhouette from all four angles.
rs=[]
for j in range(18):
    a=(pi/2)*j/17;r=8+4*sin(a);z=-.004+4*(1-cos(a));rs.append([(r*cos(i*2*pi/96),r*sin(i*2*pi/96),z) for i in range(96)])
rs.append([(12*cos(i*2*pi/96),12*sin(i*2*pi/96),12) for i in range(96)]);sweep=geom('Curved studio backdrop',[v for row in rs for v in row],[(j*96+i,(j+1)*96+i,(j+1)*96+(i+1)%96,j*96+(i+1)%96) for j in range(len(rs)-1) for i in range(96)]);stageobj(sweep);sweep.data.materials.append(m)
for facepoly in sweep.data.polygons:facepoly.use_smooth=True
floor.is_shadow_catcher=False;''')]);
ed('render.py',[("'front',(0,-7,.99)","'front',(0,-7,1.63)"),("'back',(-3.3,5.6,1.73)","'back',(3.3,5.6,1.73)")]);
ed('boneboard.py',[("(0,-7,.99)","(0,-7,1.63)")]);
