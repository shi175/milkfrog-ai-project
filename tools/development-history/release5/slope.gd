extends SceneTree
var bad:=false
func check(ok:bool,what:String) -> void:
 print('CHECK ',what,' ',ok)
 if not ok: bad=true
func _initialize()->void: call_deferred('run')
func run()->void:
 var game=load('res://main.tscn').instantiate();root.add_child(game);game.ui.start_pressed.emit();await create_timer(.8).timeout
 var p=game.player;var sk:Skeleton3D=p.find_children('*','Skeleton3D',true,false)[0];var feet=p.grounded_legs;var anim:AnimationPlayer=p.animator
 var skin:MeshInstance3D=p.model.find_children('*','MeshInstance3D',true,false)[0];var m=skin.get_active_material(0)
 check(p.model.find_children('*','MeshInstance3D',true,false).size()==1 and m.albedo_texture!=null and not m.vertex_color_use_as_albedo,'single textured mesh');check(skin.mesh.get_surface_count()==1 and skin.get_blend_shape_count()==3 and sk.get_bone_count()==24,'light rig')
 var collider:CollisionShape3D=p.find_children('*','CollisionShape3D',true,false)[0];check(abs(collider.shape.height-1.50)<.00001,'1.50m collider');check(feet.checked_steps>8,'ground modifier running');check(abs(anim.get_animation('Walk').length-.75)<.001 and abs(anim.get_animation('Run').length-.5)<.001,'cadence')
 p.global_position=Vector3(0,2.4,-24.4);p.velocity=Vector3.ZERO;feet.release_contacts();await create_timer(1.0).timeout
 print('RAMP at ',p.position,' normal ',feet.last_normal,' ankle vertical residual ',feet.last_error,' solved ',feet.solved)
 check(p.is_on_floor() and feet.solved[0] and feet.solved[1] and feet.last_normal[0].y<.996 and maxf(feet.last_error[0],feet.last_error[1])<.018,'standing on original ramp')
 game.camera.yaw=180; var key:=InputEventKey.new();key.keycode=KEY_W;key.physical_keycode=KEY_W;key.pressed=true;Input.parse_input_event(key);Input.flush_buffered_events();var start:Vector3=p.position;var moving:=0;var maxerr:=0.;var floorcount:=0
 for j in 35:
  await physics_frame
  for i in 2:
   if feet.solved[i] and feet.last_normal[i].y<.997 and feet.contact[i]:
    floorcount+=1;maxerr=maxf(maxerr,feet.last_error[i]);if feet.last_error[i]<.025:moving+=1
 key.pressed=false;Input.parse_input_event(key);Input.flush_buffered_events();print('RAMP WALK distance=',p.position.distance_to(start),' samples=',floorcount,' near=',moving,' maxerr=',maxerr);check(moving>8 and p.position.distance_to(start)>.6 and maxerr<.045,'grounded stride on ramp')
 var space:=InputEventKey.new();space.keycode=KEY_SPACE;space.physical_keycode=KEY_SPACE;space.pressed=true;Input.parse_input_event(space);Input.flush_buffered_events();await create_timer(.12).timeout;check(not p.is_on_floor() and not feet.solved[0] and not feet.solved[1],'release feet in air');space.pressed=false;Input.parse_input_event(space);Input.flush_buffered_events();await create_timer(1.2).timeout
 game.best_elapsed=0.;game._end_round(false);check(anim.assigned_animation!='Cheer' and game.ui.result_root.visible,'no celebration on timeout');game.ui.restart_pressed.emit();await create_timer(.75).timeout
 game.camera.distance=3.45;game.camera.pivot_height=.95;game.camera.pitch=-9.;game.best_elapsed=0.
 # Trigger through the real pickup handler, rather than calling celebrate().
 for i in range(12):
  p.global_position=game.collectibles[i].global_position-Vector3.UP*.48
  await create_timer(.12).timeout
 await create_timer(.81).timeout
 print('RESULT score=',game.score,' anim=',anim.current_animation,' state=',game.state)
 check(game.won and game.score==12 and anim.current_animation=='Cheer' and not game.ui.result_root.visible,'victory beat before results')
 if DisplayServer.get_name()!='headless' and OS.get_cmdline_user_args().size()>0:
  await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]+'/Cheer-game.png')
 await create_timer(1.25).timeout;check(game.ui.result_root.visible,'result panel appears');game.ui.restart_pressed.emit();await create_timer(.45).timeout;check(game.score==0 and anim.assigned_animation!='Cheer','restart clears cheer');game.audio.stop_bgm();await create_timer(.35).timeout;game.queue_free();await process_frame;await process_frame;print('FINAL ',not bad);quit(5 if bad else 0)

