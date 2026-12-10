extends "res://scripts/Main.gd"

const WATER = preload("res://shaders/pond.gdshader")
var water_mat:ShaderMaterial
var waves:=PackedVector4Array()
var wave_i:=0
var wave_t:=0.
var wave_cd:=0.
var sun_ref:DirectionalLight3D
var env_ref:Environment
var shafts:Array=[]
var birdroot:Node3D
var sky_birds:Array=[]
var koi_school:Array=[]
var river_lanterns:Array=[]
var ambient_particles:CPUParticles3D
var garden:Array=[]
var rng := RandomNumberGenerator.new()
var materials := {}
var sphere := SphereMesh.new()
var leaf_mesh: ArrayMesh
var stick_mesh := CylinderMesh.new()

func pigment(hex: String) -> StandardMaterial3D:
	if not materials.has(hex):
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(hex)
		m.roughness = 0.84
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		materials[hex] = m
	return materials[hex]

func piece(parent: Node3D, shape: Mesh, pos: Vector3, size: Vector3, hue: String) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = shape
	o.material_override = pigment(hue)
	o.position = pos
	o.scale = size
	parent.add_child(o)
	return o

func _build_environment() -> void:
	rng.seed = 24608
	sphere.radial_segments = 18
	sphere.rings = 10
	stick_mesh.radial_segments = 7
	stick_mesh.rings = 1
	stick_mesh.height = 1.0
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sk := Sky.new()
	var shader_sky=ShaderMaterial.new();shader_sky.shader=preload("res://shaders/morning.gdshader");sk.sky_material=shader_sky
	env.sky = sk
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env_ref=env
	env.ambient_light_color=Color("d5e7ff");env.ambient_light_energy=.26;env.tonemap_mode=Environment.TONE_MAPPER_AGX;env.tonemap_exposure=1.0
	env.fog_sun_scatter=.14;env.fog_light_energy=.38;env.fog_enabled=true;env.fog_light_color=Color("c4dce8");env.fog_density=.0028;env.fog_aerial_perspective=.48
	env.volumetric_fog_enabled=true;env.volumetric_fog_density=.0062;env.volumetric_fog_albedo=Color("8da6ba");env.volumetric_fog_anisotropy=.28;env.volumetric_fog_length=64.
	env.volumetric_fog_ambient_inject=.20;env.volumetric_fog_sky_affect=.24;env.volumetric_fog_gi_inject=0.;env.volumetric_fog_detail_spread=2.3;env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY;env.adjustment_enabled=true;env.adjustment_contrast=1.08;env.adjustment_brightness=1.01;env.adjustment_saturation=1.06;env.glow_enabled=true;env.glow_intensity=.40;env.glow_bloom=.08;env.glow_hdr_threshold=1.08;env.ssao_enabled=true;env.ssao_radius=1.1;env.ssao_intensity=.85
	env.ssr_enabled=true;env.ssr_max_steps=48;env.ssr_fade_in=.15;env.ssr_fade_out=2.;env.ssr_depth_tolerance=.35
	var we=WorldEnvironment.new();we.environment=env;add_child(we)
	sun_ref=DirectionalLight3D.new();sun_ref.rotation_degrees=Vector3(-23,-38,0);sun_ref.light_color=Color("ffdda8");sun_ref.light_specular=.28;sun_ref.light_energy=2.45;sun_ref.light_angular_distance=1.2;sun_ref.shadow_enabled=true;sun_ref.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS;sun_ref.directional_shadow_max_distance=68;sun_ref.shadow_blur=1.2;sun_ref.light_volumetric_fog_energy=.34;add_child(sun_ref)
	var hollow=FogVolume.new();hollow.size=Vector3(88,16,78);hollow.position=Vector3(0,3,-12);var fm=FogMaterial.new();fm.density=-.010;fm.edge_fade=.34;hollow.material=fm;add_child(hollow)
	for i in 3:
		var beam=SpotLight3D.new();beam.position=Vector3(9+i*3.4,9.2+i*.55,-17.5+i*2.2);add_child(beam);beam.look_at(beam.position+Vector3(-8.,-6.5,-2.5),Vector3.UP);beam.spot_range=21.;beam.spot_angle=6.2+i*1.8;beam.spot_angle_attenuation=1.5;beam.light_color=Color('ffdfa9');beam.light_energy=2.1;beam.light_volumetric_fog_energy=2.6;beam.shadow_enabled=false;shafts.append(beam)

