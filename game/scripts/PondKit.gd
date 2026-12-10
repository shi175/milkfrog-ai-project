extends Node3D
# Grand Chinese Water-Garden Kit: batched static pieces share mesh, material and draw call.
var shapes={}
var mats={}
var batches={}
var flock=[]
var petals=[]

func shape(k):
	if shapes.has(k):return shapes[k]
	var m
	match k:
		'box':m=BoxMesh.new()
		'ell':m=SphereMesh.new();m.radial_segments=14;m.rings=7
		'cyl','cone':m=CylinderMesh.new();m.radial_segments=14;m.rings=1;m.height=1.;m.top_radius=0.0 if k=='cone' else .5;m.bottom_radius=.5
		'tor':m=TorusMesh.new();m.inner_radius=.88;m.outer_radius=1.;m.rings=36;m.ring_segments=8
	shapes[k]=m;return m

func material(c):
	if mats.has(c):return mats[c]
	var m=StandardMaterial3D.new()
	var hex=String(c).trim_prefix('+').trim_prefix('!').trim_prefix('*')
	m.albedo_color=Color(hex);m.roughness=.74
	if c.begins_with('+'):
		m.emission_enabled=true;m.emission=Color(hex);m.emission_energy_multiplier=2.8
	elif c.begins_with('*'):
		m.metallic=.78;m.roughness=.26
	elif c.begins_with('!'):
		m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	mats[c]=m;return m

func piece_transform(p,s,rot=Vector3.ZERO):
	return Transform3D(Basis.from_euler(rot).scaled_local(s),p)

func put(k,p,s,c,rot=Vector3.ZERO):
	var key=k+':'+c
	if not batches.has(key):batches[key]=[]
	batches[key].append(piece_transform(p,s,rot))

func flush():
	for key in batches:
		var ks=key.split(':')
		var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=shape(ks[0]);mm.instance_count=batches[key].size()
		for i in mm.instance_count:mm.set_instance_transform(i,batches[key][i])
		var a=MultiMeshInstance3D.new();a.multimesh=mm;a.material_override=material(ks[1]);add_child(a)
		if ks[1].begins_with('!'):a.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	batches.clear()

func piece(host,k,p,s,c,rot=Vector3.ZERO):
	var o=MeshInstance3D.new();o.mesh=shape(k);o.material_override=material(c);host.add_child(o);o.transform=piece_transform(p,s,rot);return o

func solid(host,p,s):
	var b=StaticBody3D.new();host.add_child(b);b.position=p;var c=CollisionShape3D.new();var box=BoxShape3D.new();box.size=s;c.shape=box;b.add_child(c);return b

func lamp(p,sz=1.):
	for spec in [['box',.13,1.12,.26,'7c8378'],['cyl',.8,.36,1.22,'8a9280'],['box',1.42,.88,.16,'65726f'],['box',1.72,.54,.54,'+ffd084'],['cone',2.06,1.24,.46,'3d5355'],['ell',2.34,.18,.24,'*d4b168']]:
		put(spec[0],p+Vector3.UP*spec[1]*sz,Vector3(spec[2],spec[3],spec[2])*sz,spec[4])
	for x in [-1,1]:
		for z in [-1,1]:
			put('box',p+Vector3(x*.29,1.72,z*.29)*sz,Vector3(.075,.54,.075)*sz,'475752')

