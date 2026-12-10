extends Control
## Exquisite 6-Chapter Chinese Folio Menu over live 3D rotating pond panorama.

signal chapter_pressed(id: String)

const PAGE := Vector2(1280, 720)
const IDS := ["send", "race", "night", "launch", "hop", "catch"]
const TAGS := [
	"取花  ·  归亭",
	"掌舵  ·  跃障",
	"潜行  ·  引鹭",
	"蓄力  ·  穿环",
	"踏叶  ·  登顶",
	"蛙跃  ·  捕星",
]
const DESCS := [
	"晨雾荷塘中采摘十二朵荷花送回三层莲心阁，每篮三朵，留意巡逻苍鹭与三朵秘藏金莲。",
	"驾乘莲叶轻舟顺流而下，掌舵穿过三道青灯门赢取加时，岔口可按 W 抄石墩近路。",
	"星月夜幕下采集八只萤火归巢，善用青灯芦荡按 Ctrl 隐蔽，并按 F 投石引开苍鹭。",
	"登台俯仰瞄准、按住空格蓄力弹射，结合风偏预测穿环落叶，连中三环享额外加分。",
	"霞光暮色中沿十四片旋转巨荷与弹性金叶螺旋腾跃，收集晨露明珠，登顶摘取金冠天莲。",
	"华灯夜宴街机挑战：连采河灯、跃水锦鲤与五彩灵珠倍增连击，按 Q 或右键蛙跃冲刺。",
]
const CONTROLS := [
	"WASD 移动  ·  Space 跳跃  ·  Shift 冲刺  ·  Ctrl 采秘藏",
	"A / D 掌舵  ·  Shift 划桨  ·  Space 跃障  ·  W 近路",
	"WASD 移动  ·  Ctrl 芦荡隐蔽  ·  F 投石引鹭",
	"鼠标 瞄准  ·  按住 Space 蓄力释放  ·  A / D 空中微调",
	"WASD 移动  ·  Space 跳跃  ·  踏金叶自动高跃",
	"WASD 移动  ·  Q / 右键 蛙跃疾冲  ·  Shift 冲刺",
]
const ROMAN := ["I", "II", "III", "IV", "V", "VI"]
const INK := Color("fbf6ea")
const GOLD := Color("e6c278")
const JADE := Color("8ad4b8")
const MUTED := Color("c8c4b2")
const DEFAULT_NOTE := "六篇游记首开任选，点击或按 Enter 即刻启程"

