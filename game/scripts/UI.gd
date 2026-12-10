extends CanvasLayer
## 精细国风绢本鎏金 UI V3.0：
## 内嵌 OFL 字体 / 纯中文自适应 HUD / 胶囊提示底板 / 按钮与印章回弹动效 / 水墨溶解转场 / 设置弹窗

signal start_pressed
signal resume_pressed
signal restart_pressed
signal menu_pressed

const FONT_SERIF := preload("res://fonts/title_serif.ttf")
const FONT_SANS := preload("res://fonts/body_sans.otf")
const FONT_MONO := preload("res://fonts/mono_num.ttf")
const INK_SHADER := preload("res://shaders/ink_dissolve.gdshader")

const GOLD := Color("d8b062")
const JADE := Color("88dab8")
const INK := Color("fbf6ea")
const ROSE := Color("f49ea8")
const CRIMSON := Color("963529")

var font: FontFile = FONT_SANS
var serif := FontVariation.new()
var mono: FontFile = FONT_MONO

var menu_root: Control
var hud_root: Control
var pause_root: Control
var result_root: Control
var settings_root: Control
var atlas_root: Control
var studio_root: Control
var flash: ColorRect
var ink_rect: ColorRect
var ink_mat: ShaderMaterial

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
var keybind_pill: PanelContainer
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
var _settings_return_to := "menu"
var _displayed_score := 0
var _score_roll_tw: Tween

# Settings widgets
var _vol_slider: HSlider
var _vol_val: Label
var _sens_slider: HSlider
var _sens_val: Label
var _qual_btns := []
var _ai_toggle: Button
var _atlas_seeds_lbl: Label
var _atlas_cos_btns := {}
var _atlas_stamp_rows := []
var _studio_rec_btn: Button
var _studio_status: Label
var _studio_recording := false
var _studio_rec_frames := 0
var _studio_rec_timer := 0.0

func _ready() -> void:
	layer = 5
	serif.base_font = FONT_SERIF
	serif.variation_embolden = 0.45
	_build_menu()
	_build_hud()
	_build_pause()
	_build_result()
	_build_settings()
	_build_atlas()
	_build_studio()
	_build_flash()
	_build_ink_overlay()

func _unhandled_input(event: InputEvent) -> void:
	if hud_root.visible and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_H:
		show_hints = not show_hints
		if keybind_pill:
			keybind_pill.visible = show_hints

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

func style(hex: String, alpha := 0.85, r := 10, border_hex := "d8b062", border_alpha := 0.55) -> StyleBoxFlat:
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

