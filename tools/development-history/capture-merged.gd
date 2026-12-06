extends SceneTree

func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	print("LOADED ",ProjectSettings.globalize_path("res://")," ",game.get_script().resource_path)
	game.ui.start_pressed.emit()
	await create_timer(1.0).timeout
	var p = game.player
	# Use the game's camera and player input; the stock spawn view is behind the character.
	# Face the actual model toward the camera without moving spawn or changing the map.
	p.rotation.y += PI * .9
	game.camera.distance = 4.5
	game.camera.pivot_height = 1.07
	game.camera.pitch = -8.0
	var e := InputEventKey.new()
	e.keycode = KEY_E
	e.pressed = true
	p._unhandled_key_input(e)
	await create_timer(.8).timeout
	await RenderingServer.frame_post_draw
	var pic := root.get_texture().get_image()
	var path := OS.get_cmdline_user_args()[0]
	var res := pic.save_png(path)
	print("CAPTURED ",p.animator.current_animation," ",res," ",pic.get_size())
	quit(res)
