extends "res://modes/Mode.gd"
const Route = preload("res://scripts/RouteKit.gd")
const REFUGE_RADIUS := 2.45
var refuge_centers: Array[Vector3] = []
var sheltered := false
var glow

func setup(ctx,config):
 super(ctx,config)
 night=true
 intro_text='Ctrl 蹲伏　·　F 投石引开苍鹭　·　送八只萤火回亭'
 lamp_light(Vector3(0,6.5,0))
 glow=OmniLight3D.new()
 glow.light_color=Color('dce796')
 glow.omni_range=3.
 add_child(glow)
 for p0 in [Vector3(-4,3.8,-19),Vector3(19,3.8,-4),Vector3(4,3.8,19),Vector3(-19,3.8,4)]:
  lamp_light(p0)
 for position_data in cfg.refuges:
  var where=vec(position_data)
  refuge_centers.append(where)
  Route.reed_blind(kit,where,REFUGE_RADIUS,721+refuge_centers.size())
  var moon:=OmniLight3D.new()
  moon.position=where+Vector3.UP*2.7
  moon.light_color=Color('abd7c7')
  moon.omni_range=7.8
  moon.light_energy=2.15
  moon.shadow_enabled=false
  add_child(moon)
 kit.flush()
 for id in cfg.points:
  var loc=cfg.points[id]
  if id.begins_with('F'):
   item(id,vec(loc[0]),'firefly')
  if id.begins_with('H'):
   heron([vec(loc[0]),vec(loc[1]),vec(loc[2])])
   var p=vec(loc[1])+Vector3(2,0,1)
   p.y=.78
   kit.piece(self,'ell',p,Vector3(2.7,1.8,.65),'456b56')
   kit.solid(self,p,Vector3(2.42,1.65,.55))

## Crouch within the marked reeds to avoid being spotted. A strike already in flight still lands.
func in_refuge(at: Vector3) -> bool:
 for center in refuge_centers:
  if absf(at.y-center.y)<.85 and Vector2(at.x-center.x,at.z-center.z).length()<=REFUGE_RADIUS:
   return true
 return false

func seen(b):
 if sheltered:
  return false
 return super(b)

func on_pickup(id,a):
 carried.append(id)
 collected(a)
 level.ui.toast('萤光 +1　·　侦察距离 ×%.2f'%(1.+.18*carried.size()))

## 先更新光照和苍鹭，再处理投石边沿和巢区上交。
func tick(dt):
 super(dt)
 player.crouch=Input.is_key_pressed(KEY_CTRL)
 sheltered=player.crouch and in_refuge(player.position)
 glow.position=player.position+Vector3.UP
 glow.light_energy=carried.size()*.23
 think_birds(dt)
 var press=Input.is_key_pressed(KEY_F)
 if press and not last_stone and stones>0:
  stones-=1
  var b=birds[0]
  for h in birds:
   if h.node.position.distance_squared_to(player.position)<b.node.position.distance_squared_to(player.position):
    b=h
  var dir=-level.camera.global_basis.z
  dir.y=0.
  b.dest=player.position+dir.normalized()*7.
  b.dest.y=1.2
  b.state='lure'
  b.timer=4.
  level.ripple(b.dest)
  level.audio.play('land',-12)
  level.ui.toast('石子入水　·　剩 %d 枚'%stones)
 last_stone=press
 if player.position.distance_to(vec(cfg.points.N0[0]))<2.15 and carried.size():
  level.score+=carried.size()
  carried.clear()
  level.audio.play('pickup')
  level.ui.bounce()
  level.ui.toast('萤光归巢')
  if level.score==8:
   level._end_round(true)

func readout():
 var message='青灯芦荡内按 Ctrl 藏身'
 if sheltered: message='已隐蔽　·　观察苍鹭后再起身'
 for bird in birds:
  if bird.state=='warn': message='已被察觉　·　寻找遮挡'
  if bird.state=='strike':
   message='苍鹭正在追击　·　投石引开'
   break
 return ['携光 %d　·　石 %d'%[carried.size(),stones],'%d / 8'%level.score,message+'　·　受击 %d/3'%hits]

func summary():
 return '归巢 %d / 8　·　受击 %d / 3'%[level.score,hits]

func has_secret_stamp() -> bool:
 return hits == 0

func failure_hint() -> String:
 if hits >= 3:
  return "被夜巡苍鹭撞击 3 次，记得在青灯芦荡按 Ctrl 蹲伏隐蔽"
 return "已归巢 %d / 8 只萤火，按 F 投石可调开巡逻苍鹭" % level.score