func _btn(text: String, width: float = 196.0, accent := false) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(width, 48)
	b.pivot_offset = Vector2(width * 0.5, 24.0)
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", font)
	b.add_theme_font_size_override("font_size", 18)
	b.add_theme_color_override("font_color", Color("1c2822") if accent else INK)
	b.add_theme_color_override("font_hover_color", Color("141e19") if accent else Color.WHITE)

	var normal := StyleBoxFlat.new()
	normal.bg_color = Color("e2be74") if accent else Color("182d27", 0.92)
	normal.border_color = Color("f6dda2") if accent else Color("d8b062", 0.78)
	normal.set_border_width_all(1)
	normal.set_corner_radius_all(8)
	normal.content_margin_left = 16
	normal.content_margin_right = 16
	normal.content_margin_top = 8
	normal.content_margin_bottom = 8

	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color("f2d088") if accent else Color("28473e", 0.96)
	hover.border_color = Color("fff0c4")

	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color("c9a45c") if accent else Color("12221e", 0.98)

	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", pressed)
	b.add_theme_stylebox_override("focus", hover)

	# Plan 1 §3.3: Tactile button press squash (0.95 in 0.06s) & back-spring bounce (0.15s)
	b.button_down.connect(func():
		var tw := create_tween()
		tw.tween_property(b, "scale", Vector2(0.95, 0.95), 0.06)
	)
	b.button_up.connect(func():
		var tw := create_tween()
		tw.tween_property(b, "scale", Vector2.ONE, 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	)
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
	var st := style("12221e", 0.92, 14, "d8b062", 0.85)
	st.set_border_width_all(2)
	st.content_margin_left = 34
	st.content_margin_right = 34
	st.content_margin_top = 28
	st.content_margin_bottom = 28
	p.add_theme_stylebox_override("panel", st)
	return p

func region(host: Control, ax: float, ay: float, x: float, y: float, w: float, h: float) -> PanelContainer:
	var p := PanelContainer.new()
	host.add_child(p)
	p.set_anchor(SIDE_LEFT, ax); p.set_anchor(SIDE_RIGHT, ax)
	p.set_anchor(SIDE_TOP, ay); p.set_anchor(SIDE_BOTTOM, ay)
	p.offset_left = x; p.offset_right = x + w
	p.offset_top = y; p.offset_bottom = y + h
	p.add_theme_stylebox_override("panel", style("12221e", 0.84, 10))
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
	folio.settings_requested.connect(func(): open_settings("menu"))
	folio.atlas_requested.connect(open_atlas)
	folio.studio_requested.connect(func(): get_parent().enter_studio_mode())
	cards = folio.cards

# ------------------------------------------------------------------ HUD（纯中文 + 胶囊底板）

func stat_panel(host: Control, ax: float, ay: float, x: float, y: float, w: float, caption: String, with_bar := false, bar_hex := "d8b062"):
	var r := region(host, ax, ay, x, y, w, 88 if with_bar else 78)
	var c := VBoxContainer.new()
	r.add_child(c)
	c.add_theme_constant_override("separation", 3)
	c.add_child(_label(caption, 13, Color("dfd0a8")))
	var num := _label("", 24, INK)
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

	# P2 Unified 3-column HUD: 目标 (Objective) / 计时 (Timer) / 收集 (Collection Progress)
	var a: Array = stat_panel(hud_root, 0.035, 0.04, 0, 0, 248, "目 标", false)
	carry_box = a[0]; basket = a[1]

	a = stat_panel(hud_root, 0.5, 0.04, -92, 0, 184, "计 时", true, "d8b062")
	time_box = a[0]; time_label = a[1]; time_bar = a[2]

	a = stat_panel(hud_root, 0.965, 0.04, -220, 0, 220, "收 集", true, "7ed8b4")
	right_box = a[0]; score_label = a[1]; prog_bar = a[2]

	for l in [time_label, score_label]:
		l.add_theme_font_override("font", mono)

	# Toast banner (Plan 1 §3.3 slide-in Y+12 -> 0)
	notice = _label("", 22, Color("fff3d4"), true)
	hud_root.add_child(notice)
	notice.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	notice.offset_left = -460; notice.offset_right = 460; notice.offset_top = 142
	notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	notice.add_theme_constant_override("outline_size", 5)
	notice.add_theme_color_override("font_outline_color", Color("12221e"))

	# Contextual tip above stamina bar
	aux = _label("", 16, Color("ffe8b8"))
	hud_root.add_child(aux)
	aux.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	aux.offset_top = -110; aux.offset_left = -420; aux.offset_right = 420
	aux.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	aux.add_theme_constant_override("outline_size", 4)
	aux.add_theme_color_override("font_outline_color", Color("12221e"))

	# Stamina / Launch charge gauge
	stamina_bar = ProgressBar.new()
	hud_root.add_child(stamina_bar)
	stamina_bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	stamina_bar.offset_left = -165; stamina_bar.offset_right = 165
	stamina_bar.offset_top = -72; stamina_bar.offset_bottom = -60
	stamina_bar.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("12221e", 0.85)
	bg.border_color = Color("d8b062", 0.65)
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(6)
	stamina_bar.add_theme_stylebox_override("background", bg)
	var fg := StyleBoxFlat.new()
	fg.bg_color = Color("f0c474")
	fg.set_corner_radius_all(5)
	stamina_bar.add_theme_stylebox_override("fill", fg)

	# Plan 1 §3.2: Translucent capsule pill backdrop (#000 alpha 0.38, radius 12) for legibility on grass/water!
	keybind_pill = PanelContainer.new()
	hud_root.add_child(keybind_pill)
	keybind_pill.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	keybind_pill.offset_left = -390; keybind_pill.offset_right = 390
	keybind_pill.offset_top = -42; keybind_pill.offset_bottom = -14
	keybind_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pill_st := StyleBoxFlat.new()
	pill_st.bg_color = Color(0.0, 0.0, 0.0, 0.38)
	pill_st.set_corner_radius_all(12)
	pill_st.content_margin_left = 14
	pill_st.content_margin_right = 14
	pill_st.content_margin_top = 3
	pill_st.content_margin_bottom = 3
	keybind_pill.add_theme_stylebox_override("panel", pill_st)

	keybind_strip = _label("WASD 移动 · Space 跳跃 · 2 / 4 狂笑声波 · Esc 暂停", 12, Color("eceee4"))
	keybind_strip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	keybind_pill.add_child(keybind_strip)

func toast(msg: String, sec := 1.4) -> void:
	if note_t:
		note_t.kill()
	notice.text = msg
	notice.modulate.a = 0.0
	notice.offset_top = 154
	note_t = create_tween().set_parallel(true)
	note_t.tween_property(notice, "offset_top", 142.0, 0.18).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	note_t.tween_property(notice, "modulate:a", 1.0, 0.18)
	note_t.chain().tween_interval(sec)
	note_t.chain().tween_property(notice, "modulate:a", 0.0, 0.25)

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
	# P2 Unified readable left objective text (no cryptic tiny icons)
	basket.text = ("花篮 %d / 3 朵" % mode.carried.size()) if send else texts[0]
	basket.modulate = Color("f4b0ba") if (send and mode.carried.size() == 3) else Color.WHITE

	# Rolling numeric display for arcade score mode (Plan 1 §3.3)
	if mode.cfg.id == "catch":
		var target_s: int = int(get_parent().score)
		if target_s != _displayed_score:
			if _score_roll_tw:
				_score_roll_tw.kill()
			var start_s := _displayed_score
			_score_roll_tw = create_tween()
			_score_roll_tw.tween_method(func(v: float):
				_displayed_score = roundi(v)
				score_label.text = "%d 分" % _displayed_score
			, float(start_s), float(target_s), 0.30).set_trans(Tween.TRANS_SINE)
		elif score_label.text == "":
			score_label.text = "%d 分" % target_s
	else:
		_displayed_score = 0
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
	icon.scale = Vector2.ONE * 0.55
	var to := score_label.global_position
	var ctrl := (to + at) * 0.5 + Vector2.UP * 135.0
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_method(func(t): icon.position = at.lerp(ctrl, t).lerp(ctrl.lerp(to, t), t), 0.0, 1.0, 0.50)
	tw.tween_property(icon, "scale", Vector2.ONE * 1.15, 0.20).set_trans(Tween.TRANS_BACK)
	tw.chain().tween_callback(icon.queue_free)
	tw.tween_callback(bounce)

# ------------------------------------------------------------------ 暂停

func _build_pause() -> void:
	pause_root = Control.new()
	pause_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(pause_root)
	pause_root.add_child(_dim(0.62))

	var card := _modal_card(720, 320)
	pause_root.add_child(card)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 18)
	card.add_child(box)

	var t := _label("暂  停  游  记", 38, GOLD, true)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(t)

	pause_subtitle = _label("WASD 移动 · Space 跳跃 · Shift 冲刺 · E/2/3/4 表情(长按2笑倒)", 14, Color("c8d8cf"))
	pause_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(pause_subtitle)

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	box.add_child(row)

	var r1 := _btn("继续游玩 (Esc)", 168, true)
	r1.pressed.connect(func(): resume_pressed.emit())
	row.add_child(r1)

	var r2 := _btn("重新开始 (R)", 152)
	r2.pressed.connect(func(): restart_pressed.emit())
	row.add_child(r2)

	var r_set := _btn("设置", 116)
	r_set.pressed.connect(func(): open_settings("pause"))
	row.add_child(r_set)

	var r3 := _btn("返回游记", 140)
	r3.pressed.connect(func(): menu_pressed.emit())
	row.add_child(r3)

