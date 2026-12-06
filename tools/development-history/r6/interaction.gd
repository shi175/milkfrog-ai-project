extends SceneTree
var bad:=false
var g
var p
var lay
var feet
var a:AnimationPlayer
func _initialize():call_deferred('run')
func ck(ok:bool,s:String):
 print('CHECK ',s,': ',ok);if not ok:bad=true
func ticks(n:int):
 for i in n:await physics_frame
func key(k:int,on:bool):
 var e:=InputEventKey.new();e.keycode=k;e.physical_keycode=k;e.pressed=on;Input.parse_input_event(e);Input.flush_buffered_events()
func flower(i:int,offset:Vector3):
 var ar=g.collectibles[i];ar.global_position=p.global_position+offset;ar.base_y=ar.global_position.y
func stride(sprint:bool):
 key(KEY_SHIFT,sprint);key(KEY_W,true);await ticks(30)
 var start:Vector3=p.position;var drift=0.;var vert=0.;var count=0;var contact=[false,false];var first=[Vector3.ZERO,Vector3.ZERO]
 for k in 100:
  await physics_frame
  for i in 2:
   if feet.contact[i] and feet.solved[i]:
    if not contact[i]:first[i]=feet.last_ankle[i];count+=1
    var d:Vector3=first[i]-feet.last_ankle[i];drift=maxf(drift,Vector2(d.x,d.z).length());vert=maxf(vert,feet.last_error[i]);contact[i]=true
   else:contact[i]=false
 var d:Vector3=p.position-start;var speed=Vector2(d.x,d.z).length()*.6;var facing=p.model.global_basis.z.normalized().dot(d.normalized());var goal=3.4 if sprint else 1.8
 print('STRIDE speed=',speed,' rate=',a.get_playing_speed(),' facing_dot=',facing,' max_ankle_drift_m=',drift,' max_y_residual=',vert,' stances=',count)
 ck(abs(speed-goal)<.015 and facing>.999 and abs(a.get_playing_speed()-(2.02 if sprint else 1.93))<.001,'speed playback facing');ck(drift<.04 and vert<.023 and count>5,'foot plant');key(KEY_W,false);key(KEY_SHIFT,false);await ticks(5)
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.best_elapsed=0.;g.ui.start_pressed.emit();p=g.player;lay=p.pickup_layer;feet=p.grounded_legs;a=p.animator;var sk=p.model.find_children('*','Skeleton3D',true,false)[0];var skin=p.model.find_children('*','MeshInstance3D',true,false)[0];var mat=skin.get_active_material(0)
 ck(sk.get_bone_count()==24 and skin.get_blend_shape_count()==3 and skin.mesh.get_surface_count()==1 and mat.albedo_texture!=null and mat.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED,'imported textured opaque mesh + rig + face');ck(lay.tracks.size()>7,'pickup overlay found upper body tracks');await ticks(65);g.camera.set_process(false);g.camera.look_at(g.camera.global_position+Vector3.RIGHT,Vector3.UP)
 await stride(false);await stride(true)
 p.global_position=Vector3(0,2.4,-24.4);p.velocity=Vector3.ZERO;feet.release_contacts();await ticks(65)
 ck(p.is_on_floor() and feet.solved[0] and feet.solved[1] and feet.last_normal[0].y<.996 and maxf(feet.last_error[0],feet.last_error[1])<.018,'standing on live ramp');g.camera.look_at(g.camera.global_position+Vector3.BACK,Vector3.UP);var start:Vector3=p.position;key(KEY_W,true);var near=0;var err=0.
 for i in 60:
  await physics_frame
  for side in 2:
   if feet.contact[side] and feet.solved[side] and feet.last_normal[side].y<.997: near+=1;err=maxf(err,feet.last_error[side])
 print('RAMP samples=',near,' max_y=',err);ck(near>20 and p.position.distance_to(start)>1.4 and err<.04,'walking up ramp');key(KEY_W,false);await ticks(5);key(KEY_SPACE,true);await ticks(4);key(KEY_SPACE,false);ck(not p.is_on_floor() and not feet.solved[0] and a.current_animation=='jump','jump releases feet')
 flower(0,Vector3.UP*.9);await ticks(4);ck(g.score==1 and p._pending_pickup,'airborne overlap buffers pickup');var saw_land=false;var begin=false
 for i in 95:
  await physics_frame
  if a.current_animation=='land':saw_land=true
  if lay.full and a.current_animation=='pickup':begin=true;break
 ck(saw_land and begin,'landing plays before buffered pickup');await ticks(75)
 p.global_position=Vector3(0,1.1,-31);p.velocity=Vector3.ZERO;await ticks(55);p.rotation.y=0.;g.camera.global_position=p.global_position+Vector3(1.42,1.06,-2.16);g.camera.look_at(p.global_position+Vector3(0,.82,-.075));g.camera.fov=41.;flower(1,Vector3.UP);await ticks(5)
 ck(g.score==2 and lay.full and a.current_animation=='pickup','actual stationary overlap immediately scores, starts full-body pickup');await ticks(42);ck(lay.held.visible and lay.held.get_child_count()==5,'visible actual 5-piece flower in hands')
 if OS.get_cmdline_user_args().size()>0 and DisplayServer.get_name()!='headless':
  g.ui.hud_root.hide();await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]+'/pickup.png');g.ui.hud_root.show()
 g._apply_state(g.State.PAUSE);var tm=lay.clock;await ticks(8);ck(is_equal_approx(tm,lay.clock),'pause freezes gesture');g.ui.resume_pressed.emit();g.camera.look_at(g.camera.global_position+Vector3.RIGHT,Vector3.UP);key(KEY_W,true);await ticks(5);ck(a.current_animation=='walk' and lay.clock<0 and not lay.held.visible,'move interrupts stationary pickup')
 flower(2,Vector3(.32,1,0));await ticks(36);ck(g.score==3 and not lay.full and lay.held.visible and a.current_animation=='walk','walking overlap plays upper-body only');var t=lay.clock;flower(3,Vector3(.48,1,0));await ticks(5);ck(g.score==4 and lay.clock>=0 and lay.clock<t,'consecutive overlap restarts pickup');key(KEY_SPACE,true);await ticks(6);key(KEY_SPACE,false);key(KEY_W,false);ck(lay.clock<0 and not lay.held.visible and a.current_animation=='jump','jump interrupts pickup');await ticks(65)
 g.time_left=.03;await ticks(8);ck(g.state==g.State.RESULT and not g.won and a.assigned_animation!='cheer' and g.ui.result_root.visible,'timeout has no cheer');g.ui.restart_pressed.emit();await ticks(50);ck(g.score==0 and lay.clock<0 and a.current_animation=='idle','restart clears gestures');g.audio.stop_bgm();await ticks(50);g.queue_free();await process_frame;await process_frame;print('FINAL ',not bad);quit(5 if bad else 0)