var cards: Dictionary = {}
var page := Control.new()
var names: Array[Label] = []
var statuses: Array[Label] = []
var badges: Array[Label] = []
var row_bgs: Array[Panel] = []
var marker := Polygon2D.new()
var folio: Label
var progress_lbl: Label
var best: Label
var desc_lbl: Label
var ctrl_lbl: Label
var note: Label
var selected := 0
var records: ConfigFile
var serif := FontVariation.new()
var small_type := SystemFont.new()
var active_row_style: StyleBoxFlat
var idle_row_style: StyleBoxEmpty

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var family := SystemFont.new()
	family.font_names = PackedStringArray(["STZhongsong", "华文中宋", "SimSun", "Noto Serif CJK SC"])
	serif.base_font = family
	serif.variation_embolden = 0.7
	small_type.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI"])
	small_type.font_weight = 500

	# Atmospheric translucent ink-jade vignette over live 3D rotating pond camera
	var veil_grad := Gradient.new()
	veil_grad.offsets = PackedFloat32Array([0.0, 0.32, 0.56, 1.0])
	veil_grad.colors = PackedColorArray([
		Color(0.05, 0.09, 0.08, 0.80),
		Color(0.05, 0.09, 0.08, 0.24),
		Color(0.05, 0.09, 0.08, 0.42),
		Color(0.04, 0.08, 0.07, 0.86),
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

	# Bottom soft ink mist for footer readability
	var bot_grad := Gradient.new()
	bot_grad.colors = PackedColorArray([Color(0.04, 0.07, 0.06, 0.0), Color(0.04, 0.07, 0.06, 0.78)])
	var bot_tex := GradientTexture2D.new()
	bot_tex.gradient = bot_grad
	bot_tex.fill_from = Vector2(0.5, 0.62)
	bot_tex.fill_to = Vector2(0.5, 1.0)
	var bot_veil := TextureRect.new()
	bot_veil.texture = bot_tex
	bot_veil.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bot_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bot_veil)
	bot_veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	active_row_style = StyleBoxFlat.new()
	active_row_style.bg_color = Color(0.11, 0.20, 0.17, 0.62)
	active_row_style.border_color = Color(0.90, 0.76, 0.47, 0.85)
	active_row_style.border_width_left = 3
	active_row_style.set_corner_radius_all(6)
	idle_row_style = StyleBoxEmpty.new()

	add_child(page)
	page.size = PAGE
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(_fit)
	_fit()
	_make_masthead()
	_make_chapters()
	_make_detail_card()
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

func _fade_rule(x: float, y: float, w: float, h: float, vertical: bool) -> void:
	var gradient := Gradient.new()
	gradient.colors = PackedColorArray([Color("d4b474b8") if vertical else Color("dad7bf44"), Color("b6ab7b0a")])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.fill_to = Vector2.DOWN if vertical else Vector2.RIGHT
	var line := TextureRect.new()
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	line.texture = texture
	line.position = Vector2(x, y)
	line.size = Vector2(w, h)
	page.add_child(line)

func _make_masthead() -> void:
	var frame := Color("cfa86b48")
	var corner := Color("e6c278b0")
	_rule(24, 24, 1232, 1, frame)
	_rule(24, 695, 1232, 1, frame)
	_rule(24, 25, 1, 670, frame)
	_rule(1255, 25, 1, 670, frame)
	# Ornate corner brackets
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
	masthead.position = Vector2(82, 86)
	page.add_child(masthead)
	_fade_rule(156, 88, 1, 310, true)

	# Crimson-gold seal stamp beside title (clear of folio_title.png vertical subtitle)
	var seal := Panel.new()
	seal.mouse_filter = Control.MOUSE_FILTER_IGNORE
	seal.position = Vector2(218, 96)
	seal.size = Vector2(36, 118)
	var st := StyleBoxFlat.new()
	st.bg_color = Color("963529d8")
	st.border_color = Color("e8c47a")
	st.set_border_width_all(1)
	st.set_corner_radius_all(4)
	seal.add_theme_stylebox_override("panel", st)
	page.add_child(seal)
	_text(seal, "荷\n塘\n游\n记", Rect2(0, 4, 36, 110), serif, 15, Color("fbead2"), HORIZONTAL_ALIGNMENT_CENTER)
	_text(page, "GRAND LOTUS EDITION  ·  V2.0", Rect2(218, 224, 260, 22), small_type, 10, Color("e0cba0"))

func _make_chapters() -> void:
	_text(page, "游　记　·　六　篇", Rect2(688, 72, 210, 26), small_type, 12, GOLD)
	folio = _text(page, "", Rect2(940, 72, 240, 26), small_type, 11, Color("dfd0a8"), HORIZONTAL_ALIGNMENT_RIGHT)
	var empty := StyleBoxEmpty.new()
	for i in IDS.size():
		var y := 112 + 76 * i
		_rule(688, y, 492, 1, Color("e6c27866") if i == 0 else Color("e2dcc12e"))
		var bg := Panel.new()
		bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bg.position = Vector2(676, y + 4)
		bg.size = Vector2(508, 68)
		bg.add_theme_stylebox_override("panel", idle_row_style)
		page.add_child(bg)
		row_bgs.append(bg)

		var btn := Button.new()
		btn.flat = true
		for state_name in ["normal", "focus", "hover", "pressed", "disabled", "hover_pressed"]:
			btn.add_theme_stylebox_override(state_name, empty)
		page.add_child(btn)
		btn.position = Vector2(666, y + 1)
		btn.size = Vector2(522, 74)
		btn.mouse_entered.connect(_hover.bind(i))
		btn.focus_entered.connect(_select.bind(i))
		btn.pressed.connect(_activate.bind(i))
		cards[IDS[i]] = btn

		_text(btn, "0%d" % (i + 1), Rect2(26, 26, 30, 22), small_type, 11, GOLD)
		names.append(_text(btn, "", Rect2(66, 12, 230, 48), serif, 25, INK))
		statuses.append(_text(btn, "", Rect2(276, 22, 152, 28), small_type, 13, GOLD, HORIZONTAL_ALIGNMENT_RIGHT))
		badges.append(_text(btn, "", Rect2(440, 22, 66, 28), small_type, 12, JADE, HORIZONTAL_ALIGNMENT_CENTER))
	_rule(688, 112 + 76 * IDS.size(), 492, 1, Color("e2dcc13a"))
	marker.polygon = PackedVector2Array([Vector2(0, -5), Vector2(5, 0), Vector2(0, 5), Vector2(-5, 0)])
	marker.color = GOLD
	page.add_child(marker)

func _make_detail_card() -> void:
	var card := Panel.new()
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.position = Vector2(78, 434)
	card.size = Vector2(510, 178)
	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.08, 0.14, 0.13, 0.72)
	st.border_color = Color(0.86, 0.72, 0.45, 0.55)
	st.set_border_width_all(1)
	st.border_width_top = 2
	st.set_corner_radius_all(8)
	card.add_theme_stylebox_override("panel", st)
	page.add_child(card)

	progress_lbl = _text(card, "游 记 进 度　0 / 6", Rect2(20, 14, 220, 24), small_type, 12, JADE)
	best = _text(card, "", Rect2(220, 14, 270, 24), small_type, 13, GOLD, HORIZONTAL_ALIGNMENT_RIGHT)
	desc_lbl = _text(card, "", Rect2(20, 48, 470, 74), small_type, 14, INK, HORIZONTAL_ALIGNMENT_LEFT, true)
	ctrl_lbl = _text(card, "", Rect2(20, 134, 470, 28), small_type, 12, Color("c4d9ce"))

