extends "res://modes/Mode.gd"
## 青荷踏浪：暮色霞光下的立体巨荷跳台攀登。
## 沿旋转荷叶与弹性金叶一路腾跃至三层莲心阁之巅，摘取金冠天莲。

var pads: Array = []
var bounce_cd := 0.0
var summit_node: Area3D
var summit_pos := Vector3(0, 17.8, 0)
var checkpoint_pos := Vector3(0, 1.1, -31)
var checkpoint_idx := 0
var pearls_got := 0
var total_pearls := 10
var falls := 0
var max_alt := 0.0
var speed_buff := 0.0

func setup(ctx, config):
	super(ctx, config)
	player.set_collision_mask_value(2, true)
	player.set_platform_floor_layers(1)
	intro_text = '踏上弹性金叶腾空而起　·　收集晨露明珠，登顶莲心阁摘取金冠天莲'
	checkpoint_pos = vec(cfg.spawn)
	summit_pos = vec(cfg.summit)

	# Build 14 handcrafted ascending lotus pads spiraling around the grand pagoda
	for i in cfg.pads.size():
		var spec = cfg.pads[i]
		var base_pos := Vector3(spec.pos[0], spec.pos[1], spec.pos[2])
		var radius: float = float(spec.r)
		var kind: String = spec.kind  # 'normal', 'bounce', 'moving', 'checkpoint'
		var body := AnimatableBody3D.new()
		body.sync_to_physics = false
		body.collision_layer = 2
		body.collision_mask = 0
		add_child(body)
		body.position = base_pos

		var col := CollisionShape3D.new()
		var sh := CylinderShape3D.new()
		sh.radius = radius
		sh.height = 0.22
		col.shape = sh
		body.add_child(col)

		var hue := '5d9c6e'
		if kind == 'bounce':
			hue = 'd9a94c'
		elif kind == 'checkpoint':
			hue = '4c9e8b'
		elif kind == 'moving':
			hue = '6eb07a'
		kit.piece(body, 'cyl', Vector3.ZERO, Vector3(radius * 2.0, 0.22, radius * 2.0), hue)
		# Rim petal & glowing center emblem
		if kind == 'bounce':
			kit.piece(body, 'tor', Vector3.UP * 0.14, Vector3(radius * 0.85, 0.28, radius * 0.85), '+ffd26e')
			kit.piece(body, 'ell', Vector3.UP * 0.15, Vector3(0.55, 0.22, 0.55), '+fff0a8')
		elif kind == 'checkpoint':
			kit.piece(body, 'tor', Vector3.UP * 0.13, Vector3(radius * 0.92, 0.24, radius * 0.92), '+7ee8c4')
			kit.piece(body, 'cyl', Vector3(radius * 0.72, 0.75, 0), Vector3(0.14, 1.35, 0.14), '78563f')
			kit.piece(body, 'ell', Vector3(radius * 0.72, 1.52, 0), Vector3(0.36, 0.44, 0.36), '+80f2c8')
		else:
			kit.piece(body, 'ell', Vector3.UP * 0.10, Vector3(0.36, 0.14, 0.36), 'b7cc7e')

		pads.append({
			'body': body,
			'base': base_pos,
			'r': radius,
			'kind': kind,
			'index': i,
			'amp': float(spec.get('amp', 1.4)),
			'phase': float(i) * 0.85,
			'bounce_v': float(spec.get('bounce_v', 13.8)),
		})

	# Place 10 glowing Dewdrop Pearls along the ascent
	total_pearls = cfg.pearls.size()
	for i in total_pearls:
		item(i, vec(cfg.pearls[i]), 'hidden')

	# Grand Summit Golden Crown Lotus hovering high above the pagoda spire!
	summit_node = item(999, summit_pos, 'hidden')
	summit_node.scale = Vector3.ONE * 1.65
	kit.piece(summit_node, 'tor', Vector3.ZERO, Vector3(1.45, 0.35, 1.45), '+ffe07a')
	var glow := OmniLight3D.new()
	glow.light_color = Color('ffd978')
	glow.light_energy = 3.2
	glow.omni_range = 14.0
	summit_node.add_child(glow)

	# Summit standing lotus deck right underneath the Golden Crown Lotus
	var top_body := StaticBody3D.new()
	add_child(top_body)
	top_body.position = summit_pos + Vector3.DOWN * 1.15
	var top_col := CollisionShape3D.new()
	var top_sh := CylinderShape3D.new()
	top_sh.radius = 2.6
	top_sh.height = 0.28
	top_col.shape = top_sh
	top_body.add_child(top_col)
	kit.piece(top_body, 'cyl', Vector3.ZERO, Vector3(5.2, 0.28, 5.2), '579468')
	kit.piece(top_body, 'tor', Vector3.UP * 0.16, Vector3(2.45, 0.32, 2.45), '+ffd778')
	kit.flush()