# ------------------------------------------------------------------ 设置弹窗（Plan 1 §3.4）

func _build_settings() -> void:
	settings_root = Control.new()
	settings_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(settings_root)
	settings_root.add_child(_dim(0.68))

	var card := _modal_card(640, 420)
	settings_root.add_child(card)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 16)
	card.add_child(box)

	var title := _label("游  戏  设  置", 34, GOLD, true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)

	# 1. Master Volume
	var r_vol := HBoxContainer.new()
	r_vol.add_theme_constant_override("separation", 14)
	r_vol.add_child(_label("主 音 量", 16, INK))
	_vol_slider = HSlider.new()
	_vol_slider.min_value = 0.0; _vol_slider.max_value = 1.0; _vol_slider.step = 0.05; _vol_slider.value = 1.0
	_vol_slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	r_vol.add_child(_vol_slider)
	_vol_val = _label("100%", 15, GOLD)
	_vol_val.add_theme_font_override("font", mono)
	_vol_val.custom_minimum_size = Vector2(54, 0)
	r_vol.add_child(_vol_val)
	_vol_slider.value_changed.connect(func(v: float):
		_vol_val.text = "%d%%" % roundi(v * 100.0)
		var host := get_parent()
		if host and host.audio and host.audio.has_method("set_master_volume"):
			host.audio.set_master_volume(v)
	)
	box.add_child(r_vol)

	# 2. Mouse Sensitivity
	var r_sens := HBoxContainer.new()
	r_sens.add_theme_constant_override("separation", 14)
	r_sens.add_child(_label("视角灵敏度", 16, INK))
	_sens_slider = HSlider.new()
	_sens_slider.min_value = 0.08; _sens_slider.max_value = 0.32; _sens_slider.step = 0.01; _sens_slider.value = 0.16
	_sens_slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	r_sens.add_child(_sens_slider)
	_sens_val = _label("0.16", 15, GOLD)
	_sens_val.add_theme_font_override("font", mono)
	_sens_val.custom_minimum_size = Vector2(54, 0)
	r_sens.add_child(_sens_val)
	_sens_slider.value_changed.connect(func(v: float):
		_sens_val.text = "%.2f" % v
		var host := get_parent()
		if host and host.camera:
			host.camera.sensitivity = v
	)
	box.add_child(r_sens)

	# 3. Quality Presets (低 / 中 / 高)
	var r_qual := HBoxContainer.new()
	r_qual.add_theme_constant_override("separation", 12)
	r_qual.add_child(_label("画质预设", 16, INK))
	var labels := ["低（流畅）", "中（均衡）", "高（全效）"]
	for qi in 3:
		var qb := _btn(labels[qi], 124, false)
		qb.custom_minimum_size = Vector2(124, 38)
		qb.add_theme_font_size_override("font_size", 14)
		var level_idx := qi
		qb.pressed.connect(func():
			var host := get_parent()
			if host:
				host.quality_preset = level_idx
				if host.has_method("apply_quality_preset"):
					host.apply_quality_preset(level_idx)
				_refresh_settings_ui()
		)
		r_qual.add_child(qb)
		_qual_btns.append(qb)
	box.add_child(r_qual)

	# 4. AI Adaptive Difficulty Assist Toggle
	var r_ai := HBoxContainer.new()
	r_ai.add_theme_constant_override("separation", 14)
	r_ai.add_child(_label("AI 自适应助力与动态提示", 16, INK))
	_ai_toggle = _btn("已开启", 132, true)
	_ai_toggle.custom_minimum_size = Vector2(132, 38)
	_ai_toggle.add_theme_font_size_override("font_size", 15)
	_ai_toggle.pressed.connect(func():
		var host := get_parent()
		if host and host.ml:
			host.ml.adaptive_enabled = not host.ml.adaptive_enabled
			_refresh_settings_ui()
	)
	r_ai.add_child(_ai_toggle)
	box.add_child(r_ai)

	var b_done := _btn("保存并返回", 190, true)
	b_done.pressed.connect(func():
		var host := get_parent()
		if host and host.has_method("save_user_data"):
			host.save_user_data()
		if _settings_return_to == "pause":
			show_pause()
		else:
			show_menu("")
	)
	var foot := HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_child(b_done)
	box.add_child(foot)

