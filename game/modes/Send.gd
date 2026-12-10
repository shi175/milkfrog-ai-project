extends "res://modes/Mode.gd"
const Route = preload("res://scripts/RouteKit.gd")
const HOME := Vector3(0,4.52,0)
var beacon: MeshInstance3D
var leaves=[]
var combo=0
var window=0.
var last_normal=-10.
var leaf_wave=0.
var act=1

func setup(ctx,config):
 super(ctx,config)
 player.set_collision_mask_value(2,true)
 player.set_platform_floor_layers(1)
 intro_text='取花回亭　·　一次最多三朵，回到金灯下自动上交'
 lamp_light(Vector3(0,6.6,0))
 Route.footbridge(kit,self,vec(cfg.return_bridge[0]),vec(cfg.return_bridge[1]))
 for p in [Vector3(-2.8,.05,-28.3),Vector3(2.8,.05,-28.3),Vector3(-2.65,1.64,-19.7),Vector3(2.65,1.64,-19.7)]:
  Route.post(kit,p,1.27,'+ffbd72')
 kit.flush()
 beacon=kit.piece(self,'tor',HOME+Vector3.UP*.14,Vector3(1.96,.55,1.96),'+ffc178')
 beacon.visible=false
 for i in 4:
  item(i,vec(cfg.items[i]))
 for i in cfg.leaves.size():
  var b=AnimatableBody3D.new()
  b.sync_to_physics=false
  b.collision_layer=2
  b.collision_mask=0
  add_child(b)
  b.position=vec(cfg.leaves[i])
  var c=CollisionShape3D.new()
  var sh=CylinderShape3D.new()
  sh.radius=1.1+.1*i
  sh.height=.15
  c.shape=sh
  b.add_child(c)
  kit.piece(b,'cyl',Vector3.ZERO,Vector3(sh.radius*2,.15,sh.radius*2),'6f9e74')
  kit.piece(b,'ell',Vector3(0,.055,0),Vector3(.24,.14,.24),'a9b477')
  leaves.append(b)
 for i in 2:
  item(100+i,vec(cfg.leaves[i])+Vector3.DOWN*.4,'hidden')
 item(102,Vector3(2.4,8.0,-2.5),'hidden')
 kit.solid(self,Vector3(2.4,5.76,-2.5),Vector3(1.45,.17,1.4))
 kit.piece(self,'box',Vector3(2.4,5.76,-2.5),Vector3(1.45,.17,1.4),'ad7958')
 kit.solid(self,Vector3(2.55,7.0,-2.6),Vector3(1.3,.14,1.25))
 kit.piece(self,'box',Vector3(2.55,7.0,-2.6),Vector3(1.3,.14,1.25),'55756b')
 # Plan 1 §2.2: 3-tier difficulty heron count (易: 0, 中: 1, 难: 2)
 var tier: String = level.get_ai_tier() if level.has_method("get_ai_tier") else "medium"
 if tier != "easy":
  heron([Vector3(-11,3.2,-17),Vector3(-12,3.2,0),Vector3(8,3.2,-9)])
 if tier == "hard":
  heron([Vector3(14,3.2,12),Vector3(-8,3.2,16),Vector3(12,3.2,-12)])

func can_take(_id,k):
 if k=='hidden':
  return active_age-last_normal>=.2 and (_id==102 or Input.is_key_pressed(KEY_CTRL))
 if carried.size()<3:
  return true
 if cooldown_hint<=0.:
  level.audio.play('click',-15)
  level.ui.toast('花篮已满　请回到亭内金灯')
  cooldown_hint=1.5
 return false

