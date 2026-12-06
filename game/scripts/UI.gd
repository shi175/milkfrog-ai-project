extends CanvasLayer
## 全部 UI 都用代码搭：主菜单 / HUD / 暂停 / 结算 / 拾取闪光

signal start_pressed
signal resume_pressed
signal restart_pressed
signal menu_pressed

const CYAN := Color("e88fa0")
const DIM := Color(0.62, 0.72, 0.85)

var font: SystemFont

var menu_root: Control
var hud_root: Control
var pause_root: Control
var result_root: Control
var flash: ColorRect

var score_label: Label
var time_label: Label
var time_fill: ColorRect
var time_track: ColorRect
var collect_fill: ColorRect
var collect_track: ColorRect
var hint_label: Label
var result_title: Label
var result_body: Label
var result_best: Label

const BAR_W := 380.0

func _ready() -> void:
 layer = 5
 font = SystemFont.new()
 font.font_names = PackedStringArray([
  "Microsoft YaHei UI", "Microsoft YaHei", "SimHei", "Segoe UI", "Arial"
 ])
 _build_menu()
 _build_hud()
 _build_pause()
 _build_result()
 _build_flash()

# ------------------------------------------------------------------ 构件

func _label(text: String, size: int, color: Color = Color.WHITE) -> Label:
 var l := Label.new()
 l.text = text
 l.add_theme_font_override("font", font)
 l.add_theme_font_size_override("font_size", size)
 l.add_theme_color_override("font_color", color)
 return l

func _btn(text: String, width: float = 240.0) -> Button:
 var b := Button.new()
 b.text = text
 b.custom_minimum_size = Vector2(width, 52)
 b.add_theme_font_override("font", font)
 b.add_theme_font_size_override("font_size", 20)
 b.add_theme_color_override("font_color", Color(0.85, 0.97, 1.0))
 b.add_theme_color_override("font_hover_color", Color(1, 1, 1))

 var normal := StyleBoxFlat.new()
 normal.bg_color = Color("2b413b")
 normal.border_color = Color("bea789")
 normal.set_border_width_all(2)
 normal.set_corner_radius_all(10)
 normal.content_margin_left = 18
 normal.content_margin_right = 18
 normal.content_margin_top = 10
 normal.content_margin_bottom = 10

 var hover := normal.duplicate() as StyleBoxFlat
 hover.bg_color = Color("485c4d")
 hover.border_color = Color("edb6ab")

 var pressed := normal.duplicate() as StyleBoxFlat
 pressed.bg_color = Color(0.16, 0.42, 0.52, 0.95)

 b.add_theme_stylebox_override("normal", normal)
 b.add_theme_stylebox_override("hover", hover)
 b.add_theme_stylebox_override("pressed", pressed)
 b.add_theme_stylebox_override("focus", hover)
 return b

func _dim(alpha: float) -> ColorRect:
 var r := ColorRect.new()
 r.color = Color(0.01, 0.03, 0.06, alpha)
 r.set_anchors_preset(Control.PRESET_FULL_RECT)
 r.mouse_filter = Control.MOUSE_FILTER_IGNORE
 return r

func _center_box() -> VBoxContainer:
 var box := VBoxContainer.new()
 box.set_anchors_preset(Control.PRESET_FULL_RECT)
 box.alignment = BoxContainer.ALIGNMENT_CENTER
 box.add_theme_constant_override("separation", 14)
 box.mouse_filter = Control.MOUSE_FILTER_PASS
 return box

# ------------------------------------------------------------------ 菜单

var cards={}
var basket:Label
var notice:Label
var note_t:Tween
var stamina_bar:ProgressBar
var right_box:Control
var aux:Label
var time_box:Control
var carry_box:Control
var mot:Tween
func style(hex,alpha=.84,r=10):
 var st=StyleBoxFlat.new();st.bg_color=Color(hex,alpha);st.set_corner_radius_all(r);st.set_content_margin_all(15);return st
func region(host,ax,ay,x,y,w,h):
 var p=PanelContainer.new();host.add_child(p);p.set_anchor(SIDE_LEFT,ax);p.set_anchor(SIDE_RIGHT,ax);p.set_anchor(SIDE_TOP,ay);p.set_anchor(SIDE_BOTTOM,ay);p.offset_left=x;p.offset_right=x+w;p.offset_top=y;p.offset_bottom=y+h;p.add_theme_stylebox_override('panel',style('1b2a26',.68,8));p.mouse_filter=Control.MOUSE_FILTER_IGNORE;return p
