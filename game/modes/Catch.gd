extends "res://modes/Mode.gd"
## 锦鲤戏莲：华灯初上时的街机狂欢挑战。
## 收集漂浮河灯、跃水锦鲤与五彩灵珠，连击倍增分数，按 Q 或右键蛙跃疾冲！

const TARGET_SCORE := 180
const INSTANT_WIN_SCORE := 300

var target_score := TARGET_SCORE
var combo := 0
var combo_timer := 0.0
var fever_timer := 0.0
var dash_cd := 0.0
var prev_dash := false
var caught_count := 0
var next_uid := 1
var spawn_timer := 0.0
var rng := RandomNumberGenerator.new()
var active_meta: Dictionary = {}  # id -> {kind, base, phase, speed, amp}

func setup(ctx, config):
	super(ctx, config)
	rng.seed = 20261209
	var tier: String = level.get_ai_tier() if level.has_method("get_ai_tier") else "medium"
	target_score = 140 if tier == "easy" else 230 if tier == "hard" else TARGET_SCORE
	intro_text = '华灯夜宴　·　连采河灯与跃水锦鲤，按 Q / 右键蛙跃冲刺，达 %d 分通关' % target_score
	lamp_light(Vector3(0, 6.8, 0))
	for p0 in [Vector3(-17, 3.6, -17), Vector3(17, 3.6, -17), Vector3(17, 3.6, 17), Vector3(-17, 3.6, 17)]:
		lamp_light(p0)

	# 2 lively patrolling festival herons
	heron([Vector3(-15, 2.8, -15), Vector3(15, 2.8, -15), Vector3(15, 2.8, 15)])
	heron([Vector3(15, 3.6, 15), Vector3(-15, 3.6, 15), Vector3(-15, 3.6, -15)])

	# Spawn initial wave of golden lanterns, leaping koi, and 1 rainbow spirit pearl
	for i in 7:
		_spawn_one('koi' if i % 3 == 0 else 'lantern')
	_spawn_one('spirit')
	kit.flush()

func _pick_spot() -> Vector3:
	var pool: Array = cfg.spawns
	var idx := rng.randi_range(0, pool.size() - 1)
	var p: Vector3 = vec(pool[idx])
	# Avoid overlapping an existing item too closely
	for k in items:
		if items[k].position.distance_to(p) < 2.2:
			p += Vector3(rng.randf_range(-2.2, 2.2), 0.0, rng.randf_range(-2.2, 2.2))
			break
	return p

func _spawn_one(kind: String) -> void:
	var id := next_uid
	next_uid += 1
	var pos := _pick_spot()
	var a := Area3D.new()
	a.set_script(preload('res://scripts/Collectible.gd'))
	add_child(a)
	a.position = pos
	a.base_y = pos.y
	a.mode = self
	a.item_id = id
	a.kind = kind
	var col := CollisionShape3D.new()
	var sh := SphereShape3D.new()
	sh.radius = 1.05 if kind == 'spirit' else 0.90
	col.shape = sh
	a.add_child(col)
	items[id] = a
	level.collectibles.append(a)

	if kind == 'lantern':
		kit.piece(a, 'cyl', Vector3.DOWN * 0.16, Vector3(0.42, 0.12, 0.42), '8d4230')
		kit.piece(a, 'ell', Vector3.UP * 0.12, Vector3(0.46, 0.58, 0.46), '+ffd078')
		kit.piece(a, 'tor', Vector3.UP * 0.12, Vector3(0.40, 0.12, 0.40), '*e8bd64')
	elif kind == 'koi':
		kit.piece(a, 'ell', Vector3.ZERO, Vector3(0.34, 0.28, 0.96), '+ff7b47')
		kit.piece(a, 'cone', Vector3(0, 0, 0.56), Vector3(0.32, 0.42, 0.10), '+ffd278', Vector3(PI / 2.0, 0, 0))
		kit.piece(a, 'tor', Vector3.ZERO, Vector3(0.65, 0.16, 0.65), '+ffc170')
	else:
		# Rainbow Spirit Pearl (high score + Fever speed boost!)
		kit.piece(a, 'ell', Vector3.ZERO, Vector3(0.56, 0.56, 0.56), '+9cf7ff')
		kit.piece(a, 'tor', Vector3.ZERO, Vector3(0.88, 0.18, 0.88), '+ff9ce3')
		kit.piece(a, 'tor', Vector3.ZERO, Vector3(0.88, 0.18, 0.88), '+ffe47a', Vector3(PI / 2.0, 0, 0))
		var ps := CPUParticles3D.new()
		ps.amount = 10
		ps.lifetime = 0.75
		ps.mesh = kit.shape('ell')
		ps.material_override = kit.material('+a8f6ff')
		ps.gravity = Vector3.UP * 0.5
		ps.scale_amount_min = 0.04
		ps.scale_amount_max = 0.09
		a.add_child(ps)

	active_meta[id] = {
		'kind': kind,
		'base': pos,
		'phase': rng.randf_range(0.0, TAU),
		'amp': 0.95 if kind == 'koi' else 0.35,
	}

func _combo_mult() -> float:
	if combo >= 8: return 3.0
	if combo >= 5: return 2.5
	if combo >= 3: return 2.0
	if combo >= 2: return 1.5
	return 1.0

