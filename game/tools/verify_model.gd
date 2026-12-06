extends SceneTree
## 无头检查：加载 godot-demo/models/milkfrog.glb，打印节点树 / 骨骼 / 动画名。
## 用法: Godot --headless --path <godot-demo> --script res://tools/verify_model.gd

func _initialize() -> void:
	var t0 := Time.get_ticks_msec()
	var scene: PackedScene = load("res://models/milkfrog.glb")
	if scene == null:
		print("MODEL_LOAD_FAIL")
		quit(1)
		return
	var inst := scene.instantiate()
	print("MODEL_ROOT name=%s class=%s" % [inst.name, inst.get_class()])
	_walk(inst, 1)

	var players := inst.find_children("*", "AnimationPlayer", true, false)
	print("ANIM_PLAYERS ", players.size())
	for p in players:
		var ap := p as AnimationPlayer
		var names := ap.get_animation_list()
		print("  player=%s anims=%s" % [ap.name, str(names)])
		for n in names:
			var a := ap.get_animation(n)
			print("    %-6s length=%.2fs tracks=%d loop=%d" % [n, a.length, a.get_track_count(), a.loop_mode])

	var skels := inst.find_children("*", "Skeleton3D", true, false)
	for s in skels:
		var sk := s as Skeleton3D
		print("SKELETON %s bones=%d" % [sk.name, sk.get_bone_count()])
		var names := []
		for i in sk.get_bone_count():
			names.append(sk.get_bone_name(i))
		print("  bones=", str(names))

	var meshes := inst.find_children("*", "MeshInstance3D", true, false)
	for m in meshes:
		var mi := m as MeshInstance3D
		print("MESH %s surfaces=%d skin=%s" % [mi.name, mi.mesh.get_surface_count() if mi.mesh else -1, str(mi.skin != null)])
	inst.free()
	print("VERIFY_OK in %d ms" % (Time.get_ticks_msec() - t0))
	quit(0)

func _walk(n: Node, depth: int) -> void:
	print("%s%s (%s)" % ["  ".repeat(depth), n.name, n.get_class()])
	for c in n.get_children():
		_walk(c, depth + 1)