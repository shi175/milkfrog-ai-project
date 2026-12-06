from pathlib import Path
w=Path(__file__).parent;p=w/'build.py';s=p.read_text('utf-8-sig');s=s.replace("uvpt={}\ndef vert",'''# Decimation interpolates groups at collapsed edges. Re-establish geodesic
# separation below the armpit after reducing topology (never by world X alone).
adj=[[] for v in co]
for t in tris:
 for i,j in zip(t,(t[1],t[2],t[0])):adj[i].append(j);adj[j].append(i)
todo={i for i,v in enumerate(co) if scalept(v).z<.915};lower=[]
while todo:
 a=todo.pop();part=[a];stack=[a]
 while stack:
  for j in adj[stack.pop()]:
   if j in todo:todo.remove(j);part.append(j);stack.append(j)
 mean=np.mean([co[i].x for i in part]);sd='Left' if mean>.25 else 'Right' if mean<-.25 else '';lower.append(len(part))
 for i in part:
  def limb(n):return any(k in n for k in ('UpperArm','LowerArm','Hand','Index','Shoulder'))
  weights[i]=normalized({n:v for n,v in weights[i].items() if (limb(n) and n.startswith(sd) if sd else not limb(n))})
assert len(lower)==3
uvpt={}
def vert''');s=s.replace('# Build one object, one material', '''# Add a small, smoothly fading neck contribution on BOTH the lower muzzle
# and its supporting head skin. Eye sockets remain head-locked.
for i,p in enumerate(co):
 if p.z>1.46 and p.z<1.60 and p.y<-.15:
  h=np.clip((1.60-p.z)/.15,0,1);y=np.clip((-.15-p.y)/.09,0,1);w=.12*h*h*(3-2*h)*y
  d={n:v*(1-w) for n,v in weights[i].items()};d['Neck']=d.get('Neck',0)+w;weights[i]=normalized(d)
# Build one object, one material''');p.write_text(s,'utf-8')
