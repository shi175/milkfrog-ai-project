extends SceneTree
var game
var p
func _initialize():call_deferred('run')
func key(k:int,down:bool):
 var e:=InputEventKey.new();e.keycode=k;e.physical_keycode=k;e.pressed=down;Input.parse_input_event(e);Input.flush_buffered_events()
func run():
 game=load('res://main.tscn').instantiate();root.add_child(game);game.best_elapsed=0.;game.ui.start_pressed.emit();p=game.player;game.camera.set_process(false)
 var points=[[0,-28],[0,-19.8],[5,-18], [10,-17],[19,-19],[20.80,-20.47],[19,-19],[17,17],[20.80,20.47],[19,19],[10,17],[0,19.8],[-10,17],[-19,19],[-20.80,20.47],[-19,19],[-17,-17],[-20.80,-20.47],[-19,-19],[-10,-17],[-3.4,-19.9],[0,-20],[0,-11.75],[11.75,-11.75],[11.75,0],[11.75,11.75],[0,11.75],[-11.75,11.75],[-11.75,0],[0,0]]
 var passed=0;var overlay=0;var frames=0;var lastscore=0;key(KEY_W,true);key(KEY_SHIFT,true)
 for idx in points.size():
  var point=points[idx]
  var tar:=Vector3(point[0],0,point[1]);var past:Vector3=p.position;var stuck=0
  for n in 1100:
   await physics_frame;frames+=1
   if game.score!=lastscore:print('COLLECT ',game.score,' t=',snappedf(game.TIME_LIMIT-game.time_left,.01),' pos=',p.position,' anim=',p.animator.assigned_animation);lastscore=game.score
   if game.state!=game.State.PLAY:break
   if p.pickup_layer.held.visible and not p.pickup_layer.full and p.animator.current_animation=='run':overlay+=1
   var dir:=tar-Vector3(p.position.x,0,p.position.z)
   if dir.length()<.10:passed+=1;break
   game.camera.look_at(game.camera.global_position+dir.normalized(),Vector3.UP)
   if n%15==0:
    if n and past.distance_to(p.position)<.16:stuck+=1
    else:stuck=0
    past=p.position
   key(KEY_SPACE,stuck>0 and n%34==1)
   if n==1099:print('STUCK ',tar,' position ',p.position);break
  print('WP ',tar,' at ',p.position,' score ',game.score,' t=',snappedf(game.TIME_LIMIT-game.time_left,.01))
  if game.state!=game.State.PLAY or passed!=idx+1:break
 for k in [KEY_SHIFT,KEY_W,KEY_SPACE]:key(k,false)
 var victory=game.score==12 and game.won and p.animator.assigned_animation=='cheer' and p.pickup_layer.clock<0
 print('ROUTE win=',victory,' score=',game.score,' duration=',game.elapsed,' overlay_frames=',overlay,' frames=',frames)
 var beat=victory and not game.ui.result_root.visible
 await create_timer(1.6).timeout
 victory=beat and game.ui.result_root.visible;print('CELEBRATION before panel and panel afterwards=',victory)
 game.audio.stop_bgm();await create_timer(.5).timeout;game.queue_free();await process_frame;await process_frame;quit(0 if victory and overlay>0 else 4)
