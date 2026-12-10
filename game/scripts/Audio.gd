extends Node
## 音频管理：轮转 SFX + 循环 BGM + 动态分层环境音 + 连击升调 + 主音量控制

const SFX := {
	"bird": "res://audio/bird.wav",
	"breath": "res://audio/breath.wav",
	"pickup": "res://audio/sfx_pickup.wav",
	"jump": "res://audio/sfx_jump.wav",
	"land": "res://audio/sfx_land.wav",
	"win": "res://audio/sfx_win.wav",
	"lose": "res://audio/sfx_lose.wav",
	"click": "res://audio/sfx_click.wav",
	"laugh": "res://audio/sfx_laugh.wav",
	"flop": "res://audio/sfx_flop.wav",
	"gasp": "res://audio/sfx_gasp.wav",
	"stamp": "res://audio/sfx_stamp.wav",
}

var _streams := {}
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _bgm: AudioStreamPlayer
var _bgm_wanted := false
var layers := {}
var master_volume := 1.0

func _ready() -> void:
	for key in SFX.keys():
		var path: String = SFX[key]
		if ResourceLoader.exists(path):
			_streams[key] = load(path)

	for i in 8:
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		add_child(p)
		_voices.append(p)

	_bgm = AudioStreamPlayer.new()
	_bgm.volume_db = -15.0
	add_child(_bgm)
	if ResourceLoader.exists("res://audio/bgm_loop.wav"):
		var s: AudioStream = load("res://audio/bgm_loop.wav")
		if s is AudioStreamWAV:
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_begin = 0
			s.loop_end = int(s.get_length() * float(s.mix_rate))
		_bgm.stream = s
	_bgm.finished.connect(_on_bgm_finished)
	setup_layers()

func set_master_volume(val: float) -> void:
	master_volume = clampf(val, 0.0, 1.0)
	var bus_idx := AudioServer.get_bus_index("Master")
	if bus_idx >= 0:
		AudioServer.set_bus_mute(bus_idx, master_volume <= 0.01)
		AudioServer.set_bus_volume_db(bus_idx, linear_to_db(maxf(master_volume, 0.001)))

func play(key: String, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	if not _streams.has(key):
		return
	var p := _voices[_next]
	_next = (_next + 1) % _voices.size()
	p.stream = _streams[key]
	p.volume_db = volume_db
	p.pitch_scale = pitch
	p.play()

func play_pickup_combo(combo: int) -> void:
	# Plan 1 §2.4: +1 semitone per consecutive pickup up to +12 semitones (1 octave)
	var steps := clampi(combo, 0, 12)
	var pitch := pow(2.0, float(steps) / 12.0)
	play("pickup", -5.0, pitch)

func start_bgm() -> void:
	_bgm_wanted = true
	for id in layers:
		layers[id].stop()
		layers[id].volume_db = -60.0
		layers[id].play()
	if _bgm.stream != null and not _bgm.playing:
		_bgm.play()

func stop_bgm() -> void:
	_bgm_wanted = false
	for id in layers:
		layers[id].stop()
	for v in _voices:
		v.stop()
	_bgm.stop()

func set_bgm_speed(pitch: float) -> void:
	_bgm.pitch_scale = pitch

func _on_bgm_finished() -> void:
	if _bgm_wanted:
		_bgm.play()

func setup_layers() -> void:
	for id in ["tension", "victory", "insects", "water"]:
		var a := AudioStreamPlayer.new()
		add_child(a)
		a.stream = load("res://audio/pond_" + id + ".wav")
		a.stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		a.stream.loop_end = int(a.stream.get_length() * a.stream.mix_rate)
		a.volume_db = -60.0
		layers[id] = a

func mix_layers(urgent: bool, height: float, dt: float) -> void:
	for id in ["tension", "insects", "water"]:
		var target := (-18.0 if urgent else -60.0) if id == "tension" else (-10.0 if id == "insects" else linear_to_db(lerpf(0.5, 0.2, clampf(height / 4.0, 0.0, 1.0))))
		layers[id].volume_db = move_toward(layers[id].volume_db, target, dt * 36.0)

func finish(win: bool) -> void:
	stop_bgm()
	if win:
		layers.victory.volume_db = -11.0
		layers.victory.play()
		play("win", -6.0)
