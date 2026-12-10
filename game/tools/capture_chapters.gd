extends SceneTree
var g
func _initialize():call_deferred('run')
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.records.clear();var dest=OS.get_cmdline_user_args()[0]
 # Capture live 3D FolioMenu first
 g._on_menu();await create_timer(1.2).timeout
 await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(dest+'/menu.png')
 for id in ['send','race','night','launch','hop','catch']:
  await g.stage_chapter_photo(id)
  await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(dest+'/'+id+'.png')
  for k in [KEY_SPACE,KEY_CTRL]:
   var e=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=false;Input.parse_input_event(e);Input.flush_buffered_events()
  g._on_menu();await create_timer(.15).timeout
 g.audio.stop_bgm();var end=Time.get_ticks_msec()+400;while Time.get_ticks_msec()<end:await process_frame
 g.queue_free();await process_frame;await process_frame;quit()
