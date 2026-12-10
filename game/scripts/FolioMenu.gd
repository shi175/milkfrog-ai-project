extends Control
## Exquisite V3.0 Chinese Folio Menu over live 3D rotating pond panorama.
## Features: Embedded OFL fonts, smooth hover animations, 3-stamp passport per chapter,
## Difficulty selector (自动AI/易/中/难), Bone-Cosmetics Wardrobe (莲子兑换), and Settings shortcut.

signal chapter_pressed(id: String)
signal settings_requested
signal atlas_requested
signal studio_requested

const PAGE := Vector2(1280, 720)
const FONT_SERIF := preload("res://fonts/title_serif.ttf")
const FONT_SANS := preload("res://fonts/body_sans.otf")
const FONT_MONO := preload("res://fonts/mono_num.ttf")

# Recommended learning curve order (Plan 1 §2.2): 送花 -> 弹射 -> 竞速 -> 踏浪 -> 夜潜 -> 捕星
const IDS := ["send", "launch", "race", "hop", "night", "catch"]
const TAGS := [
	"取花  ·  归亭",
	"蓄力  ·  穿环",
	"掌舵  ·  竞舟",
	"踏叶  ·  登顶",
	"潜行  ·  引鹭",
	"蛙跃  ·  捕星",
]
const DESCS := [
	"晨雾荷塘中采摘十二朵荷花送回三层莲心阁，每篮三朵，留意巡逻苍鹭与三朵秘藏金莲。",
	"登台俯仰瞄准、按住空格蓄力弹射，结合风偏与绿十字双编码预测穿环落叶，连中三环加分。",
	"驾乘莲叶轻舟顺流而下，与个人幽灵舟及 AI 对手舟同场竞速，穿青灯门加时、按 W 抄近路。",
	"霞光暮色中沿十五片重算可达的巨荷与弹性金叶螺旋腾跃，收集晨露明珠，登顶摘取金冠天莲。",
	"星月夜幕下采集八只萤火归巢，善用青灯芦荡按 Ctrl 隐蔽，并按 F 投石引开智能苍鹭。",
	"华灯夜宴街机挑战：连采河灯、跃水锦鲤与五彩灵珠倍增连击，按 Q 或右键蛙跃疾冲。",
]
const CONTROLS := [
	"WASD 移动 · Space 跳跃 · Shift 冲刺 · Ctrl 采秘藏",
	"鼠标 瞄准 · 按住 Space 蓄力释放 · A / D 空中微调",
	"A / D 掌舵 · Shift 划桨 · Space 跃障 · W 近路",
	"WASD 移动 · Space 跳跃 · 踏金叶自动高跃",
	"WASD 移动 · Ctrl 芦荡隐蔽 · F 投石引鹭",
	"WASD 移动 · Q / 右键 蛙跃疾冲 · Shift 冲刺",
]
const ROMAN := ["I", "II", "III", "IV", "V", "VI"]
const DIFF_OPTS := [
	{"id": "auto", "label": "自动 AI"},
	{"id": "easy", "label": "易"},
	{"id": "normal", "label": "中"},
	{"id": "hard", "label": "难"},
]

const INK := Color("fbf6ea")
const GOLD := Color("e6c278")
const JADE := Color("8ad4b8")
const MUTED := Color("c8c4b2")
const CRIMSON := Color("963529")

var cards: Dictionary = {}
var page := Control.new()
var names: Array[Label] = []
var statuses: Array[Label] = []
var badges: Array[Label] = []
var stamps_lbls: Array[Label] = []
var row_bgs: Array[Panel] = []
var row_tweens: Array = []
var marker := Polygon2D.new()
var folio: Label
var progress_lbl: Label
var best: Label
var desc_lbl: Label
var ctrl_lbl: Label
var note: Label
var seeds_lbl: Label
var diff_btns := {}
var cos_btns := {}
var selected := 0
var records: ConfigFile
var host_ref: Node

