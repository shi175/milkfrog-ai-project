from pathlib import Path
w=Path('work/r7/game');
def edit(n,old,new):
 p=w/n;s=p.read_text(encoding='utf-8-sig');p.write_text(s.replace(old,new),encoding='utf-8')
edit('modes/Launch.gd','r.speed*r.speed*sin(2*theta)/player.launch_gravity','r.speed*cos(theta)*(r.speed*sin(theta)+sqrt(pow(r.speed*sin(theta),2)+2*player.launch_gravity*(.9-.13)))/player.launch_gravity')
edit('scripts/Main.gd','camera.yaw=180;camera.pitch=-16;camera.distance=8.5','camera.yaw=180;camera.pitch=-35 if mode_id=="launch" else -16;camera.distance=8.5');edit('scripts/PondLevel.gd','sk.sky_material = sm','var shader_sky=ShaderMaterial.new();shader_sky.shader=preload("res://shaders/morning.gdshader");sk.sky_material=shader_sky');edit('scripts/PondLevel.gd',"env_ref.sky.sky_material.sky_top_color=Color('0a1837') if night else Color('83cce6');env_ref.sky.sky_material.sky_horizon_color=Color('314369') if night else Color('e8f4dc')","env_ref.sky.sky_material.set_shader_parameter('darkness',1. if night else 0.)");edit('scripts/PondLevel.gd','env.glow_enabled=true','env.volumetric_fog_ambient_inject=.23;env.volumetric_fog_sky_affect=.30;env.volumetric_fog_gi_inject=0.;env.volumetric_fog_detail_spread=2.3;env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY;env.adjustment_enabled=true;env.adjustment_contrast=1.09;env.adjustment_brightness=.87;env.glow_enabled=true');edit('scripts/PondLevel.gd','sun_ref.light_energy=2.4','sun_ref.light_specular=.48;sun_ref.light_energy=2.4');edit('scripts/PondLevel.gd','func scenery():','''func scenery():''');edit('scripts/PondLevel.gd','kit.shore();kit.flush();','''kit.shore();kit.foreground();kit.flush();''');edit('shaders/pond.gdshader','exp(-age*1.6)','exp(-clamp(age,0.,1.6)*1.6)');edit('shaders/pond.gdshader','ROUGHNESS=.12+.08*h;SPECULAR=.85','ROUGHNESS=.23+.11*h;SPECULAR=.40');edit('scripts/PondLevel.gd',"['send','night']", "['send','night']") if False else None
edit('scripts/PondKit.gd','func architecture():','''func foreground():
 var rng=RandomNumberGenerator.new();rng.seed=61207
 for at in [Vector3(-4,0,-29),Vector3(4.8,0,-27),Vector3(-6,0,-24),Vector3(7,0,-24),Vector3(-8,0,-20),Vector3(8,0,-18)]:
  for i in 12:
   var a=rng.randf()*TAU;var r=rng.randf_range(.62,2.1);var p=at+Vector3(cos(a)*r,.01,sin(a)*r);put('ell',p,Vector3(.28+rng.randf()*.75,.05,.28+rng.randf()*.7),['527c63','648e70','72966a'][i%3]);if i%3==0:
    for j in 8:
     var q=j*TAU/8;put('ell',p+Vector3(cos(q)*.18,.18,sin(q)*.18),Vector3(.17,.48,.21),'dca0a3' if j%2 else 'f2c5bd',Vector3(sin(q)*.68,0,-cos(q)*.68))
    put('ell',p+Vector3.UP*.21,Vector3(.19,.13,.19),'e2b261')
  for i in 8:
   var p=at+Vector3(rng.randf_range(-.95,.95),0,rng.randf_range(-.65,.65));var h=rng.randf_range(.74,1.42);put('cone',p+Vector3.UP*h*.48,Vector3(.11,h,.08),'68875c',Vector3(.23,0,rng.randf_range(-.28,.30)));if i%2==0:put('ell',p+Vector3.UP*h*.94,Vector3(.08,.26,.08),'7d684b')
func architecture():''');edit('scripts/PondKit.gd','pavilion(Vector3(0,4.5,0),3.7)','''pavilion(Vector3(0,4.5,0),3.7)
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
''');edit('scripts/UI.gd',"hud_root.add_child(icon);icon.position=at","hud_root.add_child(icon);icon.position=at");edit('scripts/Main.gd','timer(1.6).timeout','timer(3.2).timeout')
