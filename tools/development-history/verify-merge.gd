extends SceneTree

var game
var p
var frame := 0
var failed := false
var seen := {}
var paused_at := 0.0
var paused_time := 0.0
var jumped := 0
var landed := 0

func _initialize() -> void:
	game = load("res://main.tscn").instantiate()
	root.add_child(game)

func check(cond: bool, label_: String) -> void:
	print("CHECK ", label_, " = ", cond)
	if not cond: failed = true

func key(k: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = k
	e.physical_keycode = k
	e.pressed = down
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func _physics_process(_dt: float) -> bool:
	if not is_instance_valid(game):
		quit(6 if failed else 0)
		return false
	if p == null:
		p = game.get_node_or_null("Player")
		if p == null: return false
	frame += 1
	if frame>=256 and frame<352 and (frame-256)%8==0:
		p.global_position = game.collectibles[(frame-256)/8].global_position - Vector3.UP*.55
	if p.animator:
		seen[String(p.animator.assigned_animation)] = true
	else:
		check(false,"animator missing")
		quit(5)
		return false
	match frame:
		5:
			check(game.state==0 and game.ui.menu_root.visible,"menu")
			check(game.audio!=null and p.walk_speed==5.5 and p.sprint_speed==9.5,"existing player tuning/audio")
			check(game.collectibles.size()==12 and game.collectibles[11].position.y>5.0,"tier pickups")
			p.jumped.connect(func(): jumped+=1)
			p.landed.connect(func(_v): landed+=1)
			game.ui.start_pressed.emit()
		45: key(KEY_D,true)
		75: key(KEY_SHIFT,true)
		95: key(KEY_SPACE,true)
		98: key(KEY_SPACE,false)
		104:
			key(KEY_D,false)
			key(KEY_SHIFT,false)
		185: key(KEY_E,true)
		188: key(KEY_E,false)
		200: key(KEY_ESCAPE,true)
		201: key(KEY_ESCAPE,false)
		204:
			paused_at = p.animator.current_animation_position
			paused_time = game.time_left
		215:
			check(game.state==2 and game.ui.pause_root.visible and is_equal_approx(p.animator.current_animation_position,paused_at) and is_equal_approx(game.time_left,paused_time),"pause freezes timer and pose")
			game.ui.resume_pressed.emit()
		225:
			check(game.state==1 and p.animator.speed_scale>0.0,"resume")
			p.global_position = game.collectibles[0].global_position - Vector3.UP*.5
		235:
			check(game.score==1,"pickup collision and score")
			game.best_elapsed = 0.0 # No writes to the user save during this check.
			game.time_left = .002
		242:
			check(game.state==3 and game.ui.result_root.visible and not game.won,"timeout result")
			game.ui.restart_pressed.emit()
		250:
			print("RESTART VALUES ", game.score," / ",game.collectibles.size()," time=",game.time_left," state=",game.state," spawn=",p.spawn_point," at=",p.position)
			check(game.score==0 and game.collectibles.size()==12 and game.time_left>74.0,"restart")
		354:
			check(game.state==3 and game.score==12 and game.won,"all pickups win")
			check(jumped>0 and landed>0,"jump/land signals")
			for k in ["Idle","Walk","Run","Jump","Land","Wave"]: check(seen.has(k),k)
			print("RESULT ", "FAILED" if failed else "OK")
		460:
			game.queue_free()
	return false
