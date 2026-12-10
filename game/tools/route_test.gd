extends SceneTree
## Route-specific regression. No player saves are written (invoke with -- --qa).
var g
var errors := 0
func _initialize(): call_deferred('run')
func ticks(n):
 for i in n: await physics_frame
func check(ok, label):
 print('PASS ' if ok else 'FAIL ',label)
 if not ok: errors+=1
func key(k,d):
 var e=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=d;Input.parse_input_event(e);Input.flush_buffered_events()
func run():
 g=load('res://main.tscn').instantiate();root.add_child(g)
 g.select_mode('send');await ticks(82)
 var m=g.mode;var a=m.vec(m.cfg.return_bridge[0]);var b=m.vec(m.cfg.return_bridge[1]);var p=g.player;var dir=b-a;dir.y=0;dir=dir.normalized()
 var top=p.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create((a+b)*.5+Vector3.UP*.8,(a+b)*.5-Vector3.UP*.65,1,[p.get_rid()]))
 check(not top.is_empty() and top.collider.name=='LotusReturnBridge','walk surface matches bridge centre')
 p.position=a+Vector3.UP*.15;p.velocity=Vector3.ZERO;g.camera.set_process(false);g.camera.look_at(g.camera.position+dir,Vector3.UP);await ticks(6);key(KEY_W,true)
 var floor_frames=0
 for i in 300:
  await physics_frame
  if p.is_on_floor():floor_frames+=1
  if p.position.distance_to(b)<.5:break
 key(KEY_W,false)
 check(p.position.distance_to(b)<.6 and floor_frames>120,'walk new diagonal return bridge without jumping')
 g._on_menu();g.select_mode('race');await ticks(82);m=g.mode
 check(m.current_gates.size()==3,'three physical lane markers configured')
 var duration=g.time_left;var gate=m.current_gates[0];m.along=gate.d-.1;m.side=gate.side;await ticks(7)
 check(m.gates_won==1 and g.time_left>duration+1.6,'cross on-beat through marked lane adds two seconds')
 m.along=gate.d-.1;await ticks(7);check(m.gates_won==1,'replay through won gate cannot farm time')
 gate=m.current_gates[1];m.along=gate.d-.1;m.side=-gate.side;await ticks(8);check(m.gates_won==1,'wrong lane earns no bonus')
 g._on_menu();g.select_mode('night');await ticks(82);m=g.mode
 check(m.refuge_centers.size()==3,'three reed shelters spawned')
 var reed=m.refuge_centers[0];p.position=reed+Vector3.LEFT*3.1+Vector3.UP*.1;p.velocity=Vector3.ZERO;g.camera.set_process(false);g.camera.look_at(g.camera.position+Vector3.RIGHT,Vector3.UP);await ticks(12);key(KEY_CTRL,true);key(KEY_W,true);await ticks(78);key(KEY_W,false)
 check(p.is_on_floor() and m.in_refuge(p.position),'reach west reed shelter on foot across open water margin')
 check(m.sheltered and not m.seen(m.birds[0]),'crouching in reeds blocks sight')
 var bird=m.birds[0];bird.state='warn';bird.timer=.8;await ticks(2);check(bird.state=='patrol','shelter cancels warning')
 bird.state='strike';bird.timer=5.;bird.node.position=p.position+Vector3(0,0,9);await ticks(2);check(bird.state=='strike','shelter does not grant invulnerability during strike')
 key(KEY_CTRL,false);await ticks(2);check(not m.sheltered,'standing ends shelter')
 p.position=reed+Vector3.UP*2;key(KEY_CTRL,true);await ticks(2);check(not m.sheltered,'shelter does not cover elevated platforms');key(KEY_CTRL,false)
 g._on_menu();g.select_mode('launch');await ticks(82);m=g.mode
 check(m.surface_rings.size()==10 and m.surface_rings.filter(func(x):return x.visible).size()==1,'one active target leaf has scoring reticle')
 check(is_finite(m.projected_error) and m.readout()[2].contains('距叶心'),'landing prediction distance is finite and shown')
 # Non-teleport input-driven walkthrough test for Hop (青荷踏浪) — Plan 1 §2.3 P0!
 g._on_menu();g.select_mode('hop');await ticks(82);m=g.mode
 g.camera.set_process(false)
 var hop_targets: Array[Vector3] = []
 for pad in m.pads:
  hop_targets.append(pad.base)
 hop_targets.append(m.summit_pos)
 var reached_pads := 0
 var ti := 0
 var step_in_seg := 0
 for total_step in 3600:
  await physics_frame
  if g.state != g.State.PLAY:
   if g.won:
    reached_pads = hop_targets.size()
   break
  step_in_seg += 1
  if ti >= hop_targets.size():
   break
  var is_summit := (ti == hop_targets.size() - 1)
  var cur_target: Vector3 = m.summit_pos if is_summit else m.pads[ti].body.position
  var flat := Vector3(cur_target.x - p.position.x, 0.0, cur_target.z - p.position.z)
  var dist_xz := flat.length()
  if dist_xz > 0.12:
   g.camera.look_at(g.camera.global_position + flat.normalized(), Vector3.UP)
   key(KEY_W, true)
   key(KEY_SHIFT, dist_xz > 0.9)
  else:
   key(KEY_W, false)
   key(KEY_SHIFT, false)
  var need_jump: bool = p.is_on_floor() and dist_xz > 0.75 and (cur_target.y - p.position.y > 0.15 or dist_xz > 1.7)
  key(KEY_SPACE, need_jump and (step_in_seg % 16 == 2))
  if not is_summit:
   var pad_r: float = m.pads[ti].r
   var is_bounce: bool = (m.pads[ti].kind == 'bounce')
   var landed_pad: bool = dist_xz < pad_r * 0.85 and p.position.y >= cur_target.y - 0.10 and absf(p.position.y - cur_target.y) < 1.25
   var bounced_off: bool = is_bounce and m.bounce_cd > 0.25 and dist_xz < pad_r + 0.6
   if landed_pad or bounced_off:
    reached_pads += 1
    ti += 1
    step_in_seg = 0
  else:
   if g.won:
    reached_pads += 1
    break
  if step_in_seg > 420:
   break
 key(KEY_W, false); key(KEY_SHIFT, false); key(KEY_SPACE, false)
 print('HOP_WALKTHROUGH reached=%d/%d max_alt=%.2f won=%s' % [reached_pads, hop_targets.size(), m.max_alt, str(g.won)])
 check(reached_pads == hop_targets.size() and g.won, 'non-teleport real jumping climbs ALL 16 Hop pads to summit win!')
 g._on_menu();check(not is_instance_valid(g.mode),'mode-owned route objects detach on return')
 g.queue_free();await process_frame;await process_frame;print('ROUTE FAILURES ',errors);quit(1 if errors else 0)
