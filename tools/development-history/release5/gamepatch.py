from pathlib import Path
w=Path(__file__).parent;src=w/'before/godot-demo/scripts';dst=w/'game/scripts';s=(src/'Player.gd').read_text('utf-8-sig');s=s.replace('var _landing :=', '''var grounded_legs: SkeletonModifier3D
var _landing :=''');s=s.replace('if animator:\n\t\tfor clip', '''if animator:
		animator.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
		var sk: Skeleton3D = model.find_children("*","Skeleton3D",true,false)[0]
		sk.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_PHYSICS
		var feet = preload("res://scripts/MilkFrogGrounding.gd").new()
		feet.name="GroundedFeet"; feet.actor=self; feet.mixer=animator; sk.add_child(feet); grounded_legs=feet
		for clip''');s=s.replace('func respawn() -> void:', '''func celebrate() -> void:
	if animator and animator.has_animation(&"Cheer"):
		animator.speed_scale=1.0
		animator.play(&"Cheer",.12)

func respawn() -> void:
	if grounded_legs: grounded_legs.call("release_contacts")''');(dst/'Player.gd').write_text(s,'utf-8');s=(src/'Main.gd').read_text('utf-8-sig').replace('cap.radius = 0.36','cap.radius = 0.32').replace('cap.height = 1.8','cap.height = 1.50').replace('col.position = Vector3(0, 0.9, 0)','col.position = Vector3(0, 0.75, 0)').replace('capsule.height = 1.8','capsule.height = 1.50').replace('capsule.radius = 0.36','capsule.radius = 0.32').replace('bm.position = Vector3(0, 0.9, 0)','bm.position = Vector3(0, 0.75, 0)').replace('\tui.show_result(title, body, _best_text(), win)','''	if win:
		player.celebrate()
		# Show the actual character before the result panel covers it. A restart
		# or menu transition cancels the delayed panel automatically.
		var cam_to_player: Vector3=camera.global_position-player.global_position
		player.rotation.y=atan2(-cam_to_player.x,-cam_to_player.z)
		ui.hud_root.hide()
		await get_tree().create_timer(1.40).timeout
		if state!=State.RESULT or not won: return
	ui.show_result(title, body, _best_text(), win)''');(dst/'Main.gd').write_text(s,'utf-8');s=(src/'PondLevel.gd').read_text('utf-8-sig');a=s.index('\tfor mi: MeshInstance3D in p.find_children');b=s.index('\tfor child in p.get_children():',a);(dst/'PondLevel.gd').write_text(s[:a]+s[b:],'utf-8')
