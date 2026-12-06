from pathlib import Path
import json
p=Path(__file__).parent/'project'; f=p/'data/modes.json';j=json.loads(f.read_text('utf8'));j['night']['refuges']=[[-24.8,.04,6.6],[-5,.04,23.5],[24.0,.04,-9.5]];f.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n','utf8');f=p/'modes/Night.gd';s=f.read_text('utf8').replace('  Route.reed_blind(kit,where,REFUGE_RADIUS,721+refuge_centers.size())','''  Route.reed_blind(kit,where,REFUGE_RADIUS,721+refuge_centers.size())
  var moon:=OmniLight3D.new()
  moon.position=where+Vector3.UP*2.7
  moon.light_color=Color('abd7c7')
  moon.omni_range=7.8
  moon.light_energy=2.15
  moon.shadow_enabled=false
  add_child(moon)''');f.write_text(s,'utf8');f=p/'tools/route_test.gd';s=f.read_text('utf8').replace(' var reed=m.refuge_centers[0];p.position=reed;p.velocity=Vector3.ZERO;key(KEY_CTRL,true);await ticks(4)', ''' var reed=m.refuge_centers[0];p.position=reed+Vector3.LEFT*3.1+Vector3.UP*.1;p.velocity=Vector3.ZERO;g.camera.set_process(false);g.camera.look_at(g.camera.position+Vector3.RIGHT,Vector3.UP);await ticks(12);key(KEY_CTRL,true);key(KEY_W,true);await ticks(78);key(KEY_W,false)
 check(p.is_on_floor() and m.in_refuge(p.position),'reach west reed shelter on foot across open water margin')''');f.write_text(s,'utf8')
