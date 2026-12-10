extends SceneTree
var fail_count := 0
var folder := "user://face_motion_verification/"
func ck(ok:bool,label:String):
	print("PASS " if ok else "FAIL ",label)
	if not ok: fail_count+=1
func _initialize():call_deferred("run")
func shot(name:String):
	await RenderingServer.frame_post_draw
	ck(root.get_texture().get_image().save_png(folder+name)==OK,"screenshot "+name)
func run():
	DirAccess.make_dir_recursive_absolute(folder)
	var g=load("res://main.tscn").instantiate();root.add_child(g)
	await create_timer(.6).timeout
	var p=g.player
	ck(p.animator != null,"Player animation binding")
	for mi in p.model.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null or mi.mesh.get_surface_count()<2:continue
		var eye_mat=mi.get_surface_override_material(1)
		var center:Vector2=RenderingServer.shader_get_parameter_default(eye_mat.shader.get_rid(), "eye_uv_center")
		var uvs:PackedVector2Array=mi.mesh.surface_get_arrays(1)[Mesh.ARRAY_TEX_UV]
		var bounds=Rect2(uvs[0],Vector2.ZERO)
		for uv in uvs:bounds=bounds.expand(uv)
		ck(bounds.has_point(center),"eye shader center lies inside imported eye UV island")
		ck(center.distance_to(bounds.get_center())<0.001,"eye shader center matches glTF V coordinate")
	ck(is_equal_approx(p.animator.get_animation("laugh").length,5.5),"laugh 5.5 seconds")
	ck(is_equal_approx(p.animator.get_animation("laugh_flop").length,7.75),"laugh_flop 7.75 seconds")
	for name in ["idle","walk","run","jump","land","pickup","cheer","wave","dash","laugh","laugh_flop"]:ck(p.animator.has_animation(name),"retained "+name)
	await g.stage_chapter_photo("laugh")
	p.apply_cosmetic("none")
	await create_timer(1.6).timeout
	ck(p._waving and p._emote_name==&"laugh","laugh continues into head-hold phase")
	await shot("新版Demo抱头狂笑.png")
	await create_timer(2.4).timeout
	ck(not p._waving,"laugh returns to gameplay")
	p.play_emote(&"laugh_flop")
	await create_timer(4.85).timeout
	ck(p._emote_sfx_stage==3,"flop impact effects synchronized at frame 112")
	await shot("新版Demo笑倒动作.png")
	await create_timer(3.3).timeout
	ck(not p._waving,"laugh_flop returns to gameplay")
	ck(p.global_position.is_finite(),"player remains valid")
	p.animator.play("idle")
	p.animator.seek(0.0,true)
	p.animator.pause()
	await create_timer(.2).timeout
	await shot("新版Demo睁眼核验.png")
	g.queue_free();await process_frame;await process_frame
	print("FACE_MOTION_DEMO failures=",fail_count);quit(1 if fail_count else 0)