## 普通花进入花篮。按已上交与在篮中的总数，生成下一幕的花。
func on_pickup(id,source):
 if id>=100:
  hidden+=1
  level.ui.toast('秘藏金莲　%d / 3'%hidden)
 else:
  last_normal=active_age
  carried.append(id)
  player.carry_count=carried.size()
  player.play_pickup(source)
  combo=combo+1 if window>0 else 1
  window=8.
  var bonus=minf(6.,(combo-1)*1.5)
  level.time_left+=bonus
  if bonus>0:
   level.ui.toast('%d 连采　+%.1f 秒'%[combo,bonus])
  if carried.size()==3:
   combo=0
   window=0.
   level.ui.toast('花篮已满　向中央金灯送花')
 collected(source)
 var count=level.score+carried.size()
 if count==4 and act==1:
  act=2
  for i in range(4,9):
   item(i,vec(cfg.items[i]))
  level.ui.toast('第二幕　·　踏叶过桥',2.)
 elif count==9 and act==2:
  act=3
  for i in range(9,12):
   item(i,vec(cfg.items[i]))
  level.ui.toast('第三幕　·　金亭最后三朵',2.)

## 只有进入灯亭后才把花篮结算到总分。
func on_deliver():
 if carried.is_empty():
  return
 level.score+=carried.size()
 carried.clear()
 player.carry_count=0
 level.ui.bounce()
 level.audio.play('pickup',-2,.82)
 level.ui.toast('荷花已送达　%d / 12'%level.score)
 if level.score==12:
  level._end_round(true)

func hurt(b):
 super(b)
 combo=0
 window=0.

func tick(dt):
 super(dt)
 beacon.visible=not carried.is_empty()
 if beacon.visible:
  beacon.scale=Vector3(1.92,.55,1.92)*(1.+.045*sin(active_age*3.4))
 window=maxf(0.,window-dt)
 leaf_wave-=dt
 player.on_leaf=false
 for i in leaves.size():
  var b=leaves[i]
  var before=b.position
  var phase=TAU*i/6.
  var t=active_age
  var occupied=player.is_on_floor() and absf(player.position.y-b.position.y)<.22 and Vector2(player.position.x-b.position.x,player.position.z-b.position.z).length()<1.2
  player.on_leaf=player.on_leaf or occupied
  b.position=vec(cfg.leaves[i])+Vector3(cos(t*TAU/12.+phase)*1.2,sin(t*TAU/4.2+phase)*.35-(.12 if occupied else 0.),sin(t*TAU/12.+phase)*.72)
  if occupied and player.locked_time<=0. and not Input.is_key_pressed(KEY_SPACE):
   player.position+=b.position-before
  if i in [0,2] and items.has(4 if i==0 else 5):
   var bud=items[4 if i==0 else 5]
   bud.position=b.position+Vector3.UP*.85
   bud.base_y=bud.position.y
  if i<2 and items.has(100+i):
   items[100+i].position=b.position-Vector3.UP*.4
   items[100+i].base_y=b.position.y-.4
 if leaf_wave<=0.:
  var i=int(active_age*1.4)%6
  level.ripple(leaves[i].position)
  leaf_wave=.85
 player.crouch=Input.is_key_pressed(KEY_CTRL) and player.position.y<.85
 think_birds(dt)
 if player.position.distance_to(Vector3(0,4.52,0))<2.1:
  on_deliver()

func readout():
 var msg='循暖灯上坡　·　每篮最多三朵'
 if carried.size()>0:
  msg='金灯交花　·　距亭 %d 米'%roundi(player.position.distance_to(HOME))
 elif act==2:
  msg='第二幕　·　过荷叶后可走斜栈桥回亭'
 elif act==3:
  msg='第三幕　·　在亭前寻花'
 return ['送花回亭',str(level.score)+' / 12',msg]

func grade():
 if level.elapsed<=8 and hits==0:
  return 'S'
 var adjusted=level.time_left/float(cfg.time_limit)+.025*hidden
 return 'A' if adjusted>=.25 else 'B' if adjusted>=.10 else 'C'

func summary():
 return '已送达 %d / 12　·　秘藏金莲 %d / 3　·　受击 %d'%[level.score,hidden,hits]

func failure_hint() -> String:
 if hits >= 2:
  return "被苍鹭打断 %d 次，建议绕避巡逻扇区" % hits
 if carried.size() > 0:
  return "尚有 %d 朵花未送回金灯，满篮请尽快归亭" % carried.size()
 return "已送达 %d / 12，善用 Shift 冲刺与斜栈桥可节省时间" % level.score