func _build_menu() -> void:
 var folio := preload("res://scripts/FolioMenu.gd").new()
 menu_root = folio
 add_child(folio)
 folio.chapter_pressed.connect(get_parent().select_mode)
 cards = folio.cards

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
 var texts=mode.readout();var send=mode.cfg.id=='send';basket.text=('✿ '.repeat(mode.carried.size())+'❀ '.repeat(3-mode.carried.size())) if send else texts[0];basket.modulate=Color('efb0b9') if send else Color.WHITE;score_label.text=texts[1];aux.text=texts[2];time_label.text='—' if mode.cfg.time_limit==0 else '%05.1f'%time_left;time_label.modulate=Color('f2b544') if time_left<20 and mode.cfg.time_limit>0 else Color.WHITE;time_label.scale=Vector2.ONE*(1.+.08*maxf(0.,cos(time_left*TAU)) if time_left<20 and mode.cfg.time_limit>0 else 1.);basket.scale=Vector2.ONE*(1.+.025*sin(mode.active_age*5.) if send and mode.carried.size()==3 else 1.);stamina_bar.visible=stamina<99.99 or mode.cfg.id=='launch';stamina_bar.value=mode.charging/1.5*100 if mode.cfg.id=='launch' else stamina
func bounce():
 if mot:mot.kill()
 score_label.scale=Vector2.ONE*1.25;score_label.position.y-=6;mot=create_tween();mot.tween_property(score_label,'scale',Vector2.ONE,.22);mot.parallel().tween_property(score_label,'position:y',score_label.position.y+6,.22)
func fly(at):
 var icon=_label('✿',32,Color('f6b5ba'));hud_root.add_child(icon);icon.position=at;var to=score_label.global_position;var ctrl=(to+at)*.5+Vector2.UP*135.;var tw=create_tween();tw.tween_method(func(t):icon.position=at.lerp(ctrl,t).lerp(ctrl.lerp(to,t),t),0.,1.,.55);tw.tween_callback(icon.queue_free);tw.tween_callback(bounce)
func _build_pause() -> void:
 pause_root = Control.new()
 pause_root.set_anchors_preset(Control.PRESET_FULL_RECT)
 add_child(pause_root)

 pause_root.add_child(_dim(0.62))

 var box := _center_box()
 pause_root.add_child(box)

 var t := _label("已 暂 停", 54, CYAN)
 t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
 box.add_child(t)

 var row := HBoxContainer.new()
 row.alignment = BoxContainer.ALIGNMENT_CENTER
 row.add_theme_constant_override("separation", 16)
 box.add_child(row)

 var r1 := _btn("继续 (Esc)", 200)
 r1.pressed.connect(func(): resume_pressed.emit())
 row.add_child(r1)

 var r2 := _btn("重来 (R)", 200)
 r2.pressed.connect(func(): restart_pressed.emit())
 row.add_child(r2)

 var r3 := _btn("模式选择", 200)
 r3.pressed.connect(func(): menu_pressed.emit())
 row.add_child(r3)

# ------------------------------------------------------------------ 结算

func _build_result() -> void:
 result_root = Control.new()
 result_root.set_anchors_preset(Control.PRESET_FULL_RECT)
 add_child(result_root)

 result_root.add_child(_dim(0.66))

 var box := _center_box()
 result_root.add_child(box)

 result_title = _label("全部收集完成！", 58, CYAN)
 result_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
 box.add_child(result_title)

 result_body = _label("", 26, Color(0.85, 0.93, 1.0))
 result_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
 box.add_child(result_body)

 result_best = _label("", 20, Color(0.55, 0.85, 0.75))
 result_best.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
 box.add_child(result_best)

 var gap := Control.new()
 gap.custom_minimum_size = Vector2(0, 10)
 box.add_child(gap)

 var row := HBoxContainer.new()
 row.alignment = BoxContainer.ALIGNMENT_CENTER
 row.add_theme_constant_override("separation", 16)
 box.add_child(row)

 var b1 := _btn("再来一次 (R)", 220)
 b1.pressed.connect(func(): restart_pressed.emit())
 row.add_child(b1)

 var b2 := _btn("模式选择", 220)
 b2.pressed.connect(func(): menu_pressed.emit())
 row.add_child(b2)

# ------------------------------------------------------------------ 闪光

func _build_flash() -> void:
 flash = ColorRect.new()
 flash.color = Color(0.75, 0.98, 1.0, 0.0)
 flash.set_anchors_preset(Control.PRESET_FULL_RECT)
 flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
 add_child(flash)

func flash_pickup() -> void:
 flash.color = Color(0.70, 0.96, 1.0, 0.16)
 var tw := create_tween()
 tw.tween_property(flash, "color:a", 0.0, 0.22)

# ------------------------------------------------------------------ 对外

func show_menu(_best_text: String) -> void:
 _set_only(menu_root)
 menu_root.refresh(get_parent())

func show_hud() -> void:
 _set_only(hud_root)

func show_pause() -> void:
 _set_only(hud_root, pause_root)

func show_result(title: String, body: String, best_text: String, win: bool) -> void:
 _set_only(result_root)
 result_title.text = title
 result_title.add_theme_color_override("font_color", CYAN if win else Color(1.0, 0.55, 0.45))
 result_body.text = body
 result_best.text = best_text

func _set_only(a: Control, b: Control = null) -> void:
 for c in [menu_root, hud_root, pause_root, result_root]:
  c.visible = (c == a or (b != null and c == b))

