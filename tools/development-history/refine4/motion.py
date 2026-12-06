rigdata=bpy.data.armatures.new('MilkFrog Skeleton');rig=bpy.data.objects.new('MilkFrog_Rig',rigdata);S.collection.objects.link(rig);active(rig)
bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,p=None):
    b=rigdata.edit_bones.new(n);b.head=h;b.tail=t
    if p:
        b.parent=rigdata.edit_bones[p]
        if (b.head-b.parent.tail).length < .00001:b.use_connect=True
    return b
bone('Root',(0,0,0),(0,0,.15)).use_deform=False
bone('Pelvis',(0,.025,.59),(0,.020,.78),'Root');bone('Spine',(0,.020,.78),(0,.016,.965),'Pelvis');bone('Chest',(0,.016,.965),(0,.014,1.236),'Spine');bone('Neck',(0,.014,1.236),(0,.014,1.35),'Chest');bone('Head',(0,.014,1.35),(0,-.105,1.74),'Neck')
for s in (-1,1):
    side='.L' if s==1 else '.R'
    def chain(names,pts,parent):
        for n,a,b in zip(names,pts,pts[1:]):
            bone(n+side,(s*a[0],*a[1:]),(s*b[0],*b[1:]),parent);parent=n+side
    chain(['Thigh','Shin','Foot'],[(.181,.037,.60),(.203,-.051,.34),(.175,.006,.10),(.24,-.265,.042)],'Pelvis')
    bone('Collar'+side,(.04*s,.025,1.19),(.287*s,.038,1.24),'Chest')
    chain(['Arm','Forearm','Palm'],[(.287,.038,1.24),(.442,.003,.947),(.479,-.062,.71),(.467,-.112,.566)],'Collar'+side)
    for j,(x,y) in enumerate([(.488,-.14),(.497,-.08),(.490,-.020)]):
        k='Finger'+str(j);lift=(.005,0,.014)[j];chain([k,k+'Tip'],[(x+.012,y,.646),(x+.008,y-.006,.597+lift),(x-.024,y-.021,.558+lift)],'Palm'+side)
    chain(['Thumb','ThumbTip'],[(.469,-.129,.698),(.449,-.16,.666),(.434,-.179,.64)],'Palm'+side)
    for j,x in enumerate([-.077,0,.077]):chain(['Toe'+str(j)],[(.231+x,-.21,.042),(.251+x*1.14,-.329,.031)],'Foot'+side)
for n,x in [('Lids',-.07),('Jaw',0),('Grin',.07)]:
    bone(n,(x,-.32,1.46),(x,-.32,1.51),'Head').use_deform=False
bpy.ops.object.mode_set(mode='OBJECT');rigdata.display_type='STICK';rig.show_in_front=False
for o in [body]+faces:
    o.parent=rig;mod=o.modifiers.new('MilkFrog skinning','ARMATURE');mod.object=rig
    mod.use_deform_preserve_volume=False
pb=rig.pose.bones;rest={b.name:b.matrix_local.to_quaternion() for b in rigdata.bones};pr={b.name:b.head_local.copy() for b in rigdata.bones};localrot={}
def rot(n,q):
    p=pb[n];p.rotation_quaternion=rest[n].inverted() @ q @ rest[n];localrot[n]=q
def rotE(n,x=0,y=0,z=0):rot(n,Euler(tuple(math.radians(v) for v in (x,y,z))).to_quaternion())
def worldrot(n):
    p=pb[n].parent;return (worldrot(p.name) if p else Q()) @ localrot.get(n,Q())
def hd(n):
    p=pb[n].parent
    if n=='Pelvis':return pr[n]+pelshift
    if p:return hd(p.name)+worldrot(p.name)@(pr[n]-pr[p.name])
    return pr[n].copy()
def setabs(n,q):rot(n,worldrot(pb[n].parent.name).inverted() @ q)
def leg(s,ank,angle):
    e='.L' if s>0 else '.R';th,sh,ft=[v+e for v in ('Thigh','Shin','Foot')];hip=hd(th)
    a=(pr[sh]-pr[th]);b=(pr[ft]-pr[sh]);di=(ank-hip).normalized();d=max(.06,min((ank-hip).length,a.length+b.length-.00003))
    pole=V((s*.115,-1,0));pole=(pole-di*di.dot(pole)).normalized();v=(a.length**2-b.length**2+d*d)/(2*d)
    knee=hip+di*v+pole*sqrt(max(0,a.length**2-v*v));end=hip+di*d
    setabs(th,a.rotation_difference(knee-hip));setabs(sh,b.rotation_difference(end-knee));setabs(ft,Q((1,0,0),angle))
def curve(points,t):
    if t<=points[0][0]:return points[0][1]
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:return x+(y-x)*smooth(a,b,t)
    return points[-1][1]
