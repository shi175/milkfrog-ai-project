extends SceneTree
var g;var p;var failures=0
func _initialize():call_deferred('run')
func ck(x,s):
 print('PASS ' if x else 'FAIL ',s);if not x:failures+=1
func tk(n):for i in n:await physics_frame
func key(k,d):var e=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=d;Input.parse_input_event(e);Input.flush_buffered_events()
func menu():
 for k in [KEY_W,KEY_SHIFT,KEY_SPACE,KEY_A,KEY_D,KEY_CTRL,KEY_F]:key(k,false)
 g._on_menu();await tk(3)
func start(id):g.select_mode(id);await tk(80)
func nav(pos,rad=.20):
 var prev=p.position;var stuck=0;var targ=Vector3(pos.x,0,pos.z);key(KEY_W,true);key(KEY_SHIFT,true)
 for i in 1200:
  await physics_frame
  if g.state!=g.State.PLAY:return g.won
  var warning=false;for b in g.mode.birds:
   if b.state in ['warn','strike'] and b.node.position.distance_to(p.position)<12.:warning=true
  key(KEY_F,warning and g.mode.stones>0);var dir=targ-Vector3(p.position.x,0,p.position.z);if dir.length()<rad:break
  g.camera.look_at(g.camera.global_position+dir.normalized(),Vector3.UP)
  if i%12==0:
   if i>0 and p.position.distance_to(prev)<.12:stuck+=1
   else:stuck=0
   prev=p.position
  key(KEY_SPACE,stuck>0 and i%30==1)
  if i==1199:print('NAV STUCK ',pos,' at ',p.position);return false
 key(KEY_SPACE,false);return true
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);p=g.player;g.records.clear();g.records.set_value('modes/race','finished',true);await start('night');var m=g.mode;g.camera.set_process(false);var route=[Vector3(8,0,-24),Vector3(0,0,-28.3),Vector3(0,0,-19.8),Vector3(16,0,-18),Vector3(16,0,-6),Vector3(17,0,17),Vector3(21,0,20.5),Vector3(21.75,0,20.4),Vector3(18,0,17),Vector3(10,0,16),Vector3(-6,0,22),Vector3(-19,0,20.2),Vector3(-18,0,16),Vector3(-24,0,4),Vector3(-28,0,0),Vector3(-18,0,0),Vector3(-17,0,16),Vector3(0,0,19.5),Vector3(0,0,11.75),Vector3(-4,0,10),Vector3(-11.75,0,11),Vector3(-11.75,0,0),Vector3(0,0,0)]
 for pt in route:
  if g.state!=g.State.PLAY:break
  if not await nav(pt):break
  print('STEALTH ',pt,' at ',p.position,' carried=',m.carried.size(),' remain=',m.items.keys(),' hits=',m.hits,' t=',g.elapsed)
 print('NIGHT END ',g.won,' score=',g.score,' left=',m.items.keys(),' time=',g.elapsed);g.audio.stop_bgm();var drain=Time.get_ticks_msec()+380;while Time.get_ticks_msec()<drain:await process_frame
 g.queue_free();await process_frame;await process_frame;quit()
