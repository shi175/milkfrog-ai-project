from pathlib import Path
W=Path(__file__).parent;p=W/'motion.py';s=p.read_text('utf-8-sig');s=s.replace("chain(['Arm','Forearm','Palm']", "bone('Collar'+side,(.04*s,.025,1.19),(.287*s,.038,1.24),'Chest')\n    chain(['Arm','Forearm','Palm']");s=s.replace("(.467,-.112,.566)],'Chest')", """(.467,-.112,.566)],'Collar'+side)
    for j,(x,y) in enumerate([(.488,-.14),(.497,-.08),(.490,-.020)]):
        chain(['Finger'+str(j)],[(x+.012,y,.644),(x-.027,y-.020,.559)],'Palm'+side)
    chain(['Thumb'],[(.469,-.129,.698),(.432,-.179,.64)],'Palm'+side)
    for j,x in enumerate([-.077,0,.077]):chain(['Toe'+str(j)],[(.231+x,-.21,.042),(.251+x*1.14,-.329,.031)],'Foot'+side)
for n,x in [('Lids',-.07),('Jaw',0),('Grin',.07)]:
    bone(n,(x,-.32,1.46),(x,-.32,1.51),'Head').use_deform=False""");s=s.replace("clips={'Idle'", "clips={'LotusSway':76,'Laugh':66,'CheekPoint':58,'Idle'");s=s.replace("for clip,frames in clips.items():", "keys=face.data.shape_keys; keys.animation_data_create();pairs=[]\nfor clip,frames in clips.items():");s=s.replace("for f in range(frames+1):", "fac=bpy.data.actions.new('Face.'+clip);fac.use_fake_user=True;keys.animation_data.action=fac;pairs.append((clip,action,fac))\n    for f in range(frames+1):");s=s.replace("pelshift=V((dx,0,dz));", """env=curve([(0,0),(.18,1),(.81,1),(1,0)],t);phase=sin(ang*1.5-.5);blink=0;jaw=0;grin=0
        if clip=='LotusSway':
            tilt=env*(9*phase);lean=env*(2+3*cos(ang*1.5));ch=env*7*cos(ang*1.5);look=-ch*.5;dx=.038*phase*env;dz=-.022*env;grin=.60*env
        elif clip=='Laugh':
            dip=curve([(0,0),(.16,.64),(.33,-.60),(.48,.95),(.67,-.53),(.83,.37),(1,0)],t)
            lean=22*dip;dz=-.085*max(dip,0);look=4*env*sin(ang*1.4);jaw=curve([(0,0),(.12,.22),(.27,.97),(.39,.75),(.48,.42),(.63,1),(.74,.87),(.85,.35),(1,0)],t);blink=min(1,jaw*1.30);grin=.40*env*(1-jaw)
        elif clip=='CheekPoint':
            tilt=-6*env;lean=1.4*env;look=8*env;grin=.73*env;dx=-.015*env;dz=-.011*env
        if clip in ('Idle','CheekPoint','LotusSway','Wave'):
            mid={'Idle':.72,'CheekPoint':.70,'LotusSway':.47,'Wave':.30}[clip];blink=max(blink,curve([(mid-.045,0),(mid-.006,1),(mid+.014,.94),(mid+.067,0)],t))
        pelshift=V((dx,0,dz));""");s=s.replace("for b in pb:\n            if b.name=='Pelvis':", """    # Independent clavicle, palm and digital motion (not one rigid hand).
            cl=0;ac=0;fcurl=0;toe=0
            if walk:cl=-s*1.6*cos(ang+(.0 if s==1 else pi));toe=-math.degrees(roll)*.80 if roll>0 else 0;fcurl=3+3*cos(2*pi*u)
            if clip=='Wave' and s==1: cl=-s*9*waveamt;fcurl=-7*waveamt
            if clip=='Laugh':
                cl=-s*(5+4*sin(ang*2))*env;rotE('Arm'+side,-19*env,-s*9*env,0);rotE('Forearm'+side,-(24+15*sin(ang*2))*env,-s*7*env,0);fcurl=20*env
            if clip in ('LotusSway','CheekPoint'):
                liftarm=env if clip=='LotusSway' or s==1 else .0;cl=-s*15*liftarm
            rotE('Collar'+side,0,cl,0)
            if clip in ('LotusSway','CheekPoint') and (clip=='LotusSway' or s==1):
                sh=hd('Arm'+side)
                if clip=='LotusSway':
                    # Walk wrist from the outside of the shoulder to the crown, never through the face.
                    sign=phase*s;target=V((s*(.24+.15*sign)+dx,-.15+.09*sign,1.76+.15*sign));pole=V((s,.08,.28));aim=V((-s*(.70-.22*sign),-.23,.48+.68*sign))
                else:
                    target=hd('Head')+worldrot('Head')@V((.207,-.245,.23));pole=V((s,-.29,-.45));aim=worldrot('Head')@V((-.58,-.16,.65))
                start=pr['Palm'+side];to=start.lerp(target,liftarm);to.x+=s*.21*sin(pi*liftarm)
                upper=pr['Forearm'+side]-pr['Arm'+side];lower=pr['Palm'+side]-pr['Forearm'+side];di=(to-sh).normalized();d=max(.06,min((to-sh).length,upper.length+lower.length-.0001));line=(upper.length**2-lower.length**2+d*d)/(2*d);nrm=(pole-di*di.dot(pole)).normalized();elbow=sh+di*line+nrm*sqrt(max(0,upper.length**2-line**2));end=sh+di*d
                setabs('Arm'+side,upper.rotation_difference(elbow-sh));setabs('Forearm'+side,lower.rotation_difference(end-elbow));axis=V((-.03*s,-.06,-.12));q=axis.rotation_difference(aim);setabs('Palm'+side,Q().slerp(q,liftarm))
                fcurl=14*liftarm
            for j in range(3):
                curl=fcurl if clip!='CheekPoint' or s!=1 else (-8 if j==0 else 46-.5*j)*env
                rotE('Finger'+str(j)+side,0,s*curl,0);rotE('Toe'+str(j)+side,toe*(1-abs(j-1)*.12),0,0)
            rotE('Thumb'+side,-fcurl*.50,s*fcurl*.24,0)
        for nm,driver,val in [('Blink','Lids',blink),('JawOpen','Jaw',jaw),('Smile','Grin',grin)]:
            sk=keys.key_blocks[nm];sk.value=val;sk.keyframe_insert('value',frame=f+1);pb[driver].location.y=val*.04;pb[driver].keyframe_insert('location',frame=f+1,group=driver)
        for b in pb:
            if b.name=='Pelvis':""");s=s[:s.index("rig.animation_data.action=bpy.data.actions['Walk']")]+"exec(compile((W/'publish.py').read_text(encoding='utf-8-sig'),str(W/'publish.py'),'exec'))\n";p.write_text(s,'utf-8')