func _refresh_settings_ui() -> void:
	var host := get_parent()
	if not host:
		return
	if host.audio:
		_vol_slider.set_value_no_signal(host.audio.master_volume)
		_vol_val.text = "%d%%" % roundi(host.audio.master_volume * 100.0)
	if host.camera:
		_sens_slider.set_value_no_signal(host.camera.sensitivity)
		_sens_val.text = "%.2f" % host.camera.sensitivity
	for qi in _qual_btns.size():
		var on: bool = (host.quality_preset == qi)
		var st := StyleBoxFlat.new()
		st.bg_color = Color("e2be74") if on else Color("182d27", 0.90)
		st.border_color = Color("fff0c4") if on else Color("d8b062", 0.55)
		st.set_border_width_all(1)
		st.set_corner_radius_all(6)
		_qual_btns[qi].add_theme_stylebox_override("normal", st)
		_qual_btns[qi].add_theme_color_override("font_color", Color("18241f") if on else INK)
	if host.ml:
		var en: bool = host.ml.adaptive_enabled
		_ai_toggle.text = "已开启" if en else "已关闭"

func open_settings(return_to: String) -> void:
	_settings_return_to = return_to
	_refresh_settings_ui()
	_set_only(settings_root)

# ------------------------------------------------------------------ 结算（含印章盖章动效 + 诊断）

