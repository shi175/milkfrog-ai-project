extends "res://modes/Mode.gd"
const Route = preload("res://scripts/RouteKit.gd")
const GATE_HALF_WIDTH := 1.0
var current_gates: Array = []
var gates_won := 0
var line=PackedVector3Array()
var dist=PackedFloat32Array()
var widths=PackedFloat32Array()
var total=0.
var along=0.
var side=0.
var steer=0.
var speed=0.
var boat
var falls=0
var checkpoint=0.
var stun=0.
var boost=0.
var jump=0.
var old_jump=false
var props=[]
var touched={}
var short=false
var sd=0.
var entrance=Vector3(-1.3,0,6.5)
var exit_pt=Vector3(-15,0,-2.2)
var entry_d=0.
var exit_d=0.
var snapdir=Vector3.BACK
var cut_used=false
const GHOST_PATH := "user://race_ghost.json"
var lane_mult := 1.0
var ghost_boat: Node3D
var ghost_samples: Array = []
var record_samples: Array = []
var record_timer := 0.0
var rival_boat: Node3D
var rival_along := 0.0
var rival_side := 0.0
var rival_jump := 0.0
var _rival_ai_cd := 0.0
var _rival_steer := 0.0
var _rival_boost := 0.0
var _rival_jump_cmd := -1.0

func cp(i):
 var q=cfg.spline[clampi(i,0,cfg.spline.size()-1)]
 return Vector3(q[0],0,q[1])

func curve(i,u):
 var b=cp(i)
 var c=cp(i+1)
 var a=cp(i-1) if i>0 else 2*b-c
 var d=cp(i+2) if i+2<cfg.spline.size() else 2*c-b
 var k=b.distance_to(a)**.5
 var l=c.distance_to(b)**.5
 var m=d.distance_to(c)**.5
 var t=k+u*l
 var a1=a.lerp(b,t/k)
 var a2=b.lerp(c,u)
 var a3=c.lerp(d,(t-k-l)/m)
 return a1.lerp(a2,t/(k+l)).lerp(a2.lerp(a3,(t-k)/(l+m)),u)

func near_dist(p):
 var val=1e10
 var at=0.
 for i in line.size():
  var x=line[i].distance_squared_to(p)
  if x<val:
   val=x
   at=dist[i]
 return at

func idx(s):
 return clampi(dist.bsearch(s)-1,0,dist.size()-2)

func sample(s):
 var i=idx(s)
 return line[i].lerp(line[i+1],clampf((s-dist[i])/(dist[i+1]-dist[i]),0,1))