func _build_ground() -> void:
	var water := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(300,300)
	water.mesh = plane
	water.position.y = -0.035
	var m := ShaderMaterial.new()
	m.shader = WATER
	water_mat=m;waves.resize(8);m.set_shader_parameter("rings",waves)
	water.material_override = m
	add_child(water)
	barrier(Vector3(0,-0.5,0), Vector3(84,1,84))
	_spawn_shore()
	var bed=PlaneMesh.new();bed.size=Vector2(200,200);bed.subdivide_width=70;bed.subdivide_depth=70
	var ar=bed.get_mesh_arrays();var vs:PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
	for i in vs.size():
		var q=Vector2(vs[i].x,vs[i].z);var near=clampf((q.distance_to(Vector2(0,-31))-3.)/12.,0.,1.);vs[i].y=-.085-near*(1.15+.7*sin(q.x*.12)*cos(q.y*.13))
	ar[Mesh.ARRAY_VERTEX]=vs;var sea=ArrayMesh.new();sea.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar);var mi=MeshInstance3D.new();mi.mesh=sea;mi.material_override=pigment("9d9972");add_child(mi)

func barrier(pos: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	col.shape = box
	body.add_child(col)
	body.position = pos
	add_child(body)

func _build_boundary() -> void:
	for s in [-1,1]:
		barrier(Vector3(41*s,3,0),Vector3(1,6,84))
		barrier(Vector3(0,3,41*s),Vector3(84,6,1))

func pad_geometry() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 36:
		var a := .16 + (TAU-.32)*i/36.0
		var b := .16 + (TAU-.32)*(i+1)/36.0
		for p in [Vector3.ZERO,Vector3(cos(a),.045,sin(a)),Vector3(cos(b),.045,sin(b))]:
			st.set_normal(Vector3.UP)
			st.add_vertex(p)
	return st.commit()

func _build_player() -> CharacterBody3D:
	var p := super._build_player()
	for child in p.get_children():
		if child is OmniLight3D: child.light_energy = 0.52
	return p

func _spawn_shore() -> void:
	var bank := Node3D.new()
	bank.name = "SpawnSandbar"
	bank.position = Vector3(SPAWN.x, 0, SPAWN.z)
	add_child(bank)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 84
	var rings: Array = []
	var colors := [Color("d9c99c"), Color("d5c59a"), Color("c4b58a"), Color("a0a47e"), Color("869e7e")]
	for k in 5:
		var ring := PackedVector3Array()
		var r: float = [0.0, 0.63, 0.84, 0.96, 1.0][k]
		for i in n:
			var a := TAU*i/n
			var edge := 1.0 + .066*sin(3*a+.3) + .043*cos(5*a-.8) + .019*sin(8*a)
			var h: float = [.006, .006, .004, .0, -.048][k]
			ring.append(Vector3(cos(a)*4.65*r*edge,h,sin(a)*3.35*r*edge+.19*r*sin(2*a)))
		rings.append(ring)
	for k in 4:
		for i in n:
			var j := (i+1)%n
			var inds := [[k,i],[k+1,i],[k+1,j]]
			if k>0: inds.append_array([[k,i],[k+1,j],[k,j]])
			for ix: Array in inds:
				st.set_normal(Vector3.UP)
				st.set_color(colors[ix[0]].srgb_to_linear())
				st.add_vertex(rings[ix[0]][ix[1]])
	var sand := MeshInstance3D.new()
	sand.mesh = st.commit()
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = .96
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	sand.material_override = mat
	bank.add_child(sand)
	var local_rng := RandomNumberGenerator.new()
	local_rng.seed = 61205
	for c: Vector3 in [Vector3(-3.3,0,.8),Vector3(3.55,0,-.55),Vector3(2.8,0,1.48)]:
		for j in 6:
			var at := c + Vector3(local_rng.randf_range(-.52,.52),0,local_rng.randf_range(-.38,.38))
			var sz := local_rng.randf_range(.15,.43)
			var pebble := piece(bank,sphere,at+Vector3.UP*.012,sz*Vector3(1,.38,.72),["a59c7e","afab8d","c2b598"][j%3])
			pebble.rotation.y = local_rng.randf_range(-PI,PI)
		for j in 5:
			var at := c+Vector3(local_rng.randf_range(-.23,.23),0,local_rng.randf_range(-.23,.23))
			var dir := Vector3(local_rng.randf_range(-.26,.26),1,local_rng.randf_range(-.22,.22)).normalized()
			var h := local_rng.randf_range(.22,.62)
			var blade := piece(bank,sphere,at+dir*h*.47,Vector3(.048,h,.025),["718654","849b68","96a877"][j%3])
			blade.quaternion = Quaternion(Vector3.UP,dir)

func scenery():
	var kit=kit_type.new();add_child(kit);kit.shore();kit.foreground();kit.flush();leaf_mesh=pad_geometry()
	# Dense blooming lotus pond carpet
	for i in 88:
		var ang=i*2.39996;var rad=sqrt((i+.5)/88.)*39.5;var at=Vector3(cos(ang)*rad,.015,sin(ang)*rad)
		var leaf=piece(self,leaf_mesh,at,Vector3(1.15,.20,.98),["5d9066","779f6b","59896e"][i%3]);leaf.rotation.y=ang
		if i%6==0:
			var parent=Node3D.new();add_child(parent);parent.position=at;garden.append(parent)
			for j in 10:
				var a=j*TAU/10.;var v=Vector3(cos(a),0,sin(a))
				var pet=kit.piece(parent,'ell',v*.32+Vector3.UP*.24,Vector3(.33,.70,.26),'f2beb2' if j%2 else 'e299a1')
				pet.quaternion=Quaternion(Vector3.UP,(v+Vector3.UP*.82).normalized())
			kit.piece(parent,'ell',Vector3.UP*.38,Vector3(.30,.22,.30),'+f2c86a')
	# Batch static pads & pieces
	var groups={}
	for o in get_children():
		if not o is MeshInstance3D or o.material_override==null or o.material_override is ShaderMaterial:continue
		var k=str(o.mesh.get_instance_id())+':'+str(o.material_override.get_instance_id());if not groups.has(k):groups[k]=[]
		groups[k].append(o)
	for arr in groups.values():
		if arr.size()<3:continue
		var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=arr[0].mesh;mm.instance_count=arr.size();var multi=MultiMeshInstance3D.new();multi.multimesh=mm;multi.material_override=arr[0].material_override;add_child(multi)
		for i in arr.size():mm.set_instance_transform(i,arr[i].transform);arr[i].hide();arr[i].queue_free()

	# Soaring crane flock across the misty karst sky
	birdroot=Node3D.new();add_child(birdroot)
	for i in 14:
		var b=Node3D.new();birdroot.add_child(b);sky_birds.append(b)
		kit.piece(b,'ell',Vector3.ZERO,Vector3(.22,.16,.72),'!f3f1e6')
		for side in [-1,1]:kit.piece(b,'ell',Vector3(side*.46,0,0),Vector3(1.05,.09,.28),'!eef0e8' if i%2 else '!7b9598')

	# Living Koi Fish schools gliding beneath the translucent pond surface
	var koi_root=Node3D.new();koi_root.name='KoiSchool';add_child(koi_root)
	var koi_colors=['e86238','f6a536','f4ece0','e04b36']
	for i in 14:
		var k=Node3D.new();koi_root.add_child(k)
		var col=koi_colors[i%koi_colors.size()]
		kit.piece(k,'ell',Vector3.ZERO,Vector3(.26,.18,.88),col)
		var tail=kit.piece(k,'cone',Vector3(0,0,.52),Vector3(.24,.38,.08),'f6d9a8',Vector3(PI/2,0,0))
		koi_school.append({'node':k,'tail':tail,'r':23.5+float(i%5)*2.7,'speed':(.14+float(i%3)*.045)*(1. if i%2==0 else -1.),'phase':i*TAU/14.,'depth':-.13-float(i%3)*.04})

	# Warm vermilion-orange floating lotus river lanterns (Plan 1 §1.1: avoid clashing with yellow MilkFrog!)
	var lant_root=Node3D.new();lant_root.name='RiverLanterns';add_child(lant_root)
	for i in 16:
		var ang=i*TAU/16.+.22;var rad=26.5 if i%2==0 else 33.5
		var base_p=Vector3(cos(ang)*rad,.08,sin(ang)*rad)
		var ln=Node3D.new();lant_root.add_child(ln);ln.position=base_p
		var l_base: MeshInstance3D = kit.piece(ln,'cyl',Vector3.ZERO,Vector3(.58,.08,.58),'5f8a62')
		var l_orb: MeshInstance3D = kit.piece(ln,'ell',Vector3.UP*.18,Vector3(.38,.36,.38),'+e65c3a')
		l_base.visibility_range_end = 56.0
		l_orb.visibility_range_end = 64.0
		river_lanterns.append({'node':ln,'base':base_p,'phase':i*.75})

	# Drifting golden sunlight pollen / lotus petals across the arena
	ambient_particles=CPUParticles3D.new()
	ambient_particles.amount=55
	ambient_particles.lifetime=7.5
	ambient_particles.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	ambient_particles.emission_box_extents=Vector3(34,8,34)
	ambient_particles.position=Vector3(0,6.5,0)
	ambient_particles.direction=Vector3(.35,-.15,.25)
	ambient_particles.spread=45.
	ambient_particles.initial_velocity_min=.45
	ambient_particles.initial_velocity_max=1.15
	ambient_particles.gravity=Vector3(0,-.08,0)
	ambient_particles.scale_amount_min=.05
	ambient_particles.scale_amount_max=.12
	ambient_particles.mesh=kit.shape('ell')
	ambient_particles.material_override=kit.material('+ffdf9a')
	add_child(ambient_particles)

func ripple(at:Vector3):
	waves[wave_i]=Vector4(at.x,at.z,wave_t,1.);wave_i=(wave_i+1)%8;water_mat.set_shader_parameter('rings',waves)

func visual_tick(dt):
	wave_t+=dt;wave_cd-=dt;water_mat.set_shader_parameter('clock',wave_t)
	if wave_cd<=0. and player and player.position.y<.28 and Vector2(player.velocity.x,player.velocity.z).length()>.3:
		wave_cd=.12;var feet=player.grounded_legs;ripple(feet.last_ankle[wave_i%2] if feet and feet.solved[wave_i%2] else player.position)
	for i in sky_birds.size():
		var a=wave_t*.068+(i/4)*2.1;var b=sky_birds[i]
		b.position=Vector3(58*cos(a)+(i%4)*1.8,17+sin(a*3)+(i%3)*.85,54*sin(a)+(i%4)*1.4)
		b.rotation.y=-a
		b.get_child(1).rotation.z=sin(wave_t*TAU/.45+i)*.34
		b.get_child(2).rotation.z=-b.get_child(1).rotation.z
	for k in koi_school:
		var a=wave_t*k.speed+k.phase
		var r=k.r+1.6*sin(a*2.3)
		var x=cos(a)*r;var z=sin(a)*r
		var nx=cos(a+.05*signf(k.speed))*r;var nz=sin(a+.05*signf(k.speed))*r
		k.node.position=Vector3(x,k.depth,z)
		k.node.rotation.y=atan2(-(nx-x),-(nz-z))
		k.tail.rotation.y=sin(wave_t*9.+k.phase)*.36
	for l in river_lanterns:
		l.node.position=l.base+Vector3(sin(wave_t*.4+l.phase)*.28,sin(wave_t*1.6+l.phase)*.035,cos(wave_t*.35+l.phase)*.28)
		l.node.rotation.y=wave_t*.25+l.phase

func lighting(night):
	set_atmosphere('night' if night else 'morning')

func set_atmosphere(mood: String):
	var sky_mat: ShaderMaterial = env_ref.sky.sky_material
	match mood:
		'night':
			env_ref.ambient_light_energy=.05
			env_ref.ambient_light_color=Color('7da2d4')
			env_ref.fog_light_color=Color('233656')
			env_ref.volumetric_fog_albedo=Color('3a5070')
			env_ref.background_energy_multiplier=.34
			sun_ref.light_color=Color('94add3')
			sun_ref.light_energy=.24
			sun_ref.rotation_degrees=Vector3(-26,142,0)
			sky_mat.set_shader_parameter('darkness',1.)
			sky_mat.set_shader_parameter('sunset',0.)
			sky_mat.set_shader_parameter('twilight',0.)
			water_mat.set_shader_parameter('night',1.)
		'sunset':
			env_ref.ambient_light_energy=.26
			env_ref.ambient_light_color=Color('ffd0b2')
			env_ref.fog_light_color=Color('e0a782')
			env_ref.volumetric_fog_albedo=Color('cfa186')
			env_ref.background_energy_multiplier=1.08
			sun_ref.light_color=Color('ff9e5e')
			sun_ref.light_energy=2.65
			sun_ref.rotation_degrees=Vector3(-12,-42,0)
			sky_mat.set_shader_parameter('darkness',0.)
			sky_mat.set_shader_parameter('sunset',1.)
			sky_mat.set_shader_parameter('twilight',0.)
			water_mat.set_shader_parameter('night',.15)
		'twilight':
			env_ref.ambient_light_energy=.14
			env_ref.ambient_light_color=Color('9fb2e6')
			env_ref.fog_light_color=Color('41486b')
			env_ref.volumetric_fog_albedo=Color('5a5e82')
			env_ref.background_energy_multiplier=.62
			sun_ref.light_color=Color('f2a57a')
			sun_ref.light_energy=.78
			sun_ref.rotation_degrees=Vector3(-18,-55,0)
			sky_mat.set_shader_parameter('darkness',.25)
			sky_mat.set_shader_parameter('sunset',.35)
			sky_mat.set_shader_parameter('twilight',.95)
			water_mat.set_shader_parameter('night',.58)
		_:
			env_ref.ambient_light_energy=.24
			env_ref.ambient_light_color=Color('d5e7ff')
			env_ref.fog_light_color=Color('c4dce8')
			env_ref.volumetric_fog_albedo=Color('8da6ba')
			env_ref.background_energy_multiplier=1.0
			sun_ref.light_color=Color('ffdda8')
			sun_ref.light_energy=2.45
			sun_ref.rotation_degrees=Vector3(-23,-38,0)
			sky_mat.set_shader_parameter('darkness',0.)
			sky_mat.set_shader_parameter('sunset',0.)
			sky_mat.set_shader_parameter('twilight',0.)
			water_mat.set_shader_parameter('night',0.)
	env_ref.volumetric_fog_emission=Color('000000')
	for beam in shafts:beam.visible=(mood in ['morning','sunset'])
	# Keep a gentle character-only rim fill at night so MilkFrog stays crisp & readable (Plan 1 §1.3)
	var lights := player.find_children('*','OmniLight3D',true,false)
	for idx in lights.size():
		var l := lights[idx] as OmniLight3D
		l.visible = true
		if mood == 'night':
			l.light_energy = 0.42 if idx == 0 else 0.18
			l.light_color = Color('b8d4ff') if idx == 0 else Color('ffe8b8')
		else:
			l.light_energy = 0.52
			l.light_color = Color('fff2d8')
	if player.has_method('set_skin_night_boost'):
		player.set_skin_night_boost(0.10 if mood == 'night' else 0.05 if mood == 'twilight' else 0.03)

func apply_quality_preset(level: int) -> void:
	if env_ref == null:
		return
	# 0 = 低 (no vol fog / SSR / SSAO), 1 = 中 (SSAO only), 2 = 高 (full)
	env_ref.volumetric_fog_enabled = (level >= 2)
	env_ref.ssr_enabled = (level >= 2)
	env_ref.ssao_enabled = (level >= 1)
	if is_instance_valid(ambient_particles):
		ambient_particles.amount = 24 if level == 0 else 40 if level == 1 else 55
