import zipfile,xml.etree.ElementTree as E
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import io
w=Path('work/r7');f=next(Path('C:/Users/石骐瑞/Doubao/chats/2026-12-05/new-chat').glob('奶蛙收集大作战-玩法与视觉升级规格书.docx'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
with zipfile.ZipFile(f) as z:
 xml=E.fromstring(z.read('word/document.xml'));rels={n.get('Id'):n.get('Target') for n in E.fromstring(z.read('word/_rels/document.xml.rels'))};lines=[];ims=[]
 for p in xml.findall('.//w:p',ns):
  t=''.join(n.text or '' for n in p.findall('.//w:t',ns));pics=[rels[n.get('{'+ns['r']+'}embed')] for n in p.findall('.//a:blip',ns)];
  if t or pics:lines.append(t+' '.join(pics))
 for k in z.namelist():
  if k.startswith('word/media/'):
   data=z.read(k);(w/Path(k).name).write_bytes(data);im=Image.open(io.BytesIO(data)).convert('RGB');print(k,im.size);im.thumbnail((308,225));ims.append((k,im))
 (w/'spec.txt').write_text('\n'.join(lines),encoding='utf-8');sheet=Image.new('RGB',(960,260*((len(ims)+2)//3)),'#ddd');d=ImageDraw.Draw(sheet)
 for i,(k,im) in enumerate(ims):x=i%3*320;y=i//3*260;sheet.paste(im,(x,y));d.text((x+3,y+226),k,fill='black')
 sheet.save(w/'refs.jpg')
