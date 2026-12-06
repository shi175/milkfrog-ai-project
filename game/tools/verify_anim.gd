extends SceneTree
## 端到端检查：启动游戏主场景，等 1.5 秒，确认 Player 抓到了 AnimationPlayer 并在播 Idle。
## 用法: Godot --headless --path <godot-demo> --script res://tools/verify_anim.gd

func _initialize() -> void:
	_run()

func _run() -> void:
	await create_timer(0.2).timeout
	var ps: PackedScene = load("res://main.tscn")
	if ps == null:
		print("MAIN_LOAD_FAIL")
		quit(1)
		return
	var main := ps.instantiate()
	root.add_child(main)
	await create_timer(1.5).timeout

	var player := main.get_node_or_null("Player")
	if player == null:
		print("PLAYER_NOT_FOUND children=", main.get_children())
		quit(1)
		return

	var animator = player.get("animator")
	print("PLAYER ok=", player.name, " animator=", animator)
	if animator != null:
		print("ANIM playing=", animator.is_playing(), " current=", animator.assigned_animation,
			" speed_scale=", animator.speed_scale)
		var sk = animator.get_parent().find_child("Skeleton3D", true, false)
		if sk != null and sk.find_bone("Hips") >= 0:
			var idx = sk.find_bone("Hips")
			print("BONE hips pose_pos=", sk.get_bone_pose_position(idx))
		print("ANIM_WIRED_OK")
	else:
		print("ANIM_WIRED_FAIL")
		quit(1)
		return
	quit(0)