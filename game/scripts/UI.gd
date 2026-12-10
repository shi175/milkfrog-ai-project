extends CanvasLayer
## 精细国风翡翠烫金 UI：主菜单 / HUD / 暂停弹窗 / 结算印章卡片 / 拾取特效

signal start_pressed
signal resume_pressed
signal restart_pressed
signal menu_pressed

const GOLD := Color("f0ca7d")
const JADE := Color("88dab8")
const INK := Color("fbf6ea")
const ROSE := Color("f49ea8")

var font: SystemFont
var serif: FontVariation
var mono: SystemFont

var menu_root: Control
var hud_root: Control
var pause_root: Control
var result_root: Control
var flash: ColorRect

var cards := {}
var basket: Label
var score_label: Label
var time_label: Label
var time_bar: ProgressBar
var prog_bar: ProgressBar
var notice: Label
var note_t: Tween
var stamina_bar: ProgressBar
var right_box: Control
var aux: Label
var keybind_strip: Label
var time_box: Control
var carry_box: Control
var mot: Tween

var result_seal: Label
var result_title: Label
var result_body: Label
var result_best: Label
var pause_subtitle: Label
var show_hints := true

func _ready() -> void:
	layer = 5
	font = SystemFont.new()
	font.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "SimHei", "Segoe UI"])
	var sf := SystemFont.new()
	sf.font_names = PackedStringArray(["STZhongsong", "华文中宋", "SimSun", "Microsoft YaHei"])
	serif = FontVariation.new()
	serif.base_font = sf
	serif.variation_embolden = 0.65
	mono = SystemFont.new()
	mono.font_names = PackedStringArray(["Consolas", "Cascadia Mono", "Microsoft YaHei UI"])
	_build_menu()
	_build_hud()
	_build_pause()
	_build_result()
	_build_flash()

func _unhandled_input(event: InputEvent) -> void:
	if hud_root.visible and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_H:
		show_hints = not show_hints
		if keybind_strip:
			keybind_strip.visible = show_hints

# ------------------------------------------------------------------ 样式构件

func _label(text: String, size: int, color: Color = INK, use_serif := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", serif if use_serif else font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_shadow_color", Color(0.02, 0.05, 0.04, 0.65))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	return l

func style(hex: String, alpha := 0.80, r := 10, border_hex := "d8b672", border_alpha := 0.45) -> StyleBoxFlat:
	var st := StyleBoxFlat.new()
	st.bg_color = Color(hex, alpha)
	st.border_color = Color(border_hex, border_alpha)
	st.set_border_width_all(1)
	st.border_width_top = 2
	st.set_corner_radius_all(r)
	st.content_margin_left = 16
	st.content_margin_right = 16
	st.content_margin_top = 10
	st.content_margin_bottom = 10
	st.shadow_color = Color(0.01, 0.03, 0.03, 0.35)
	st.shadow_size = 8
	return st

func _btn(text: String, width: float = 210.0, accent := false) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(width, 50)
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", font)
	b.add_theme_font_size_override("font_size", 18)
	b.add_theme_color_override("font_color", Color("1c2822") if accent else INK)
	b.add_theme_color_override("font_hover_color", Color("141e19") if accent else Color.WHITE)

	var normal := StyleBoxFlat.new()
	normal.bg_color = Color("e2be74") if accent else Color("1d322c", 0.92)
	normal.border_color = Color("f6dda2") if accent else Color("c9a96e", 0.80)
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(8)
	normal.content_margin_left = 18
	normal.content_margin_right = 18
	normal.content_margin_top = 8
	normal.content_margin_bottom = 8

	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color("f2d088") if accent else Color("2c4a40", 0.96)
	hover.border_color = Color("fff0c4")

	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color("c9a45c") if accent else Color("172b26", 0.98)

	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", pressed)
	b.add_theme_stylebox_override("focus", hover)
	return b

func _dim(alpha: float) -> ColorRect:
	var r := ColorRect.new()
	r.color = Color(0.02, 0.05, 0.05, alpha)
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r