func setup(ctx,config):
 super(ctx,config)
 intro_text='A / D 掌舵　·　Shift 划水　·　空格跳障　·　岔口按 W 抄近路'
 boat=kit.piece(self,'cyl',player.position,Vector3(1.7,.16,2.1),'7fae6e')
 for i in 11:
  for j in 35:
   var u=j/35.
   var pt=curve(i,u)
   if line.size():
    total+=pt.distance_to(line[-1])
   line.append(pt)
   dist.append(total)
   widths.append(lerpf(cfg.spline[i][3],cfg.spline[i+1][3],u))
 total+=line[-1].distance_to(cp(11))
 line.append(cp(11))
 dist.append(total)
 widths.append(8.)
 var prev=[]
 var rng=RandomNumberGenerator.new()
 rng.seed=612
 for i in range(0,line.size()-1,2):
  var f=(line[i+1]-line[i]).normalized()
  var r=f.cross(Vector3.UP)
  var edge=[]
  for k in [-1,1]:
   var at=line[i]+r*(widths[i]*.5+.2)*k
   edge.append(at)
   kit.put('ell',at+Vector3.DOWN*.06,Vector3(.65,.22,.85),'91af76')
   if i%8==0 or (dist[i]/total>.19 and dist[i]/total<.38):
    for j in 4:
     kit.put('cone',at+r*k*rng.randf_range(.1,1.4)+Vector3(rng.randf_range(-.4,.4),.75,rng.randf_range(-.4,.4)),Vector3(.14,rng.randf_range(1.0,2.2),.15),'97a16b')
  prev=edge
 for pr in cfg.props:
  var id=pr.id
  var at=vec(pr.pos)
  var off=near_dist(at)
  var f=(sample(off+.3)-sample(off-.3)).normalized()
  var n
  if id.begins_with('B'):
   n=kit.piece(self,'tor',at,Vector3.ONE*1.25,'+f5c576')
   n.quaternion=Quaternion(Vector3.UP,f)
  elif id.begins_with('O'):
   var k=(int(id.substr(1))-1)%3
   n=kit.piece(self,['cyl','ell','cyl'][k],at,[Vector3(.6,2.,.6),Vector3(1.65,.55,1.4),Vector3(1.1,.78,1.1)][k],['825b45','708962','8c9481'][k])
   if k==0:
    n.quaternion=Quaternion(Vector3.UP,f.cross(Vector3.UP))
  props.append({'id':id,'at':at,'d':off,'node':n})
 entry_d=near_dist(entrance)
 exit_d=near_dist(exit_pt)
 var axis=(exit_pt-entrance).normalized()
 for i in 15:
  var q=entrance.lerp(exit_pt,i/14.)
  for k in [-1,1]:
   kit.put('ell',q+axis.cross(Vector3.UP)*1.8*k,Vector3(.28,.11,.28),'edc887')
 for at in [Vector3(-4.7,.17,4.4),Vector3(-8.2,.17,2.2),Vector3(-11.6,.17,-.1)]:
  kit.put('cyl',at,Vector3(1.8,.4,1.8),'9a9e85')
 for f in [.68,.77]:
  var at=sample(total*f)
  var d=(sample(total*f+.2)-at).normalized()
  kit.put('box',at+Vector3.UP*.024,Vector3(5.2,.035,.6),'d5e0cc',Vector3(0,atan2(d.x,d.z),0))
 var bp=sample(total*.90)
 var bf=(sample(total*.90+.3)-bp).normalized()
 var yaw=atan2(bf.x,bf.z)
 kit.put('box',bp+Vector3.UP*2.7,Vector3(9,.5,2.4),'989e8c',Vector3(0,yaw,0))
 for k in [-1,1]:
  kit.put('box',bp+bf.cross(Vector3.UP)*3.65*k+Vector3.UP*1.2,Vector3(.8,2.5,2.3),'8b9486',Vector3(0,yaw,0))
 kit.pavilion(cp(11)+Vector3(0,0,3.8),2.15)
 for spec in cfg.current_gates:
  var km:float=total*spec[0]
  var forward:Vector3=(sample(km+.2)-sample(km-.2)).normalized()
  var right:=forward.cross(Vector3.UP)
  var offset:float=spec[1]*minf(1.8,widths[idx(km)]*.5-GATE_HALF_WIDTH-.15)
  var center:Vector3=sample(km)+right*offset
  Route.current_gate(kit,center,right,forward,GATE_HALF_WIDTH)
  current_gates.append({'d':km,'side':offset,'won':false})
 kit.flush()
 var dm: float = level.get_effective_diff_mult() if level.has_method("get_effective_diff_mult") else 1.0
 lane_mult = clampf(1.0 / dm, 0.85, 1.20)
 # Load Personal-Best Ghost Replay (Plan 1 §2.4)
 if FileAccess.file_exists(GHOST_PATH):
  var gp = JSON.parse_string(FileAccess.get_file_as_string(GHOST_PATH))
  if gp is Array and gp.size() >= 2:
   ghost_samples = gp
   ghost_boat = Node3D.new()
   add_child(ghost_boat)
   var gb_mesh := MeshInstance3D.new()
   var gcm := CylinderMesh.new()
   gcm.top_radius = 0.78; gcm.bottom_radius = 0.72; gcm.height = 0.16
   gb_mesh.mesh = gcm
   var gmat := StandardMaterial3D.new()
   gmat.albedo_color = Color(0.45, 0.92, 0.96, 0.42)
   gmat.emission_enabled = true
   gmat.emission = Color(0.35, 0.88, 0.95)
   gmat.emission_energy_multiplier = 0.9
   gmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
   gb_mesh.material_override = gmat
   ghost_boat.add_child(gb_mesh)
 # Spawn Behavioral-Cloning 2x32 MLP AI Rival Boat (Plan 1 §4)
 rival_boat = Node3D.new()
 add_child(rival_boat)
 kit.piece(rival_boat, 'cyl', Vector3.ZERO, Vector3(1.5, 0.16, 1.9), 'c95244')
 kit.piece(rival_boat, 'ell', Vector3.UP * 0.48, Vector3(0.42, 0.56, 0.42), 'f0c654')
 rival_along = 2.0
 rival_side = 0.5
 player.position=cp(0)+Vector3.UP*.27
 level.camera.yaw=180.

## 落水时回到最近检查点并重置侧移和跳跃。第三次落水触发失败。
func splash():
 falls+=1
 level.ripple(player.position)
 level.audio.play('land')
 level.ui.toast('落水　%d / 3　·　返回检查点'%falls)
 along=checkpoint
 short=false
 cut_used=checkpoint>entry_d
 side=0.
 jump=0.
 steer=0.
 stun=.45
 boost=0.
 if falls>=3:
  level._end_round(false)

