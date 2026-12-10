extends Node
## 机器学习驱动交互模块（纯 GDScript 推理，零外部运行时依赖）：
## 1. 逻辑回归自适应难度（res://data/ml_difficulty_model.json）+ user://telemetry.csv 埋点
## 2. ε-greedy 上下文赌博机动态提示教练（user://bandit_hints.json）
## 3. 2×32 MLP 神经网络策略前向推理（智能苍鹭追击 + 行为克隆竞速对手舟）

const DIFF_MODEL_PATH := "res://data/ml_difficulty_model.json"
const AGENTS_MODEL_PATH := "res://data/ml_agents_policy.json"
const TELEMETRY_PATH := "user://telemetry.csv"
const BANDIT_PATH := "user://bandit_hints.json"

var diff_model: Dictionary = {}
var agents_model: Dictionary = {}

var adaptive_enabled := true
var diff_mult := 1.0
var last_pred_win := 0.65
var last_adjust_note := ""

# Contextual Bandit (ε-greedy) Dynamic Hint Coach
const HINT_ARMS := ["directional", "mechanical", "pacing"]
var bandit_q := {"directional": 0.5, "mechanical": 0.5, "pacing": 0.5}
var bandit_n := {"directional": 1, "mechanical": 1, "pacing": 1}
var _active_arm := ""
var _hint_timer := 0.0
var _stall_timer := 0.0
var _cam_spin_accum := 0.0
var _last_pos := Vector3.ZERO
var _last_cam_yaw := 0.0
var _hint_cd := 0.0
var _last_score := 0

func _ready() -> void:
	_load_models()
	_load_bandit()

func _load_models() -> void:
	if FileAccess.file_exists(DIFF_MODEL_PATH):
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(DIFF_MODEL_PATH))
		if parsed is Dictionary:
			diff_model = parsed
	if FileAccess.file_exists(AGENTS_MODEL_PATH):
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(AGENTS_MODEL_PATH))
		if parsed is Dictionary:
			agents_model = parsed

func _load_bandit() -> void:
	if FileAccess.file_exists(BANDIT_PATH):
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(BANDIT_PATH))
		if parsed is Dictionary and parsed.has("q") and parsed.has("n"):
			bandit_q = parsed.q
			bandit_n = parsed.n

func _save_bandit() -> void:
	var f := FileAccess.open(BANDIT_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify({"q": bandit_q, "n": bandit_n}))

func sigmoid(z: float) -> float:
	return 1.0 / (1.0 + exp(-clampf(z, -18.0, 18.0)))

func predict_win_prob(mode_id: String, pickups_per_min: float, hits: int, falls: int, max_seg_fails: int, elapsed_ratio: float, cur_diff: float) -> float:
	if diff_model.is_empty():
		return 0.65
	var mode_base: float = float(diff_model.get("mode_base_diff", {}).get(mode_id, 0.2))
	var raw := [pickups_per_min, float(hits), float(falls), float(max_seg_fails), elapsed_ratio, cur_diff, mode_base]
	var means: Array = diff_model.get("scaler_mean", [])
	var scales: Array = diff_model.get("scaler_scale", [])
	var weights: Array = diff_model.get("weights", [])
	var z: float = float(diff_model.get("intercept", 0.0))
	for i in mini(raw.size(), weights.size()):
		var mu: float = float(means[i]) if i < means.size() else 0.0
		var sd: float = float(scales[i]) if i < scales.size() else 1.0
		var x_std: float = (raw[i] - mu) / maxf(sd, 1e-6)
		z += float(weights[i]) * x_std
	return sigmoid(z)

