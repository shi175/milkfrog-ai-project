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
 var sm := ProceduralSkyMaterial.new()
 sm.sky_top_color = Color("83cce6")
 sm.sky_horizon_color = Color("e8f4dc")
 sm.ground_horizon_color = sm.sky_horizon_color
 sm.sun_angle_max = 3.5
 var shader_sky=ShaderMaterial.new();shader_sky.shader=preload("res://shaders/morning.gdshader");sk.sky_material=shader_sky
 env.sky = sk
 env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
 env_ref=env
 env.ambient_light_color=Color("cfe3ff");env.ambient_light_energy=.22;env.tonemap_mode=Environment.TONE_MAPPER_ACES;env.tonemap_exposure=.95
 env.fog_sun_scatter=0.;env.fog_light_energy=.42;env.fog_enabled=true;env.fog_light_color=Color("bcd8e8");env.fog_density=.006;env.fog_aerial_perspective=.65
 env.volumetric_fog_enabled=true;env.volumetric_fog_density=.014;env.volumetric_fog_albedo=Color("859db2");env.volumetric_fog_anisotropy=.28;env.volumetric_fog_length=56.
 env.volumetric_fog_ambient_inject=.23;env.volumetric_fog_sky_affect=.30;env.volumetric_fog_gi_inject=0.;env.volumetric_fog_detail_spread=2.3;env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY;env.adjustment_enabled=true;env.adjustment_contrast=1.09;env.adjustment_brightness=.94;env.adjustment_saturation=1.16;env.glow_enabled=true;env.glow_intensity=.55;env.glow_bloom=.10;env.glow_hdr_threshold=1.05;env.ssao_enabled=true;env.ssao_radius=1.4;env.ssao_intensity=1.6
 env.ssr_enabled=true;env.ssr_max_steps=56;env.ssr_fade_in=.15;env.ssr_fade_out=2.;env.ssr_depth_tolerance=.35
 var we=WorldEnvironment.new();we.environment=env;add_child(we)
 sun_ref=DirectionalLight3D.new();sun_ref.rotation_degrees=Vector3(-22,-38,0);sun_ref.light_color=Color("ffd9a8");sun_ref.light_specular=.26;sun_ref.light_energy=2.4;sun_ref.light_angular_distance=1.2;sun_ref.shadow_enabled=true;sun_ref.directional_shadow_max_distance=60;sun_ref.shadow_blur=1.2;sun_ref.light_volumetric_fog_energy=.32;add_child(sun_ref)
 # Keep near-field colours legible; leave the rear of the grove in denser haze.
 var hollow=FogVolume.new();hollow.size=Vector3(84,13,74);hollow.position=Vector3(0,2,-13);var fm=FogMaterial.new();fm.density=-.011;fm.edge_fade=.34;hollow.material=fm;add_child(hollow)
 for i in 2:
  var beam=SpotLight3D.new();beam.position=Vector3(10+i*2.9,8.2+i*.45,-16.5+i*1.6);add_child(beam);beam.look_at(beam.position+Vector3(-8.,-6.,-2.7),Vector3.UP);beam.spot_range=17.;beam.spot_angle=5.8+i*1.8;beam.spot_angle_attenuation=1.5;beam.light_color=Color('ffdfa9');beam.light_energy=2.1;beam.light_volumetric_fog_energy=2.6;beam.shadow_enabled=false;shafts.append(beam)

func _build_ground() -> void:
 var water := MeshInstance3D.new()
 var plane := PlaneMesh.new()
 plane.size = Vector2(260,260)
 water.mesh = plane
 water.position.y = -0.035
 var m := ShaderMaterial.new()
 m.shader = WATER
 water_mat=m;waves.resize(8);m.set_shader_parameter("rings",waves)
 water.material_override = m
 add_child(water)
 barrier(Vector3(0,-0.5,0), Vector3(84,1,84))
 _spawn_shore()
 var bed=PlaneMesh.new();bed.size=Vector2(184,184);bed.subdivide_width=70;bed.subdivide_depth=70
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
 for i in 28:
  var a := TAU*i/28.0
  var r := rng.randf_range(64,85)
  var h := rng.randf_range(8,19)
  piece(self,sphere,Vector3(cos(a)*r,-1.7,sin(a)*r),Vector3(43,h,31),["79918c","829b94","93a69a"][i%3])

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