func roof(p,r,h,tile_col='385258',ridge_col='*cfa55c'):
	# Curved upturned Chinese eaves with ribbed tiles & gilded corner ridges.
	var st=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in 4:
		var rot=Basis(Vector3.UP,side*PI/2);var rows=[]
		for j in 8:
			var u=j/7.;var row=[]
			for i in 17:
				var t=i/8.-1.;var z=r*(.14+.86*u)
				var y=h*pow(1.-u,1.82)+.42*pow(abs(t),3.6)*pow(u,1.95)
				row.append(p+rot*Vector3(t*z,y,z))
			rows.append(row)
		for j in 7:
			for i in 16:
				for ij in [[j,i],[j+1,i+1],[j+1,i],[j,i],[j,i+1],[j+1,i+1]]:
					st.add_vertex(rows[ij[0]][ij[1]])
		for i in range(0,17,2):
			for j in 7:
				var a=rows[j][i];var b=rows[j+1][i];var d=b-a
				var col_k=ridge_col if (i==0 or i==16) else '5f7775'
				var rad=.085 if (i==0 or i==16) else .062
				var key='cyl:'+col_k
				if not batches.has(key):batches[key]=[]
				batches[key].append(Transform3D(Basis(Quaternion(Vector3.UP,d.normalized())).scaled_local(Vector3(rad,d.length()+.045,rad)),(a+b)*.5+Vector3.UP*.038))
		put('box',p+rot*Vector3(0,-.06,r*.94),Vector3(r*2.02,.17,.17),'91533b',Vector3(0,side*PI/2,0))
	st.generate_normals()
	var m=MeshInstance3D.new();m.mesh=st.commit();m.material_override=material(tile_col);m.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED;add_child(m)

func pavilion(p,r,grand=false):
	# Grand 3-tiered Golden Lotus Pagoda for central shrine; 2-tier elegant gazebo elsewhere.
	for x in [-1,1]:
		for z in [-1,1]:
			var a=p+Vector3(x*r*.72,0,z*r*.72)
			put('cyl',a+Vector3.UP*1.85,Vector3(.33,3.7,.33),'8e3b2e')
			put('cyl',a+Vector3.UP*.20,Vector3(.60,.40,.60),'c7c4b0')
			put('box',a+Vector3.UP*3.38,Vector3(.72,.26,.72),'d8ae6e')
			# Hanging palace lantern under each eave corner
			var lp=p+Vector3(x*r*.96,2.92,z*r*.96)
			put('cyl',lp+Vector3.UP*.32,Vector3(.035,.55,.035),'8a5c3d')
			put('ell',lp,Vector3(.36,.52,.36),'+ffba5c')
			put('cyl',lp+Vector3.DOWN*.34,Vector3(.08,.24,.08),'c24838')
	# Tier 1 eaves
	roof(p+Vector3.UP*3.65,r*1.08,1.55)
	if grand:
		# Tier 2 crimson upper gallery + curved eaves
		for x in [-1,1]:
			for z in [-1,1]:
				var a2=p+Vector3(x*r*.50,4.55,z*r*.50)
				put('cyl',a2+Vector3.UP*.82,Vector3(.24,1.65,.24),'8e3b2e')
				put('box',a2+Vector3.UP*1.52,Vector3(.50,.18,.50),'d8ae6e')
				put('ell',p+Vector3(x*r*.76,5.55,z*r*.76),Vector3(.26,.38,.26),'+ffca70')
		put('box',p+Vector3.UP*5.0,Vector3(r*.88,1.1,r*.88),'6b2f27')
		put('box',p+Vector3.UP*5.05,Vector3(r*.94,.52,r*.40),'+f4c472')
		put('box',p+Vector3.UP*5.05,Vector3(r*.40,.52,r*.94),'+f4c472')
		roof(p+Vector3.UP*6.15,r*.82,1.35)
		# Tier 3 golden crown pavilion + lotus spire finial
		put('cyl',p+Vector3.UP*7.35,Vector3(r*.42,1.0,r*.42),'7d352a')
		roof(p+Vector3.UP*7.85,r*.54,1.12,'2e474f','*e8c068')
		put('cyl',p+Vector3.UP*9.20,Vector3(.16,.85,.16),'*e8c068')
		put('ell',p+Vector3.UP*9.45,Vector3(.42,.52,.42),'*f5cf72')
		put('cone',p+Vector3.UP*10.05,Vector3(.26,.65,.26),'*ffe08a')
		# Decorative gold-framed eaves plaque facing spawn (-Z)
		put('box',p+Vector3(0,3.26,-r*.72),Vector3(1.95,.66,.14),'283c39')
		put('box',p+Vector3(0,3.26,-r*.73),Vector3(2.06,.76,.08),'*d8b062')
		# Central warm heart lantern
		put('ell',p+Vector3.UP*2.55,Vector3(.76,1.02,.76),'+ffc46b')
		put('cyl',p+Vector3.UP*3.22,Vector3(.05,.75,.05),'805642')
	else:
		roof(p+Vector3.UP*4.92,r*.68,1.18)
		put('ell',p+Vector3.UP*6.15,Vector3(.28,.42,.28),'*d6ac60')
		put('ell',p+Vector3.UP*2.55,Vector3(.62,.84,.62),'+ffb964')
		put('cyl',p+Vector3.UP*3.12,Vector3(.04,.64,.04),'805642')

