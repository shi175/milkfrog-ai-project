from pathlib import Path
import re,json
r=Path(__file__).parent;p=r/'project';
def edit(f,fun):
 f=p/f;t=f.read_text(encoding='utf-8-sig');f.write_text(fun(t),encoding='utf8')
edit('data/modes.json',lambda t:re.sub(r'^    "unlock": ".*?",\n','',t,flags=re.M))
edit('scripts/Main.gd',lambda t:t.replace('func unlocked(id):return cfg[id].unlock=="" or records.get_value("modes/"+cfg[id].unlock,"finished",false)\n','').replace('func select_mode(id):\n if not cfg.has(id) or not unlocked(id):return\n mode_id=id;_start_round()', '''## 所有已注册的玩法都可直接进入。存档仅用于显示成绩，入口也校验配置与实现是否成对存在。
func select_mode(id: String) -> void:
 if not cfg.has(id) or not MODES.has(id):
  return
 mode_id = id
 _start_round()'''))
edit('project.godot',lambda t:t.replace('在晨间荷塘的三层高台间跑跳，限时收齐 12 个花苞','在荷塘自由选择送花、竞速、夜潜或弹射，分别挑战自己的最佳纪录。'))
f=p/'scripts/FolioMenu.gd';t=f.read_text(encoding='utf8');t=t.replace('选择一篇游记，依次完成一局','任选一篇游记，点击或按 Enter 出发');t=t.replace('        btn.mouse_exited.connect(_leave.bind(i))\n','');a=t.index('        btn.disabled = not host.');b=t.index('    cards[IDS[selected]].grab_focus()',a);t=t[:a]+'''        btn.focus_mode = Control.FOCUS_ALL
        btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
        names[i].text = host.cfg[id].name
        statuses[i].text = TAGS[i]
        btn.accessibility_name = names[i].text + "，" + TAGS[i]
'''+t[b:];t=t.replace('if not records or cards[IDS[index]].disabled:', 'if not records:');a=t.index('        var locked:');b=t.index('    best.text',a);t=t[:a]+'''        names[i].add_theme_color_override("font_color", INK if i == index else MUTED)
        statuses[i].add_theme_color_override("font_color", GOLD if i == index else Color("d8c59e"))
'''+t[b:];a=t.index('    if cards[IDS[index]].disabled:');b=t.index('func _activate',a);t=t[:a]+'''    cards[IDS[index]].grab_focus()
    _select(index)

'''+t[b:];t=t.replace(' and not cards[IDS[index]].disabled','');a=t.index('    for offset in range(');t=t[:a]+'''    var index := wrapi(selected + direction, 0, IDS.size())
    cards[IDS[index]].grab_focus()
    _select(index)
''';f.write_text(t,encoding='utf8')
# Preserve Godot semantics when expanding dense one-line suites: statements after an inline header belong to that nested suite.
# Only modify known gameplay modules; validate with engine and full regression.
def expand(line):
 base=len(line)-len(line.lstrip(' '));z=line[base:];quote='';escaped=False;depth=0;parts=[];start=0
 for i,c in enumerate(z):
  if quote:
   if escaped:escaped=False
   elif c=='\\':escaped=True
   elif c==quote:quote=''
  elif c in "'\"":quote=c
  elif c=='#':break
  elif c in '([{':depth+=1
  elif c in ')]}':depth-=1
  elif depth==0 and c==';':parts.append(z[start:i].strip());start=i+1
  elif depth==0 and c==':' and re.match(r'^(?:func\s|for\s|while\s|if\s|elif\s|else\s*:|match\s)', z[start:].lstrip()):
   parts.append((z[start:i+1].strip(),));start=i+1
 parts.append(z[start:].strip());out=[]
 for part in parts:
  if isinstance(part,tuple):out.append(' '*base+part[0]);base+=1
  elif part:out.append(' '*base+part)
 return '\n'.join(out) if len(parts)>1 else line
notes={'Mode':{'setup':'共享一局的上下文。关卡主控持有玩家和 HUD，各玩法持有本局生成的节点。','collected':'拾取物同时登记在模式和主控中。回收时两处都要清理。','seen':'检测分距离、视角、遮挡三步。夜间携带萤火会扩大被发现的范围。'},'Send':{'on_pickup':'普通花进入花篮。按已上交与在篮中的总数，生成下一幕的花。','on_deliver':'只有进入灯亭后才把花篮结算到总分。'},'Race':{'splash':'落水时回到最近检查点并重置侧移和跳跃。第三次落水触发失败。','tick':'along 为赛道弧长，side 为横向偏移。每一帧先求速度，再处理位移、障碍与终点。'},'Night':{'tick':'先更新光照和苍鹭，再处理投石边沿和巢区上交。'},'Launch':{'reset':'依照当前目标环选择发射点，同时同步按键状态，防止一次松手重复发射。','tick':'蓄力阶段显示轨迹。飞行阶段检查线段穿环，下降至水面时核对落点。'}}
for f in sorted((p/'modes').glob('*.gd')):
 t=f.read_text(encoding='utf8');new=[]
 for line in t.splitlines():
  m=re.match(r'^func (\w+)\(',line)
  if m:
   if new and new[-1]!='':new.append('')
   if m[1] in notes[f.stem]:new.append('## '+notes[f.stem][m[1]])
  new.append(expand(line))
 f.write_text('\n'.join(new)+'\n',encoding='utf8')
