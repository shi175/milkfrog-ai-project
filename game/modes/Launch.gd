extends "res://modes/Mode.gd"
const Route = preload("res://scripts/RouteKit.gd")
var projected_error := INF
var surface_rings: Array[Node3D] = []
var attempts=12
var index=0
var streak=0
var bonus=0
var ring_nodes=[]
var land_nodes=[]
var shot=false
var charging=0.
var vel=Vector3.ZERO
var wind=0.
var corrected=false
var prev=false
var passed=false
var ghost
var trails=[]
var current_pad=0

func launch_at(i):
 var p=vec(cfg.pads[i])
 return Vector3(p.x,.90,p.z)

func setup(ctx,config):
 super(ctx,config)
 intro_text='鼠标转向、俯仰瞄准　·　按住空格蓄力，松开发射　·　空中 A/D 微调一次'
 for i in 3:
  kit.piece(self,'cyl',launch_at(i)-Vector3.UP*.45,Vector3(2.4,.90,2.4),'729563')
 for i in cfg.pads.size():
  var pt=launch_at(i)
  for side in [-1,1]: Route.post(kit,pt+Vector3(side*1.42,-.8,-1.15),1.25,'+efbd79')
 kit.flush()
 for r in cfg.rings:
  var at=vec(r.pos)
  var pad=launch_at(int(r.pad))
  var h=Vector3(at.x-pad.x,0,at.z-pad.z).normalized()
  var tor=kit.piece(self,'tor',at,Vector3.ONE*1.6,'7b9783')
  tor.quaternion=Quaternion(Vector3.UP,h)
  ring_nodes.append(tor)
  var theta=deg_to_rad(r.angle)
  var len=r.speed*cos(theta)*(r.speed*sin(theta)+sqrt(pow(r.speed*sin(theta),2)+2*player.launch_gravity*(.9-.13)))/player.launch_gravity
  var dest=pad+h*len
  dest.y=.06
  land_nodes.append(kit.piece(self,'cyl',dest,Vector3(2.1,.14,2.1),'82a177'))
  var mark=Node3D.new()
  add_child(mark)
  mark.position=dest+Vector3.UP*.09
  kit.piece(mark,'tor',Vector3.ZERO,Vector3(.90,.20,.90),'!f2cc83')
  kit.piece(mark,'tor',Vector3.UP*.015,Vector3(.40,.16,.40),'!e9e3aa')
  for i in 5:
   var a=i*TAU/5.
   kit.piece(mark,'ell',Vector3(cos(a)*.17,.035,sin(a)*.17),Vector3(.24,.055,.12),'f3c7b1',Vector3(0,-a,0))
  surface_rings.append(mark)
 # Plan 1 §3.4: Colorblind-friendly dual encoding (color + distinct shape: cross-ring when locked, diamond when off)
 ghost=Node3D.new()
 add_child(ghost)
 var g_ring: MeshInstance3D = kit.piece(ghost,'tor',Vector3.ZERO,Vector3.ONE*.65,'+bde6a0')
 g_ring.name = "Ring"
 var g_cross1: MeshInstance3D = kit.piece(ghost,'box',Vector3.UP*.05,Vector3(0.75,0.06,0.12),'+9de19b')
 g_cross1.name = "Cross1"
 var g_cross2: MeshInstance3D = kit.piece(ghost,'box',Vector3.UP*.05,Vector3(0.12,0.06,0.75),'+9de19b')
 g_cross2.name = "Cross2"
 var g_diamond: MeshInstance3D = kit.piece(ghost,'box',Vector3.UP*.05,Vector3(0.55,0.12,0.55),'+f0bc78',Vector3(0,PI/4.0,0))
 g_diamond.name = "Diamond"
 g_diamond.visible = false
 for i in 12:
  trails.append(kit.piece(self,'ell',Vector3.ZERO,Vector3.ONE*.085,'+e8cb85'))
 reset()
 level.camera.yaw=180.
 level.camera.pitch=-35.

## 依照当前目标环选择发射点，同时同步按键状态，防止一次松手重复发射。
func reset():
 shot=false
 charging=0.
 projected_error=INF
 prev=Input.is_key_pressed(KEY_SPACE)
 corrected=false
 passed=false
 current_pad=int(cfg.rings[index].pad)
 player.position=launch_at(current_pad)
 player.velocity=Vector3.ZERO
 for i in ring_nodes.size():
  ring_nodes[i].visible=i>=index and int(cfg.rings[i].pad)==current_pad
  ring_nodes[i].material_override=kit.material('+ffca77' if i==index else '81998d')
  land_nodes[i].visible=i==index
  surface_rings[i].visible=i==index

