from pathlib import Path
p=Path(__file__).parent/'project'
f=p/'scripts/Main.gd';s=f.read_text('utf8').replace('audio.stop_bgm();ui.show_menu','audio.start_menu();ui.show_menu').replace('func _on_resume():state=State.PLAY;', 'func _on_resume():audio.set_paused(false);state=State.PLAY;').replace('if s==State.PAUSE:state=s;', 'if s==State.PAUSE:audio.set_paused(true);state=s;');f.write_text(s,'utf8')
f=p/'scripts/UI.gd';s=f.read_text('utf8');s=s.replace(' row.add_child(r3)\n',''' row.add_child(r3)
 var preferences := HBoxContainer.new()
 preferences.alignment = BoxContainer.ALIGNMENT_CENTER
 preferences.add_theme_constant_override("separation", 14)
 box.add_child(preferences)
 var volume := _btn("声音：标准", 204)
 volume.pressed.connect(func(): volume.text = "声音：" + get_parent().audio.cycle_volume())
 preferences.add_child(volume)
 var detail := _btn("画质：精细", 204)
 detail.pressed.connect(func():
  var full := get_viewport().scaling_3d_scale < .99
  get_viewport().scaling_3d_scale = 1.0 if full else .83
  detail.text = "画质：精细" if full else "画质：均衡"
 )
 preferences.add_child(detail)
''');f.write_text(s,'utf8')
for n,items in {'Race':[('level.audio.play(\'pickup\',-8)',"level.audio.play_at('gate',sample(gate.d),-1.)"),("level.audio.play('land')","level.audio.play_at('splash',player.position,0.)")],'Send':[("level.audio.play('pickup',-2,.82)","level.audio.play_at('deliver',HOME+Vector3.UP,-1.)")],'Night':[("level.audio.play('land',-12)","level.audio.play_at('splash',b.dest,-8.)")],'Launch':[("level.audio.play('pickup')","level.audio.play_at('ring',center,-1.)")]}.items():
 f=p/'modes'/f'{n}.gd';s=f.read_text('utf8');
 for a,b in items:assert s.count(a)==1,a;s=s.replace(a,b)
 f.write_text(s,'utf8')
