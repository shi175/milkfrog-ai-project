extends CharacterBody3D
## 第三人称角色：相机相对移动 + 重力 + 跳跃（含土狼时间/跳跃缓冲）+ 掉落重生
## active = false 时完全不响应输入（菜单/暂停/结算）

signal jumped
signal landed(fall_speed: float)

@export var walk_speed := 2.0
@export var sprint_speed := 4.2
@export var jump_height := 1.6
@export var gravity := 24.0
@export var coyote_time := 0.12
@export var jump_buffer := 0.12

var camera: Camera3D
var model: Node3D
var spawn_point := Vector3.ZERO
var active := false

var _coyote := 0.0
var _buffer := 0.0
var _prev_space := false
var _was_on_floor := true
var _fall_speed := 0.0
var animator: AnimationPlayer
var grounded_legs: SkeletonModifier3D
var pickup_layer: SkeletonModifier3D
var _pending_pickup := false
var _landing := 0.0
var _waving := false

@export var launch_gravity:=12.0
var carry_count=0
var stamina=100.
var on_leaf=false
var tired=false
var crouch=false
var special=false
var sprinting=false
var locked_time=0.
var shove=Vector3.ZERO
var pose_tween:Tween
var speed_boost := 1.0
var dash_time := 0.0
var dash_dir := Vector3.ZERO
func knock(dir):locked_time=.4;shove=dir*3.;velocity.y=.9;on_leaf=false
func dash_impulse(dir: Vector3) -> void:
 dash_time = 0.24
 dash_dir = dir.normalized()
 velocity.y = maxf(velocity.y, 3.6)
 squash(true, 1.05)
 if animator and animator.has_animation(&"dash"):
  animator.play(&"dash", 0.06, 1.5)
func squash(up,amount):
 if not model:return
 if pose_tween:pose_tween.kill()
 model.scale=Vector3(.94,1.12,.94) if up else Vector3.ONE.lerp(Vector3(1.10,.88,1.10),amount);pose_tween=create_tween();pose_tween.tween_property(model,'scale',Vector3.ONE,.12 if up else .16).set_trans(Tween.TRANS_SINE)
func _clip(name_: StringName, rate := 1.0) -> void:
 if animator and animator.assigned_animation != name_:
  animator.play(name_, 0.09, rate)
 elif animator and name_ in [&"walk",&"run"] and absf(animator.get_playing_speed()-rate)>.02:
  animator.play(name_,0.,rate)

const EMOTES := { KEY_E: &"wave", KEY_2: &"laugh", KEY_3: &"cheer" }

func _unhandled_key_input(e: InputEvent) -> void:
 if not active or not (e is InputEventKey) or not e.pressed or e.echo: return
 if _pending_pickup or (pickup_layer and pickup_layer.get("clock")>=0): return
 if not EMOTES.has(e.keycode) or animator == null: return
 if not is_on_floor() or Vector2(velocity.x,velocity.z).length() > 0.01 or _landing > 0.0: return
 var gesture: StringName = EMOTES[e.keycode]
 if not animator.has_animation(gesture): return
 _waving = true
 animator.play(gesture, 0.13, 1.0)

func _ready() -> void:
 spawn_point = global_position
 if model:
  var players := model.find_children("*", "AnimationPlayer", true, false)
  if not players.is_empty(): animator = players[0] as AnimationPlayer
 if animator:
  animator.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
  var sk: Skeleton3D = model.find_children("*","Skeleton3D",true,false)[0]
  sk.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_PHYSICS
  var feet = preload("res://scripts/MilkFrogGrounding.gd").new()
  feet.name="GroundedFeet"; feet.actor=self; feet.mixer=animator; sk.add_child(feet); grounded_legs=feet
  var gather=preload("res://scripts/MilkFrogPickup.gd").new()
  gather.name="PickupGesture";gather.actor=self;gather.mixer=animator;sk.add_child(gather);pickup_layer=gather
  for clip in [&"idle", &"walk", &"run"]:
   animator.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
  _clip(&"idle")

func play_pickup(source:Node3D) -> void:
 if not active or not pickup_layer: return
 _waving=false
 if not is_on_floor():
  # Cache the display pieces while the collected Area still exists.
  pickup_layer.call("take",source,false)
  pickup_layer.call("clear_pose")
  _pending_pickup=true
  return
 _begin_pickup(source)

func _begin_pickup(source:Node3D) -> void:
 _pending_pickup=false
 var standing:=Vector2(velocity.x,velocity.z).length()<.08
 if standing:
  animator.play(&"pickup",.07)
  animator.seek(0.,true)
 pickup_layer.call("take",source,standing)

func _clear_pickup() -> void:
 _pending_pickup=false
 if pickup_layer: pickup_layer.call("clear_pose")

func set_motion_state(frozen: bool, resting: bool) -> void:
 if not animator: return
 animator.speed_scale = 0.0 if frozen else 1.0
 if resting:
  _clear_pickup()
  _waving = false
  _landing = 0.0
  _clip(&"idle")