func _build_result() -> void:
	result_root = Control.new()
	result_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(result_root)
	result_root.add_child(_dim(0.68))

	var card := _modal_card(740, 440)
	result_root.add_child(card)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 12)
	card.add_child(box)

	result_seal = _label("S", 58, GOLD, true)
	result_seal.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	result_seal.pivot_offset = Vector2(320, 34)
	box.add_child(result_seal)

	result_title = _label("挑 战 完 成", 38, INK, true)
	result_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(result_title)

	result_body = _label("", 20, Color("e6efe9"))
	result_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(result_body)

	result_best = _label("", 16, JADE)
	result_best.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	result_best.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(result_best)

	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 8)
	box.add_child(gap)

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	box.add_child(row)

	var b_next := _btn("下一篇游记", 184, true)
	b_next.pressed.connect(func():
		var host := get_parent()
		if host.has_method("get_next_mode_id"):
			host.select_mode(host.get_next_mode_id())
	)
	row.add_child(b_next)

	var b1 := _btn("再来一局 (R)", 172)
	b1.pressed.connect(func(): restart_pressed.emit())
	row.add_child(b1)

	var b2 := _btn("返回游记", 156)
	b2.pressed.connect(func(): menu_pressed.emit())
	row.add_child(b2)

# ------------------------------------------------------------------ 闪光 & 水墨溶解转场

func _build_flash() -> void:
	flash = ColorRect.new()
	flash.color = Color(0.95, 0.90, 0.72, 0.0)
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(flash)

func _build_ink_overlay() -> void:
	ink_rect = ColorRect.new()
	ink_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	ink_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ink_mat = ShaderMaterial.new()
	ink_mat.shader = INK_SHADER
	ink_mat.set_shader_parameter("progress", 0.0)
	ink_rect.material = ink_mat
	add_child(ink_rect)

func play_ink_transition() -> void:
	# Plan 1 §3.3: Ink-wash dissolve transition (0.55s)
	if ink_mat == null:
		return
	ink_mat.set_shader_parameter("progress", 0.95)
	var tw := create_tween()
	tw.tween_method(func(v: float): ink_mat.set_shader_parameter("progress", v), 0.95, 0.0, 0.55).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)

func flash_pickup() -> void:
	flash.color = Color(0.98, 0.88, 0.65, 0.14)
	var tw := create_tween()
	tw.tween_property(flash, "color:a", 0.0, 0.22)

# ------------------------------------------------------------------ 对外

func show_menu(_best_text: String) -> void:
	_set_only(menu_root)
	menu_root.refresh(get_parent())

