extends Control
## Each folio is a real button. The pond photograph contains no interface text.

signal chapter_pressed(id: String)

const PAGE := Vector2(1280, 720)
const IDS := ["send", "race", "night", "launch"]
const TAGS := ["取花  ·  归亭", "掌舵  ·  跃障", "潜行  ·  引鹭", "蓄力  ·  穿环"]
const ROMAN := ["I", "II", "III", "IV"]
const INK := Color("f8f3e5")
const GOLD := Color("dfbc76")
const MUTED := Color("c5c1ad")
const DEFAULT_NOTE := "任选一篇游记，点击或按 Enter 出发"

var cards: Dictionary = {}
var page := Control.new()
var names: Array[Label] = []
var statuses: Array[Label] = []
var marker := Polygon2D.new()
var folio: Label
var best: Label
var note: Label
var selected := 0
var records: ConfigFile
var serif := FontVariation.new()
var small_type := SystemFont.new()

func _ready() -> void:
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var family := SystemFont.new()
    family.font_names = PackedStringArray(["STZhongsong", "华文中宋", "SimSun", "Noto Serif CJK SC"])
    serif.base_font = family
    serif.variation_embolden = 0.7
    small_type.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI"])
    small_type.font_weight = 500
    var pond := TextureRect.new()
    pond.texture = preload("res://art/folio_pond.webp")
    pond.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    pond.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
    pond.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(pond)
    pond.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    add_child(page)
    page.size = PAGE
    page.mouse_filter = Control.MOUSE_FILTER_IGNORE
    resized.connect(_fit)
    _fit()
    _make_masthead()
    _make_chapters()
    _make_footer()

func _fit() -> void:
    var ratio := minf(size.x / PAGE.x, size.y / PAGE.y)
    page.scale = Vector2.ONE * ratio
    page.position = (size - PAGE * ratio) * 0.5

func _text(parent: Control, copy: String, box: Rect2, face: Font, pts: int, ink: Color, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
    var label := Label.new()
    label.mouse_filter = Control.MOUSE_FILTER_IGNORE
    label.text = copy
    label.add_theme_font_override("font", face)
    label.add_theme_font_size_override("font_size", pts)
    label.add_theme_color_override("font_color", ink)
    label.horizontal_alignment = align
    label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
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
    gradient.colors = PackedColorArray([Color("c2a56da6") if vertical else Color("dad7bf36"), Color("b6ab7b0a")])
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
    var frame := Color("bfa06b38")
    _rule(26, 26, 1228, 1, frame)
    _rule(26, 693, 1228, 1, frame)
    _rule(26, 27, 1, 666, frame)
    _rule(1253, 27, 1, 666, frame)
    _rule(26, 27, 35, 1, Color("caa56591"))
    var masthead := TextureRect.new()
    masthead.texture = preload("res://art/folio_title.png")
    masthead.mouse_filter = Control.MOUSE_FILTER_IGNORE
    masthead.accessibility_name = "奶蛙收集大作战"
    masthead.position = Vector2(96, 110)
    page.add_child(masthead)
    _fade_rule(170, 112, 1, 324, true)

func _make_chapters() -> void:
    _text(page, "游　记　·　四　篇", Rect2(690, 106, 200, 27), small_type, 10, Color("ceba8e"))
    folio = _text(page, "", Rect2(1000, 106, 162, 27), small_type, 10, Color("d1bd92"), HORIZONTAL_ALIGNMENT_RIGHT)
    var empty := StyleBoxEmpty.new()
    for i in IDS.size():
        var y := 156 + 83 * i
        _rule(690, y, 474, 1, Color("d9bd806e") if i == 0 else Color("e2dcc12e"))
        var btn := Button.new()
        btn.flat = true
        for state_name in ["normal", "focus", "hover", "pressed", "disabled", "hover_pressed"]:
            btn.add_theme_stylebox_override(state_name, empty)
        page.add_child(btn)
        btn.position = Vector2(665, y + 1)
        btn.size = Vector2(505, 82)
        btn.mouse_entered.connect(_hover.bind(i))
        btn.focus_entered.connect(_select.bind(i))
        btn.pressed.connect(_activate.bind(i))
        cards[IDS[i]] = btn
        _text(btn, "0 %d" % (i + 1), Rect2(27, 39, 32, 20), small_type, 10, Color("d3af6a"))
        names.append(_text(btn, "", Rect2(72, 17, 262, 52), serif, 26, INK))
        statuses.append(_text(btn, "", Rect2(306, 35, 188, 30), small_type, 12, GOLD, HORIZONTAL_ALIGNMENT_RIGHT))
    _rule(690, 488, 474, 1, Color("e2dcc12e"))
    marker.polygon = PackedVector2Array([Vector2(0,-4.5), Vector2(4.5,0), Vector2(0,4.5), Vector2(-4.5,0)])
    marker.color = GOLD
    page.add_child(marker)

func _make_footer() -> void:
    best = _text(page, "", Rect2(96, 584, 440, 32), small_type, 12, Color("c7ad76"))
    _text(page, "WASD　 移动　 •　　 鼠标　 环视　 •　　 Esc　 暂停", Rect2(96, 638, 340, 32), small_type, 11, Color("b5b6a8"))
    _fade_rule(392, 654, 603, 1, false)
    note = _text(page, DEFAULT_NOTE, Rect2(790, 638, 393, 32), small_type, 12, Color("b5b6a8"), HORIZONTAL_ALIGNMENT_RIGHT)

func refresh(host: Node) -> void:
    records = host.records
    for i in IDS.size():
        var id: String = IDS[i]
        var btn: Button = cards[id]
        btn.focus_mode = Control.FOCUS_ALL
        btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
        names[i].text = host.cfg[id].name
        statuses[i].text = TAGS[i]
        btn.accessibility_name = names[i].text + "，" + TAGS[i]
    cards[IDS[selected]].grab_focus()
    _select(selected)

func _select(index: int) -> void:
    if not records:
        return
    selected = index
    marker.position = Vector2(677, 198 + 83 * index)
    folio.text = "F O L I O   " + ROMAN[index]
    for i in IDS.size():
        names[i].add_theme_color_override("font_color", INK if i == index else MUTED)
        statuses[i].add_theme_color_override("font_color", GOLD if i == index else Color("d8c59e"))
    best.text = "最 佳 记 录　" + _record_text(IDS[index])
    note.text = DEFAULT_NOTE

func _record_text(id: String) -> String:
    var section := "modes/" + id
    if id == "launch" and records.has_section_key(section, "best_score"):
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
