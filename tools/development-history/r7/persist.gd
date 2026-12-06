extends SceneTree
func _initialize():call_deferred('run')
func run():
 var g=load('res://main.tscn').instantiate();root.add_child(g);var writing=OS.get_cmdline_user_args().has('--write-validation')
 if writing:
  g.select_mode('send');g.elapsed=96.75;g.score=12;g._end_round(true);await create_timer(1.55,true,false,true).timeout;g._on_menu();g.select_mode('race');g.elapsed=71.75;g.score=1;g._end_round(true);await create_timer(1.55,true,false,true).timeout;g._on_menu()
 var ok=g.records.get_value('modes/send','best_time',0.)==96.75 and g.records.get_value('modes/race','best_time',0.)==71.75 and g.unlocked('night') and not g.unlocked('launch');print('PERSIST ',ok,' writing=',writing);g.audio.stop_bgm();var drain=Time.get_ticks_msec()+360
 while Time.get_ticks_msec()<drain:await process_frame
 g.queue_free();await process_frame;await process_frame;quit(0 if ok else 1)