func show_hud() -> void:
	_displayed_score = 0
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

	# Plan 1 §3.3: Stamp slam animation (scale 1.6 -> 1.0 in 0.35s BACK ease + stamp SFX + micro shake!)
	result_seal.scale = Vector2.ONE * 1.6
	result_seal.modulate.a = 0.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(result_seal, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(result_seal, "modulate:a", 1.0, 0.18)
	if host and host.audio:
		host.audio.play("stamp", -4.0)
	if host and host.camera:
		host.camera.shake(0.14)

func _set_only(a: Control, b: Control = null) -> void:
	for c in [menu_root, hud_root, pause_root, result_root, settings_root, atlas_root, studio_root]:
		if is_instance_valid(c):
			c.visible = (c == a or (b != null and c == b))

# ------------------------------------------------------------------ 装扮与图鉴弹窗 (P3)

func _build_atlas() -> void:
	atlas_root = Control.new()
	atlas_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(atlas_root)
	atlas_root.add_child(_dim(0.70))

	var card := _modal_card(740, 480)
	atlas_root.add_child(card)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 14)
	card.add_child(box)

	var h := _label("奶 蛙 装 扮 与 荷 塘 图 鉴", 32, GOLD, true)
	h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(h)

	_atlas_seeds_lbl = _label("当前莲子：60  ·  印章：0 / 18", 15, JADE)
	_atlas_seeds_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_atlas_seeds_lbl)

	var cos_row := HBoxContainer.new()
	cos_row.alignment = BoxContainer.ALIGNMENT_CENTER
	cos_row.add_theme_constant_override("separation", 10)
	box.add_child(cos_row)
	for item in [
		{"id": "none", "label": "原初奶蛙"},
		{"id": "lotus_hat", "label": "青荷叶帽(30)"},
		{"id": "golden_bell", "label": "鎏金铃铛(50)"},
		{"id": "red_scarf", "label": "朱红围巾(80)"},
	]:
		var b := _btn(item.label, 152, false)
		b.custom_minimum_size = Vector2(152, 40)
		b.add_theme_font_size_override("font_size", 14)
		var cid: String = item.id
		b.pressed.connect(func():
			var host := get_parent()
			if host and host.has_method("try_equip_or_buy_cosmetic"):
				host.try_equip_or_buy_cosmetic(cid)
				_refresh_atlas()
		)
		cos_row.add_child(b)
		_atlas_cos_btns[cid] = b

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 24)
	grid.add_theme_constant_override("v_separation", 8)
	box.add_child(grid)
	for id in ["send", "launch", "race", "hop", "night", "catch"]:
		var lbl := _label("", 14, INK)
		grid.add_child(lbl)
		_atlas_stamp_rows.append({"id": id, "lbl": lbl})

	var foot := HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	var b_close := _btn("返回游记", 180, true)
	b_close.pressed.connect(func(): show_menu(""))
	foot.add_child(b_close)
	box.add_child(foot)

func _refresh_atlas() -> void:
	var host := get_parent()
	if not host: return
	var st_tot: Vector2i = host.get_total_stamps()
	_atlas_seeds_lbl.text = "当前莲子：%d  ·  游记印章：%d / %d（每篇含 通关 / 限时 / 秘藏）" % [host.lotus_seeds, st_tot.x, st_tot.y]
	for item in host.COSMETIC_CATALOG:
		var cid: String = item.id
		if _atlas_cos_btns.has(cid):
			var b: Button = _atlas_cos_btns[cid]
			var eq: bool = host.equipped_cosmetic == cid
			var ul: bool = cid in host.unlocked_cosmetics
			b.text = ("✓ " + item.name) if eq else (item.name if ul else "%s(%d)" % [item.name, int(item.cost)])
	for row in _atlas_stamp_rows:
		var id: String = row.id
		var sec := "modes/" + id
		var c1 := "★通关" if host.records.get_value(sec, "stamp_clear", false) else "☆通关"
		var c2 := "★限时" if host.records.get_value(sec, "stamp_fast", false) else "☆限时"
		var c3 := "★秘藏" if host.records.get_value(sec, "stamp_secret", false) else "☆秘藏"
		row.lbl.text = "%s ： %s  %s  %s" % [host.cfg[id].name, c1, c2, c3]

func open_atlas() -> void:
	_refresh_atlas()
	_set_only(atlas_root)

# ------------------------------------------------------------------ 9:16 竖屏出片模式 (P4)

