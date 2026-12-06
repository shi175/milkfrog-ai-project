from pathlib import Path
w=Path('work/r6');g=w/'game';
def edit(f,pairs):
 s=f.read_text(encoding='utf-8-sig');
 for old,new in pairs:
  assert old in s,old;s=s.replace(old,new)
 f.write_text(s,encoding='utf-8')
edit(g/'scripts/Main.gd',[('TIME_LIMIT := 300.0','TIME_LIMIT := 110.0')]);edit(g/'scripts/UI.gd',[('"晨间荷塘 · 75 秒内收齐三层高台上的 12 个花苞"','"晨间荷塘 · %d 秒内收齐三层高台上的 12 个花苞" % int(get_parent().TIME_LIMIT)'),('"75.0", 46','"%.1f" % float(get_parent().TIME_LIMIT), 46')]);edit(g/'project.godot',[('75 秒收齐 12 个能量块的三层跑酷收集关','在晨间荷塘的三层高台间跑跳，限时收齐 12 个花苞')])
edit(w/'patchblend.py',[('# A keyed full-body reach.', '''# Keep component key times aligned after repairing the end of jump.
for dp in {fc.data_path for fc in j.fcurves}:
 fs=[fc for fc in j.fcurves if fc.data_path==dp];frames=sorted({int(k.co.x) for fc in fs for k in fc.keyframe_points});missing=[]
 for fc in fs:
  old={int(k.co.x) for k in fc.keyframe_points};missing.append([(t,fc.evaluate(t)) for t in frames if t not in old])
 for fc,add in zip(fs,missing):
  for t,v in add:fc.keyframe_points.insert(t,v,options={'FAST'}).interpolation='LINEAR'
  if add:fc.update()
# A keyed full-body reach.''')])
