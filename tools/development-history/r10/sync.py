from pathlib import Path
import shutil,hashlib,sys
r=Path(__file__).parent.resolve();p=r/'project';d=Path('C:/Users/石骐瑞/Desktop/奶蛙收集大作战-完整交付');l=Path('D:/Users/石骐瑞/Documents/deepseek-harness/default-workspace/godot-demo');desk=d/'03 Godot完整工程'; w=r.parents[1]/'outputs'/d.name
files='scripts/Main.gd scripts/RouteKit.gd scripts/RouteKit.gd.uid modes/Send.gd modes/Race.gd modes/Night.gd modes/Launch.gd data/modes.json tools/capture_chapters.gd tools/project.ps1 tools/route_test.gd tools/route_test.gd.uid'.split()
def h(p):return hashlib.sha256(p.read_bytes()).digest()
def put(src,dst,key):
 if dst.exists() and h(src)==h(dst):return
 if dst.exists():
  old=r/'before'/key;old.parent.mkdir(parents=True,exist_ok=True)
  if not old.exists():shutil.copy2(dst,old)
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);assert h(src)==h(dst)
for n in files:
 if (desk/n).exists() and (l/n).exists() and h(desk/n)!=h(l/n):raise ValueError('两份源文件有未合并修改: '+n)
for tag,root in [('live',l),('desktop',desk),('archive',w/'03 Godot完整工程')]:
 for n in files:put(p/n,root/n,Path(tag)/n)
for tag,target in [('live',l/'build/nafrog.exe'),('desktop',d/'01 可玩Demo/奶蛙收集大作战.exe'),('archive',w/'01 可玩Demo/奶蛙收集大作战.exe')]:put(r/'export/nafrog.exe',target,Path(tag)/'old-release.exe')
print('synced sources + binaries', h(r/'export/nafrog.exe').hex())