func celebrate() -> void:
 _clear_pickup()
 if animator and animator.has_animation(&"cheer"):
  animator.speed_scale=1.0
  animator.play(&"cheer",.12)

func respawn() -> void:
 _clear_pickup()
 if grounded_legs: grounded_legs.call("release_contacts")
 global_position = spawn_point
 velocity = Vector3.ZERO
 _waving = false
 _landing = 0.0
 _clip(&"idle")

func _physics_process(delta: float) -> void:
 if special:return
 if not active:
  velocity.x = 0.0
  velocity.z = 0.0
  if not is_on_floor():
   velocity.y -= gravity * delta
  move_and_slide()
  _prev_space = Input.is_key_pressed(KEY_SPACE)
  return

 if locked_time>0.:
  locked_time-=delta;velocity.x=shove.x;velocity.z=shove.z;velocity.y-=gravity*delta;move_and_slide();return
 if dash_time>0.:
  dash_time-=delta;velocity.x=dash_dir.x*9.8;velocity.z=dash_dir.z*9.8;velocity.y-=gravity*delta;move_and_slide()
  rotation.y = lerp_angle(rotation.y, atan2(-dash_dir.x, -dash_dir.z), 1.0 - exp(-20.0 * delta))
  return
 # ---- 输入 ----
 var ix := 0.0
 var iz := 0.0
 if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
  ix += 1.0
 if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
  ix -= 1.0
 if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
  iz += 1.0
 if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
  iz -= 1.0

 var input := Vector2(ix, iz)
 if input.length() > 1.0:
  input = input.normalized()

 # ---- 相机相对方向 ----
 var fwd := Vector3.FORWARD
 var right := Vector3.RIGHT
 if camera != null:
  fwd = -camera.global_transform.basis.z
  fwd.y = 0.0
  fwd = fwd.normalized()
  right = camera.global_transform.basis.x
  right.y = 0.0
  right = right.normalized()

 var dir := fwd * input.y + right * input.x
 if dir.length() > 0.001:
  dir = dir.normalized()

 # ---- 水平速度 ----
 if tired and stamina>=40.:tired=false
 sprinting=Input.is_key_pressed(KEY_SHIFT) and not tired and not crouch and carry_count==0 and dir.length_squared()>.01
 stamina=clampf(stamina+delta*(-30. if sprinting else 40. if on_leaf else 25.),0.,100.)
 if sprinting and stamina<20.:tired=true;sprinting=false;get_parent().audio.play('breath',-8);get_parent().ui.toast('慢走喘口气，再冲刺');squash(false,.8)
 var speed:float=(1.1 if crouch else walk_speed*.92 if carry_count>0 else sprint_speed if sprinting else walk_speed)*speed_boost
 if not pose_tween or not pose_tween.is_running():model.scale=model.scale.lerp(Vector3(1.04,.74,1.04) if crouch else Vector3.ONE,clampf(delta*10.,0.,1.))
 velocity.x = dir.x * speed
 velocity.z = dir.z * speed

 # ---- 跳跃：土狼时间 + 缓冲 ----
 var space := Input.is_key_pressed(KEY_SPACE)
 if space and not _prev_space:
  _buffer = jump_buffer
 _prev_space = space

 if is_on_floor():
  _coyote = coyote_time
  if velocity.y < 0.0:
   velocity.y = -0.1
 else:
  _coyote = maxf(0.0, _coyote - delta)
  velocity.y -= gravity * delta

 _buffer = maxf(0.0, _buffer - delta)
 if _buffer > 0.0 and _coyote > 0.0:
  velocity.y = sqrt(2.0 * gravity * jump_height)
  _buffer = 0.0
  _coyote = 0.0
  jumped.emit()

 _fall_speed = velocity.y
 move_and_slide()

 # ---- 落地反馈 ----
 var on_floor := is_on_floor()
 if animator:
  if not on_floor:
   if pickup_layer: pickup_layer.call("clear_pose")
   _waving = false
   _landing = 0.0
   _clip(&"jump")
  elif not _was_on_floor and _fall_speed < -2.0:
   _landing = 0.20
   _clip(&"land", 1.35)
  elif _landing > 0.0:
   _landing -= delta
  elif _pending_pickup:
   _begin_pickup(self)
  elif dir.length_squared() > 0.001:
   if pickup_layer and pickup_layer.get("full"): pickup_layer.call("clear_pose")
   _waving = false
   if speed == sprint_speed: _clip(&"run", 2.50)
   else: _clip(&"walk", 2.15 * speed / walk_speed)
  elif animator.assigned_animation==&"pickup" and animator.is_playing():
   pass
  elif not _waving or not animator.is_playing():
   _waving = false
   _clip(&"idle")
 if on_floor and not _was_on_floor and _fall_speed < -5.0:
  landed.emit(-_fall_speed)
 _was_on_floor = on_floor

 # ---- 朝向 ----
 if dir.length() > 0.001:
  var target_yaw := atan2(-dir.x, -dir.z)
  rotation.y = lerp_angle(rotation.y, target_yaw, 1.0 - exp(-16.0 * delta))

 # ---- 掉出去就重生 ----
 if global_position.y < -30.0:
  respawn()

