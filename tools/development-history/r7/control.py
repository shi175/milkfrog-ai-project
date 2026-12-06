from pathlib import Path
w=Path('work/r7');g=w/'game';b=w/'base';
def read(n):return (b/n).read_text(encoding='utf-8-sig')
def put(n,s):(g/n).write_text(s,encoding='utf-8')
f='scripts/Player.gd';s=read(f).replace('walk_speed := 1.8','walk_speed := 2.0').replace('sprint_speed := 3.4','sprint_speed := 4.2').replace('func _clip(','''@export var launch_gravity:=12.0
var carry_count=0
var stamina=100.
var on_leaf=false
var tired=false
var crouch=false
var special=false
var sprinting=false
var locked_time=0.
var shove=Vector3.ZERO
var pose_tween:Tween
func knock(dir):locked_time=.4;shove=dir*3.;velocity.y=.9;on_leaf=false
func squash(up,amount):
 if not model:return
 if pose_tween:pose_tween.kill()
 model.scale=Vector3(.94,1.12,.94) if up else Vector3.ONE.lerp(Vector3(1.10,.88,1.10),amount);pose_tween=create_tween();pose_tween.tween_property(model,'scale',Vector3.ONE,.12 if up else .16).set_trans(Tween.TRANS_SINE)
func _clip(''').replace('if not active:\n\t\tvelocity','if special:return\n\tif not active:\n\t\tvelocity',1).replace('# ---- 输入 ----','''if locked_time>0.:
		locked_time-=delta;velocity.x=shove.x;velocity.z=shove.z;velocity.y-=gravity*delta;move_and_slide();return
	# ---- 输入 ----''');i=s.index('\tvar speed := walk_speed');j=s.index('\tvelocity.x = dir.x',i);s=s[:i]+'''\tif tired and stamina>=40.:tired=false
	sprinting=Input.is_key_pressed(KEY_SHIFT) and not tired and not crouch and carry_count==0 and dir.length_squared()>.01
	stamina=clampf(stamina+delta*(-30. if sprinting else 40. if on_leaf else 25.),0.,100.)
	if sprinting and stamina<20.:tired=true;sprinting=false;get_parent().audio.play('breath',-8);get_parent().ui.toast('慢走喘口气，再冲刺');squash(false,.8)
	var speed:float=1.1 if crouch else walk_speed*.92 if carry_count>0 else sprint_speed if sprinting else walk_speed
	if not pose_tween or not pose_tween.is_running():model.scale=model.scale.lerp(Vector3(1.04,.74,1.04) if crouch else Vector3.ONE,clampf(delta*10.,0.,1.))
'''+s[j:];s=s.replace('_clip(&"run", 2.02)','_clip(&"run", 2.50)').replace('_clip(&"walk", 1.93)','_clip(&"walk", 2.15 * speed / walk_speed)');s=s.replace('animator.play(name_, 0.09, rate)','animator.play(name_, 0.09, rate)\n\telif animator and name_ in [&"walk",&"run"] and absf(animator.get_playing_speed()-rate)>.02:\n\t\tanimator.play(name_,0.,rate)');put(f,s)
f='scripts/FollowCamera.gd';s=read(f).replace('var _shake','var lift=0.\nvar tier=0\nvar _shake').replace('var want := _desired_position(false)','var new_tier=clampi(floori((target.position.y+.1)/1.6),0,3)\n\tif target.is_on_floor() and new_tier!=tier:lift=1.2;tier=new_tier\n\tlift=move_toward(lift,0.,delta*2.4)\n\tvar want := _desired_position(false)').replace('Vector3.UP * pivot_height','Vector3.UP * (pivot_height+lift)').replace('base_fov + 6.0 * _sprint','base_fov + 8.0 * _sprint - (4. if target.get("carry_count")==3 else 0.)').replace('var d := distance','var d := distance - (.6 if target.get("carry_count")==3 else 0.)').replace('back * distance)','back * d)').replace('- 0.25, min_distance, distance','- 0.4, .18, d');put(f,s)
f='scripts/UI.gd';s=read(f);s=s.replace('const CYAN := Color(0.55, 0.95, 1.0)','const CYAN := Color("e88fa0")');i=s.index('func _build_menu()');j=s.index('func _build_pause()',i);s=s[:i]+'''var cards={}
var basket:Label
var notice:Label
var note_t:Tween
var stamina_bar:ProgressBar
var right_box:Control
var aux:Label
var time_box:Control
var carry_box:Control
var mot:Tween
const IDS=['send','race','night','launch']
const TITLES=['荷塘送花','顺流竞速','萤火夜潜','莲蓬弹射']
const TAGS=['取花　·　归亭','掌舵　·　跃障','潜行　·　引鹭','蓄力　·　穿环']
const TINT=['eaa6ad','b3d2c0','b3bbde','e4c081']
func style(hex,alpha=.84,r=10):
 var st=StyleBoxFlat.new();st.bg_color=Color(hex,alpha);st.set_corner_radius_all(r);st.set_content_margin_all(15);return st
func region(host,ax,ay,x,y,w,h):
 var p=PanelContainer.new();host.add_child(p);p.set_anchor(SIDE_LEFT,ax);p.set_anchor(SIDE_RIGHT,ax);p.set_anchor(SIDE_TOP,ay);p.set_anchor(SIDE_BOTTOM,ay);p.offset_left=x;p.offset_right=x+w;p.offset_top=y;p.offset_bottom=y+h;p.add_theme_stylebox_override('panel',style('1b2a26',.68,8));p.mouse_filter=Control.MOUSE_FILTER_IGNORE;return p
func _build_menu():
 menu_root=Control.new();add_child(menu_root);menu_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);menu_root.add_child(_dim(.24))
 var center=CenterContainer.new();menu_root.add_child(center);center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);var col=VBoxContainer.new();center.add_child(col);col.add_theme_constant_override('separation',14)
 var a=_label('荷　塘　游　记　　 /　　 P O N D   A R C A D E',18,Color('ecd5b0'));col.add_child(a);var h=_label('奶蛙收集大作战',48,Color('f7f3e8'));col.add_child(h);col.add_child(_label('选择一篇游记　　依次完成一局，即可开启下一篇。',20,Color('e0e9dd')));var row=HBoxContainer.new();col.add_child(row);row.add_theme_constant_override('separation',16)
 for i in 4:
  var btn=Button.new();row.add_child(btn);btn.custom_minimum_size=Vector2(235,185);btn.alignment=HORIZONTAL_ALIGNMENT_LEFT;btn.add_theme_font_override('font',font);btn.add_theme_font_size_override('font_size',22);btn.add_theme_stylebox_override('normal',style('1d3832',.92));btn.add_theme_stylebox_override('hover',style('46594c',.97));btn.add_theme_stylebox_override('disabled',style('263632',.83));btn.add_theme_color_override('font_color',Color(TINT[i]));btn.add_theme_color_override('font_disabled_color',Color('b5bbb0'));btn.pressed.connect(get_parent().select_mode.bind(IDS[i]));cards[IDS[i]]=btn
 menu_best=_label('WASD 移动　 /　 鼠标环视　 /　 Esc 暂停',18,Color('f1e8d7'));col.add_child(menu_best)
func stat_panel(host,ax,ay,x,y,w,caption):
 var r=region(host,ax,ay,x,y,w,79);var c=VBoxContainer.new();r.add_child(c);c.add_theme_constant_override('separation',0);c.add_child(_label(caption,16,Color('d6d5bd')));var num=_label('',26,Color('f7f3e8'));c.add_child(num);return [r,num]
func _build_hud():
 hud_root=Control.new();add_child(hud_root);hud_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);hud_root.mouse_filter=Control.MOUSE_FILTER_IGNORE
 var a=stat_panel(hud_root,.05,.05,0,0,244,'随 身　/　IN HAND');carry_box=a[0];basket=a[1];a=stat_panel(hud_root,.5,.05,-88,0,176,'时 间　/　TIME');time_box=a[0];time_label=a[1];a=stat_panel(hud_root,.95,.05,-200,0,200,'进 度　/　PROGRESS');right_box=a[0];score_label=a[1]
 var mono=SystemFont.new();mono.font_names=PackedStringArray(['Consolas','Microsoft YaHei UI']);for l in [time_label,score_label]:l.add_theme_font_override('font',mono)
 notice=_label('',25,Color('fff0cd'));hud_root.add_child(notice);notice.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP);notice.offset_left=-440;notice.offset_right=440;notice.offset_top=165;notice.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER;notice.add_theme_constant_override('outline_size',6);notice.add_theme_color_override('font_outline_color',Color('263c35'))
 aux=_label('',20,Color('ffe0ac'));hud_root.add_child(aux);aux.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM);aux.offset_top=-108;aux.offset_left=-380;aux.offset_right=380;aux.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER;aux.add_theme_constant_override('outline_size',4)
 stamina_bar=ProgressBar.new();hud_root.add_child(stamina_bar);stamina_bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM);stamina_bar.offset_left=-155;stamina_bar.offset_right=155;stamina_bar.offset_top=-65;stamina_bar.offset_bottom=-54;stamina_bar.show_percentage=false;var bg=style('24392e',.75,5);bg.set_content_margin_all(0);stamina_bar.add_theme_stylebox_override('background',bg);var fg=style('e8b888',1.,5);fg.set_content_margin_all(0);stamina_bar.add_theme_stylebox_override('fill',fg)
func toast(msg,sec=1.2):
 if note_t:note_t.kill()
 notice.text=msg;notice.modulate.a=1.;note_t=create_tween();note_t.tween_interval(sec);note_t.tween_property(notice,'modulate:a',0.,.20)
func draw_mode(mode,time_left,stamina):
 var texts=mode.readout();var send=mode.cfg.id=='send';basket.text=('✿ '.repeat(mode.carried.size())+'◇ '.repeat(3-mode.carried.size())) if send else texts[0];basket.modulate=Color('efb0b9') if send else Color.WHITE;score_label.text=texts[1];aux.text=texts[2];time_label.text='—' if mode.cfg.time_limit==0 else '%05.1f'%time_left;time_label.modulate=Color('f2b544') if time_left<20 and mode.cfg.time_limit>0 else Color.WHITE;time_label.scale=Vector2.ONE*(1.+.08*maxf(0.,cos(time_left*TAU)) if time_left<20 and mode.cfg.time_limit>0 else 1.);basket.scale=Vector2.ONE*(1.+.025*sin(mode.active_age*5.) if send and mode.carried.size()==3 else 1.);stamina_bar.visible=stamina<99.99 or mode.cfg.id=='launch';stamina_bar.value=mode.charging/1.5*100 if mode.cfg.id=='launch' else stamina
func bounce():
 if mot:mot.kill()
 score_label.scale=Vector2.ONE*1.25;score_label.position.y-=6;mot=create_tween();mot.tween_property(score_label,'scale',Vector2.ONE,.22);mot.parallel().tween_property(score_label,'position:y',score_label.position.y+6,.22)
func fly(at):
 var icon=_label('✿',32,Color('f6b5ba'));hud_root.add_child(icon);icon.position=at;var to=score_label.global_position;var ctrl=(to+at)*.5+Vector2.UP*135.;var tw=create_tween();tw.tween_method(func(t):icon.position=at.lerp(ctrl,t).lerp(ctrl.lerp(to,t),t),0.,1.,.55);tw.tween_callback(icon.queue_free);tw.tween_callback(bounce)
''' +s[j:];s=s.replace('menu_best.text = best_text','''var host=get_parent()
	for i in 4:
		var id=IDS[i];var enabled=host.unlocked(id);cards[id].disabled=not enabled;var best=host.records.get_value('modes/'+id,'best_time',-1.);var record=('最佳 %.1f 秒'%best) if best>=0 else '尚无纪录';cards[id].text='%02d    /    %s\\n\\n%s\\n%s'%[i+1,TITLES[i],TAGS[i],record if enabled else '完成「'+TITLES[i-1]+'」解锁']''').replace('回主菜单','模式选择');s=s[:s.index('func update_hud(')];put(f,s)
f='export_presets.cfg';s=read(f).replace('include_filter=""','include_filter="data/*.json"',1).replace('exclude_filter=""','exclude_filter="shots/*,build/*,tools/*,preview.png"',1).replace('build/奶蛙收集大作战.exe','build/nafrog.exe');put(f,s)