func record_and_adapt(mode_id: String, elapsed: float, time_limit: float, score: int, hits: int, falls: int, max_seg_fails: int, won: bool, preset: String, skip_io := false) -> String:
	var elapsed_ratio := clampf(elapsed / maxf(time_limit, 30.0), 0.1, 1.0)
	var ppm := clampf(float(maxi(score, 1)) / maxf(elapsed / 60.0, 0.15), 0.5, 22.0)
	var p_win := predict_win_prob(mode_id, ppm, hits, falls, max_seg_fails, elapsed_ratio, diff_mult)
	last_pred_win = p_win

	# 1. Append telemetry row to user://telemetry.csv (unless QA/shot mode)
	if not skip_io:
		var exists := FileAccess.file_exists(TELEMETRY_PATH)
		var f := FileAccess.open(TELEMETRY_PATH, FileAccess.READ_WRITE if exists else FileAccess.WRITE)
		if f:
			if not exists:
				f.store_line("mode,elapsed,hits,falls,pickups_per_min,max_seg_fails,won,diff_mult,preset,pred_p")
			else:
				f.seek_end()
			f.store_line("%s,%.2f,%d,%d,%.3f,%d,%d,%.3f,%s,%.4f" % [
				mode_id, elapsed, hits, falls, ppm, max_seg_fails, 1 if won else 0, diff_mult, preset, p_win
			])

	# 2. Between-round Flow Zone adaptation (cap <= +-15%, target P(win) in [0.60, 0.70])
	if preset != "auto" or not adaptive_enabled:
		last_adjust_note = ""
		return ""

	var low: float = float(diff_model.get("flow_target_low", 0.60))
	var high: float = float(diff_model.get("flow_target_high", 0.70))
	var mid: float = float(diff_model.get("flow_target_mid", 0.65))
	var max_step: float = float(diff_model.get("max_step", 0.15))
	var min_d: float = float(diff_model.get("min_diff_mult", 0.75))
	var max_d: float = float(diff_model.get("max_diff_mult", 1.30))

	var old_d := diff_mult
	var step := 0.0
	if p_win < low or not won:
		step = -minf(max_step, maxf(0.05, (mid - p_win) * 0.45))
	elif p_win > high and won:
		step = minf(max_step, (p_win - mid) * 0.45)
	diff_mult = clampf(diff_mult + step, min_d, max_d)

	if absf(diff_mult - old_d) >= 0.01:
		var dir_txt := "略微放宽" if diff_mult < old_d else "适度增强"
		last_adjust_note = "AI 助力模式已调整（%s至 ×%.2f · 预测心流胜率 %d%%）" % [dir_txt, diff_mult, roundi(p_win * 100.0)]
	else:
		last_adjust_note = "AI 助力模式稳定心流区间（难度 ×%.2f · 预测胜率 %d%%）" % [diff_mult, roundi(p_win * 100.0)]
	return last_adjust_note

# ==============================================================================
# Contextual Bandit (ε-greedy) Dynamic Hint Coach
# ==============================================================================

func reset_round_coach(pos: Vector3, cam_yaw: float, score: int) -> void:
	_last_pos = pos
	_last_cam_yaw = cam_yaw
	_last_score = score
	_stall_timer = 0.0
	_cam_spin_accum = 0.0
	_hint_cd = 7.0
	_active_arm = ""
	_hint_timer = 0.0

func tick_hint_coach(dt: float, mode_id: String, pos: Vector3, cam_yaw: float, score: int, seg_fails: int) -> String:
	_hint_cd = maxf(0.0, _hint_cd - dt)
	var moved := pos.distance_to(_last_pos)
	_last_pos = pos
	var yaw_delta := absf(wrapf(cam_yaw - _last_cam_yaw, -180.0, 180.0))
	_last_cam_yaw = cam_yaw

	# Reward active hint if player scored or moved meaningfully within 8s
	if _active_arm != "":
		_hint_timer += dt
		if score > _last_score:
			_update_bandit(_active_arm, 1.0)
			_active_arm = ""
		elif _hint_timer >= 8.0:
			_update_bandit(_active_arm, 0.25 if moved > 0.1 else 0.0)
			_active_arm = ""
	_last_score = score

	if moved < 0.025 * (dt * 60.0):
		_stall_timer += dt
	else:
		_stall_timer = maxf(0.0, _stall_timer - dt * 1.5)
	_cam_spin_accum = lerpf(_cam_spin_accum, yaw_delta, clampf(dt * 3.0, 0.0, 1.0))

	var stuck := (_stall_timer >= 6.5) or (seg_fails >= 2) or (_cam_spin_accum > 12.0 and _stall_timer >= 3.0)
	if stuck and _hint_cd <= 0.0:
		_stall_timer = 0.0
		_hint_cd = 16.0
		var arm := _select_bandit_arm()
		_active_arm = arm
		_hint_timer = 0.0
		return _format_hint(mode_id, arm)
	return ""

