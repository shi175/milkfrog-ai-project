from pathlib import Path
w=Path('work/r7/game');p=w/'modes/Mode.gd';s=p.read_text(encoding='utf-8');s=s.replace("if not night and q.y>1.3:q=Vector3(clampf(q.x,-4.,4.),0,-22.3)",'''if not night and q.y>1.3:
   # Find the nearest unobstructed patch of water, not a hardcoded respawn point.
   var found=false
   for radius in range(1,28):
    for i in 16:
     var a=i*TAU/16.;var guess=q+Vector3(cos(a),0,sin(a))*radius;var query=PhysicsRayQueryParameters3D.create(Vector3(guess.x,9,guess.z),Vector3(guess.x,-.4,guess.z),1,[player.get_rid()]);var hit=get_world_3d().direct_space_state.intersect_ray(query)
     if not hit.is_empty() and hit.position.y<.15:q=Vector3(guess.x,0,guess.z);found=true;break
    if found:break''');p.write_text(s,encoding='utf-8');p=w/'scripts/Main.gd';s=p.read_text(encoding='utf-8').replace(' DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://shots"))',' if OS.has_feature("template"):path=path.replace("res://shots/","user://shots/")\n DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))');p.write_text(s,encoding='utf-8');p=w/'scripts/UI.gd';s=p.read_text(encoding='utf-8').replace("'荷花已送达'", "'荷花已送达'");p.write_text(s,encoding='utf-8');
