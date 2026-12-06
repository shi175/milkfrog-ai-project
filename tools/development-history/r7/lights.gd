extends SceneTree
func _initialize():call_deferred('run')
func run():
 var g=load('res://main.tscn').instantiate();root.add_child(g);g.select_mode('send');await create_timer(2.5).timeout;var e=g.env_ref
 for k in ['as_is','voloff','nofog','noglow','tuned']:
  if k=='voloff':e.volumetric_fog_enabled=false
  if k=='nofog':e.fog_enabled=false
  if k=='noglow':e.glow_enabled=false
  if k=='tuned':e.volumetric_fog_enabled=true;e.volumetric_fog_density=.014;e.volumetric_fog_albedo=Color('859db2');e.volumetric_fog_anisotropy=.28;g.sun_ref.light_volumetric_fog_energy=.3;e.fog_enabled=true;e.glow_enabled=true;e.adjustment_brightness=.94
  await create_timer(.48).timeout;await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]+'/'+k+'.png')
 g.audio.stop_bgm();await create_timer(.3).timeout;quit()
