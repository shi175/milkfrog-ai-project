from pathlib import Path
import json,struct,numpy as np
p=Path(__file__).parent/'build/MilkFrog.glb';f=p.read_bytes();L=struct.unpack_from('<I',f,12)[0];j=json.loads(f[20:20+L]);b=f[28+L:]
for a in j['animations']:
 print(a['name'],[(j['accessors'][t['input']]['min'],j['accessors'][t['input']]['max'],j['accessors'][t['input']]['count']) for t in a['samplers'][:1]])
