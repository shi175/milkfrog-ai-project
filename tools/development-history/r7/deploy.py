from pathlib import Path
import hashlib,shutil,os,zipfile,json,datetime,sys
w=Path(__file__).resolve().parent;b=w/'base';g=w/'game';root=Path('D:/Users/石骐瑞/Documents/deepseek-harness/default-workspace/godot-demo');out=w.parents[1]/'outputs/荷塘游记-玩法与视觉升级';out.mkdir(exist_ok=True);h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
files={f.relative_to(g).as_posix():f for d in ['scripts','audio','modes','shaders','data'] for f in (g/d).rglob('*') if f.is_file()};files.update({k:g/k for k in ['project.godot','export_presets.cfg']});files={k:f for k,f in files.items() if not (b/k).exists() or h(b/k)!=h(f)};assert 'scripts/MilkFrogGrounding.gd' not in files and 'scripts/MilkFrogPickup.gd' not in files
exe='build/nafrog.exe';assert (root/exe).stat().st_size==113607816;oldexe=w/'before-build/nafrog.exe';oldexe.parent.mkdir(exist_ok=True);shutil.copy2(root/exe,oldexe);files[exe]=w/'export/nafrog.exe';before={k:(oldexe if k==exe else b/k) for k in files};protected=['models/milkfrog.glb','models/milkfrog_MilkFrog_Albedo.png','models/milkfrog_skin.png','scripts/MilkFrogGrounding.gd','scripts/MilkFrogPickup.gd'];assert all(h(root/k)==h(b/k) for k in protected)
for k,p in before.items():assert (h(root/k)==h(p) if p.is_file() else not (root/k).exists()),f'Conflict, not overwriting: {k}'
backup=out/'更新前备份.zip';assert not backup.exists()
with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for k,p in before.items():
  if p.is_file():z.write(p,k)
 z.writestr('恢复说明.txt',('关闭游戏和编辑器，将备份文件覆盖回原 godot-demo 工程。以下是本轮新建文件：仅在确认仍为本轮版本时移除；重新用 Godot 导入项目。存档和角色模型不在改动范围内。\n'+'\n'.join(k for k in files if not before[k].exists())).encode('utf-8-sig'))
written=[]
try:
 for k,src in files.items():
  dst=root/k;old=before[k];assert h(dst)==h(old) if old.exists() else not dst.exists();dst.parent.mkdir(exist_ok=True,parents=True);tmp=dst.with_name(dst.name+'.r7part');assert not tmp.exists();shutil.copyfile(src,tmp)
  try:os.replace(tmp,dst)
  finally:tmp.unlink(missing_ok=True)
  written.append(k);assert h(src)==h(dst)
except BaseException:
 for k in reversed(written):
  dst=root/k
  if h(dst)!=h(files[k]):continue
  if before[k].is_file():shutil.copy2(before[k],dst)
  else:dst.unlink()
 raise
manifest={'live':str(root), 'changed':[dict(path=str(root/k),size=(root/k).stat().st_size,modified=datetime.datetime.fromtimestamp((root/k).stat().st_mtime).astimezone().isoformat(timespec='seconds'),sha256=h(root/k)) for k in files],'protected':{k:h(root/k) for k in protected}};(out/'部署清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');shutil.copy2(files[exe],out/'奶蛙收集大作战.exe');
with zipfile.ZipFile(out/'Godot工程源码.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p in g.rglob('*'):
  k=p.relative_to(g)
  if p.is_file() and k.parts[0] not in ['.godot','shots','build']:z.write(p,k.as_posix())
print('IN PLACE',len(files),'protected hash checks:',len(protected),'binary:',h(root/exe),'backup',backup.stat().st_size)
