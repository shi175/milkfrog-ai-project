from pathlib import Path
import hashlib,shutil
r=Path(__file__).parent.resolve();d=Path('C:/Users/石骐瑞/Desktop/奶蛙收集大作战-完整交付');w=r.parents[1]/'outputs'/d.name;l=Path('D:/Users/石骐瑞/Documents/deepseek-harness/default-workspace/godot-demo');build=r/'release'
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for root in [w,d]:
 for f in build.rglob('*'):
  if f.is_file():
   rel=f.relative_to(build);dst=root/rel
   if root==d and dst.exists():
    prev=r/'before'/'documents'/rel;prev.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,prev)
   dst.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(f,dst);assert h(f)==h(dst)
shutil.copy2(build/'03 Godot完整工程/README.md',l/'README.md');
for root in [w,d]:
 manifest=root/'05 AI交接与验证/SHA256.txt';files=sorted((f for f in root.rglob('*') if f.is_file() and f!=manifest and '.godot' not in f.relative_to(root).parts),key=lambda f:f.relative_to(root).as_posix());manifest.write_text(''.join(f'{h(f)}  {f.relative_to(root).as_posix()}\n' for f in files),'utf8')
for id in ['free_play','gameplay_regression','route_test']:
 t=(d/'05 AI交接与验证'/f'{id}.log').read_text('utf8');print(id,t.count('PASS '),t.strip().splitlines()[-1]);assert t.strip().splitlines()[-1].endswith(' 0')
assert h(d/'01 可玩Demo/奶蛙收集大作战.exe')==h(l/'build/nafrog.exe')==h(r/'export/nafrog.exe');print('Desktop EXE and live build verified', (d/'01 可玩Demo/奶蛙收集大作战.exe').stat().st_size);print('live regression:',(r/'live-route.log').read_text('utf8').strip().splitlines()[-1]);print('Desktop source/art/PDF/notes synced')
