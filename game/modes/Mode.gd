extends Node3D
var level
var player
var cfg
var kit
var intro_text=''
var items={}
var carried=[]
var hidden=0
var hits=0
var nectar=0
var birds=[]
var active_age=0.
var stones=3
var last_stone=false
var hurt_cd=0.
var cooldown_hint=0.
var night=false
var last_tier=0
var seg_fail_counts: Dictionary = {}

func get_falls() -> int:
 return 0

func get_max_seg_fails() -> int:
 var m := 0
 for v in seg_fail_counts.values():
  m = maxi(m, int(v))
 return m

func failure_hint() -> String:
 if hits >= 3:
  return "被苍鹭拦截 %d 次，建议多用掩体/蹲伏避开视野" % hits
 return "调整路线节奏，善用冲刺与提示再试一局"

func has_secret_stamp() -> bool:
 return hidden >= 3

func vec(a):
 return Vector3(a[0],a[1],a[2])

## 共享一局的上下文。关卡主控持有玩家和 HUD，各玩法持有本局生成的节点。
func setup(ctx,config):
 level=ctx
 cfg=config
 player=ctx.player
 kit=level.kit_type.new()
 add_child(kit)

func begin():
 pass

func tick(dt):
 active_age+=dt
 hurt_cd=maxf(0.,hurt_cd-dt)
 cooldown_hint=maxf(0.,cooldown_hint-dt)

func points():
 return level.score

func grade():
 return 'A' if level.time_left>=float(cfg.time_limit)*.25 else 'B' if level.time_left>=float(cfg.time_limit)*.1 else 'C'

func summary():
 return '%s　·　%d' % [cfg.name,points()]

func readout():
 return ['',str(level.score),'']

func finale():
 for b in birds:
  var bird=b.node
  var tw=create_tween()
  tw.tween_property(bird,'position',bird.position+Vector3(-8,12,10),1.)
 for f in level.garden:
  f.scale=Vector3.ONE*.65
  var tw=create_tween()
  tw.tween_property(f,'scale',Vector3(1.42,.84,1.42),.55)

func item(id,at,kind='flower'):
 var a=Area3D.new()
 a.set_script(preload('res://scripts/Collectible.gd'))
 add_child(a)
 a.position=at
 a.base_y=at.y
 a.mode=self
 a.item_id=id
 a.kind=kind
 var col=CollisionShape3D.new()
 var sh=SphereShape3D.new()
 sh.radius=.72
 col.shape=sh
 a.add_child(col)
 items[id]=a
 level.collectibles.append(a)
 if kind=='firefly':
  kit.piece(a,'ell',Vector3.ZERO,Vector3.ONE*.19,'+ebf672')
  var ps=CPUParticles3D.new()
  ps.amount=5
  ps.lifetime=.8
  ps.mesh=kit.shape('ell')
  ps.material_override=kit.material('+dcef77')
  ps.gravity=Vector3.UP*.12
  ps.scale_amount_min=.025
  ps.scale_amount_max=.075
  a.add_child(ps)
 else:
  kit.piece(a,'ell',Vector3.ZERO,Vector3(.34,.54,.34),'+ffd789' if kind=='hidden' else '+ffad9f')
  for j in 4:
   var v=Vector3(cos(j*PI/2),0,sin(j*PI/2))
   var o=kit.piece(a,'ell',v*.16,Vector3(.25,.55,.25),'eac35c' if kind=='hidden' else 'efa0ae')
   o.quaternion=Quaternion(Vector3.UP,(Vector3.UP+v*.45).normalized())
 return a

func can_take(_id,_kind):
 return true

func on_pickup(_id,_source):
 pass

## 拾取物同时登记在模式和主控中。回收时两处都要清理。
func collected(a):
 level.feedback(a.global_position)
 a.burst(kit)
 a.taken=true
 a.hide()
 items.erase(a.item_id)
 level.collectibles.erase(a)
 a.queue_free()