func arch_gate(p: Vector3, yaw: float):
	# Grand Chinese Paifang archway framing bridge entrances (wide clearance, no physics blockage).
	var b=Basis(Vector3.UP,yaw);var rot=Vector3(0,yaw,0)
	for s in [-1,1]:
		put('cyl',p+b*Vector3(s*3.0,2.45,0),Vector3(.38,4.9,.38),'8c3a2d',rot)
		put('cyl',p+b*Vector3(s*3.0,.28,0),Vector3(.72,.56,.72),'c4c0ab',rot)
		put('cyl',p+b*Vector3(s*3.9,1.80,0),Vector3(.26,3.6,.26),'7f362a',rot)
		put('ell',p+b*Vector3(s*2.55,3.72,0),Vector3(.34,.46,.34),'+ffbe64',rot)
	put('box',p+b*Vector3(0,4.55,0),Vector3(8.2,.32,.42),'9d6644',rot)
	put('box',p+b*Vector3(0,5.02,0),Vector3(2.4,.62,.24),'2c423f',rot)
	put('box',p+b*Vector3(0,5.02,0),Vector3(2.54,.74,.16),'*d8b062',rot)
	put('box',p+b*Vector3(0,5.55,0),Vector3(6.2,.24,1.25),'3b555a',rot)
	put('box',p+b*Vector3(0,5.76,0),Vector3(6.5,.14,.28),'*d8b062',rot)
	for s in [-1,1]:
		put('box',p+b*Vector3(s*3.85,3.72,0),Vector3(2.1,.20,1.0),'3b555a',rot)

func corner_water_pavilion(p: Vector3):
	# Ornate octagonal-feel lakeside island gazebo on stone plinths.
	put('cyl',p+Vector3.UP*.32,Vector3(6.8,.78,6.8),'8e9585')
	put('cyl',p+Vector3.UP*.75,Vector3(6.2,.16,6.2),'b7baa7')
	pavilion(p+Vector3.UP*.83,2.35,false)
	for i in 6:
		var a=i*TAU/6.
		put('ell',p+Vector3(cos(a)*4.1,.25,sin(a)*4.1),Vector3(1.15,.55,1.05),'7d897a')

func bamboo_clump(p: Vector3, seed_val: int):
	var rng=RandomNumberGenerator.new();rng.seed=seed_val
	for i in 9:
		var off=Vector3(rng.randf_range(-1.6,1.6),0,rng.randf_range(-1.6,1.6))
		var h=rng.randf_range(4.2,7.6)
		var tilt=Vector3(rng.randf_range(-.12,.12),0,rng.randf_range(-.12,.12))
		put('cyl',p+off+Vector3.UP*h*.5,Vector3(.14,h,.14),'5b8a57' if i%2 else '6e9b62',tilt)
		put('ell',p+off+Vector3(tilt.z*h,h*.82,-tilt.x*h),Vector3(1.85,.92,1.65),'588652' if i%2 else '6ea063')
		put('ell',p+off+Vector3(tilt.z*h*1.1,h*.98,-tilt.x*h*1.1),Vector3(1.45,.75,1.35),'7bb06e')

