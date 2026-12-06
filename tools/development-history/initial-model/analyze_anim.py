import bpy
print("\n#### ACTIONS ####")
for a in bpy.data.actions:
    slots = len(getattr(a, "slots", []) or [])
    fcs = 0
    try:
        for layer in a.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs += len(cb.fcurves)
    except Exception as e:
        fcs = -1
    print(f"  {a.name} | range={tuple(round(v,1) for v in a.frame_range)} | slots={slots} | fcurves={fcs} | fake_user={a.use_fake_user}")

print("\n#### ASSIGNMENT ####")
for o in bpy.data.objects:
    ad = o.animation_data
    if ad:
        print(f"  {o.name}: action={ad.action.name if ad.action else None} nla={[t.name for t in ad.nla_tracks]}")

print("\n#### SCENE RANGE ####")
sc = bpy.context.scene
print(f"  frames {sc.frame_start}-{sc.frame_end} fps={sc.render.fps}")

print("\n#### BONE CONSTRAINTS ####")
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        for pb in o.pose.bones:
            if pb.constraints:
                print(f"  {pb.name}: {[c.type for c in pb.constraints]}")

print("\n#### MODIFIER DETAIL ####")
for o in bpy.data.objects:
    for m in o.modifiers:
        print(f"  {o.name}: {m.type} obj={getattr(m,'object',None)}")

print("#### END ####")