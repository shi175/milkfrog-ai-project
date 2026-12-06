from pathlib import Path
W=Path(__file__).parent
p=W/'build.py';s=p.read_text('utf-8-sig');s=s.replace("OUT=W.parent/'outputs'","OUT=W/'build'")
s=s.replace("name in ('arm','finger')","(name=='arm' or name.startswith(('digit','thumb')))")
s=s.replace("x+=.023*(1-smooth(.91,1.19,z));a*=.94","x+=.015*(1-smooth(.91,1.19,z));a*=.91")
s=s.replace("r-=.025*exp", "r-=.033*exp");s=s.replace("(.484,-.136,.007),(.492,-.087,0),(.491,-.038,.019)","(.488,-.14,.005),(.497,-.08,0),(.490,-.020,.014)")
s=s.replace("add('finger',[(xx,", "add('digit'+str(j),[(xx,").replace("add('finger',[(.462", "add('thumb',[(.462");s=s.replace("(.424,-.171,.640,.006,.008)","(.419,-.179,.637,.006,.008)");s=s.replace("(.236,-.255,.037,.061,.027)","(.233,-.231,.036,.057,.024)");s=s.replace("[-.068,0,.068]","[-.077,0,.077]").replace("add('foot',[(.219+dx", "add('toe'+str(j),[(.219+dx");s=s.replace("-.323+(.021", "-.334+(.024")
s=s.replace("size=.009", "size=.0065").replace("sm.iterations=5", "sm.iterations=8").replace("dec.ratio=.20", "dec.ratio=.138")
s=s.replace("def weights(tag,z):", "def weights(tag,z,x,y):");s=s.replace("if kind=='body':return torso_weights(z)","""if kind=='body':
        d=torso_weights(z);h=smooth(1.25,1.45,z)*(1-smooth(-.15,-.04,y));d={n:v*(1-h) for n,v in d.items()};d['Head']=d.get('Head',0)+h
        a=smooth(.15,.36,abs(x))*smooth(1.04,1.20,z)*(1-smooth(1.22,1.36,z))*.75
        d={n:v*(1-a) for n,v in d.items()};d['Collar'+('.L' if x>0 else '.R')]=a;return d
    if kind.startswith(('digit','thumb')):
        t=1-smooth(.594,.657,z) if kind!='thumb' else 1-smooth(.656,.707,z)
        n=('Finger'+kind[-1] if kind!='thumb' else 'Thumb')+side;return {n:t,'Palm'+side:1-t}
    if kind.startswith('toe'):
        t=1-smooth(-.258,-.182,y);return {'Toe'+kind[-1]+side:t,'Foot'+side:1-t}""");s=s.replace("{'Chest':shoulder, 'Arm'", "{'Collar'+side:shoulder, 'Arm'");s=s.replace('weights(tag,z).items()', 'weights(tag,z,x,y).items()');s=s.replace('range(18):','range(9):');
a=s.index('for p in body.data.polygons:\n    ctr=');b=s.index("exec(compile((W/'motion.py'",a)
s=s[:a]+'''for p in body.data.polygons:
    x,y,z=p.center;tag=tags[tree.find(p.center)[1]];p.material_index=1
    us=[]
    for i in p.loop_indices:
        vx,vy,vz=body.data.vertices[body.data.loops[i].vertex_index].co
        if tag=='body':
            rx,c,ry=profile(vz);theta=math.atan2(vx/max(.002,rx),-(vy-c)/max(.002,ry));u=(.5+theta/(2*pi))*.76
        else:u=.96 if tag.startswith(('toe','foot','leg')) else .87
        us.append(u)
        uv.data[i].uv=(u,max(.001,min(.999,vz/1.80)))
    if tag=='body' and max(us)-min(us)>.42:
        for i in p.loop_indices:uv.data[i].uv.x=.79
bs.inputs['Subsurface Weight'].default_value=.045;bs.inputs['Subsurface Radius'].default_value=(.19,.10,.045)
exec(compile((W/'face.py').read_text(encoding='utf-8-sig'),str(W/'face.py'),'exec'))
''' +s[b:];s=s.replace("read_text(encoding='utf-8')", "read_text(encoding='utf-8-sig')");p.write_text(s,'utf-8')
