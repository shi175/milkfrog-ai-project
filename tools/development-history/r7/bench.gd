extends SceneTree
var g
func _initialize():call_deferred('run')
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.select_mode('send');await create_timer(2.).timeout;RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(),true);var t=Time.get_ticks_usec();var n=0;var gpu=0.;var peak=0.
 while Time.get_ticks_usec()-t<30000000:
  await RenderingServer.frame_post_draw;RenderingServer.force_sync();n+=1;var v=RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid());gpu+=v;peak=maxf(peak,v)
 var ms=(Time.get_ticks_usec()-t)/1000./n;print('BENCH resolution=',root.size,' frames=',n,' avg_ms=',ms,' fps=',1000./ms,' calls=',RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),' GPU_ms=',gpu/n,' GPU_peak_ms=',peak,' objects=',RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME));g.audio.stop_bgm();await create_timer(.2).timeout;quit()
