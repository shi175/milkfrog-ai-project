from pathlib import Path
import hashlib,sys,zipfile,shutil,os
w=Path(__file__).resolve().parent; before=w/'before';root=Path('D:/Users/石骐瑞/Documents/deepseek-harness/default-workspace');out=w.parents[1]/'outputs/奶蛙-拾取与步态版';out.mkdir(exist_ok=True)
old={p.relative_to(before).as_posix():p for p in before.rglob('*') if p.is_file()};new={'blender/MilkFrog_Albedo.png','godot-demo/scripts/MilkFrogPickup.gd','godot-demo/scripts/MilkFrogPickup.gd.uid'}
assert len(old)==8
src=lambda k:(w/'build'/k.split('/')[-1]) if k.startswith('blender/') else (w/'game'/k.split('/',1)[1]);h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for k,p in old.items():assert h(root/k)==h(p),f'File changed since audit: {k}'
for k in new:assert not (root/k).exists(),f'New target already exists: {k}'
keys=sorted(set(old)|new);assert all(src(k).is_file() for k in keys)
with zipfile.ZipFile(out/'更新前备份.zip','w',zipfile.ZIP_DEFLATED) as z:
 for k,p in old.items():z.write(p,k)
 z.writestr('恢复说明.txt',('关闭 Demo；Blender 如有个人未保存编辑，先另存副本。解压至桌面两个快捷方式指向的原项目根目录，覆盖同名文件。以下文件为本次新增，仅在仍为本次版本时移除：\n'+'\n'.join(sorted(new))+'\n然后重新导入项目或重启编辑器。').encode('utf-8-sig'))
if '--write' in sys.argv:
 written=[]
 try:
  for k in keys:
   assert h(root/k)==h(old[k]) if k in old else not (root/k).exists(),k
   dst=root/k;temp=dst.with_name(dst.name+'.r6-tmp');assert not temp.exists();shutil.copyfile(src(k),temp)
   try:os.replace(temp,dst)
   finally:temp.unlink(missing_ok=True)
   written.append(k);assert h(dst)==h(src(k));print('installed:',k)
 except BaseException:
  for k in reversed(written):
   if h(root/k)!=h(src(k)):continue
   if k in old:shutil.copyfile(old[k],root/k)
   else:(root/k).unlink()
  raise
 for name in ['milkfrog.blend','milkfrog.glb','MilkFrog_Albedo.png']:shutil.copyfile(w/'build'/name,out/name)
print('MATCH',len(old),'existing,',len(new),'new;',out)
