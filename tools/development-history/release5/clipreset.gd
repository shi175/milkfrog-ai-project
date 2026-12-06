extends SceneTree
func _initialize():call_deferred('run')
func run():
 var scene=load('res://models/milkfrog.glb').instantiate();root.add_child(scene);var sk=scene.find_children('*','Skeleton3D',true,false)[0];var a=scene.find_children('*','AnimationPlayer',true,false)[0];a.play('Idle');a.seek(.1,true);a.advance(0);var before={};for i in sk.get_bone_count():before[i]=sk.get_bone_pose_rotation(i)
 a.play('Cheer');a.seek(.85,true);a.advance(0);a.play('Idle');a.seek(.1,true);a.advance(0)
 for i in sk.get_bone_count():
  var k=rad_to_deg(before[i].angle_to(sk.get_bone_pose_rotation(i)));if k>1:print('DIFF ',sk.get_bone_name(i),' ',k)
 quit()