func _modal_card(w: float, h: float) -> PanelContainer:
	var p := PanelContainer.new()
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.offset_left = -w * 0.5
	p.offset_right = w * 0.5
	p.offset_top = -h * 0.5
	p.offset_bottom = h * 0.5
	var st := style("12221e", 0.92, 14, "e2be74", 0.80)
	st.set_border_width_all(2)
	st.content_margin_left = 36
	st.content_margin_right = 36
	st.content_margin_top = 30
	st.content_margin_bottom = 30
	p.add_theme_stylebox_override("panel", st)
	return p

func region(host: Control, ax: float, ay: float, x: float, y: float, w: float, h: float) -> PanelContainer:
	var p := PanelContainer.new()
	host.add_child(p)
	p.set_anchor(SIDE_LEFT, ax); p.set_anchor(SIDE_RIGHT, ax)
	p.set_anchor(SIDE_TOP, ay); p.set_anchor(SIDE_BOTTOM, ay)
	p.offset_left = x; p.offset_right = x + w
	p.offset_top = y; p.offset_bottom = y + h
	p.add_theme_stylebox_override("panel", style("13231f", 0.76, 10))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p

func _mini_bar(fill_hex: String) -> ProgressBar:
	var pb := ProgressBar.new()
	pb.custom_minimum_size = Vector2(0, 6)
	pb.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("0c1815", 0.85)
	bg.set_corner_radius_all(3)
	var fg := StyleBoxFlat.new()
	fg.bg_color = Color(fill_hex)
	fg.set_corner_radius_all(3)
	pb.add_theme_stylebox_override("background", bg)
	pb.add_theme_stylebox_override("fill", fg)
	return pb

# ------------------------------------------------------------------ 菜单

func _build_menu() -> void:
	var folio := preload("res://scripts/FolioMenu.gd").new()
	menu_root = folio
	add_child(folio)
	folio.chapter_pressed.connect(get_parent().select_mode)
	cards = folio.cards

# ------------------------------------------------------------------ HUD

func stat_panel(host: Control, ax: float, ay: float, x: float, y: float, w: float, caption: String, with_bar := false, bar_hex := "e6c278"):
	var r := region(host, ax, ay, x, y, w, 92 if with_bar else 82)
	var c := VBoxContainer.new()
	r.add_child(c)
	c.add_theme_constant_override("separation", 3)
	c.add_child(_label(caption, 13, Color("d4c49a")))
	var num := _label("", 25, INK)
	c.add_child(num)
	var bar: ProgressBar = null
	if with_bar:
		bar = _mini_bar(bar_hex)
		c.add_child(bar)
	return [r, num, bar]