var serif := FontVariation.new()
var small_type: FontFile = FONT_SANS
var mono_type: FontFile = FONT_MONO
var active_row_style: StyleBoxFlat
var idle_row_style: StyleBoxEmpty

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	serif.base_font = FONT_SERIF
	serif.variation_embolden = 0.45

	# Atmospheric translucent ink-jade vignette over live 3D rotating pond camera
	var veil_grad := Gradient.new()
	veil_grad.offsets = PackedFloat32Array([0.0, 0.34, 0.58, 1.0])
	veil_grad.colors = PackedColorArray([
		Color(0.05, 0.09, 0.08, 0.84),
		Color(0.05, 0.09, 0.08, 0.28),
		Color(0.05, 0.09, 0.08, 0.46),
		Color(0.04, 0.08, 0.07, 0.88),
	])
	var veil_tex := GradientTexture2D.new()
	veil_tex.gradient = veil_grad
	veil_tex.fill_from = Vector2(0.0, 0.5)
	veil_tex.fill_to = Vector2(1.0, 0.5)
	var veil := TextureRect.new()
	veil.texture = veil_tex
	veil.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	veil.stretch_mode = TextureRect.STRETCH_SCALE
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(veil)
	veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	active_row_style = StyleBoxFlat.new()
	active_row_style.bg_color = Color("12221e", 0.85)
	active_row_style.border_color = Color("d8b062", 0.92)
	active_row_style.border_width_left = 3
	active_row_style.border_width_top = 1
	active_row_style.border_width_bottom = 1
	active_row_style.set_corner_radius_all(6)
	idle_row_style = StyleBoxEmpty.new()

	add_child(page)
	page.size = PAGE
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(_fit)
	_fit()
	_make_masthead()
	_make_chapters()
	_make_detail_and_meta()
	_make_footer()

func _fit() -> void:
	var ratio := minf(size.x / PAGE.x, size.y / PAGE.y)
	page.scale = Vector2.ONE * ratio
	page.position = (size - PAGE * ratio) * 0.5

func _text(parent: Control, copy: String, box: Rect2, face: Font, pts: int, ink: Color, align := HORIZONTAL_ALIGNMENT_LEFT, wrap := false) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.text = copy
	label.add_theme_font_override("font", face)
	label.add_theme_font_size_override("font_size", pts)
	label.add_theme_color_override("font_color", ink)
	label.add_theme_color_override("font_shadow_color", Color(0.02, 0.05, 0.04, 0.65))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	if wrap:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.position = box.position
	label.size = box.size
	parent.add_child(label)
	return label

func _rule(x: float, y: float, w: float, h: float, ink: Color) -> void:
	var line := ColorRect.new()
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.position = Vector2(x, y)
	line.size = Vector2(w, h)
	line.color = ink
	page.add_child(line)

func _pill_btn(parent: Control, label_txt: String, box: Rect2, pts := 12) -> Button:
	var b := Button.new()
	b.text = label_txt
	b.position = box.position
	b.size = box.size
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", small_type)
	b.add_theme_font_size_override("font_size", pts)
	b.add_theme_color_override("font_color", INK)
	var st := StyleBoxFlat.new()
	st.bg_color = Color("12221e", 0.82)
	st.border_color = Color("d8b062", 0.55)
	st.set_border_width_all(1)
	st.set_corner_radius_all(6)
	var hov := st.duplicate() as StyleBoxFlat
	hov.bg_color = Color("1f3830", 0.94)
	hov.border_color = Color("f0ca7d", 0.95)
	b.add_theme_stylebox_override("normal", st)
	b.add_theme_stylebox_override("hover", hov)
	b.add_theme_stylebox_override("pressed", hov)
	b.add_theme_stylebox_override("focus", hov)
	parent.add_child(b)
	return b

func _style_pill_active(b: Button, on: bool) -> void:
	var st := StyleBoxFlat.new()
	st.bg_color = Color("d8b062", 0.92) if on else Color("12221e", 0.80)
	st.border_color = Color("fff0c2") if on else Color("d8b062", 0.45)
	st.set_border_width_all(1)
	st.set_corner_radius_all(6)
	b.add_theme_stylebox_override("normal", st)
	b.add_theme_color_override("font_color", Color("16221d") if on else INK)

