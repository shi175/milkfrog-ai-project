extends SceneTree

func _initialize() -> void: call_deferred("run")

func run() -> void:
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	game.ui.start_pressed.emit()
	await create_timer(.8).timeout
	var p=game.player
	p.rotation.y += PI*.94
	var before: float=game.camera.distance
	var wheel:=InputEventMouseButton.new();wheel.button_index=MOUSE_BUTTON_WHEEL_UP;wheel.pressed=true;Input.parse_input_event(wheel);Input.flush_buffered_events()
	await process_frame
	var shore_zoom: bool=game.has_node("SpawnSandbar") and game.camera.distance<before
	print("CHECK original level=",game.get_script().resource_path," shore + camera zoom=",shore_zoom)
	game.camera.distance=4.4
	game.camera.pivot_height=1.1
	game.camera.pitch=-7
	var face: MeshInstance3D
	for mi: MeshInstance3D in p.find_children("*","MeshInstance3D",true,false):
		if mi.get_blend_shape_count()==3: face=mi
	var bones: Skeleton3D=p.find_children("*","Skeleton3D",true,false)[0]
	print("CHECK skeleton=",bones.get_bone_count()," face=",face!=null," animations=",p.animator.get_animation_list())
	var failed=not shore_zoom or face==null or bones.get_bone_count()!=24 or p.animator.get_animation_list().size()!=10
	for item in [[KEY_1,"LotusSway",.86,"Smile",.45],[KEY_2,"Laugh",.77,"JawOpen",.70],[KEY_3,"CheekPoint",.97,"Smile",.55]]:
		var e:=InputEventKey.new();e.keycode=item[0];e.physical_keycode=item[0];e.pressed=true;Input.parse_input_event(e);Input.flush_buffered_events()
		await create_timer(float(item[2])).timeout
		var value=face.get_blend_shape_value(face.find_blend_shape_by_name(item[3])) if face else 0.
		print("POSE ",p.animator.current_animation," ",item[3],"=",value)
		if p.animator.current_animation!=item[1] or value<float(item[4]): failed=true
		if DisplayServer.get_name()!="headless":
			await RenderingServer.frame_post_draw
			var err=root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]+"/"+str(item[1])+"-game.png")
			if err!=OK: failed=true
		e.pressed=false;Input.parse_input_event(e);Input.flush_buffered_events()
	var e:=InputEventKey.new();e.keycode=KEY_D;e.physical_keycode=KEY_D;e.pressed=true;Input.parse_input_event(e);Input.flush_buffered_events();await create_timer(.22).timeout
	if p.animator.current_animation!="Walk": failed=true
	print("CHECK break_to_walk=",p.animator.current_animation," RESULT=",not failed)
	game.audio.stop_bgm()
	await create_timer(.45).timeout
	game.queue_free()
	await process_frame
	await process_frame
	quit(5 if failed else 0)