func on_pickup(id, source):
	var meta = active_meta.get(id, {'kind': 'lantern'})
	var kind: String = meta.kind
	active_meta.erase(id)
	caught_count += 1
	combo = (combo + 1) if combo_timer > 0.0 else 1
	combo_timer = 5.5

	var base_pts := 15
	if kind == 'koi':
		base_pts = 25
	elif kind == 'spirit':
		base_pts = 50
		fever_timer = 6.0
		player.stamina = 100.0

	var gained := roundi(base_pts * _combo_mult())
	level.score += gained
	player.play_pickup(source)
	collected(source)

	if level.audio.has_method("play_pickup_combo"):
		level.audio.play_pickup_combo(combo)
	else:
		var pitch := minf(1.55, 0.95 + combo * 0.07)
		level.audio.play('pickup', -4, pitch)
	if kind == 'spirit':
		level.ui.toast('五彩灵珠 +%d 分！疾风狂热 6 秒（自动吸珠）' % gained, 2.0)
	elif combo >= 2:
		level.ui.toast('%d 连击 ×%.1f　·　+%d 分' % [combo, _combo_mult(), gained], 1.2)
	else:
		level.ui.toast(('跃水锦鲤' if kind == 'koi' else '祈福河灯') + ' +%d 分' % gained, 1.0)

	# Immediately replenish to keep festival lively
	if items.size() < 8:
		_spawn_one('spirit' if caught_count % 6 == 0 else ('koi' if rng.randf() < 0.42 else 'lantern'))

	if level.score >= INSTANT_WIN_SCORE:
		level._end_round(true)

func hurt(b):
	hits += 1
	hurt_cd = 1.2
	b.cd = 6.5
	combo = 0
	combo_timer = 0.0
	level.score = maxi(0, level.score - 15)
	player.knock(b.dir)
	level.camera.shake(0.40)
	level.audio.play('land', -4)
	level.ui.toast('被苍鹭冲散连击　−15 分', 1.4)

func tick(dt):
	super(dt)
	combo_timer = maxf(0.0, combo_timer - dt)
	if combo_timer <= 0.0:
		combo = 0
	fever_timer = maxf(0.0, fever_timer - dt)
	dash_cd = maxf(0.0, dash_cd - dt)
	player.speed_boost = 1.38 if fever_timer > 0.0 else 1.0

	# Frog lunge dash on Q key or Right Mouse Button!
	var dash_pressed := Input.is_key_pressed(KEY_Q) or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
	if dash_pressed and not prev_dash and dash_cd <= 0.0:
		dash_cd = 2.4
		var fwd: Vector3 = -level.camera.global_basis.z
		fwd.y = 0.0
		if fwd.length_squared() < 0.001:
			fwd = -player.global_basis.z
		player.dash_impulse(fwd.normalized())
		level.audio.play('jump', -5, 1.35)
		level.ripple(player.position)
		level.ui.toast('蛙跃疾冲！', 0.7)
	prev_dash = dash_pressed

	# Animate leaping koi arcs and magnetize nearby collectibles during Fever!
	for id in items.keys():
		var a = items[id]
		var meta = active_meta.get(id)
		if meta == null:
			continue
		if meta.kind == 'koi':
			var arc := absf(sin(active_age * 2.1 + meta.phase))
			a.base_y = meta.base.y + arc * meta.amp
			a.rotation.y = active_age * 1.4 + meta.phase
		elif meta.kind == 'spirit':
			a.base_y = meta.base.y + 0.45 * sin(active_age * 2.8 + meta.phase)
		if fever_timer > 0.0 and a.position.distance_to(player.position + Vector3.UP * 0.7) < 6.2:
			a.position = a.position.move_toward(player.position + Vector3.UP * 0.7, 9.5 * dt)
			a.base_y = a.position.y

	# Periodic wave replenishment
	spawn_timer += dt
	if spawn_timer >= 3.5 and items.size() < 9:
		spawn_timer = 0.0
		_spawn_one('koi' if rng.randf() < 0.45 else 'lantern')

	think_birds(dt)

	# When timer expires: clear if >= target_score!
	if level.time_left <= 0.05 and level.state == level.State.PLAY:
		level._end_round(level.score >= target_score)

func points():
	return level.score

func grade():
	if level.score >= 300: return 'S'
	if level.score >= 240: return 'A'
	if level.score >= target_score: return 'B'
	return 'C'

func has_secret_stamp() -> bool:
	return level.score >= 300

func failure_hint() -> String:
	if hits >= 2:
		return "被苍鹭打断连击 %d 次，可用 Q 蛙跃拉开距离" % hits
	return "本局 %d / %d 分，多抓五彩灵珠触发磁吸狂热更容易破关" % [level.score, target_score]

func readout():
	var left := '连击 ×%.1f' % _combo_mult() if combo >= 2 else ('疾风 %.1fs' % fever_timer if fever_timer > 0.0 else '蛙跃就绪 (Q)')
	if dash_cd > 0.0 and combo < 2 and fever_timer <= 0.0:
		left = '蛙跃冷却 %.1fs' % dash_cd
	var tip := '目标 %d 分（300 分 S 级）　·　按 Q / 右键蛙跃冲刺' % target_score
	if level.score >= target_score:
		tip = '已达通关线！冲刺 300 分 S 级　·　已捕 %d 件' % caught_count
	return [left, '%d 分' % level.score, tip]

func summary():
	return '华灯总分 %d　·　捕获 %d 件　·　受击 %d' % [level.score, caught_count, hits]
