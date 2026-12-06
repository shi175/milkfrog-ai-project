from pathlib import Path
import json
r=Path(__file__).parent;p=r/'project'
f=p/'data/modes.json';j=json.loads(f.read_text('utf8'));j['send']['return_bridge']=[[-5.7,3.21,-10.0],[-2.8,4.52,-2.8]];j['night']['refuges']=[[-24.5,.04,1.5],[-5,.04,23.5],[21.5,.04,-9.5]];j['race']['current_gates']=[[.13,-1],[.43,1],[.82,-1]];f.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n','utf8')
def change(f, pairs):
 f=p/f;t=f.read_text('utf-8-sig');
 for old,new in pairs:
  assert t.count(old)==1,old
  t=t.replace(old,new)
 f.write_text(t,'utf8')
kit='const Route = preload("res://scripts/RouteKit.gd")\n'
change('modes/Send.gd', [('var leaves=[]',kit+'''const HOME := Vector3(0,4.52,0)
var beacon: MeshInstance3D
var leaves=[]'''),(' lamp_light(Vector3(0,6.6,0))',''' lamp_light(Vector3(0,6.6,0))
 Route.footbridge(kit,self,vec(cfg.return_bridge[0]),vec(cfg.return_bridge[1]))
 for p in [Vector3(-2.8,.05,-28.3),Vector3(2.8,.05,-28.3),Vector3(-2.65,1.64,-19.7),Vector3(2.65,1.64,-19.7)]:
  Route.post(kit,p,1.27,'+ffbd72')
 kit.flush()
 beacon=kit.piece(self,'tor',HOME+Vector3.UP*.14,Vector3(1.96,.55,1.96),'+ffc178')
 beacon.visible=false'''),(' window=maxf(0.,window-dt)',''' beacon.visible=not carried.is_empty()
 if beacon.visible:
  beacon.scale=Vector3(1.92,.55,1.92)*(1.+.045*sin(active_age*3.4))
 window=maxf(0.,window-dt)'''),(" return ['送花回亭',str(level.score)+' / 12','']", """ var msg='循暖灯上坡　·　每篮最多三朵'
 if carried.size()>0:
  msg='金灯交花　·　距亭 %d 米'%roundi(player.position.distance_to(HOME))
 elif act==2:
  msg='第二幕　·　过荷叶后可走斜栈桥回亭'
 elif act==3:
  msg='第三幕　·　在亭前寻花'
 return ['送花回亭',str(level.score)+' / 12',msg]""")]);
change('modes/Night.gd',[('var glow',kit+'''const REFUGE_RADIUS := 2.45
var refuge_centers: Array[Vector3] = []
var sheltered := false
var glow'''),(' for id in cfg.points:', ''' for position_data in cfg.refuges:
  var where=vec(position_data)
  refuge_centers.append(where)
  Route.reed_blind(kit,where,REFUGE_RADIUS,721+refuge_centers.size())
 kit.flush()
 for id in cfg.points:'''),('func on_pickup(id,a):','''## Crouch within the marked reeds to avoid being spotted. A strike already in flight still lands.
func in_refuge(at: Vector3) -> bool:
 for center in refuge_centers:
  if absf(at.y-center.y)<.85 and Vector2(at.x-center.x,at.z-center.z).length()<=REFUGE_RADIUS:
   return true
 return false

func seen(b):
 if sheltered:
  return false
 return super(b)

func on_pickup(id,a):'''),(' glow.position=player.position+Vector3.UP',' sheltered=player.crouch and in_refuge(player.position)\n glow.position=player.position+Vector3.UP'),(" return ['携光 %d　·　石 %d'%[carried.size(),stones],'%d / 8'%level.score,'目击 %d / 3'%hits]", """ var message='青灯芦荡内按 Ctrl 藏身'
 if sheltered: message='已隐蔽　·　观察苍鹭后再起身'
 for bird in birds:
  if bird.state=='warn': message='已被察觉　·　寻找遮挡'
  if bird.state=='strike':
   message='苍鹭正在追击　·　投石引开'
   break
 return ['携光 %d　·　石 %d'%[carried.size(),stones],'%d / 8'%level.score,message+'　·　受击 %d/3'%hits]""")]);
