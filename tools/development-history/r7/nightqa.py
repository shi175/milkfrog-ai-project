from pathlib import Path
w=Path('work/r7');p=w/'test.gd';s=p.read_text(encoding='utf-8-sig');i=s.index('func run():');s=s[:i]+'''func run():
 g=load('res://main.tscn').instantiate();root.add_child(g);p=g.player;g.records.clear();g.records.set_value('modes/race','finished',true);await start('night');var m=g.mode;g.camera.set_process(false);var route=[Vector3(8,0,-24),Vector3(0,0,-28.3),Vector3(0,0,-19.8),Vector3(16,0,-18),Vector3(16,0,-6),Vector3(17,0,17),Vector3(21,0,20.5),Vector3(21.75,0,20.4),Vector3(18,0,17),Vector3(10,0,16),Vector3(-6,0,22),Vector3(-19,0,20.2),Vector3(-18,0,16),Vector3(-24,0,4),Vector3(-28,0,0),Vector3(-18,0,0),Vector3(-17,0,16),Vector3(0,0,19.5),Vector3(0,0,11.75),Vector3(-4,0,10),Vector3(-11.75,0,11),Vector3(-11.75,0,0),Vector3(0,0,0)]
 for pt in route:
  if g.state!=g.State.PLAY:break
  if not await nav(pt):break
  print('STEALTH ',pt,' at ',p.position,' carried=',m.carried.size(),' remain=',m.items.keys(),' hits=',m.hits,' t=',g.elapsed)
 print('NIGHT END ',g.won,' score=',g.score,' left=',m.items.keys(),' time=',g.elapsed);g.audio.stop_bgm();var drain=Time.get_ticks_msec()+380;while Time.get_ticks_msec()<drain:await process_frame
 g.queue_free();await process_frame;await process_frame;quit()
''';(w/'nightwalk.gd').write_text(s,encoding='utf-8');