## Optional time gates: misses cost nothing; revisiting a won gate cannot farm time.
func cross_gates(start: float, finish: float, offset: float) -> void:
 for gate in current_gates:
  if gate.won or not (start<gate.d and gate.d<=finish): continue
  if absf(offset-gate.side)>GATE_HALF_WIDTH: continue
  gate.won=true
  gates_won+=1
  level.time_left+=2.0
  level.audio.play('pickup',-8)
  level.ui.toast('顺流穿灯　+2 秒　·　%d / 3'%gates_won)

## along 为赛道弧长，side 为横向偏移。每一帧先求速度，再处理位移、障碍与终点。
func tick(dt):
 super(dt)
 stun=maxf(0.,stun-dt)
 boost=maxf(0.,boost-dt)
 var steering=float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A))
 steer=move_toward(steer,steering,dt*2./.35)
 var width=(3.6 if short else widths[idx(along)]) * lane_mult
 var paddle=Input.is_key_pressed(KEY_SHIFT) and player.stamina>0.5
 player.stamina=clampf(player.stamina+dt*(-25 if paddle else 25),0,100)
 var rate=clampf(width*.5-absf(side),0.,1.)
 speed=lerpf(1.6,3.2,rate)+(2.75 if paddle else 0.)+(2.5 if boost>0 else 0.)
 if absf(along-total*.68)<3 or absf(along-total*.77)<3:
  speed=maxf(speed,5.)
 var js=Input.is_key_pressed(KEY_SPACE)
 if js and not old_jump and jump<=0.:
  jump=.68
  level.audio.play('jump',-12)
 old_jump=js
 jump=maxf(0.,jump-dt)
 var h=1.4*sin(PI*jump/.68)
 var advance=(.4 if stun>0. else speed)*dt
 side+=steer*3.35*dt
 if not short and not cut_used and absf(along-entry_d)<2. and Input.is_key_pressed(KEY_W):
  short=true
  sd=0.
  side=0.
  cut_used=true
  level.ui.toast('近路　·　跳过三个石墩')
 var at
 var f
 if short:
  sd+=advance
  var length=entrance.distance_to(exit_pt)
  f=(exit_pt-entrance).normalized()
  at=entrance+f*sd
  for x in [4.1,8.2,12.25,length-.35]:
   if absf(sd-x)<.18 and h<.33:
    splash()
    return
  if sd>=length:
   short=false
   along=exit_d
   side=0.
 else:
  var before=along
  along=minf(total,along+advance)
  cross_gates(before,along,side)
  at=sample(along)
  f=(sample(minf(total,along+.16))-sample(maxf(0,along-.16))).normalized()
 if absf(side)>width*.5+.35:
  splash()
  return
 var pos=at+f.cross(Vector3.UP)*side
 boat.position=pos+Vector3.UP*(.12+h)
 boat.rotation.y=atan2(-f.x,-f.z)
 player.position=boat.position+Vector3.UP*.10
 player.rotation.y=boat.rotation.y
 player._clip(&'idle')
 level.camera.yaw=rad_to_deg(lerp_angle(deg_to_rad(level.camera.yaw),boat.rotation.y,1.-exp(-dt*5.)))
 for pr in props:
  if touched.has(pr.id):
   continue
  if pr.id.begins_with('C') and not short and along>=pr.d:
   touched[pr.id]=true
   checkpoint=pr.d
   continue
  if absf(along-pr.d)>4. or short:
   continue
  if Vector2(pos.x-pr.at.x,pos.z-pr.at.z).length()<(1.38 if pr.id.begins_with('B') else 1.02):
   if pr.id.begins_with('B'):
    boost=1.2
    touched[pr.id]=true
    pr.node.hide()
    level.feedback(pr.at)
   elif h<.52:
    touched[pr.id]=true
    stun=.4
    level.time_left=maxf(0,level.time_left-2)
    hits+=1
    level.camera.shake(.3)
    level.ui.toast('碰撞　罚时 2 秒')
 if along>=total-.01:
  level.score=1
  _save_ghost_if_best()
  level._end_round(true)
 _tick_ghost_and_rival(dt)

func _save_ghost_if_best() -> void:
 if OS.get_cmdline_user_args().has('--qa'):
  return
 var prev_t: float = float(level.records.get_value("modes/race", "best_time", 1e7))
 if level.elapsed < prev_t and record_samples.size() >= 4:
  var f := FileAccess.open(GHOST_PATH, FileAccess.WRITE)
  if f:
   f.store_string(JSON.stringify(record_samples))

