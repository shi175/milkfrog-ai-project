rigdata=bpy.data.armatures.new('MilkFrog Skeleton');rig=bpy.data.objects.new('MilkFrog_Rig',rigdata);S.collection.objects.link(rig);active(rig)
bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,p=None):
    b=rigdata.edit_bones.new(n);b.head=h;b.tail=t
    if p:b.parent=rigdata.edit_bones[p]
    return b
bone('Root',(0,0,0),(0,0,.15)).use_deform=False
bone('Pelvis',(0,.025,.59),(0,.018,.91),'Root');bone('Chest',(0,.018,.91),(0,.014,1.35),'Pelvis');bone('Head',(0,.014,1.35),(0,-.105,1.74),'Chest')
for s in (-1,1):
    side='.L' if s==1 else '.R'
    def chain(names,pts,parent):
        for n,a,b in zip(names,pts,pts[1:]):
            bone(n+side,(s*a[0],*a[1:]),(s*b[0],*b[1:]),parent);parent=n+side
    chain(['Thigh','Shin','Foot'],[(.181,.037,.60),(.203,-.051,.34),(.175,.006,.10),(.24,-.265,.042)],'Pelvis')
    chain(['Arm','Forearm','Palm'],[(.287,.038,1.24),(.442,.003,.947),(.479,-.062,.71),(.467,-.112,.566)],'Chest')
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
clips={'Idle':72,'Walk':24,'Run':16,'Jump':18,'Land':9,'Wave':48};rig.animation_data_create()
for clip,frames in clips.items():
    action=bpy.data.actions.new(clip);action.use_fake_user=True;rig.animation_data.action=action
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
        pelshift=V((dx,0,dz));pb['Pelvis'].location=rest['Pelvis'].inverted()@pelshift
        rotE('Pelvis',lean*.27,tilt,twist);rotE('Chest',lean*.73,-tilt*.55,ch);rotE('Head',-lean*.55,-tilt*.3,look-ch*.38)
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
        for b in pb:
            if b.name=='Pelvis':b.keyframe_insert('location',frame=f+1,group=b.name)
            if b.name!='Root':b.keyframe_insert('rotation_quaternion',frame=f+1,group=b.name)
    print('ACTION',clip,action.frame_range[:],flush=True)
rig.animation_data.action=bpy.data.actions['Walk'];S.frame_start=1;S.frame_end=25;S.frame_set(1)
active(rig)
for o in [body]+faces:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'MilkFrog.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_anim_single_armature=True,export_optimize_animation_size=True,export_frame_range=False)
exec(compile((W/'studio.py').read_text(encoding='utf-8'),str(W/'studio.py'),'exec'))