func _make_masthead() -> void:
	var frame := Color("cfa86b48")
	var corner := Color("e6c278b0")
	_rule(24, 24, 1232, 1, frame)
	_rule(24, 695, 1232, 1, frame)
	_rule(24, 25, 1, 670, frame)
	_rule(1255, 25, 1, 670, frame)
	for cx in [24, 1230]:
		_rule(cx, 24, 26, 2, corner)
		_rule(cx, 694, 26, 2, corner)
	for cy in [24, 670]:
		_rule(24, cy, 2, 26, corner)
		_rule(1254, cy, 2, 26, corner)

	var masthead := TextureRect.new()
	masthead.texture = preload("res://art/folio_title.png")
	masthead.mouse_filter = Control.MOUSE_FILTER_IGNORE
	masthead.accessibility_name = "奶蛙收集大作战"
	masthead.position = Vector2(72, 62)
	page.add_child(masthead)

	# Crimson-gold seal stamp
	var seal := Panel.new()
	seal.mouse_filter = Control.MOUSE_FILTER_IGNORE
	seal.position = Vector2(212, 70)
	seal.size = Vector2(36, 114)
	var st := StyleBoxFlat.new()
	st.bg_color = Color(CRIMSON, 0.88)
	st.border_color = GOLD
	st.set_border_width_all(1)
	st.set_corner_radius_all(4)
	seal.add_theme_stylebox_override("panel", st)
	page.add_child(seal)
	_text(seal, "荷\n塘\n游\n记", Rect2(0, 2, 36, 110), serif, 15, Color("fbead2"), HORIZONTAL_ALIGNMENT_CENTER)
	_text(page, "荷塘游记  ·  V4.0", Rect2(212, 192, 240, 24), serif, 13, Color("e0cba0"))

	# Top-right Settings button
	var btn_set := _pill_btn(page, "⚙ 设置", Rect2(1110, 40, 88, 30), 13)
	btn_set.pressed.connect(func(): settings_requested.emit())

func _make_chapters() -> void:
	_text(page, "游　记　·　六　篇", Rect2(666, 76, 300, 24), serif, 15, GOLD)
	folio = _text(page, "", Rect2(970, 76, 228, 24), mono_type, 12, Color("dfd0a8"), HORIZONTAL_ALIGNMENT_RIGHT)
	var empty := StyleBoxEmpty.new()
	row_tweens.resize(IDS.size())
	for i in IDS.size():
		var y := 110 + 78 * i
		_rule(666, y, 532, 1, Color("e6c27866") if i == 0 else Color("e2dcc12e"))
		var bg := Panel.new()
		bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bg.position = Vector2(658, y + 4)
		bg.size = Vector2(544, 70)
		bg.pivot_offset = Vector2(272, 35)
		bg.add_theme_stylebox_override("panel", idle_row_style)
		page.add_child(bg)
		row_bgs.append(bg)

		var btn := Button.new()
		btn.flat = true
		for state_name in ["normal", "focus", "hover", "pressed", "disabled", "hover_pressed"]:
			btn.add_theme_stylebox_override(state_name, empty)
		page.add_child(btn)
		btn.position = Vector2(654, y + 2)
		btn.size = Vector2(552, 74)
		btn.mouse_entered.connect(_hover.bind(i))
		btn.focus_entered.connect(_select.bind(i))
		btn.pressed.connect(_activate.bind(i))
		cards[IDS[i]] = btn

		# P3: 64x36 live chapter preview thumbnail on every chapter row!
		var thumb_path := "res://shots/v3/%s.png" % IDS[i]
		if ResourceLoader.exists(thumb_path):
			var tr := TextureRect.new()
			tr.texture = load(thumb_path)
			tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
			tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
			tr.position = Vector2(18, 19)
			tr.size = Vector2(64, 36)
			btn.add_child(tr)

		names.append(_text(btn, "", Rect2(94, 12, 178, 48), serif, 23, INK))
		statuses.append(_text(btn, "", Rect2(268, 14, 136, 26), small_type, 13, GOLD, HORIZONTAL_ALIGNMENT_RIGHT))
		stamps_lbls.append(_text(btn, "☆☆☆", Rect2(268, 42, 136, 20), small_type, 12, Color("d8b062"), HORIZONTAL_ALIGNMENT_RIGHT))
		badges.append(_text(btn, "", Rect2(418, 22, 114, 28), small_type, 13, JADE, HORIZONTAL_ALIGNMENT_CENTER))
	_rule(666, 110 + 78 * IDS.size(), 532, 1, Color("e2dcc13a"))
	marker.polygon = PackedVector2Array([Vector2(0, -5), Vector2(5, 0), Vector2(0, 5), Vector2(-5, 0)])
	marker.color = GOLD
	page.add_child(marker)

