extends Node3D
# Common low-poly kit: batched static pieces share a mesh, material and draw call.
var shapes={};var mats={};var batches={};var flock=[];var petals=[]
func shape(k):
 if shapes.has(k):return shapes[k]
 var m
 match k:
  'box':m=BoxMesh.new()
  'ell':m=SphereMesh.new();m.radial_segments=12;m.rings=6
  'cyl','cone':m=CylinderMesh.new();m.radial_segments=12;m.rings=1;m.height=1.;m.top_radius=0.0 if k=='cone' else .5;m.bottom_radius=.5
  'tor':m=TorusMesh.new();m.inner_radius=.90;m.outer_radius=1.;m.rings=36;m.ring_segments=6
 shapes[k]=m;return m
func material(c):
 if mats.has(c):return mats[c]
 var m=StandardMaterial3D.new();var hex=String(c).trim_prefix('+').trim_prefix('!');m.albedo_color=Color(hex);m.roughness=.76
 if c.begins_with('+'):m.emission_enabled=true;m.emission=Color(hex);m.emission_energy_multiplier=2.8
 if c.begins_with('!'):m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 mats[c]=m;return m
func piece_transform(p,s,rot=Vector3.ZERO):return Transform3D(Basis.from_euler(rot).scaled_local(s),p)
func put(k,p,s,c,rot=Vector3.ZERO):
 var key=k+':'+c
 if not batches.has(key):batches[key]=[]
 batches[key].append(piece_transform(p,s,rot))
func flush():
 for key in batches:
  var ks=key.split(':');var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=shape(ks[0]);mm.instance_count=batches[key].size()
  for i in mm.instance_count:mm.set_instance_transform(i,batches[key][i])
  var a=MultiMeshInstance3D.new();a.multimesh=mm;a.material_override=material(ks[1]);add_child(a)
  if ks[1].begins_with('!'):a.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
 batches.clear()
func piece(host,k,p,s,c,rot=Vector3.ZERO):
 var o=MeshInstance3D.new();o.mesh=shape(k);o.material_override=material(c);host.add_child(o);o.transform=piece_transform(p,s,rot);return o
func solid(host,p,s):
 var b=StaticBody3D.new();host.add_child(b);b.position=p;var c=CollisionShape3D.new();var box=BoxShape3D.new();box.size=s;c.shape=box;b.add_child(c);return b
func lamp(p,sz=1.):
 for spec in [['box',.13,1.05,.26,'797f74'],['cyl',.8,.36,1.2,'878e7b'],['box',1.42,.84,.16,'65726f'],['box',1.70,.52,.52,'+ffd084'],['cone',2.04,1.18,.44,'455958'],['ell',2.31,.17,.22,'bdac7a']]:put(spec[0],p+Vector3.UP*spec[1]*sz,Vector3(spec[2],spec[3],spec[2])*sz,spec[4]);
 for x in [-1,1]:
  for z in [-1,1]:put('box',p+Vector3(x*.28,1.69,z*.28)*sz,Vector3(.075,.52,.075)*sz,'495752')
func roof(p,r,h):
 # Curved eaves, ribbed tiles and a raised ridge, not overlapping flat pyramids.
 var st=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
 for side in 4:
  var rot=Basis(Vector3.UP,side*PI/2);var rows=[]
  for j in 7:
   var u=j/6.;var row=[]
   for i in 17:
    var t=i/8.-1.;var z=r*(.16+.84*u);var y=h*pow(1.-u,1.85)+.32*pow(abs(t),4.)*pow(u,2.);row.append(p+rot*Vector3(t*z,y,z))
   rows.append(row)
  for j in 6:
   for i in 16:
    for ij in [[j,i],[j+1,i+1],[j+1,i],[j,i],[j,i+1],[j+1,i+1]]:st.add_vertex(rows[ij[0]][ij[1]])
  for i in range(0,17,2):
   for j in 6:
    var a=rows[j][i];var b=rows[j+1][i];var d=b-a;var key='cyl:677975';if not batches.has(key):batches[key]=[]
    batches[key].append(Transform3D(Basis(Quaternion(Vector3.UP,d.normalized())).scaled_local(Vector3(.065,d.length()+.045,.065)),(a+b)*.5+Vector3.UP*.035))
  put('box',p+rot*Vector3(0,-.055,r*.95),Vector3(r*1.99,.16,.16),'905f40',Vector3(0,side*PI/2,0))
 st.generate_normals();var m=MeshInstance3D.new();m.mesh=st.commit();m.material_override=material('3c5458');m.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED;add_child(m)