func lamp_light(at):
 var light=OmniLight3D.new()
 light.position=at
 light.light_color=Color('ffc37c')
 light.omni_range=7.
 light.light_energy=2.2
 add_child(light)

func heron(path):
 var n=Node3D.new()
 add_child(n)
 n.position=path[0]
 kit.piece(n,'ell',Vector3.ZERO,Vector3(.47,.47,1.24),'d4d7c6')
 kit.piece(n,'ell',Vector3(0,.35,-.52),Vector3(.16,.76,.19),'e1e2d2',Vector3(-.25,0,0))
 kit.piece(n,'ell',Vector3(0,.70,-.60),Vector3(.23,.20,.32),'f5ecd0')
 kit.piece(n,'cone',Vector3(0,.68,-.90),Vector3(.15,.55,.14),'ca9956',Vector3(-PI/2,0,0))
 var wings=[]
 for s in [-1,1]:
  wings.append(kit.piece(n,'ell',Vector3(s*.53,.04,.05),Vector3(1.14,.12,.58),'7e918c'))
  kit.piece(n,'cyl',Vector3(s*.10,-.19,.51),Vector3(.035,.65,.035),'8b8068',Vector3(-1.,0,0))
 birds.append({'node':n,'path':path,'i':1,'state':'patrol','timer':0.,'rest':0.,'cd':0.,'dir':Vector3.FORWARD,'dest':path[1],'wings':wings,'seen':0.,'origin':path[0],'step':1})

## 检测分距离、视角、遮挡三步。夜间携带萤火会扩大被发现的范围。
func seen(b):
 var n=b.node
 var eye=n.global_position+Vector3.UP*.62
 var dst=player.global_position+Vector3.UP*(.60 if player.crouch else 1.)
 var d=dst-eye
 var flat=Vector3(d.x,0,d.z)
 var diff_m: float = level.get_effective_diff_mult() if level.has_method("get_effective_diff_mult") else 1.0
 var reach=(14.*(1.+.18*carried.size()) if night else 18.) * clampf(diff_m, 0.78, 1.25)
 if flat.length()>reach or flat.length()<.001:
  return false
 if b.dir.dot(flat.normalized())<cos(deg_to_rad(30. if night else 45.)):
  return false
 var q=PhysicsRayQueryParameters3D.create(eye,dst,1,[player.get_rid()])
 return get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func bird_move(b,dest,speed,dt):
 var n=b.node
 var d=dest-n.position
 var f=Vector3(d.x,0,d.z)
 if f.length()>.025:
  b.dir=b.dir.slerp(f.normalized(),minf(1.,dt*3.5)).normalized()
  n.rotation.y=atan2(-b.dir.x,-b.dir.z)
 n.position=n.position.move_toward(dest,speed*dt)

