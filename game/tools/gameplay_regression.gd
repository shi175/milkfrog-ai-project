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
  var dir=targ-Vector3(p.position.x,0,p.position.z);if dir.length()<rad:break
  g.camera.look_at(g.camera.global_position+dir.normalized(),Vector3.UP)
  if i%12==0:
   if i>0 and p.position.distance_to(prev)<.12:stuck+=1
   else:stuck=0
   prev=p.position
  key(KEY_SPACE,stuck>0 and i%30==1)
  if i==1199:print('NAV STUCK ',pos,' at ',p.position);return false
 key(KEY_SPACE,false);return true
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);p=g.player;g.records.clear();g.difficulty_mode='normal';g.ui.show_menu('');ck(g.ui.cards.size()==6,'six chapters in index')
 for n in 3:
  await start('send');var m=g.mode;g.camera.set_process(false);var path=[Vector3(-1.2,0,-30),Vector3(-3.4,0,-28.5),Vector3(-4.7,0,-26.2),Vector3(0,0,-28.6),Vector3(0,0,-20),Vector3(0,0,-11),Vector3(0,0,-1),Vector3(0,0,-11),Vector3(0,0,-20),Vector3(-3.6,0,-23.4),Vector3(-4,0,-22),Vector3(-5.3,0,-17.3),Vector3(0,0,-20),Vector3(0,0,-11),Vector3(0,0,-1),Vector3(1.2,0,-11),Vector3(1.3,0,-8),Vector3(-1,0,-6.5),Vector3(0,0,-1),Vector3(.8,0,-4.1),Vector3(-1.8,0,-2.8),Vector3(1.9,0,-2.6),Vector3(0,0,-1)]
  for pt in path:
   if not await nav(pt) or g.state!=g.State.PLAY:break
   if n==0:print('SEG ',pt,' at ',p.position,' carried=',m.carried,' score=',g.score,' t=',g.elapsed)
  for extra in 3:
   if g.won or g.state!=g.State.PLAY:break
   for id in m.items.keys():
    if int(id)>=100 or m.carried.size()>=3:continue
    for tries in 3:
     if not m.items.has(id):break
     var q=m.items[id].position;await nav(q);if m.items.has(id):key(KEY_SPACE,true);await tk(3);key(KEY_SPACE,false);await tk(32)
   await nav(Vector3(0,0,-19.8)) if p.position.z< -17 else await tk(1)
   await nav(Vector3(0,0,-11.2)) if p.position.z< -11 else await tk(1)
   await nav(Vector3(0,0,-1))
  ck(g.won and g.score==12,'continuous delivery run '+str(n+1)+' elapsed='+str(g.elapsed)+' left='+str(g.time_left)+' remaining='+str(m.items.keys()));if not g.won:g._end_round(false)
  await menu()
 await start('send');g.camera.set_process(true);var m=g.mode;var tick0=m.leaves[2].position;await tk(22);ck(m.leaves[2].position.distance_to(tick0)>.05,'moving leaves');for i in 3:m.on_pickup(i,m.items[i]);await tk(10)
 ck(m.carried.size()==3 and not m.can_take(3,'flower') and m.items.has(3),'carry cap does not consume fourth');var tm=g.time_left;m.hurt(m.birds[0]);ck(m.carried.size()==2 and absf(tm-g.time_left-6)<.001 and g.score==0,'heron drops one / penalty six');await menu()
 await start('race');var r=g.mode;print('RACE meters ',r.total);ck(r.cfg.spline.size()==12 and r.props.size()==23 and not g.terrain.visible,'race independent course and tables');key(KEY_SHIFT,true)
 for i in 5950:
  await physics_frame
  if g.state!=g.State.PLAY:break
  key(KEY_W,false)
 ck(g.won,'continuous race finish t='+str(g.elapsed)+' distance='+str(r.along)+' hits='+str(r.hits));await menu();await start('race');g.mode.splash();g.mode.splash();g.mode.splash();ck(g.state==g.State.RESULT and not g.won,'three falls end race');await menu()
 await start('night');m=g.mode;ck(m.items.size()==8 and m.birds.size()==3 and g.env_ref.ambient_light_energy<.051,'night setup');key(KEY_CTRL,true);key(KEY_F,true);await tk(3);ck(m.stones==2 and p.crouch,'stealth crouch and lure');key(KEY_F,false);key(KEY_CTRL,false);for bird in m.birds:m.hurt(bird)
 ck(g.state==g.State.RESULT and not g.won,'third heron hit ends night');await menu();await start('night');m=g.mode
 for id in m.items.keys():var a=m.items[id];p.global_position=a.position-Vector3.UP*.60;await tk(20)
 p.position=Vector3(0,4.52,0);await tk(20);ck(g.won and g.score==8,'night real overlaps then nest delivery');await menu()
 await start('launch');m=g.mode;g.camera.set_process(false);ck(m.ring_nodes.size()==10 and m.land_nodes.size()==10 and m.attempts==12,'launch arena')
 for i in 10:
  var r0=m.cfg.rings[m.index];var dir=m.vec(r0.pos)-p.position;g.camera.yaw=rad_to_deg(atan2(-dir.x,-dir.z));g.camera.pitch=-r0.angle;var frames=roundi((r0.speed-6.)/8.*1.5*60.);key(KEY_SPACE,true);await tk(frames);key(KEY_SPACE,false);await tk(5);var wait=0
  while m.shot and g.state==g.State.PLAY and wait<240:await physics_frame;wait+=1
  ck(m.index==i+1,'reference shot P'+str(i+1)+' accepted, index='+str(m.index));if m.index!=i+1:break
 ck(g.won and m.points()==16,'ten rings and ten landings');await menu()
 # Mode 5: Hop (青荷踏浪) regression: 15 reachable pads, bounce pad, checkpoint, dewdrop pearl, summit win
 await start('hop');m=g.mode
 ck(m.pads.size()==15 and m.total_pearls==10,'hop arena 15 pads and 10 pearls')
 p.global_position=m.pads[0].base+Vector3.UP*.14;p.velocity=Vector3.ZERO;await tk(6)
 ck(p.velocity.y>6.0 or m.bounce_cd>0.0,'hop golden bounce pad launches frog')
 p.global_position=m.pads[5].base+Vector3.UP*.14;p.velocity=Vector3.ZERO;await tk(6)
 ck(m.checkpoint_idx>=6,'hop sky checkpoint activates')
 var first_pearl=m.items[0];m.on_pickup(0,first_pearl);ck(m.pearls_got>=1 and p.speed_boost>1.1,'hop pearl gives time and speed buff')
 var summit=m.items[999];m.on_pickup(999,summit);ck(g.won and m.points()>=110,'hop summit lotus clears stage');await menu()
 # Mode 6: Catch (锦鲤戏莲) regression: spawn wave, combo multiplier, dash impulse, spirit fever, instant win
 await start('catch');m=g.mode
 ck(m.items.size()>=8 and m.birds.size()==2,'catch festival wave and two herons')
 key(KEY_Q,true);await tk(3);key(KEY_Q,false)
 ck(m.dash_cd>1.5,'catch Q frog lunge dash triggers')
 var keys_list=m.items.keys()
 for k_id in keys_list.slice(0,3):
  if m.items.has(k_id): m.on_pickup(k_id,m.items[k_id])
 ck(m.combo>=3 and g.score>50,'catch combo multiplier escalates score')
 var safety=0
 while g.state==g.State.PLAY and safety<20:
  safety+=1
  var ks=m.items.keys()
  if ks.is_empty(): break
  m.on_pickup(ks[0],m.items[ks[0]])
 ck(g.won and g.score>=300,'catch festival reaches S-rank instant victory');await menu()
 # V3 New Systems Regression: Emotes (laugh & laugh_flop + IK exclusion), AdaptiveML, Cosmetics & Settings!
 await start('send')
 key(KEY_2,true);await tk(4);key(KEY_2,false);await tk(6)
 ck(p.animator.assigned_animation==&'laugh','KEY_2 plays upgraded manic laugh animation')
 key(KEY_4,true);await tk(4);key(KEY_4,false);await tk(12)
 ck(p.animator.assigned_animation==&'laugh_flop','KEY_4 plays new laugh_flop animation')
 ck(p.grounded_legs.ik_blend < 0.25,'MilkFrogGrounding IK fades out during laugh_flop')
 g.difficulty_mode = 'auto'
 var p_win: float = g.ml.predict_win_prob('send', 8.0, 0, 0, 0, 0.65, 1.0)
 ck(p_win > 0.05 and p_win < 0.99,'AdaptiveML logistic regression sigmoid inference valid')
 var ml_note: String = g.ml.record_and_adapt('send', 65.0, 110.0, 12, 0, 0, 0, true, 'auto', true)
 ck(ml_note.contains('AI 助力'),'AdaptiveML between-round flow adjustment generates transparent note')
 var heron_act: Array = g.ml.infer_heron('medium', 0.3, -0.4, 0.5, 0.6, 0.0, 0.2)
 var rival_act: Array = g.ml.infer_race_rival('medium', 0.1, 1.0, 0.4, -1.0, 0.6)
 ck(heron_act.size()==3 and rival_act.size()==3,'2x32 MLP heron & race rival forward inference valid')
 var equip_msg: String = g.try_equip_or_buy_cosmetic('lotus_hat')
 ck(g.equipped_cosmetic=='lotus_hat' and equip_msg.contains('佩戴'),'cosmetic purchase and Head bone equip works')
 g.apply_quality_preset(0)
 ck(not g.env_ref.volumetric_fog_enabled and not g.env_ref.ssao_enabled,'quality preset Low disables vol fog and SSAO')
 g.apply_quality_preset(2)
 ck(g.env_ref.volumetric_fog_enabled and g.env_ref.ssao_enabled,'quality preset High re-enables full effects')
 await menu()
 g.audio.stop_bgm();await tk(45);var wait_until=Time.get_ticks_msec()+380;while Time.get_ticks_msec()<wait_until:await process_frame
 g.queue_free();await process_frame;await process_frame;print('QA TOTAL FAIL ',failures);quit(1 if failures else 0)
