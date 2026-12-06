extends Area3D
var mode
var item_id
var kind='flower'
var taken=false
var base_y=0.
var phase=0.
var linger=0.
func _ready():phase=position.x*.28;body_entered.connect(_on_body_entered)
func _process(dt):
 if not mode or mode.level.state!=mode.level.State.PLAY:return
 rotation.y+=dt*1.22;position.y=base_y+.075*sin(mode.active_age*1.8+phase)
 linger-=dt
 if linger<=0. and not taken and (kind=='hidden' or mode.player.carry_count<3):
  linger=.15
  if overlaps_body(mode.player):_on_body_entered(mode.player)
func _on_body_entered(body):
 if not mode or taken or body!=mode.player or not body.active or mode.level.state!=mode.level.State.PLAY:return
 if mode.can_take(item_id,kind):mode.on_pickup(item_id,self)
func burst(kit):
 var ps=CPUParticles3D.new();ps.amount=14;ps.lifetime=.8;ps.one_shot=true;ps.explosiveness=.98;ps.direction=Vector3.UP;ps.spread=58.;ps.initial_velocity_min=1.8;ps.initial_velocity_max=2.6;ps.gravity=Vector3.DOWN*2.;ps.angular_velocity_min=-155;ps.angular_velocity_max=155;ps.scale_amount_min=.045;ps.scale_amount_max=.1;ps.mesh=kit.shape('ell');ps.material_override=kit.material('+efadac');mode.add_child(ps);ps.global_position=global_position;ps.emitting=true;ps.finished.connect(ps.queue_free)