func on_pickup(id, source):
	if id == 999:
		level.score = pearls_got + 10
		collected(source)
		level._end_round(true)
		return
	pearls_got += 1
	level.score = pearls_got
	speed_buff = 4.0
	player.speed_boost = 1.24
	level.time_left += 2.0
	player.stamina = 100.0
	collected(source)
	level.ui.toast('晨露明珠 %d / %d　·　+2 秒 · 轻身提速' % [pearls_got, total_pearls], 1.6)

func tick(dt):
	super(dt)
	bounce_cd = maxf(0.0, bounce_cd - dt)
	speed_buff = maxf(0.0, speed_buff - dt)
	player.speed_boost = 1.24 if speed_buff > 0.0 else 1.0
	max_alt = maxf(max_alt, player.position.y)

	if is_instance_valid(summit_node):
		summit_node.rotation.y = active_age * 1.1

	player.on_leaf = false
	for p in pads:
		var b: AnimatableBody3D = p.body
		var before := b.position
		var t: float = active_age
		var occupied: bool = (
			player.is_on_floor()
			and absf(player.position.y - (b.position.y + 0.11)) < 0.35
			and Vector2(player.position.x - b.position.x, player.position.z - b.position.z).length() < p.r + 0.25
		)
		player.on_leaf = player.on_leaf or occupied
		if p.kind == 'moving':
			b.position = p.base + Vector3(cos(t * 0.95 + p.phase) * p.amp, sin(t * 1.4 + p.phase) * 0.28, sin(t * 0.95 + p.phase) * p.amp * 0.7)
		else:
			b.position = p.base + Vector3(0.0, sin(t * 1.6 + p.phase) * 0.09 - (0.08 if occupied else 0.0), 0.0)

		if occupied and player.locked_time <= 0.0 and not Input.is_key_pressed(KEY_SPACE):
			player.position += b.position - before

		# Golden spring-bounce pad launches MilkFrog smoothly skyward!
		if occupied and p.kind == 'bounce' and bounce_cd <= 0.0:
			bounce_cd = 0.42
			player.velocity.y = p.bounce_v
			player.squash(true, 1.2)
			level.audio.play('jump', -4, 1.28)
			level.camera.shake(0.12)
			level.ui.toast('金叶弹跃！', 0.9)

		# Checkpoint unlock (generous vertical clearance so jumping over the pad also lights the shrine!)
		var near_cp: bool = (
			p.kind == 'checkpoint'
			and p.index + 1 > checkpoint_idx
			and absf(player.position.y - b.position.y) < 1.35
			and Vector2(player.position.x - b.position.x, player.position.z - b.position.z).length() < p.r + 0.35
		)
		if near_cp:
			checkpoint_idx = p.index + 1
			checkpoint_pos = p.base + Vector3.UP * 0.55
			level.audio.play('pickup', -6, 1.12)
			level.ui.toast('已点亮空中驿站　·　失足将在此处复归', 2.0)

	# Forgiving recovery if player falls into water after climbing past checkpoint
	if checkpoint_idx > 0 and player.position.y < 0.32 and player.is_on_floor():
		falls += 1
		var seg_k := checkpoint_idx
		seg_fail_counts[seg_k] = int(seg_fail_counts.get(seg_k, 0)) + 1
		level.ripple(player.position)
		level.audio.play('land', -8)
		player.global_position = checkpoint_pos
		player.velocity = Vector3.ZERO
		level.ui.toast('落水复归空中驿站', 1.3)

func get_falls() -> int:
	return falls

func has_secret_stamp() -> bool:
	return pearls_got >= total_pearls

func failure_hint() -> String:
	var worst_seg := 1
	var worst_cnt := 0
	for k in seg_fail_counts.keys():
		if int(seg_fail_counts[k]) > worst_cnt:
			worst_cnt = int(seg_fail_counts[k])
			worst_seg = int(k)
	if worst_cnt > 0:
		return "第 %d 驿站段落水最多（%d 次），建议踏稳金叶再起跳" % [worst_seg, worst_cnt]
	return "已攀至 %.1f m，优先借金色弹簧叶跃升更省时" % max_alt

func points():
	return pearls_got * 10 + (100 if level.won else 0)

func grade():
	var score_val: float = level.time_left / float(cfg.time_limit) + 0.03 * pearls_got
	if score_val >= 0.48 and falls == 0:
		return 'S'
	return 'A' if score_val >= 0.30 else 'B' if score_val >= 0.14 else 'C'

func readout():
	var dist_top := roundi(player.position.distance_to(summit_pos))
	var tip := '距金冠天莲 %d 米　·　最高 %.1f m' % [dist_top, max_alt]
	if speed_buff > 0.0:
		tip = '晨露轻身中 (%.1fs)　·　距顶 %d 米' % [speed_buff, dist_top]
	return ['明珠 %d / %d' % [pearls_got, total_pearls], '海拔 %.1f m' % maxf(0.0, player.position.y), tip]

func summary():
	return '登顶金冠天莲　·　晨露明珠 %d / %d　·　得分 %d' % [pearls_got, total_pearls, points()]