func karst_mountain(pos: Vector3, rad_x: float, rad_z: float, height: float, hue: String, seed_val: int):
	# Sculpted Guilin-style layered limestone karst peak mesh (craggy silhouette, not a sphere!).
	var rng=RandomNumberGenerator.new();rng.seed=seed_val
	var st=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs=16;var rings=7;var rows=[]
	for r in rings+1:
		var v=float(r)/float(rings)
		var row=[]
		# Steep dramatic karst spire profile
		var radius_scale=pow(1.-v,0.62)*(1.0+0.14*sin(v*PI*2.5))
		var y=height*pow(v,0.88)
		for i in segs:
			var a=i*TAU/float(segs)
			var crag=1.0+0.22*sin(a*3.+seed_val)+0.14*cos(a*5.-seed_val*0.7)+0.08*sin(a*7.+v*4.)
			var rx=rad_x*radius_scale*crag
			var rz=rad_z*radius_scale*crag
			row.append(Vector3(cos(a)*rx,y,sin(a)*rz))
		rows.append(row)
	for r in rings:
		for i in segs:
			var j=(i+1)%segs
			st.add_vertex(rows[r][i]);st.add_vertex(rows[r+1][j]);st.add_vertex(rows[r+1][i])
			st.add_vertex(rows[r][i]);st.add_vertex(rows[r][j]);st.add_vertex(rows[r+1][j])
	st.generate_normals()
	var m=MeshInstance3D.new();m.mesh=st.commit();m.position=pos
	var mat=StandardMaterial3D.new();mat.albedo_color=Color(hue);mat.roughness=.95;mat.shading_mode=BaseMaterial3D.SHADING_MODE_PER_PIXEL
	m.material_override=mat;m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)

func foreground():
	var rng=RandomNumberGenerator.new();rng.seed=61207
	for at in [Vector3(-4,0,-29),Vector3(4.8,0,-27),Vector3(-6,0,-24),Vector3(7,0,-24),Vector3(-8,0,-20),Vector3(8,0,-18),Vector3(-12,0,-28),Vector3(12,0,-28)]:
		for i in 12:
			var a=rng.randf()*TAU;var r=rng.randf_range(.62,2.2);var p=at+Vector3(cos(a)*r,.01,sin(a)*r)
			put('ell',p,Vector3(.30+rng.randf()*.78,.055,.30+rng.randf()*.72),['4f7c60','628e6e','709769'][i%3])
			if i%3==0:
				for j in 8:
					var q=j*TAU/8
					put('ell',p+Vector3(cos(q)*.19,.19,sin(q)*.19),Vector3(.18,.50,.22),'e69ca4' if j%2 else 'f7cbc2',Vector3(sin(q)*.68,0,-cos(q)*.68))
				put('ell',p+Vector3.UP*.22,Vector3(.20,.14,.20),'+f2c464')
		for i in 8:
			var p=at+Vector3(rng.randf_range(-.95,.95),0,rng.randf_range(-.65,.65));var h=rng.randf_range(.78,1.52)
			put('cone',p+Vector3.UP*h*.48,Vector3(.11,h,.08),'658859',Vector3(.23,0,rng.randf_range(-.28,.30)))
			if i%2==0:put('ell',p+Vector3.UP*h*.94,Vector3(.085,.28,.085),'7d684b')