func _tick_ghost_and_rival(dt: float) -> void:
 # Record current run for future ghost replay
 record_timer += dt
 if record_timer >= 0.20:
  record_timer = 0.0
  record_samples.append([roundf(active_age * 100.0) / 100.0, roundf(along * 100.0) / 100.0, roundf(side * 100.0) / 100.0])
 # Playback personal-best ghost boat
 if is_instance_valid(ghost_boat) and ghost_samples.size() >= 2:
  var gi := 0
  while gi < ghost_samples.size() - 2 and float(ghost_samples[gi + 1][0]) < active_age:
   gi += 1
  var s0: Array = ghost_samples[gi]
  var s1: Array = ghost_samples[gi + 1]
  var u := clampf((active_age - float(s0[0])) / maxf(float(s1[0]) - float(s0[0]), 0.001), 0.0, 1.0)
  var ga := lerpf(float(s0[1]), float(s1[1]), u)
  var gs := lerpf(float(s0[2]), float(s1[2]), u)
  var gat: Vector3 = sample(clampf(ga, 0.0, total))
  var gf: Vector3 = (sample(minf(total, ga + 0.2)) - sample(maxf(0.0, ga - 0.2))).normalized()
  ghost_boat.position = gat + gf.cross(Vector3.UP) * gs + Vector3.UP * 0.16
  ghost_boat.rotation.y = atan2(-gf.x, -gf.z)
 # Advance 2x32 MLP Behavioral-Cloning AI Rival Boat
 if is_instance_valid(rival_boat) and rival_along < total:
  var rw: float = widths[idx(rival_along)]
  var gate_s := 0.0
  var gate_d := 1.0
  for g in current_gates:
   if g.d > rival_along:
    gate_s = signf(float(g.side))
    gate_d = clampf((float(g.d) - rival_along) / 25.0, 0.0, 1.0)
    break
  var obs_s := 0.0
  var obs_d := 1.0
  for pr in props:
   if pr.id.begins_with("O") and float(pr.d) > rival_along and float(pr.d) - rival_along < 15.0:
    obs_d = clampf((float(pr.d) - rival_along) / 15.0, 0.0, 1.0)
    obs_s = 1.0 if pr.at.x > sample(rival_along).x else -1.0
    break
  # Throttle 2x32 MLP forward pass to 10 Hz (0.10s) for silky <0.1ms average CPU cost
  _rival_ai_cd -= dt
  if _rival_ai_cd <= 0.0 and level.get("ml") != null and level.ml.has_method("infer_race_rival"):
   _rival_ai_cd = 0.10
   var tier: String = level.get_ai_tier() if level.has_method("get_ai_tier") else "medium"
   var out: Array = level.ml.infer_race_rival(tier, clampf(rival_side / maxf(rw * 0.5, 1.0), -1.0, 1.0), gate_s, gate_d, obs_s, obs_d)
   if out.size() >= 3:
    _rival_steer = clampf(float(out[0]), -1.0, 1.0)
    _rival_boost = float(out[1])
    _rival_jump_cmd = float(out[2])
  var steer_cmd := _rival_steer
  var boost_cmd := _rival_boost
  var jump_cmd := _rival_jump_cmd
  var tier_spd := 3.6 if (level.has_method("get_ai_tier") and level.get_ai_tier() == "easy") else 4.9 if (level.has_method("get_ai_tier") and level.get_ai_tier() == "hard") else 4.25
  rival_along = minf(total, rival_along + (tier_spd + (0.9 if boost_cmd > 0.2 else 0.0)) * dt)
  rival_side = clampf(rival_side + steer_cmd * 2.2 * dt, -rw * 0.36, rw * 0.36)
  if jump_cmd > 0.35 and rival_jump <= 0.0:
   rival_jump = 0.55
  rival_jump = maxf(0.0, rival_jump - dt)
  var rat: Vector3 = sample(rival_along)
  var rf: Vector3 = (sample(minf(total, rival_along + 0.2)) - sample(maxf(0.0, rival_along - 0.2))).normalized()
  rival_boat.position = rat + rf.cross(Vector3.UP) * rival_side + Vector3.UP * (0.14 + 0.9 * sin(PI * rival_jump / 0.55))
  rival_boat.rotation.y = atan2(-rf.x, -rf.z)

func get_falls() -> int:
 return falls

func has_secret_stamp() -> bool:
 return gates_won >= 3

func failure_hint() -> String:
 if falls >= 3:
  return "航道落水 3 次出局，弯道请提前松开 Shift 稳住船头"
 return "已完成 %d%%，穿过青灯门可各获 +2 秒奖励" % roundi(along / maxf(total, 1.0) * 100.0)

func readout():
 return ['顺流竞速　%d m/s'%roundi(speed),'%d%%'%roundi(100.*along/total),'青灯门 %d / 3　·　落水 %d / 3'%[gates_won,falls]]

func summary():
 return '完成 %d%%　·　灯门 %d / 3　·　落水 %d'%[roundi(along/total*100),gates_won,falls]
