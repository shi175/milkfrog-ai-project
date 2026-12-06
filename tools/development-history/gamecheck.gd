extends SceneTree
var node: Node
var player
var tick := 0
var seen := {}
var fail := false

func _initialize() -> void:
	node = load("res://main.tscn").instantiate()
	root.add_child(node)

func press(k: Key, state: bool) -> void:
	var ev := InputEventKey.new()
	ev.keycode = k
	ev.pressed = state
	Input.parse_input_event(ev)
	if k == KEY_E: player._unhandled_key_input(ev)

func _physics_process(_dt: float) -> bool:
	if player == null:
		player = node.get_node_or_null("Player")
		if not player: return false
	tick += 1
	if tick == 6:
		print("ANIMATIONS=",player.animator.get_animation_list())
		for mi: MeshInstance3D in player.find_children("*","MeshInstance3D",true,false):
			for i in mi.mesh.get_surface_count():
				var m := mi.get_active_material(i) as StandardMaterial3D
				var ar := mi.mesh.surface_get_arrays(i)
				print("MAT ",m.resource_name," usecolors=",m.vertex_color_use_as_albedo," color=",ar[Mesh.ARRAY_COLOR][0] if ar[Mesh.ARRAY_COLOR] != null else "MISSING")
	if tick == 62: press(KEY_W,true)
	if tick == 100: press(KEY_SHIFT,true)
	if tick == 130: press(KEY_SPACE,true)
	if tick == 133: press(KEY_SPACE,false)
	if tick == 138:
		press(KEY_W,false)
		press(KEY_SHIFT,false)
	if tick == 222: press(KEY_E,true)
	if tick == 224: press(KEY_E,false)
	if player.animator: seen[String(player.animator.assigned_animation)] = true
	if tick == 365:
		print("PLAYED=",seen," FLOOR=",player.is_on_floor())
		for key in ["Idle","Walk","Run","Jump","Land","Wave"]:
			if not seen.has(key): fail = true
		quit(7 if fail else 0)
	return false