func _make_detail_and_meta() -> void:
	# Frosted silk-jade detail card (positioned cleanly below vertical masthead folio_title.png!)
	var card := Panel.new()
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.position = Vector2(64, 434)
	card.size = Vector2(548, 128)
	var st := StyleBoxFlat.new()
	st.bg_color = Color("12221e", 0.86)
	st.border_color = Color("d8b062", 0.65)
	st.set_border_width_all(1)
	st.border_width_top = 2
	st.set_corner_radius_all(8)
	card.add_theme_stylebox_override("panel", st)
	page.add_child(card)

	progress_lbl = _text(card, "游记印章 0 / 18", Rect2(16, 8, 240, 22), small_type, 13, JADE)
	best = _text(card, "", Rect2(260, 8, 272, 22), mono_type, 13, GOLD, HORIZONTAL_ALIGNMENT_RIGHT)
	desc_lbl = _text(card, "", Rect2(16, 34, 516, 62), small_type, 14, INK, HORIZONTAL_ALIGNMENT_LEFT, true)
	ctrl_lbl = _text(card, "", Rect2(16, 98, 516, 22), small_type, 12, Color("c4d9ce"))

	# P3 Clean Dock: Difficulty selector + 4 uncluttered action buttons (开始 / 装扮图鉴 / 竖屏出片 / 设置)
	var meta := Panel.new()
	meta.position = Vector2(64, 570)
	meta.size = Vector2(548, 76)
	var mst := st.duplicate() as StyleBoxFlat
	mst.border_width_top = 1
	meta.add_theme_stylebox_override("panel", mst)
	page.add_child(meta)

	_text(meta, "难度与 AI", Rect2(14, 8, 86, 24), small_type, 12, GOLD)
	var dx := 104.0
	for opt in DIFF_OPTS:
		var bw := 78.0 if opt.id == "auto" else 48.0
		var b := _pill_btn(meta, opt.label, Rect2(dx, 6, bw, 26), 12)
		var did: String = opt.id
		b.pressed.connect(func():
			if host_ref:
				host_ref.difficulty_mode = did
				host_ref.save_user_data()
				_refresh_meta_controls()
		)
		diff_btns[did] = b
		dx += bw + 6.0

	seeds_lbl = _text(meta, "✿ 莲子 60", Rect2(416, 8, 118, 24), mono_type, 12, Color("f6d57a"), HORIZONTAL_ALIGNMENT_RIGHT)

	var b_start := _pill_btn(meta, "▶ 出发游记", Rect2(14, 40, 124, 28), 13)
	_style_pill_active(b_start, true)
	b_start.pressed.connect(func(): _activate(selected))

	var b_atlas := _pill_btn(meta, "✦ 装扮与图鉴", Rect2(148, 40, 134, 28), 12)
	b_atlas.pressed.connect(func(): atlas_requested.emit())

	var b_studio := _pill_btn(meta, "◉ 竖屏出片 9:16", Rect2(292, 40, 142, 28), 12)
	b_studio.pressed.connect(func(): studio_requested.emit())

	var b_cfg := _pill_btn(meta, "⚙ 设置", Rect2(444, 40, 90, 28), 12)
	b_cfg.pressed.connect(func(): settings_requested.emit())

func _make_footer() -> void:
	_text(page, "↑/↓ 选篇 · Enter 出发 · E/2/3/4 表情(长按2笑倒) · Esc 暂停", Rect2(64, 650, 620, 28), small_type, 12, Color("c2c4b4"))
	note = _text(page, "六篇首开任选 · 含 AI 自适应难度与奶蛙狂笑彩蛋", Rect2(690, 650, 508, 28), small_type, 12, GOLD, HORIZONTAL_ALIGNMENT_RIGHT)

func _refresh_meta_controls() -> void:
	if not host_ref:
		return
	for did in diff_btns.keys():
		_style_pill_active(diff_btns[did], host_ref.difficulty_mode == did)
	seeds_lbl.text = "✿ 莲子 %d" % int(host_ref.lotus_seeds)
	for item in host_ref.COSMETIC_CATALOG:
		var cid: String = item.id
		if not cos_btns.has(cid):
			continue
		var b: Button = cos_btns[cid]
		var unlocked: bool = cid in host_ref.unlocked_cosmetics
		var equipped: bool = host_ref.equipped_cosmetic == cid
		var short_n := "原初" if cid == "none" else "荷叶帽" if cid == "lotus_hat" else "金铃铛" if cid == "golden_bell" else "红围巾"
		b.text = ("✓ " + short_n) if equipped else (short_n if unlocked else "%s(%d)" % [short_n, int(item.cost)])
		_style_pill_active(b, equipped)