func direction():
 var yaw=deg_to_rad(level.camera.yaw)
 var a=deg_to_rad(clampf(-level.camera.pitch,20,50))
 return Vector3(-sin(yaw)*cos(a),sin(a),-cos(yaw)*cos(a))

func wind_integral(t,d):
 return .6*(cos(TAU*t/5.)-cos(TAU*(t+d)/5.))/(TAU/5.)

## 蓄力阶段显示轨迹。飞行阶段检查线段穿环，下降至水面时核对落点。
func tick(dt):
 super(dt)
 wind=.6*sin(active_age*TAU/5.)
 var down=Input.is_key_pressed(KEY_SPACE)
 var r=cfg.rings[index]
 var g=player.launch_gravity
 if not shot:
  player._clip(&'idle')
  if down:
   charging=minf(1.5,charging+dt)
  var v=direction()*(6.+8.*charging/1.5)
  var t=(v.y+sqrt(v.y*v.y+2*g*(player.position.y-.13)))/g
  var origin=player.position
  for i in trails.size():
   var t0=t*i/12.
   trails[i].show()
   trails[i].position=origin+Vector3.UP*.4+v*t0+Vector3.DOWN*g*t0*t0*.5+Vector3.RIGHT*wind_integral(active_age,t0)
  ghost.show()
  ghost.position=origin+v*t+Vector3.DOWN*g*t*t*.5+Vector3.RIGHT*wind_integral(active_age,t)
  ghost.position.y=.25
  var delta_xz=ghost.position-land_nodes[index].position
  projected_error=Vector2(delta_xz.x,delta_xz.z).length()
  var locked_on: bool = projected_error <= 0.9
  ghost.get_node("Ring").material_override = kit.material('+9de19b' if locked_on else '+f0bc78')
  ghost.get_node("Cross1").visible = locked_on
  ghost.get_node("Cross2").visible = locked_on
  ghost.get_node("Diamond").visible = not locked_on
  if not locked_on:
   ghost.get_node("Diamond").rotation.y = active_age * 2.8
  if not down and prev:
   attempts-=1
   shot=true
   vel=v
   level.audio.play('jump')
   ghost.hide()
   for dot in trails:
    dot.hide()
 else:
  player._clip(&'jump')
  if not corrected and (Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_D)):
   var f=direction()
   f.y=0.
   vel+=f.normalized().cross(Vector3.UP)*(2.2 if Input.is_key_pressed(KEY_D) else -2.2)
   corrected=true
  var old=player.position
  player.position+=vel*dt+Vector3.DOWN*.5*g*dt*dt+Vector3.RIGHT*wind*dt
  vel.y-=g*dt
  var center=vec(r.pos)
  if not passed and Geometry3D.get_closest_point_to_segment(center,old+Vector3.UP*.4,player.position+Vector3.UP*.4).distance_to(center)<1.6:
   passed=true
   level.audio.play('pickup')
   ring_nodes[index].hide()
  if vel.y<0 and player.position.y<=.13:
   var q=player.position-land_nodes[index].position
   q.y=0.
   level.ripple(player.position)
   if passed and q.length()<=.9:
    index+=1
    streak+=1
    level.score+=1
    bonus+=2 if streak%3==0 else 0
    level.ui.toast('穿环落叶　·　连续 %d'%streak)
   else:
    streak=0
    ring_nodes[index].show()
    level.ui.toast('已穿环　·　落点偏离叶心 %.1f 米'%q.length() if passed else '未穿环　·　先对准空中金环')
   if index==10:
    level._end_round(true)
    return
   if attempts<=0:
    level._end_round(false)
    return
   reset()
 prev=down

func points():
 return index+bonus

func readout():
 var aim='预估距叶心 %.1f 米'%projected_error if is_finite(projected_error) and not shot else '空中可微调一次'
 return ['弹射 %d 次　·　%.1f m/s'%[attempts,6.+charging/1.5*8.],'%d / 10'%index,aim+'　·　风 %s %.1f　·　仰角 %d°'%['→' if wind>=0 else '←',absf(wind),clampi(roundi(-level.camera.pitch),20,50)]]

func summary():
 return '穿环 %d / 10　·　得分 %d / 16　·　剩余 %d 次'%[index,points(),attempts]

func has_secret_stamp() -> bool:
 return bonus >= 4

func failure_hint() -> String:
 return "停在第 %d 环，建议等落点光标变成绿色十字再松开空格" % (index + 1)