func think_birds(dt):
 for b in birds:
  b.cd=maxf(0.,b.cd-dt)
  b.timer-=dt
  var n=b.node
  b.wings[0].rotation.z=.34*sin(active_age*9.)
  b.wings[1].rotation.z=-b.wings[0].rotation.z
  match b.state:
   'patrol':
    if b.rest>0:
     b.rest-=dt
    else:
     bird_move(b,b.path[b.i],3. if night else 2.6,dt)
     if n.position.distance_to(b.path[b.i])<.1:
      b.step=-1 if b.i==b.path.size()-1 else 1 if b.i==0 else b.step
      b.i+=b.step
      b.rest=1.5
    if night and b.cd<=0. and player.velocity.length()>.3:
     var noise_radius=(3.0 if player.crouch else 7.5)
     var offset=player.position-n.position
     offset.y=0.
     if offset.length()<noise_radius and offset.length()>.1:
      b.dir=b.dir.slerp(offset.normalized(),minf(.65,dt*1.7)).normalized()
    if b.cd<=0. and seen(b):
     b.state='warn'
     b.timer=1.2 if night else .8
     level.ui.toast('苍鹭发现了动静',1.)
     level.audio.play('bird',-10)
   'warn':
    n.rotation.x=-.14
    if not seen(b):
     b.state='patrol'
     n.rotation.x=0.
    elif b.timer<=0.:
     b.state='strike'
     b.dest=player.position+Vector3.UP*.75
     b.timer=6. if night else .6
   'strike':
    var chase_speed := (5.5 if night else 7.0)
    if level.has_method("get_effective_diff_mult"):
     chase_speed *= clampf(level.get_effective_diff_mult(), 0.82, 1.18)
    if night:
     b.dest=player.position+Vector3.UP*.75
    # 2x32 MLP Smart Heron interception steering blend at 10 Hz (0.10s)
    if level.get("ml") != null and level.ml.has_method("infer_heron") and int(active_age * 60.0) % 6 == 0:
     var tier: String = level.get_ai_tier() if level.has_method("get_ai_tier") else "medium"
     var rel: Vector3 = player.position - n.position
     var d_norm := clampf(Vector2(rel.x, rel.z).length() / 20.0, 0.0, 1.4)
     var p_spd := clampf(Vector2(player.velocity.x, player.velocity.z).length() / 4.5, 0.0, 1.0)
     var p_dist := clampf(n.position.distance_to(b.path[b.i]) / 22.0, 0.0, 1.2)
     var out: Array = level.ml.infer_heron(tier, clampf(rel.x / 20.0, -1.0, 1.0), clampf(rel.z / 20.0, -1.0, 1.0), d_norm, p_spd, 1.0 if player.crouch else 0.0, p_dist)
     if out.size() >= 3:
      b["ml_lead"] = Vector3(float(out[0]), 0.0, float(out[1])) * 1.8
    if night and b.has("ml_lead"):
     b.dest = player.position + Vector3.UP * 0.75 + b["ml_lead"]
    bird_move(b,b.dest,chase_speed,dt)
    if hurt_cd<=0. and n.position.distance_to(player.position+Vector3.UP*.75)<1.02:
     hurt(b)
     b.timer=0.
    if b.timer<=0.:
     b.state='return'
     b.timer=2.5
     b.origin=n.position
     b.dest=b.path[b.i]
     level.ripple(n.position)
   'return':
    n.rotation.x=0.
    n.position=b.origin.lerp(b.dest,clampf(1.-b.timer/2.5,0.,1.))
    if b.timer<=0.:
     b.state='patrol'
   'lure':
    bird_move(b,b.dest,3.,dt)
    if b.timer<=0.:
     b.state='patrol'

func hurt(b):
 hits+=1
 hurt_cd=1.0
 b.cd=6.
 player.knock(b.dir)
 level.camera.shake(.45)
 level.audio.play('land',-4)
 level.ui.toast('被苍鹭击中' if night else '苍鹭突袭　−6 秒')
 if not night:
  level.time_left=maxf(0.,level.time_left-6.)
 if carried.size():
  var id=carried.pop_back()
  var q=player.position+Vector3(b.dir.x,0,b.dir.z)*1.6
  if not night and q.y>1.3:
   # Find the nearest unobstructed patch of water, not a hardcoded respawn point.
   var found=false
   for radius in range(1,28):
    for i in 16:
     var a=i*TAU/16.
     var guess=q+Vector3(cos(a),0,sin(a))*radius
     var query=PhysicsRayQueryParameters3D.create(Vector3(guess.x,9,guess.z),Vector3(guess.x,-.4,guess.z),1,[player.get_rid()])
     var hit=get_world_3d().direct_space_state.intersect_ray(query)
     if not hit.is_empty() and hit.position.y<.15:
      q=Vector3(guess.x,0,guess.z)
      found=true
      break
    if found:
     break
  q.y=maxf(.85,q.y+.7)
  item(id,q,'firefly' if night else 'flower')
 player.carry_count=carried.size() if not night else 0
 if night and hits>=3:
  level._end_round(false)