func refresh(host: Node) -> void:
	host_ref = host
	records = host.records
	var cleared := 0
	for i in IDS.size():
		var id: String = IDS[i]
		var btn: Button = cards[id]
		btn.focus_mode = Control.FOCUS_ALL
		btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		names[i].text = host.cfg[id].name
		statuses[i].text = TAGS[i]
		var sec := "modes/" + id
		var s_clear: bool = records.get_value(sec, "stamp_clear", false)
		var s_fast: bool = records.get_value(sec, "stamp_fast", false)
		var s_sec: bool = records.get_value(sec, "stamp_secret", false)
		stamps_lbls[i].text = ("★" if s_clear else "☆") + ("★" if s_fast else "☆") + ("★" if s_sec else "☆")
		var done: bool = records.get_value(sec, "finished", false) and (records.has_section_key(sec, "best_time") or records.has_section_key(sec, "best_score"))
		if done:
			cleared += 1
			var g := str(records.get_value(sec, "best_grade", "通关"))
			badges[i].text = "「 %s 级 」" % g if g.length() == 1 else "已通关"
			badges[i].add_theme_color_override("font_color", GOLD if g == "S" else JADE)
		else:
			badges[i].text = "出发 →" if i == selected else "可挑战"
			badges[i].add_theme_color_override("font_color", GOLD if i == selected else Color("b4c2b8"))
		btn.accessibility_name = names[i].text + "，" + TAGS[i]
	var st_tot: Vector2i = host.get_total_stamps() if host.has_method("get_total_stamps") else Vector2i(cleared, 18)
	progress_lbl.text = "通关 %d / 6  ·  印章 %d / %d" % [cleared, st_tot.x, st_tot.y]
	_refresh_meta_controls()
	cards[IDS[selected]].grab_focus()
	_select(selected)

func _select(index: int) -> void:
	if not records:
		return
	selected = index
	marker.position = Vector2(648, 148 + 78 * index)
	folio.text = "F O L I O   " + ROMAN[index]
	for i in IDS.size():
		var active_row := (i == index)
		names[i].add_theme_color_override("font_color", INK if active_row else MUTED)
		statuses[i].add_theme_color_override("font_color", GOLD if active_row else Color("cab892"))
		row_bgs[i].add_theme_stylebox_override("panel", active_row_style if active_row else idle_row_style)
		var sec: String = "modes/" + str(IDS[i])
		var done: bool = records.get_value(sec, "finished", false) and (records.has_section_key(sec, "best_time") or records.has_section_key(sec, "best_score"))
		if not done:
			badges[i].text = "出发 →" if active_row else "可挑战"
			badges[i].add_theme_color_override("font_color", GOLD if active_row else Color("b4c2b8"))
		# Plan 1 §3.3: 0.12s smooth hover scale 1.0 -> 1.02
		if row_tweens[i] is Tween:
			(row_tweens[i] as Tween).kill()
		var tw := create_tween()
		tw.tween_property(row_bgs[i], "scale", Vector2(1.02, 1.02) if active_row else Vector2.ONE, 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		row_tweens[i] = tw
	best.text = "最佳  " + _record_text(IDS[index])
	desc_lbl.text = DESCS[index]
	ctrl_lbl.text = "操作：" + CONTROLS[index]

func _record_text(id: String) -> String:
	var section := "modes/" + id
	if id in ["launch", "catch"] and records.has_section_key(section, "best_score"):
		return "%d 分" % records.get_value(section, "best_score")
	if records.has_section_key(section, "best_time"):
		return "%.1f 秒" % records.get_value(section, "best_time")
	if id == "send" and records.has_section_key(section, "legacy_time"):
		return "%.1f 秒" % records.get_value(section, "legacy_time")
	return "—"

func _hover(index: int) -> void:
	if not records:
		return
	cards[IDS[index]].grab_focus()
	_select(index)

func _activate(index: int) -> void:
	if is_visible_in_tree():
		chapter_pressed.emit(IDS[index])

func _input(event: InputEvent) -> void:
	if not is_visible_in_tree() or not records or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var direction := 0
	match event.keycode:
		KEY_UP, KEY_LEFT: direction = -1
		KEY_DOWN, KEY_RIGHT: direction = 1
		KEY_TAB: direction = -1 if event.shift_pressed else 1
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			get_viewport().set_input_as_handled()
			_activate(selected)
			return
		_: return
	get_viewport().set_input_as_handled()
	var index := wrapi(selected + direction, 0, IDS.size())
	cards[IDS[index]].grab_focus()
	_select(index)