func lotus(pos: Vector3, r: float) -> void:
 var petal_colors := ["ef9aa2","fac4bd","fff0d4"]
 for tier in 2:
  var n := 8 if tier == 0 else 6
  for i in n:
   var a := TAU*i/n + .38*tier
   var v := Vector3(cos(a),0,sin(a))
   var o := piece(self,sphere,pos+r*(v*(.34-.14*tier)+Vector3.UP*(.20+.13*tier)),r*Vector3(.31,.78,.28),petal_colors[(tier+i%2)%3])
   o.quaternion = Quaternion(Vector3.UP,(v*(.9-.5*tier)+Vector3.UP*.65).normalized())
 piece(self,sphere,pos+r*Vector3.UP*.52,r*Vector3(.38,.25,.38),"e9b64e")

func _build_player() -> CharacterBody3D:
 var p := super._build_player()
 for child in p.get_children():
  if child is OmniLight3D: child.light_energy = 0.48
 return p

# A shallow sandbar surrounds the existing spawn. The traversable surface stays
# level with the original ground collision and the opening faces the first ramp.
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
 for i in 74:
  var ang=i*2.39996;var rad=sqrt((i+.5)/74.)*39.;var at=Vector3(cos(ang)*rad,.015,sin(ang)*rad);var leaf=piece(self,leaf_mesh,at,Vector3(1.1,.20,.94),["68976f","80a370","629075"][i%3]);leaf.rotation.y=ang
  if i%7==0:
   var parent=Node3D.new();add_child(parent);parent.position=at;garden.append(parent)
   for j in 9:
    var a=j*TAU/9.;var v=Vector3(cos(a),0,sin(a));var pet=kit.piece(parent,'ell',v*.30+Vector3.UP*.23,Vector3(.32,.68,.26),'edb9ad' if j%2 else 'dda0a3');pet.quaternion=Quaternion(Vector3.UP,(v+Vector3.UP*.8).normalized());
   kit.piece(parent,'ell',Vector3.UP*.37,Vector3(.28,.20,.28),'e9be72')
 # Instance static shore and pads once per mesh/material rather than once per blade.
 var groups={}
 for o in get_children():
  if not o is MeshInstance3D or o.material_override==null or o.material_override is ShaderMaterial:continue
  var k=str(o.mesh.get_instance_id())+':'+str(o.material_override.get_instance_id());if not groups.has(k):groups[k]=[]
  groups[k].append(o)
 for arr in groups.values():
  if arr.size()<3:continue
  var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=arr[0].mesh;mm.instance_count=arr.size();var multi=MultiMeshInstance3D.new();multi.multimesh=mm;multi.material_override=arr[0].material_override;add_child(multi)
  for i in arr.size():mm.set_instance_transform(i,arr[i].transform);arr[i].hide();arr[i].queue_free()
 birdroot=Node3D.new();add_child(birdroot)
 for i in 12:
  var b=Node3D.new();birdroot.add_child(b);sky_birds.append(b)
  for side in [-1,1]:kit.piece(b,'ell',Vector3(side*.4,0,0),Vector3(.92,.10,.26),'!657e82')
func ripple(at:Vector3):
 waves[wave_i]=Vector4(at.x,at.z,wave_t,1.);wave_i=(wave_i+1)%8;water_mat.set_shader_parameter('rings',waves)
func visual_tick(dt):
 wave_t+=dt;wave_cd-=dt;water_mat.set_shader_parameter('clock',wave_t)
 if wave_cd<=0. and player and player.position.y<.28 and Vector2(player.velocity.x,player.velocity.z).length()>.3:
  wave_cd=.12;var feet=player.grounded_legs;ripple(feet.last_ankle[wave_i%2] if feet and feet.solved[wave_i%2] else player.position)
 for i in sky_birds.size():
  var a=wave_t*.072+(i/4)*2.1;var b=sky_birds[i];b.position=Vector3(54*cos(a)+(i%4)*1.6,14+sin(a*3)+(i%3)*.65,50*sin(a)+(i%4)*1.25);b.rotation.y=-a;b.get_child(0).rotation.z=sin(wave_t*TAU/.4+i)*.32;b.get_child(1).rotation.z=-b.get_child(0).rotation.z
func lighting(night):
 env_ref.ambient_light_energy=.05 if night else .22;env_ref.fog_light_color=Color('233656') if night else Color('bcd8e8');env_ref.sky.sky_material.set_shader_parameter('darkness',1. if night else 0.);sun_ref.light_color=Color('94add3') if night else Color('ffd9a8');env_ref.background_energy_multiplier=.32 if night else 1.;env_ref.volumetric_fog_emission=Color('000000');sun_ref.light_energy=.23 if night else 2.4;water_mat.set_shader_parameter('night',1. if night else 0.)
 for beam in shafts:beam.visible=not night
 for l in player.find_children('*','OmniLight3D',true,false):l.visible=not night