func pavilion(p,r):
 for x in [-1,1]:
  for z in [-1,1]:
   var a=p+Vector3(x*r*.70,0,z*r*.70);put('cyl',a+Vector3.UP*1.75,Vector3(.30,3.5,.30),'854e35');put('cyl',a+Vector3.UP*.18,Vector3(.53,.36,.53),'999b83');put('box',a+Vector3.UP*3.18,Vector3(.64,.22,.64),'d4a875')
   put('ell',a+Vector3.UP*2.85,Vector3(.34,.50,.34),'+efa955')
 roof(p+Vector3.UP*3.45,r,1.45);roof(p+Vector3.UP*4.68,r*.66,1.15);put('ell',p+Vector3.UP*5.87,Vector3(.27,.40,.27),'c99d59');put('ell',p+Vector3.UP*2.45,Vector3(.67,.89,.67),'+ffb964');put('cyl',p+Vector3.UP*3.03,Vector3(.04,.66,.04),'805642')
func foreground():
 var rng=RandomNumberGenerator.new();rng.seed=61207
 for at in [Vector3(-4,0,-29),Vector3(4.8,0,-27),Vector3(-6,0,-24),Vector3(7,0,-24),Vector3(-8,0,-20),Vector3(8,0,-18)]:
  for i in 12:
   var a=rng.randf()*TAU;var r=rng.randf_range(.62,2.1);var p=at+Vector3(cos(a)*r,.01,sin(a)*r);put('ell',p,Vector3(.28+rng.randf()*.75,.05,.28+rng.randf()*.7),['527c63','648e70','72966a'][i%3]);if i%3==0:
    for j in 8:
     var q=j*TAU/8;put('ell',p+Vector3(cos(q)*.18,.18,sin(q)*.18),Vector3(.17,.48,.21),'dca0a3' if j%2 else 'f2c5bd',Vector3(sin(q)*.68,0,-cos(q)*.68))
    put('ell',p+Vector3.UP*.21,Vector3(.19,.13,.19),'e2b261')
  for i in 8:
   var p=at+Vector3(rng.randf_range(-.95,.95),0,rng.randf_range(-.65,.65));var h=rng.randf_range(.74,1.42);put('cone',p+Vector3.UP*h*.48,Vector3(.11,h,.08),'68875c',Vector3(.23,0,rng.randf_range(-.28,.30)));if i%2==0:put('ell',p+Vector3.UP*h*.94,Vector3(.08,.26,.08),'7d684b')
