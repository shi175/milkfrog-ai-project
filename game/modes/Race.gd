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
 var width=3.6 if short else widths[idx(along)]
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
  level._end_round(true)

func readout():
 return ['顺流竞速　%d m/s'%roundi(speed),'%d%%'%roundi(100.*along/total),'青灯门 %d / 3　·　落水 %d / 3'%[gates_won,falls]]

func summary():
 return '完成 %d%%　·　灯门 %d / 3　·　落水 %d'%[roundi(along/total*100),gates_won,falls]
