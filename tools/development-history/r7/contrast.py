from pathlib import Path
w=Path('work/r7/game');
def e(n,o,v):
 p=w/n;s=p.read_text(encoding='utf-8-sig');assert o in s,o;p.write_text(s.replace(o,v),encoding='utf-8')
e('scripts/PondLevel.gd','Color("f2f6ff")','Color("859db2")');e('scripts/PondLevel.gd','fog_anisotropy=.45','fog_anisotropy=.28');e('scripts/PondLevel.gd','fog_energy=1.8','fog_energy=.32');e('scripts/PondLevel.gd','env.adjustment_brightness=.88','env.adjustment_brightness=.94');e('scripts/PondLevel.gd','var q=Vector2(vs[i].x,vs[i].z);','var q=Vector2(vs[i].x,vs[i].z);');e('scripts/PondLevel.gd','func scenery():','''func scenery():''');e('scripts/PondLevel.gd','birdroot=Node3D.new();','''# Instance static shore and pads once per mesh/material rather than once per blade.
 var groups={}
 for o in get_children():
  if not o is MeshInstance3D or o.material_override==null or o.material_override is ShaderMaterial:continue
  var k=str(o.mesh.get_instance_id())+':'+str(o.material_override.get_instance_id());if not groups.has(k):groups[k]=[]
  groups[k].append(o)
 for arr in groups.values():
  if arr.size()<3:continue
  var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=arr[0].mesh;mm.instance_count=arr.size();var multi=MultiMeshInstance3D.new();multi.multimesh=mm;multi.material_override=arr[0].material_override;add_child(multi)
  for i in arr.size():mm.set_instance_transform(i,arr[i].transform);arr[i].hide();arr[i].queue_free()
 birdroot=Node3D.new();''');e('scripts/PondKit.gd',"pavilion(Vector3(0,4.5,0),3.7)",'''pavilion(Vector3(0,4.5,0),3.7)
 # Wooden cross slats and side strings make the four stone slopes read as bridges.
 for side in 4:
  var yaw=side*PI/2.;var base=Basis(Vector3.UP,yaw)
  for row in 20:
   var z=19.7+row*.43;var y=1.85-(z-19.7)*.198;put('box',base*Vector3(0,y+.024,z),Vector3(4.5,.11,.14),'897159' if row%3 else '927c62',Vector3(0,yaw,0))
  for sign0 in [-1,1]:
   for row in 6:
    var z=19.8+row*1.6;var y=1.85-(z-19.7)*.198;put('cyl',base*Vector3(sign0*2.30,y+.29,z),Vector3(.145,.65,.145),'715844');put('ell',base*Vector3(sign0*2.30,y+.64,z),Vector3(.17,.14,.17),'a39476');if row<5:put('box',base*Vector3(sign0*2.3,y+.38,z+.8),Vector3(.09,.10,1.66),'87745c',Vector3(.194,yaw,0))''');e('scripts/PondKit.gd',"if c.begins_with('+'):","if c.begins_with('+'):");e('scripts/UI.gd',"'✿ '.repeat(mode.carried.size())+'◇ '.repeat(3-mode.carried.size())","'✿ '.repeat(mode.carried.size())+'❀ '.repeat(3-mode.carried.size())");e('scripts/Main.gd',"records.set_value('modes/send','legacy_time',records.get_value('best','time'))","records.set_value('modes/send','legacy_time',records.get_value('best','time'))");e('scripts/UI.gd',"if best>=0 else '尚无纪录'","if best>=0 else ('旧版 %.1f 秒'%host.records.get_value('modes/send','legacy_time') if id=='send' and host.records.has_section_key('modes/send','legacy_time') else '尚无纪录')");e('scripts/FollowCamera.gd','if Input.is_key_pressed', 'if Input.is_key_pressed') if False else None
e('modes/Mode.gd','if night:b.dest=player.position+Vector3.UP*.75','if night:b.dest=player.position+Vector3.UP*.75');e('scripts/PondLevel.gd',"sun_ref.light_energy=.34 if night else 2.4", "env_ref.background_energy_multiplier=.32 if night else 1.;env_ref.volumetric_fog_emission=Color('000000');sun_ref.light_energy=.23 if night else 2.4");e('shaders/pond.gdshader','vec3 col=mix(shallow_color.rgb','float bank=clamp((distance(p,vec2(0.,-31.))-3.)*.11,.07,1.65);thick=mix(bank,clamp(thick,0.,1.75),.42);vec3 col=mix(shallow_color.rgb');