func architecture():
	# Grand 3-tier central Golden Lotus Pagoda
	pavilion(Vector3(0,4.5,0),3.85,true)
	# Four Paifang entrance archways framing the cardinal bridges
	for side in 4:
		var yaw=side*PI/2.
		var base=Basis(Vector3.UP,yaw)
		arch_gate(base*Vector3(0,0,28.1),yaw)
		# Wooden cross slats and side strings make the four stone slopes read as bridges.
		for row in 20:
			var z=19.7+row*.43;var y=1.85-(z-19.7)*.198
			put('box',base*Vector3(0,y+.024,z),Vector3(4.5,.11,.14),'8c7157' if row%3 else '9b8064',Vector3(0,yaw,0))
		for sign0 in [-1,1]:
			for row in 6:
				var z=19.8+row*1.6;var y=1.85-(z-19.7)*.198
				put('cyl',base*Vector3(sign0*2.30,y+.29,z),Vector3(.145,.65,.145),'715844')
				put('ell',base*Vector3(sign0*2.30,y+.64,z),Vector3(.17,.14,.17),'*c7a568')
				if row<5:put('box',base*Vector3(sign0*2.3,y+.38,z+.8),Vector3(.09,.10,1.66),'87745c',Vector3(.194,yaw,0))
	# Stone terraces & carved pillars
	for sides in 4:
		var q=Basis(Vector3.UP,sides*PI/2);var rot=Vector3(0,sides*PI/2,0)
		for radius in [19.9,14.4]:
			var deck=1.6 if radius>18 else 3.2;var reach=19 if deck<2 else 13
			for i in range(-reach,reach+1,2):
				if absi(i)<3:continue
				put('box',q*Vector3(i,deck-.22,radius),Vector3(1.94,.39,.33),'8c9283' if i%4==0 else '899082',rot)
				put('box',q*Vector3(i,deck-.49,radius-.12),Vector3(.15,.43,.45),'685749',rot)
				if i%4 in [1,-1]:put('cyl',q*Vector3(i,deck*.47,radius-.2),Vector3(.31,deck,.31),'655749')
	# Central pedestal carved lamps
	for x in [-1,1]:
		for z in [-1,1]:lamp(Vector3(x*3.15,4.5,z*3.15),.72)
	for p in [Vector3(-4,1.6,-19),Vector3(19,1.6,-4),Vector3(4,1.6,19),Vector3(-19,1.6,4)]:lamp(p)
	# Stone terrace flagstones & timber corridor edges
	for side in 4:
		var q=Basis(Vector3.UP,side*PI/2)
		for j in range(-9,10):
			if absi(j)<2:continue
			put('box',q*Vector3(j*2.0,1.66,18.75),Vector3(1.91,.08,2.1),'a3aa96' if j%3 else '99a18d',Vector3(0,side*PI/2,0))
	for i in range(-20,21,4):
		for side in 4:
			var q=Basis(Vector3.UP,side*PI/2)
			put('box',q*Vector3(i,.75,19.92),Vector3(.22,1.5,.22),'684b3e')
			put('box',q*Vector3(i,1.36,20.13),Vector3(4,.12,.9),'6e796e',Vector3(0,side*PI/2,0))
			put('box',q*Vector3(i,1.63,19.90),Vector3(4,.08,.20),'bbc2a8',Vector3(0,side*PI/2,0))
	# Covered wooden gallery bridge leading north to central pavilion
	solid(self,Vector3(0,3.10,-7.2),Vector3(3.2,.20,12))
	for i in 30:put('box',Vector3(0,3.15,-13+i*.40),Vector3(3.3,.12,.38),'977257' if i%4 else 'a58162')
	for x in [-1,1]:
		for i in 5:
			put('cyl',Vector3(x*1.48,4.35,-12.7+i*2.75),Vector3(.18,2.3,.18),'883f30')
			put('ell',Vector3(x*1.48,5.15,-12.7+i*2.75),Vector3(.22,.30,.22),'+ffbe64')
		put('box',Vector3(x*1.52,5.50,-7.2),Vector3(.96,.15,12.2),'3c5659',Vector3(0,0,x*-.20))
	for i in 4:
		put('box',Vector3(0,3.28+.28*i,-4.8+.55*i),Vector3(2.4,.22,.64),'b7a688')
		solid(self,Vector3(0,3.28+.28*i,-4.8+.55*i),Vector3(2.4,.22,.64))
	flush()