func _build_hud() -> void:
	hud_root = Control.new()
	add_child(hud_root)
	hud_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var a: Array = stat_panel(hud_root, 0.03, 0.035, 0, 0, 268, "状 态  /  IN HAND", false)
	carry_box = a[0]; basket = a[1]

	a = stat_panel(hud_root, 0.5, 0.035, -96, 0, 192, "时 间  /  TIME", true, "e8c174")
	time_box = a[0]; time_label = a[1]; time_bar = a[2]

	a = stat_panel(hud_root, 0.97, 0.035, -228, 0, 228, "进 度  /  PROGRESS", true, "7ed8b4")
	right_box = a[0]; score_label = a[1]; prog_bar = a[2]

	for l in [time_label, score_label]:
		l.add_theme_font_override("font", mono)

	# Toast banner
	notice = _label("", 24, Color("fff3d4"), true)
	hud_root.add_child(notice)
	notice.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	notice.offset_left = -460; notice.offset_right = 460; notice.offset_top = 148
	notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	notice.add_theme_constant_override("outline_size", 6)
	notice.add_theme_color_override("font_outline_color", Color("1a2e28"))

	# Contextual tip above stamina bar
	aux = _label("", 18, Color("ffe5b4"))
	hud_root.add_child(aux)
	aux.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	aux.offset_top = -108; aux.offset_left = -420; aux.offset_right = 420
	aux.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	aux.add_theme_constant_override("outline_size", 5)
	aux.add_theme_color_override("font_outline_color", Color("162622"))

	# Stamina / Launch charge gauge
	stamina_bar = ProgressBar.new()
	hud_root.add_child(stamina_bar)
	stamina_bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	stamina_bar.offset_left = -165; stamina_bar.offset_right = 165
	stamina_bar.offset_top = -68; stamina_bar.offset_bottom = -55
	stamina_bar.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("162621", 0.82)
	bg.border_color = Color("d8b672", 0.55)
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(6)
	stamina_bar.add_theme_stylebox_override("background", bg)
	var fg := StyleBoxFlat.new()
	fg.bg_color = Color("f0c474")
	fg.set_corner_radius_all(5)
	stamina_bar.add_theme_stylebox_override("fill", fg)

	# Subtle bottom keybind bar
	keybind_strip = _label("WASD 移动  ·  Space 跳跃  ·  Shift 冲刺  ·  E / 2 / 3 表情  ·  H 显隐提示  ·  Esc 暂停", 13, Color("d4d8cc", 0.86))
	hud_root.add_child(keybind_strip)
	keybind_strip.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	keybind_strip.offset_left = -460; keybind_strip.offset_right = 460
	keybind_strip.offset_top = -34; keybind_strip.offset_bottom = -10
	keybind_strip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	keybind_strip.add_theme_constant_override("outline_size", 3)
	keybind_strip.add_theme_color_override("font_outline_color", Color("111d1a"))

func toast(msg: String, sec := 1.4) -> void:
	if note_t:
		note_t.kill()
	notice.text = msg
	notice.modulate.a = 1.0
	notice.scale = Vector2.ONE * 1.06
	note_t = create_tween()
	note_t.tween_property(notice, "scale", Vector2.ONE, 0.14).set_trans(Tween.TRANS_SINE)
	note_t.tween_interval(sec)
	note_t.tween_property(notice, "modulate:a", 0.0, 0.25)

func _progress_ratio(mode) -> float:
	var id: String = mode.cfg.id
	match id:
		"send": return clampf(float(get_parent().score) / 12.0, 0.0, 1.0)
		"race": return clampf(mode.along / maxf(mode.total, 1.0), 0.0, 1.0)
		"night": return clampf(float(get_parent().score) / 8.0, 0.0, 1.0)
		"launch": return clampf(float(mode.index) / 10.0, 0.0, 1.0)
		"hop": return clampf(get_parent().player.position.y / maxf(mode.summit_pos.y, 1.0), 0.0, 1.0)
		"catch": return clampf(float(get_parent().score) / 300.0, 0.0, 1.0)
	return 0.0

func draw_mode(mode, time_left: float, stamina: float) -> void:
	var texts: Array = mode.readout()
	var send: bool = mode.cfg.id == "send"
	basket.text = ("✿ ".repeat(mode.carried.size()) + "❀ ".repeat(3 - mode.carried.size())) if send else texts[0]
	basket.modulate = Color("f4b0ba") if send else Color.WHITE
	score_label.text = texts[1]
	aux.text = texts[2]

	var tl: float = float(mode.cfg.time_limit)
	time_label.text = "∞" if tl <= 0.0 else "%05.1f" % time_left
	var urgent := tl > 0.0 and time_left < 20.0
	time_label.modulate = Color("ff9e5c") if urgent else Color.WHITE
	time_label.scale = Vector2.ONE * (1.0 + 0.07 * maxf(0.0, cos(time_left * TAU)) if urgent else 1.0)
	if time_bar:
		time_bar.value = 100.0 if tl <= 0.0 else clampf(time_left / tl * 100.0, 0.0, 100.0)
	if prog_bar:
		prog_bar.value = _progress_ratio(mode) * 100.0

	basket.scale = Vector2.ONE * (1.0 + 0.025 * sin(mode.active_age * 5.0) if send and mode.carried.size() == 3 else 1.0)
	stamina_bar.visible = stamina < 99.99 or mode.cfg.id == "launch"
	stamina_bar.value = mode.charging / 1.5 * 100.0 if mode.cfg.id == "launch" else stamina