func architecture():
 pavilion(Vector3(0,4.5,0),3.7)
 # Wooden cross slats and side strings make the four stone slopes read as bridges.
 for side in 4:
  var yaw=side*PI/2.;var base=Basis(Vector3.UP,yaw)
  for row in 20:
   var z=19.7+row*.43;var y=1.85-(z-19.7)*.198;put('box',base*Vector3(0,y+.024,z),Vector3(4.5,.11,.14),'897159' if row%3 else '927c62',Vector3(0,yaw,0))
  for sign0 in [-1,1]:
   for row in 6:
    var z=19.8+row*1.6;var y=1.85-(z-19.7)*.198;put('cyl',base*Vector3(sign0*2.30,y+.29,z),Vector3(.145,.65,.145),'715844');put('ell',base*Vector3(sign0*2.30,y+.64,z),Vector3(.17,.14,.17),'a39476');if row<5:put('box',base*Vector3(sign0*2.3,y+.38,z+.8),Vector3(.09,.10,1.66),'87745c',Vector3(.194,yaw,0))
 for sides in 4:
  var q=Basis(Vector3.UP,sides*PI/2);var rot=Vector3(0,sides*PI/2,0)
  for radius in [19.9,14.4]:
   var deck=1.6 if radius>18 else 3.2;var reach=19 if deck<2 else 13
   for i in range(-reach,reach+1,2):
    if absi(i)<3:continue
    put('box',q*Vector3(i,deck-.22,radius),Vector3(1.94,.39,.33),'8c9283' if i%4==0 else '899082',rot);put('box',q*Vector3(i,deck-.49,radius-.12),Vector3(.15,.43,.45),'685749',rot)
    if i%4 in [1,-1]:put('cyl',q*Vector3(i,deck*.47,radius-.2),Vector3(.31,deck,.31),'655749')
 for x in [-1,1]:
  for z in [-1,1]:lamp(Vector3(x*3.0,4.5,z*3.),.67)

 for p in [Vector3(-4,1.6,-19),Vector3(19,1.6,-4),Vector3(4,1.6,19),Vector3(-19,1.6,4)]:lamp(p)
 for side in 4:
  var q=Basis(Vector3.UP,side*PI/2);for j in range(-9,10):
   if absi(j)<2:continue
   put('box',q*Vector3(j*2.0,1.66,18.75),Vector3(1.91,.08,2.1),'a3aa96' if j%3 else '99a18d',Vector3(0,side*PI/2,0))
 for i in range(-20,21,4):
  for side in 4:
   var q=Basis(Vector3.UP,side*PI/2);put('box',q*Vector3(i,.75,19.92),Vector3(.22,1.5,.22),'684b3e');put('box',q*Vector3(i,1.36,20.13),Vector3(4,.12,.9),'6e796e',Vector3(0,side*PI/2,0));put('box',q*Vector3(i,1.63,19.90),Vector3(4,.08,.20),'bbc2a8',Vector3(0,side*PI/2,0))
 solid(self,Vector3(0,3.10,-7.2),Vector3(3.2,.20,12));
 for i in 30:put('box',Vector3(0,3.15,-13+i*.40),Vector3(3.3,.12,.38),'977257' if i%4 else 'a58162')
 for x in [-1,1]:
  for i in 5:put('cyl',Vector3(x*1.48,4.35,-12.7+i*2.75),Vector3(.18,2.3,.18),'80553e')
  put('box',Vector3(x*1.52,5.50,-7.2),Vector3(.92,.15,12.),'4a605d',Vector3(0,0,x*-.20))
 for i in 4:put('box',Vector3(0,3.28+.28*i,-4.8+.55*i),Vector3(2.4,.22,.64),'b7a688');solid(self,Vector3(0,3.28+.28*i,-4.8+.55*i),Vector3(2.4,.22,.64))
 flush()
func shore():
 var rng=RandomNumberGenerator.new();rng.seed=92743
 for i in 56:
  var a=i*TAU/56.+rng.randf_range(-.04,.04);var p=Vector3(cos(a),0,sin(a));p*=rng.randf_range(38,42)/maxf(absf(p.x),absf(p.z))
  for j in 10:
   var at=p+Vector3(rng.randf_range(-.8,.8),0,rng.randf_range(-.8,.8));var h=rng.randf_range(1.,1.9);put('cone',at+Vector3.UP*h*.48,Vector3(.16,h,.10),'89975c',Vector3(rng.randf_range(-.24,.24),0,rng.randf_range(-.20,.20)));if j%3==0:put('ell',at+Vector3.UP*h*.88,Vector3(.1,.30,.1),'916d4c')
 for x in [-1,1]:
  for z in [-1,1]:
   var p=Vector3(x*35,0,z*36);put('cyl',p+Vector3.UP*3.,Vector3(.9,6,.86),'675447',Vector3(.08,0,-.13))
   for j in 8:
    var a=j*TAU/8;var top=p+Vector3(2.5*cos(a),5.4+.55*cos(a*3),2.5*sin(a));put('ell',top,Vector3(4.5,2.7,3.9),'778e67' if j%2 else '839b6d');
    for k in 6:put('cone',top+Vector3(cos(a+k)*1.8,-1.7,sin(a+k)*1.8),Vector3(.3,3.8,.34),'879f6d')
 for layer in 2:
  for i in 20:
   var a=i*TAU/20+.13*layer;var r=94+layer*32;put('ell',Vector3(cos(a)*r,-2,sin(a)*r),Vector3(39,rng.randf_range(17,34),32),'!92aeb7' if layer else '!829fa4')
 flush()
