from pathlib import Path
w=Path(__file__).parent;src=w/'before/godot-demo';dst=w/'game';
def read(n):return (src/n).read_text('utf-8-sig')
def put(n,s):(dst/n).write_text(s,encoding='utf-8')
def lower(s):
 for n in ('Jump','Land','Walk','Run','Wave','Idle','Cheer','Laugh'):s=s.replace('"'+n+'"','"'+n.lower()+'"')
 return s
s=lower(read('scripts/Player.gd'));s=s.replace('walk_speed := 5.5','walk_speed := 1.8').replace('sprint_speed := 9.5','sprint_speed := 3.4').replace('_clip(&"walk", 1.45)','_clip(&"walk", 1.93)').replace('_clip(&"run", 1.7)','_clip(&"run", 2.02)');s=s.replace(', KEY_1: &"LotusSway"','').replace(', KEY_3: &"CheekPoint"','');s=s.replace('var _landing :=', '''var pickup_layer: SkeletonModifier3D
var _pending_pickup := false
var _landing :=''');s=s.replace('if not EMOTES.has(e.keycode)', 'if _pending_pickup or (pickup_layer and pickup_layer.get("clock")>=0): return\n\tif not EMOTES.has(e.keycode)');s=s.replace('for clip in [&"idle",', '''var gather=preload("res://scripts/MilkFrogPickup.gd").new()
		gather.name="PickupGesture";gather.actor=self;gather.mixer=animator;sk.add_child(gather);pickup_layer=gather
		for clip in [&"idle",''');s=s.replace('func set_motion_state(','''func play_pickup(source:Node3D) -> void:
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

func set_motion_state(''');s=s.replace('if resting:\n','if resting:\n\t\t_clear_pickup()\n');s=s.replace('func celebrate() -> void:\n','func celebrate() -> void:\n\t_clear_pickup()\n');s=s.replace('func respawn() -> void:\n','func respawn() -> void:\n\t_clear_pickup()\n');s=s.replace('if not on_floor:\n\t\t\t_waving','if not on_floor:\n\t\t\tif pickup_layer: pickup_layer.call("clear_pose")\n\t\t\t_waving');s=s.replace('elif dir.length_squared() > 0.001:', '''elif _pending_pickup:
			_begin_pickup(self)
		elif dir.length_squared() > 0.001:
			if pickup_layer and pickup_layer.get("full"): pickup_layer.call("clear_pose")''');s=s.replace('elif not _waving or not animator.is_playing():','elif animator.assigned_animation==&"pickup" and animator.is_playing():\n\t\t\tpass\n\t\telif not _waving or not animator.is_playing():');put('scripts/Player.gd',s)
s=read('scripts/Main.gd').replace('if score >= TOTAL:\n\t\t_end_round(true)','if score >= TOTAL:\n\t\t_end_round(true)\n\telse:\n\t\tplayer.play_pickup(_c)');put('scripts/Main.gd',s);s=lower(read('scripts/MilkFrogGrounding.gd'));s=s.replace('var checked_steps := 0','var last_ankle: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]\nvar checked_steps := 0');s=s.replace('last_error[side]=absf(sk.to_global(final.origin).y-sk.to_global(goal).y);','last_ankle[side]=sk.to_global(final.origin);last_error[side]=absf(last_ankle[side].y-sk.to_global(goal).y);');put('scripts/MilkFrogGrounding.gd',s)
s=read('scripts/UI.gd').replace('1 举手摆动    2 大笑    3 点脸','2 大笑    碰花自动拾取').replace('1 摆动 / 2 大笑 / 3 点脸','2 大笑    碰花自动拾取');put('scripts/UI.gd',s)
