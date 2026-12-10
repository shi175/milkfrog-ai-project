extends SceneTree
## Captures live 1280x720 Vulkan screenshots of all V3 chapters + new 'laugh' & 'laugh_flop' close-ups
## + records real Godot Performance monitors (FPS, frame_ms, draw_calls, objects) per mode for the report!

func _initialize() -> void:
	call_deferred("_run")

func _shot(path: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_viewport().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
	var err := img.save_png(ProjectSettings.globalize_path(path))
	print("V3_SHOT ", path, " err=", err)

func _sample_perf(mode_id: String) -> Dictionary:
	var fps_sum := 0.0
	var ft_sum := 0.0
	var dc_sum := 0.0
	var prim_sum := 0.0
	var n := 20
	for _i in n:
		await process_frame
		fps_sum += Performance.get_monitor(Performance.TIME_FPS)
		ft_sum += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
		dc_sum += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		prim_sum += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
	return {
		"mode": mode_id,
		"fps": roundf(fps_sum / n * 10.0) / 10.0,
		"process_ms": roundf(ft_sum / n * 100.0) / 100.0,
		"draw_calls": roundi(dc_sum / n),
		"primitives": roundi(prim_sum / n),
	}

func _run() -> void:
	var g = load("res://main.tscn").instantiate()
	root.add_child(g)
	await create_timer(0.8).timeout

	# 1. Main Menu (V3 with difficulty, cosmetics wardrobe, stamp passport, embedded OFL fonts)
	await _shot("res://shots/v3/menu.png")

	# 2. All 6 gameplay chapters + real performance profiling
	var perf_rows := []
	for id in ["send", "race", "night", "launch", "hop", "catch"]:
		await g.stage_chapter_photo(id)
		var pm := await _sample_perf(id)
		perf_rows.append(pm)
		print("PERF ", JSON.stringify(pm))
		await _shot("res://shots/v3/%s.png" % id)

	# 3. MilkFrog V3 Emote Close-ups: 'laugh' (Lotus Hat) & 'laugh_flop' (Golden Bell flat on back!)
	await g.stage_chapter_photo("laugh")
	await _shot("res://shots/v3/laugh.png")

	await g.stage_chapter_photo("laugh_flop")
	await _shot("res://shots/v3/laugh_flop.png")

	# 3b. V4.0 9:16 Vertical Studio Showcase Mode
	await g.stage_chapter_photo("studio")
	await _shot("res://shots/v3/studio.png")
	g.exit_studio_mode()
	await create_timer(0.25).timeout

	# 4. Result screen with S-rank seal + AI Assist note
	g.select_mode("send")
	await create_timer(0.6).timeout
	g.score = 12
	g.elapsed = 74.5
	g.time_left = 35.5
	g._end_round(true)
	await create_timer(1.8, true, false, true).timeout
	await _shot("res://shots/v3/result.png")

	# Save real performance measurements for AI report
	var pf := FileAccess.open(ProjectSettings.globalize_path("res://shots/v3/perf_metrics.json"), FileAccess.WRITE)
	if pf:
		pf.store_string(JSON.stringify(perf_rows, "  "))

	g.audio.stop_bgm()
	await create_timer(0.35).timeout
	g.queue_free()
	await process_frame
	await process_frame
	print("ALL_V3_SHOTS_AND_PERF_DONE")
	quit(0)