clips={'LotusSway':76,'Laugh':66,'CheekPoint':58,'Idle':72,'Walk':24,'Run':16,'Jump':18,'Land':9,'Wave':48};rig.animation_data_create()
keys=face.data.shape_keys; keys.animation_data_create();pairs=[]
for clip,frames in clips.items():
    action=bpy.data.actions.new(clip);action.use_fake_user=True;rig.animation_data.action=action
    fac=bpy.data.actions.new('Face.'+clip);fac.use_fake_user=True;keys.animation_data.action=fac;pairs.append((clip,action,fac))
    for f in range(frames+1):
        t=f/frames;ang=2*pi*t;walk=clip in ('Walk','Run');run=clip=='Run';localrot={}
        for b in pb:b.matrix_basis=Matrix.Identity(4)
        tilt=0;twist=0;lean=0;dx=0;dz=0;ch=0;look=0;lift=0;waveamt=0
        if walk:
            dx=(.027 if not run else .020)*sin(ang);dz=(-.047 if not run else -.055)-(.017 if not run else .033)*cos(ang*2-.55)
            tilt=(3.0 if not run else 4.0)*sin(ang+.25);twist=(4 if not run else 7)*cos(ang);lean=4 if not run else 9;ch=-twist*1.65
        elif clip=='Idle':
            dz=.006*(cos(ang)-1);tilt=.65*sin(ang);look=2.2*sin(ang);lean=.7*sin(ang)
        elif clip=='Jump':
            dz=curve([(0,-.035),(.16,.008),(.62,-.025),(1,-.005)],t);lift=curve([(0,.005),(.18,.015),(.62,.119),(1,.024)],t);lean=curve([(0,9),(.4,2),(1,5)],t)
        elif clip=='Land':
            dz=curve([(0,-.015),(.32,-.134),(.8,-.012),(1,0)],t);lean=curve([(0,5),(.34,14),(1,0)],t)
        elif clip=='Wave':
            waveamt=curve([(0,0),(.22,1),(.72,1),(1,0)],t);tilt=-4*waveamt;look=-6*waveamt;dx=-.021*waveamt;dz=-.012*waveamt
        env=curve([(0,0),(.18,1),(.81,1),(1,0)],t);phase=sin(ang*1.5-.5);blink=0;jaw=0;grin=0
        if clip=='LotusSway':
            tilt=env*(9*phase);lean=env*(2+3*cos(ang*1.5));ch=env*7*cos(ang*1.5);look=-ch*.5;dx=.038*phase*env;dz=-.022*env;grin=.60*env
        elif clip=='Laugh':
            dip=curve([(0,0),(.16,.64),(.33,-.60),(.48,.95),(.67,-.53),(.83,.37),(1,0)],t)
            lean=22*dip;dz=-.085*max(dip,0);look=4*env*sin(ang*1.4);jaw=curve([(0,0),(.12,.22),(.27,.97),(.39,.75),(.48,.42),(.63,1),(.74,.87),(.85,.35),(1,0)],t);blink=min(1,jaw*1.30);grin=.40*env*(1-jaw)
        elif clip=='CheekPoint':
            tilt=-6*env;lean=1.4*env;look=8*env;grin=.73*env;dx=-.015*env;dz=-.011*env
        if clip in ('Idle','CheekPoint','LotusSway','Wave'):
            mid={'Idle':.72,'CheekPoint':.70,'LotusSway':.47,'Wave':.30}[clip];blink=max(blink,curve([(mid-.045,0),(mid-.006,1),(mid+.014,.94),(mid+.067,0)],t))
        pelshift=V((dx,0,dz));pb['Pelvis'].location=rest['Pelvis'].inverted()@pelshift
        rotE('Pelvis',lean*.27,tilt,twist);rotE('Spine',lean*.26,-tilt*.18,ch*.32);rotE('Chest',lean*.47,-tilt*.37,ch*.68);rotE('Neck',-lean*.21,-tilt*.12,(look-ch*.38)*.36);rotE('Head',-lean*.34,-tilt*.18,(look-ch*.38)*.64)
        for s in (-1,1):
            side='.L' if s==1 else '.R';u=(t+(0 if s==1 else .5))%1;ank=pr['Foot'+side].copy();roll=0;sw=0;el=0;fan=0;hand=0
            if walk:
                duty=.49 if run else .59;span=.47 if run else .40
                if u<duty:
                    v=u/duty;ank.y+=span*(v-.5);roll=math.radians(-7*(1-smooth(0,.23,v))+(18 if run else 13)*smooth(.58,1,v))
                else:
                    v=(u-duty)/(1-duty);h=v*v*(3-2*v);ank.y+=span*(.5-h)+span*(1-duty)/duty*(2*v**3-3*v*v+v)
                    ank.z+=(.15 if run else .105)*sin(pi*v)**2;ank.x+=s*.019*sin(pi*v)**2
                    roll=math.radians((18 if run else 13)*(1-smooth(0,.6,v))-7*smooth(.52,1,v))
                ank.z+=(.279 if roll>0 else -.080)*sin(roll)
                sw=(30 if run else 18)*cos(2*pi*u-.17);el=(-23 if run else -7)-(11 if run else 4)*cos(2*pi*u);fan=s*(4 if run else 1.7)
            elif clip=='Idle':sw=1.2*sin(ang-.2);el=-1.1*(1-cos(ang))
            elif clip=='Jump':
                ank.z+=lift;ank.y+=lift*.48;sw=-curve([(0,-9),(.4,30),(1,16)],t);fan=-s*curve([(0,7),(.48,22),(1,12)],t);el=-17*sin(pi*t)
            elif clip=='Land':sw=-lean*.9;fan=-s*lean*.7;el=-lean*.7
            elif clip=='Wave' and s==1:
                fan=-(76+4*sin(ang*3))*waveamt;sw=-16*waveamt;el=-15*waveamt;hand=(-17+22*sin(ang*3))*waveamt
            leg(s,ank,roll);rotE('Arm'+side,sw,fan,0);rotE('Forearm'+side,el,(-64+8*cos(ang*3))*waveamt if s==1 else 0,0);rotE('Palm'+side,0,hand,0)
            # Independent clavicle, palm and digital motion (not one rigid hand).
            cl=0;ac=0;fcurl=0;toe=0
            if walk:cl=-s*1.6*cos(ang+(.0 if s==1 else pi));toe=-math.degrees(roll)*.80 if roll>0 else 0;fcurl=3+3*cos(2*pi*u)
            if clip=='Wave' and s==1: cl=-s*9*waveamt;fcurl=-7*waveamt
            if clip=='Laugh':
                cl=-s*(4+2*sin(ang*2))*env;rotE('Arm'+side,-11*env,s*3*env,0);rotE('Forearm'+side,-(26+11*sin(ang*2))*env,s*6*env,0);fcurl=20*env
            if clip in ('LotusSway','CheekPoint'):
                liftarm=env if clip=='LotusSway' or s==1 else .0;cl=-s*(29 if clip=='LotusSway' else 19)*liftarm
            rotE('Collar'+side,0,cl,0)
            if clip in ('LotusSway','CheekPoint') and (clip=='LotusSway' or s==1):
                sh=hd('Arm'+side)
                if clip=='LotusSway':
                    # Walk wrist from the outside of the shoulder to the crown, never through the face.
                    sign=phase*s;target=V((s*(.24+.15*sign)+dx,-.15+.09*sign,1.76+.15*sign));pole=V((s,.08,.28));aim=V((-s*(.70-.22*sign),-.23,.48+.68*sign))
                else:
                    target=hd('Head')+worldrot('Head')@V((.289,-.215,.185));pole=V((s,-.29,-.45));aim=worldrot('Head')@V((-.70,-.34,.43))
                start=pr['Palm'+side];to=start.lerp(target,liftarm);to.x+=s*.21*sin(pi*liftarm)
                upper=pr['Forearm'+side]-pr['Arm'+side];lower=pr['Palm'+side]-pr['Forearm'+side];di=(to-sh).normalized();d=max(.06,min((to-sh).length,upper.length+lower.length-.0001));line=(upper.length**2-lower.length**2+d*d)/(2*d);nrm=(pole-di*di.dot(pole)).normalized();elbow=sh+di*line+nrm*sqrt(max(0,upper.length**2-line**2));end=sh+di*d
                qa=upper.rotation_difference(elbow-sh);qb=(qa@lower).rotation_difference(end-elbow)@qa;setabs('Arm'+side,qa);setabs('Forearm'+side,qb)
                axis=V((-.03*s,-.06,-.12));current=qb@axis;toaim=current.rotation_difference(aim);angle=min(toaim.angle,2*pi-toaim.angle);frac=liftarm*min(1.0,math.radians(67)/max(angle,.00001));setabs('Palm'+side,Q().slerp(toaim,frac)@qb)
                fcurl=14*liftarm
            for j in range(3):
                curl=fcurl if clip!='CheekPoint' or s!=1 else (-8 if j==0 else 46-.5*j)*env
                rotE('Finger'+str(j)+side,0,s*curl*.76,0);rotE('Finger'+str(j)+'Tip'+side,0,s*curl*.63,0);rotE('Toe'+str(j)+side,toe*(1-abs(j-1)*.12),0,0)
            rotE('Thumb'+side,-fcurl*.42,s*fcurl*.22,0);rotE('ThumbTip'+side,-fcurl*.37,s*fcurl*.22,0)
        for nm,driver,val in [('Blink','Lids',blink),('JawOpen','Jaw',jaw),('Smile','Grin',grin)]:
            sk=keys.key_blocks[nm];sk.value=val;sk.keyframe_insert('value',frame=f+1);pb[driver].location.y=val*.04;pb[driver].keyframe_insert('location',frame=f+1,group=driver)
        for b in pb:
            if b.name=='Pelvis':b.keyframe_insert('location',frame=f+1,group=b.name)
            if b.name!='Root':b.keyframe_insert('rotation_quaternion',frame=f+1,group=b.name)
    print('ACTION',clip,action.frame_range[:],flush=True)
exec(compile((W/'publish.py').read_text(encoding='utf-8-sig'),str(W/'publish.py'),'exec'))
