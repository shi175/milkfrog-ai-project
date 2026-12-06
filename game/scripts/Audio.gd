extends Node
## 极简音频管理：一组播放器轮转播音效 + 一条循环 BGM
## 音频文件由 tools/gen_audio.mjs 程序化合成，没有任何外部素材。

const SFX := {
 "bird":"res://audio/bird.wav","breath":"res://audio/breath.wav",
 "pickup": "res://audio/sfx_pickup.wav",
 "jump": "res://audio/sfx_jump.wav",
 "land": "res://audio/sfx_land.wav",
 "win": "res://audio/sfx_win.wav",
 "lose": "res://audio/sfx_lose.wav",
 "click": "res://audio/sfx_click.wav",
}

var _streams := {}
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _bgm: AudioStreamPlayer
var _bgm_wanted := false

func _ready() -> void:
 for key in SFX.keys():
  var path: String = SFX[key]
  if ResourceLoader.exists(path):
   _streams[key] = load(path)

 for i in 6:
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

func play(key: String, volume_db: float = 0.0, pitch: float = 1.0) -> void:
 if not _streams.has(key):
  return
 var p := _voices[_next]
 _next = (_next + 1) % _voices.size()
 p.stream = _streams[key]
 p.volume_db = volume_db
 p.pitch_scale = pitch
 p.play()

func start_bgm() -> void:
 _bgm_wanted = true
 for id in layers: layers[id].stop();layers[id].volume_db=-60;layers[id].play()
 if _bgm.stream != null and not _bgm.playing:
  _bgm.play()

func stop_bgm() -> void:
 _bgm_wanted = false
 for id in layers: layers[id].stop()
 for v in _voices:v.stop()
 _bgm.stop()

func set_bgm_speed(pitch: float) -> void:
 _bgm.pitch_scale = pitch

func _on_bgm_finished() -> void:
 if _bgm_wanted:
  _bgm.play()
var layers={}
func setup_layers():
 for id in ['tension','victory','insects','water']:
  var a=AudioStreamPlayer.new();add_child(a);a.stream=load('res://audio/pond_'+id+'.wav');a.stream.loop_mode=AudioStreamWAV.LOOP_FORWARD;a.stream.loop_end=int(a.stream.get_length()*a.stream.mix_rate);a.volume_db=-60.;layers[id]=a
func mix_layers(urgent,height,dt):
 for id in ['tension','insects','water']:
  var target=(-18. if urgent else -60.) if id=='tension' else (-10. if id=='insects' else linear_to_db(lerpf(.5,.2,clampf(height/4.,0.,1.))));layers[id].volume_db=move_toward(layers[id].volume_db,target,dt*36.)
func finish(win):
 stop_bgm();if win:layers.victory.volume_db=-11.;layers.victory.play();play('win',-6.)
