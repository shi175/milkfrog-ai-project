extends SceneTree
var g
func _initialize():call_deferred('run')
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.records.clear();var dest=OS.get_cmdline_user_args()[0]
 for id in ['race','night','launch']:
  g.records.set_value('modes/'+g.cfg[id].unlock,'finished',true);g.select_mode(id);await create_timer(2.9).timeout
  if id=='race':g.mode.along=g.mode.total*.24;await create_timer(1.0).timeout
  if id=='night':g.player.position=Vector3(-23,.1,3.8);g.camera.yaw=21.;g.camera.distance=5.6;await create_timer(.8).timeout
  if id=='launch':g.camera.yaw=173.;g.camera.pitch=-32.;var e=InputEventKey.new();e.keycode=KEY_SPACE;e.physical_keycode=KEY_SPACE;e.pressed=true;Input.parse_input_event(e);Input.flush_buffered_events();await create_timer(.83).timeout
  await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(dest+'/'+id+'.png');g._on_menu();await create_timer(.15).timeout
 g.audio.stop_bgm();var end=Time.get_ticks_msec()+400;while Time.get_ticks_msec()<end:await process_frame
 g.queue_free();await process_frame;await process_frame;quit()