func _select_bandit_arm() -> String:
	if randf() < 0.18:
		return HINT_ARMS[randi() % HINT_ARMS.size()]
	var best_arm := HINT_ARMS[0]
	var best_q := -1.0
	for a in HINT_ARMS:
		var q: float = float(bandit_q.get(a, 0.5))
		if q > best_q:
			best_q = q
			best_arm = a
	return best_arm

func _update_bandit(arm: String, reward: float) -> void:
	var n: int = int(bandit_n.get(arm, 1)) + 1
	var q: float = float(bandit_q.get(arm, 0.5))
	bandit_n[arm] = n
	bandit_q[arm] = q + (reward - q) / float(n)
	_save_bandit()

func _format_hint(mode_id: String, arm: String) -> String:
	match mode_id:
		"hop":
			if arm == "directional": return "智能提示：顺金色弹簧叶螺旋上行，可直达莲心阁顶！"
			if arm == "mechanical": return "智能提示：踏上发光金叶无需按跳即可自动高跃"
			return "智能提示：在移动青荷上稳住节奏，贴近边缘再起跳"
		"send":
			if arm == "directional": return "智能提示：跟随发光暖灯与石阶即可快速回亭交花"
			if arm == "mechanical": return "智能提示：按住 Shift 冲刺搬运，满 3 朵先回亭更稳"
			return "智能提示：避开苍鹭视野扇区，或趁它转身时加速通过"
		"night":
			if arm == "directional": return "智能提示：发光青灯芦荡是安全隐蔽点"
			if arm == "mechanical": return "智能提示：按 Ctrl 蹲伏藏进芦荡，按 F 投石引开苍鹭"
			return "智能提示：先运送 2–3 只萤火回巢，降低自身发光警戒"
		"race":
			if arm == "directional": return "智能提示：穿过青灯门可 +2 秒，岔口按 W 可走近路"
			if arm == "mechanical": return "智能提示：临近木桩按 Space 跃过，直道按 Shift 划水"
			return "智能提示：贴近航道中心线可保持最高顺流航速"
		"launch":
			if arm == "directional": return "智能提示：观察水面落点光标变为绿色十字后再松开空格"
			if arm == "mechanical": return "智能提示：起飞后按一次 A 或 D 可在空中微调落点"
			return "智能提示：留意风向箭头，逆风适当多蓄 0.15 秒"
		"catch":
			if arm == "directional": return "智能提示：优先追逐五彩灵珠，可触发 6 秒磁吸狂热！"
			if arm == "mechanical": return "智能提示：按 Q 或右键发动蛙跃疾冲，快速衔接连击"
			return "智能提示：保持 5 秒内连续捕获即可维持 ×2.5 以上倍率"
	return "智能提示：调整视角观察周围发光地标前进"

# ==============================================================================
# Pure GDScript 2x32 MLP Neural Policy Forward Inference
# ==============================================================================

func _mlp_forward(net: Dictionary, x: Array) -> Array:
	if net.is_empty() or not net.has("layers"):
		return []
	var h: Array = x
	var layers: Array = net.layers
	for li in layers.size():
		var W: Array = layers[li].W  # shape [in_dim][out_dim]
		var b: Array = layers[li].b  # shape [out_dim]
		var out_dim := b.size()
		var nxt := []
		nxt.resize(out_dim)
		var is_last := (li == layers.size() - 1)
		for j in out_dim:
			var acc: float = float(b[j])
			for i in mini(h.size(), W.size()):
				acc += float(h[i]) * float(W[i][j])
			nxt[j] = acc if is_last else tanh(acc)
		h = nxt
	return h

func infer_heron(tier: String, rel_x: float, rel_z: float, dist_norm: float, player_spd_norm: float, in_refuge: float, patrol_dist_norm: float) -> Array:
	var pol: Dictionary = agents_model.get("heron_policy", {}).get(tier, {})
	return _mlp_forward(pol, [rel_x, rel_z, dist_norm, player_spd_norm, in_refuge, patrol_dist_norm])

func infer_race_rival(tier: String, lat_norm: float, gate_side: float, gate_dist_norm: float, obs_side: float, obs_dist_norm: float) -> Array:
	var pol: Dictionary = agents_model.get("race_rival_policy", {}).get(tier, {})
	return _mlp_forward(pol, [lat_norm, gate_side, gate_dist_norm, obs_side, obs_dist_norm])