change('modes/Race.gd',[('var line=',kit+'''const GATE_HALF_WIDTH := 1.0
var current_gates: Array = []
var gates_won := 0
var line='''),(' kit.flush()',''' for spec in cfg.current_gates:
  var km:float=total*spec[0]
  var forward:Vector3=(sample(km+.2)-sample(km-.2)).normalized()
  var right:=forward.cross(Vector3.UP)
  var offset:float=spec[1]*minf(1.8,widths[idx(km)]*.5-GATE_HALF_WIDTH-.15)
  var center:Vector3=sample(km)+right*offset
  Route.current_gate(kit,center,right,forward,GATE_HALF_WIDTH)
  current_gates.append({'d':km,'side':offset,'won':false})
 kit.flush()'''),('## along 为赛道弧长','''## Optional time gates: misses cost nothing; revisiting a won gate cannot farm time.
func cross_gates(start: float, finish: float, offset: float) -> void:
 for gate in current_gates:
  if gate.won or not (start<gate.d and gate.d<=finish): continue
  if absf(offset-gate.side)>GATE_HALF_WIDTH: continue
  gate.won=true
  gates_won+=1
  level.time_left+=2.0
  level.audio.play('pickup',-8)
  level.ui.toast('顺流穿灯　+2 秒　·　%d / 3'%gates_won)

## along 为赛道弧长'''),('  along=minf(total,along+advance)','  var before=along\n  along=minf(total,along+advance)\n  cross_gates(before,along,side)'),("'落水 %d / 3'%falls","'青灯门 %d / 3　·　落水 %d / 3'%[gates_won,falls]"),("'完成 %d%%　·　碰撞 %d　·　落水 %d'%[roundi(along/total*100),hits,falls]","'完成 %d%%　·　灯门 %d / 3　·　落水 %d'%[roundi(along/total*100),gates_won,falls]")]);
change('modes/Launch.gd',[('var attempts=12',kit+'''var projected_error := INF
var surface_rings: Array[Node3D] = []
var attempts=12'''),(' for r in cfg.rings:', ''' for i in cfg.pads.size():
  var pt=launch_at(i)
  for side in [-1,1]: Route.post(kit,pt+Vector3(side*1.42,-.8,-1.15),1.25,'+efbd79')
 kit.flush()
 for r in cfg.rings:'''),(" ghost=kit.piece",'''  var mark=Node3D.new()
  add_child(mark)
  mark.position=dest+Vector3.UP*.09
  kit.piece(mark,'tor',Vector3.ZERO,Vector3(.90,.20,.90),'!f2cc83')
  kit.piece(mark,'tor',Vector3.UP*.015,Vector3(.40,.16,.40),'!e9e3aa')
  for i in 5:
   var a=i*TAU/5.
   kit.piece(mark,'ell',Vector3(cos(a)*.17,.035,sin(a)*.17),Vector3(.24,.055,.12),'f3c7b1',Vector3(0,-a,0))
  surface_rings.append(mark)
 ghost=kit.piece'''),(' charging=0.\n prev=', ' charging=0.\n projected_error=INF\n prev='),('  land_nodes[i].visible=i==index','  land_nodes[i].visible=i==index\n  surface_rings[i].visible=i==index'),('  ghost.position.y=.17','''  ghost.position.y=.25
  var delta_xz=ghost.position-land_nodes[index].position
  projected_error=Vector2(delta_xz.x,delta_xz.z).length()
  ghost.material_override=kit.material('+9de19b' if projected_error<=.9 else '+f0bc78')'''),("'未踩中落叶' if passed else '未穿过金环'","'已穿环　·　落点偏离叶心 %.1f 米'%q.length() if passed else '未穿环　·　先对准空中金环'"),(" return ['弹射 %d 次", " var aim='预估距叶心 %.1f 米'%projected_error if is_finite(projected_error) and not shot else '空中可微调一次'\n return ['弹射 %d 次"),("'风 %s %.1f　·　仰角 %d°'%[", "aim+'　·　风 %s %.1f　·　仰角 %d°'%[")]);
