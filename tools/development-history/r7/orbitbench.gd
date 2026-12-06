extends SceneTree
var g
func _initialize():call_deferred('run')
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);g.select_mode('send');await create_timer(2.4).timeout
 var rid=root.get_viewport_rid();RenderingServer.viewport_set_measure_render_time(rid,true);var begin=Time.get_ticks_usec();var gpu=0.;var n=0;var times=[];var prev=begin
 while Time.get_ticks_usec()-begin<30000000:
  var t=(Time.get_ticks_usec()-begin)/1e6;g.camera.yaw=158.+t*12.;g.camera.pitch=-16.+5.*sin(t*.3);await RenderingServer.frame_post_draw;RenderingServer.force_sync();var now=Time.get_ticks_usec();times.append((now-prev)/1000.);prev=now;gpu+=RenderingServer.viewport_get_measured_render_time_gpu(rid);n+=1
 times.sort();print('BENCH target=',root.size,' render_scale=',root.scaling_3d_scale,' frames=',n,' seconds=',(prev-begin)/1e6,' avg_ms=',(prev-begin)/1000./n,' fps=',n*1.e6/(prev-begin),' p95_ms=',times[clampi(int(n*.95),0,n-1)],' gpu_ms=',gpu/n)
 g.audio.stop_bgm();var drain=Time.get_ticks_msec()+380
 while Time.get_ticks_msec()<drain:await process_frame
 g.queue_free();await process_frame;await process_frame;quit()
