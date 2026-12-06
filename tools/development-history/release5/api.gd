extends SceneTree
func _initialize():
 for cls in ["SkeletonModifier3D", "Skeleton3D", "AnimationMixer"]:
  print(cls, " ",ClassDB.class_get_integer_constant_list(cls,true)," ",ClassDB.class_get_property_list(cls,true).map(func(a):return a.name))
  for m in ClassDB.class_get_method_list(cls,true):
   if 'modification' in m.name or 'bone_aim' in m.name:print(m)
 quit()
