extends SceneTree
var g;var fail=0
func _initialize():call_deferred('run')
func ck(x,s):print('PASS ' if x else 'FAIL ',s);fail+=0 if x else 1
func tk(n):for i in n:await physics_frame
func key(k,d):var e=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=d;Input.parse_input_event(e);Input.flush_buffered_events()
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.records.clear();g.select_mode('send');await tk(82);var m=g.mode;var p=g.player;var leaf=m.leaves[3];p.position=leaf.position+Vector3.UP*.18;p.velocity=Vector3.ZERO;await tk(20);var rel=p.position-leaf.position;var start=leaf.position;await tk(90);var delta=p.position-leaf.position-rel;ck(p.is_on_floor() and leaf.position.distance_to(start)>.35 and Vector2(delta.x,delta.z).length()<.24,'leaf carries standing character, drift '+str(delta));key(KEY_CTRL,true);var hf=m.items[100];p.position=hf.position-Vector3.UP*.55;await tk(22);key(KEY_CTRL,false);ck(m.hidden>0 and g.score==0,'dive collects optional flower independently');g._end_round(false);g._on_menu();g.select_mode('race');await tk(85);m=g.mode
 for pr in m.props:
  if pr.id.begins_with('C'):m.along=pr.d+.15;m.tick(.001);m.falls=0;m.splash();m.tick(.001);ck(absf(m.along-pr.d)<.1 and m.boat.position.distance_to(pr.at)<1.9,'checkpoint '+pr.id+' reachable and respawn')
 m.falls=0;m.cut_used=false;m.along=m.entry_d-.2;key(KEY_W,true);await tk(3);key(KEY_W,false);ck(m.short,'player input selects independent shortcut');await tk(150);ck(m.falls==1 and not m.short,'missed stepping stone returns to checkpoint');m.stun=0.;m.cut_used=false;m.along=m.entry_d-.1;m.side=0.;key(KEY_W,true);await tk(3);key(KEY_W,false)
 for i in 550:
  await physics_frame
  if not m.short:break
  var near=false;for s in [4.1,8.2,12.25,m.entrance.distance_to(m.exit_pt)-.35]:
   if m.sd>s-1.23 and m.sd<s-.80:near=true
  key(KEY_SPACE,near)
 key(KEY_SPACE,false);ck(not m.short and absf(m.along-m.exit_d)<1. and m.falls==1,'successful shortcut requires repeated manual jumps');g._end_round(false);g._on_menu();g.select_mode('night');await tk(83);m=g.mode;var b=m.birds[0];b.dir=Vector3.FORWARD;b.node.position=Vector3(32,1,30);p.position=Vector3(32,0,14.2);m.carried=[];ck(not m.seen(b),'empty outside 14m');m.carried=['a'];ck(m.seen(b),'one firefly increases reach');var cover=m.kit.solid(m,Vector3(32,1.3,25),Vector3(3.2,3.8,.65));await tk(2);var never=true;for j in 600:
  if m.seen(b):never=false
  await physics_frame
 ck(never,'solid cover blocks sight over 10s');g._end_round(false);g._on_menu();g.audio.stop_bgm();await tk(25);var wait_until=Time.get_ticks_msec()+380;while Time.get_ticks_msec()<wait_until:await process_frame
 g.queue_free();await process_frame;await process_frame;print('QA TOTAL FAIL ',fail);quit(1 if fail else 0)
