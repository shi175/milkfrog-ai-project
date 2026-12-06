extends SceneTree
func _initialize():call_deferred('run')
func run():
 var g=load('res://main.tscn').instantiate();root.add_child(g);g.best_elapsed=0.;g.ui.start_pressed.emit();var p=g.player;var c=g.camera;var dest=OS.get_cmdline_user_args()[0]
 for i in 60:await physics_frame
 # Place the player over an existing ground-level bud, no edits to the level or collectible.
 var b=g.collectibles[2];p.global_position=b.global_position+Vector3.UP*.15;p.velocity=Vector3.ZERO;p.rotation.y=-.34;c.set_process(false);g.ui.hud_root.hide()
 var time=0;var seen=false;var captured=0
 for n in 190:
  await physics_frame
  var dir=Vector3(.78,.0,-.76).normalized();c.global_position=Vector3(21,2.38,-21)+dir*3.00;c.look_at(Vector3(21,.79,-21));c.fov=33.
  if p.pickup_layer.full:seen=true
  if seen:
   if time%4==0:
    await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(dest+'/frame-%02d.png'%captured);captured+=1
   time+=1
   if time>=84:break
 print('SHOT captured=',captured,' score=',g.score,' argc=',OS.get_cmdline_user_args());g.audio.stop_bgm();await create_timer(.55).timeout;g.queue_free();await process_frame;await process_frame;quit(0 if seen and captured>14 else 3)