func bounce() -> void:
	if mot:
		mot.kill()
	score_label.scale = Vector2.ONE * 1.24
	mot = create_tween()
	mot.tween_property(score_label, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK)

func fly(at: Vector2) -> void:
	var icon := _label("✿", 32, Color("f8be9c"))
	hud_root.add_child(icon)
	icon.position = at
	var to := score_label.global_position
	var ctrl := (to + at) * 0.5 + Vector2.UP * 135.0
	var tw := create_tween()
	tw.tween_method(func(t): icon.position = at.lerp(ctrl, t).lerp(ctrl.lerp(to, t), t), 0.0, 1.0, 0.52)
	tw.tween_callback(icon.queue_free)
	tw.tween_callback(bounce)

# ------------------------------------------------------------------ 暂停

func _build_pause() -> void:
	pause_root = Control.new()
	pause_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(pause_root)
	pause_root.add_child(_dim(0.62))

	var card := _modal_card(660, 310)
	pause_root.add_child(card)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 18)
	card.add_child(box)

	var t := _label("暂  停  游  记", 42, GOLD, true)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(t)

	pause_subtitle = _label("WASD 移动 · Space 跳跃 · Shift 冲刺 · Q/右键 蛙跃(捕星) · E/2/3 表情", 15, Color("c8d8cf"))
	pause_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(pause_subtitle)

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	box.add_child(row)

	var r1 := _btn("继续游玩 (Esc)", 186, true)
	r1.pressed.connect(func(): resume_pressed.emit())
	row.add_child(r1)

	var r2 := _btn("重新开始 (R)", 170)
	r2.pressed.connect(func(): restart_pressed.emit())
	row.add_child(r2)

	var r3 := _btn("返回游记", 160)
	r3.pressed.connect(func(): menu_pressed.emit())
	row.add_child(r3)

# ------------------------------------------------------------------ 结算

func _build_result() -> void:
	result_root = Control.new()
	result_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(result_root)
	result_root.add_child(_dim(0.68))

	var card := _modal_card(720, 410)
	result_root.add_child(card)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 14)
	card.add_child(box)

	result_seal = _label("S", 64, GOLD, true)
	result_seal.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(result_seal)

	result_title = _label("挑 战 完 成", 44, INK, true)
	result_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(result_title)

	result_body = _label("", 22, Color("e6efe9"))
	result_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(result_body)

	result_best = _label("", 18, JADE)
	result_best.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(result_best)

	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 8)
	box.add_child(gap)

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	box.add_child(row)

	var b_next := _btn("下一篇游记", 190, true)
	b_next.pressed.connect(func():
		var host := get_parent()
		if host.has_method("get_next_mode_id"):
			host.select_mode(host.get_next_mode_id())
	)
	row.add_child(b_next)

	var b1 := _btn("再来一局 (R)", 180)
	b1.pressed.connect(func(): restart_pressed.emit())
	row.add_child(b1)

	var b2 := _btn("返回游记", 160)
	b2.pressed.connect(func(): menu_pressed.emit())
	row.add_child(b2)

# ------------------------------------------------------------------ 闪光

func _build_flash() -> void:
	flash = ColorRect.new()
	flash.color = Color(0.95, 0.90, 0.72, 0.0)
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(flash)

func flash_pickup() -> void:
	flash.color = Color(0.98, 0.88, 0.65, 0.14)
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
	var host := get_parent()
	var grade_txt: String = str(host.mode.grade()) if (win and is_instance_valid(host.mode)) else "—"
	result_seal.text = "「 %s 级 」" % grade_txt if win else "「 惜 败 」"
	result_seal.add_theme_color_override("font_color", GOLD if win else ROSE)
	result_title.text = title
	result_title.add_theme_color_override("font_color", INK if win else Color("f6c2b8"))
	result_body.text = body
	result_best.text = best_text

func _set_only(a: Control, b: Control = null) -> void:
	for c in [menu_root, hud_root, pause_root, result_root]:
		c.visible = (c == a or (b != null and c == b))
