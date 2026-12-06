extends SceneTree
var g
func _initialize():call_deferred('run')
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.select_mode('send');g.camera.auto_orbit=false;g.camera.pitch=-12;g.camera.distance=8
 var rid=root.get_viewport_rid();RenderingServer.viewport_set_measure_render_time(rid,true)
 var times=[];var gpu=[]
 for i in 320:
  g.camera.yaw=158+float(i%160)*360./160.;var t=Time.get_ticks_usec();await RenderingServer.frame_post_draw;RenderingServer.force_sync()
  if i>=160:times.append((Time.get_ticks_usec()-t)/1000.);gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
 times.sort();gpu.sort();print('FRAME ',root.size,' scale=',root.scaling_3d_scale,' frames=',times.size(),' median_ms=',times[80],' p95_ms=',times[152],' median_gpu_ms=',gpu[80]);g.audio.stop_bgm();g.queue_free();await process_frame;await process_frame;quit()