func _make_footer() -> void:
	_text(page, "↑ / ↓  切换游记　•　Enter / 点击  出发　•　E / 2 / 3  奶蛙表情　•　Esc  暂停", Rect2(78, 642, 620, 30), small_type, 12, Color("c2c4b4"))
	_fade_rule(655, 657, 170, 1, false)
	note = _text(page, DEFAULT_NOTE, Rect2(760, 642, 424, 30), small_type, 12, GOLD, HORIZONTAL_ALIGNMENT_RIGHT)

func refresh(host: Node) -> void:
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
		var done: bool = records.get_value(sec, "finished", false) and (records.has_section_key(sec, "best_time") or records.has_section_key(sec, "best_score"))
		if done:
			cleared += 1
			var g := str(records.get_value(sec, "best_grade", "通关"))
			badges[i].text = "[ %s ]" % g if g.length() == 1 else "已通关"
			badges[i].add_theme_color_override("font_color", GOLD if g == "S" else JADE)
		else:
			badges[i].text = "新篇" if i >= 4 else "未挑战"
			badges[i].add_theme_color_override("font_color", Color("f2a88c") if i >= 4 else Color("8a968e"))
		btn.accessibility_name = names[i].text + "，" + TAGS[i]
	progress_lbl.text = "游 记 进 度　%d / %d" % [cleared, IDS.size()]
	cards[IDS[selected]].grab_focus()
	_select(selected)

func _select(index: int) -> void:
	if not records:
		return
	selected = index
	marker.position = Vector2(666, 150 + 76 * index)
	folio.text = "F O L I O   " + ROMAN[index]
	for i in IDS.size():
		names[i].add_theme_color_override("font_color", INK if i == index else MUTED)
		statuses[i].add_theme_color_override("font_color", GOLD if i == index else Color("cab892"))
		row_bgs[i].add_theme_stylebox_override("panel", active_row_style if i == index else idle_row_style)
	best.text = "最 佳 记 录　" + _record_text(IDS[index])
	desc_lbl.text = DESCS[index]
	ctrl_lbl.text = "操作：" + CONTROLS[index]
	note.text = DEFAULT_NOTE

func _record_text(id: String) -> String:
	var section := "modes/" + id
	if id in ["launch", "catch"] and records.has_section_key(section, "best_score"):
		return "%d 分" % records.get_value(section, "best_score")
	if records.has_section_key(section, "best_time"):
		return "%.1f 秒" % records.get_value(section, "best_time")
	if id == "send" and records.has_section_key(section, "legacy_time"):
		return "旧版 %.1f 秒" % records.get_value(section, "legacy_time")
	return "—  —"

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
