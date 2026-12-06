from pathlib import Path
from PIL import Image
import numpy as np
base=Path(__file__).parent; art=base/'project/art'
ref=Image.open('C:/Windows/TEMP/codex-clipboard-c6e60a76-d0d4-4f36-94e7-a08ecc3f0ac1.png').convert('RGB'); bg=Image.open(art/'folio_pond.webp').convert('RGB');box=(96,110,212,451)
s=np.array(ref.crop(box)).astype(float); b=np.array(bg.crop(box)).astype(float);ink=np.zeros_like(s);opacity=np.zeros(s.shape[:2]);
for x1,y1,x2,y2 in [(4,3,46,341),(100,3,116,257)]:
 sl=np.s_[y1:y2,x1:x2];sample=s[sl];back=b[sl];fg=sample.reshape(-1,3)[sample.sum(-1).argmax()];delta=fg-back;alpha=np.clip(np.sum((sample-back)*delta,axis=-1)/np.maximum(1,(delta**2).sum(axis=-1)),0,1);alpha[alpha<.025]=0;opacity[sl]=alpha;ink[sl]=fg
Image.fromarray(np.uint8(np.dstack((ink,opacity*255)).round())).save(art/'folio_title.png')
f=base/'project/scripts/FolioMenu.gd';t=f.read_text(encoding='utf8');a=t.index('    var title :=');e=t.index('func _make_chapters()',a);t=t[:a]+'''    var masthead := TextureRect.new()
    masthead.texture = preload("res://art/folio_title.png")
    masthead.mouse_filter = Control.MOUSE_FILTER_IGNORE
    masthead.accessibility_name = "奶蛙收集大作战"
    masthead.position = Vector2(96, 110)
    page.add_child(masthead)
    _fade_rule(170, 112, 1, 324, true)

'''+t[e:];t=t.replace('Rect2(72, 15,','Rect2(72, 17,').replace('Rect2(306, 33,','Rect2(306, 35,').replace('small_type.font_weight = 600','small_type.font_weight = 500');f.write_text(t,encoding='utf8')
# Read actual Windows link metadata. The shell's sandbox expands the relative path against the sandbox profile.
import struct
lnk=Path('C:/Users/石骐瑞/Desktop/奶蛙 Demo.lnk').read_bytes();print('shortcut fields:');
for encoding in ('utf-16-le','gbk'):
 import re
 strings=re.findall(r'[\u4e00-\u9fffA-Za-z0-9%_ .:\\/\-]{11,}',lnk.decode(encoding,errors='ignore'));print([v for v in strings if 'play.bat' in v or 'workspace' in v])