func _build_studio() -> void:
	studio_root = Control.new()
	studio_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(studio_root)

	# Left & Right cinema matte bars creating an exact centered 9:16 portrait frame!
	for side in [0, 1]:
		var bar := ColorRect.new()
		bar.color = Color(0.06, 0.09, 0.08, 0.94)
		bar.set_anchor(SIDE_TOP, 0.0); bar.set_anchor(SIDE_BOTTOM, 1.0)
		bar.set_anchor(SIDE_LEFT, 0.0 if side == 0 else 0.658)
		bar.set_anchor(SIDE_RIGHT, 0.342 if side == 0 else 1.0)
		studio_root.add_child(bar)

	var left_box := VBoxContainer.new()
	left_box.set_anchor(SIDE_LEFT, 0.03); left_box.set_anchor(SIDE_RIGHT, 0.31)
	left_box.set_anchor(SIDE_TOP, 0.14); left_box.set_anchor(SIDE_BOTTOM, 0.88)
	left_box.add_theme_constant_override("separation", 14)
	studio_root.add_child(left_box)

	left_box.add_child(_label("9:16 竖屏出片室", 28, GOLD, true))
	_studio_status = _label("纯白影棚 · 点一下立即狂笑/笑倒，支持一键连拍 15 秒竖屏帧！", 14, Color("d4ded8"))
	_studio_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left_box.add_child(_studio_status)

	var b_l := _btn("一按狂笑 (2)", 220, true)
	b_l.pressed.connect(func():
		var h := get_parent()
		if h and h.player: h.player.play_emote(&"laugh")
	)
	left_box.add_child(b_l)

	var b_f := _btn("笑倒在地 (4)", 220)
	b_f.pressed.connect(func():
		var h := get_parent()
		if h and h.player: h.player.play_emote(&"laugh_flop")
	)
	left_box.add_child(b_f)

	var b_c := _btn("循环切换装扮", 220)
	b_c.pressed.connect(func():
		var h := get_parent()
		if h:
			var ids: Array[String] = ["none", "lotus_hat", "golden_bell", "red_scarf"]
			var nxt: String = ids[(ids.find(str(h.equipped_cosmetic)) + 1) % ids.size()]
			h.player.apply_cosmetic(nxt)
			h.equipped_cosmetic = nxt
	)
	left_box.add_child(b_c)

	_studio_rec_btn = _btn("◉ 录制 15 秒竖屏帧", 220)
	_studio_rec_btn.pressed.connect(func():
		_studio_recording = not _studio_recording
		_studio_rec_frames = 0
		_studio_rec_timer = 0.0
		_studio_rec_btn.text = "■ 停止录制..." if _studio_recording else "◉ 录制 15 秒竖屏帧"
		_studio_status.text = "正在录制 9:16 竖屏序列帧至 user://studio_clips/ ..." if _studio_recording else "已停止录制"
	)
	left_box.add_child(_studio_rec_btn)

	var b_back := _btn("返回游记", 220)
	b_back.pressed.connect(func():
		_studio_recording = false
		get_parent().exit_studio_mode()
	)
	left_box.add_child(b_back)

func show_studio() -> void:
	_set_only(studio_root)

func _process(delta: float) -> void:
	if _studio_recording and studio_root.visible:
		_studio_rec_timer += delta
		if _studio_rec_timer >= 0.25:
			_studio_rec_timer = 0.0
			_studio_rec_frames += 1
			var vp_img := get_viewport().get_texture().get_image()
			var w := vp_img.get_width()
			var h := vp_img.get_height()
			var pw := int(float(h) * 9.0 / 16.0)
			var crop := vp_img.get_region(Rect2i((w - pw) / 2, 0, pw, h))
			var dir_p := ProjectSettings.globalize_path("user://studio_clips")
			DirAccess.make_dir_recursive_absolute(dir_p)
			crop.save_png("%s/frame_%03d.png" % [dir_p, _studio_rec_frames])
			_studio_status.text = "已录制 %d / 60 帧（%.1f / 15.0 秒）" % [_studio_rec_frames, _studio_rec_frames * 0.25]
			if _studio_rec_frames >= 60:
				_studio_recording = false
				_studio_rec_btn.text = "◉ 录制 15 秒竖屏帧"
				_studio_status.text = "15 秒竖屏帧录制完成！已保存至 user://studio_clips/"