func shore():
	var rng=RandomNumberGenerator.new();rng.seed=92743
	# Four magnificent lakeside corner pavilions outside gameplay boundary
	for sx in [-1,1]:
		for sz in [-1,1]:
			corner_water_pavilion(Vector3(sx*31.5,0.0,sz*31.5))
			bamboo_clump(Vector3(sx*36.5,0.0,sz*25.5), 400 + sx*17 + sz*31)
	# Lush reeds around pond perimeter
	for i in 64:
		var a=i*TAU/64.+rng.randf_range(-.04,.04);var p=Vector3(cos(a),0,sin(a));p*=rng.randf_range(38,42)/maxf(absf(p.x),absf(p.z))
		for j in 10:
			var at=p+Vector3(rng.randf_range(-.85,.85),0,rng.randf_range(-.85,.85));var h=rng.randf_range(1.1,2.2)
			put('cone',at+Vector3.UP*h*.48,Vector3(.16,h,.10),'7d9658',Vector3(rng.randf_range(-.24,.24),0,rng.randf_range(-.20,.20)))
			if j%3==0:put('ell',at+Vector3.UP*h*.88,Vector3(.11,.32,.11),'8b6343')
	# Tall weeping willows at 8 lakeside spots
	for spot in [Vector3(-36,0,-35),Vector3(36,0,-35),Vector3(-36,0,36),Vector3(36,0,36),Vector3(-38,0,0),Vector3(38,0,0),Vector3(0,0,38),Vector3(-18,0,-38)]:
		put('cyl',spot+Vector3.UP*3.4,Vector3(.95,6.8,.90),'634f42',Vector3(.08,0,-.12))
		for j in 9:
			var a=j*TAU/9.;var top=spot+Vector3(2.8*cos(a),6.0+.6*cos(a*3),2.8*sin(a))
			put('ell',top,Vector3(4.8,2.9,4.2),'6d8d61' if j%2 else '7c9c69')
			for k in 6:put('cone',top+Vector3(cos(a+k)*1.95,-1.9,sin(a+k)*1.95),Vector3(.30,4.2,.32),'819f68')
	# Sculpted Taihu lakeside ornamental rocks & distant waterfall cliff
	for r_pos in [Vector3(-34,0,-16),Vector3(35,0,-14),Vector3(-33,0,18),Vector3(34,0,16)]:
		put('ell',r_pos+Vector3.UP*1.1,Vector3(3.4,2.5,2.8),'6f7a74')
		put('ell',r_pos+Vector3(1.2,2.2,.6),Vector3(1.9,2.8,1.7),'7a867e')
	# Distant misty Karst Mountain Ring (2 majestic layers: inner jade peaks & outer ink-wash spires!)
	for i in 18:
		var a=i*TAU/18.+rng.randf_range(-.08,.08)
		var r=rng.randf_range(68.,84.)
		var h=rng.randf_range(22.,42.)
		karst_mountain(Vector3(cos(a)*r,-2.0,sin(a)*r), rng.randf_range(16.,24.), rng.randf_range(14.,22.), h, ['6c8885','74908c','7f9892'][i%3], 100+i)
	for i in 22:
		var a=i*TAU/22.+.14
		var r=rng.randf_range(106.,138.)
		var h=rng.randf_range(36.,62.)
		karst_mountain(Vector3(cos(a)*r,-4.0,sin(a)*r), rng.randf_range(22.,34.), rng.randf_range(20.,30.), h, ['85a1a9','93aeb6','7d99a2'][i%3], 300+i)
	# Shimmering distant cliff waterfall on far mountain peak (z=+74, x=-24)
	var wf=Vector3(-24,0,72)
	put('box',wf+Vector3(0,15.5,-3.5),Vector3(4.6,31.,1.2),'+d8f0f2')
	put('ell',wf+Vector3(0,.8,-4.5),Vector3(9.5,2.8,7.2),'!e2f4f0')
	# Glowing mountain-ridge silhouette shrine on far peak
	pavilion(Vector3(32,26.5,72),3.2,false)
	flush()
