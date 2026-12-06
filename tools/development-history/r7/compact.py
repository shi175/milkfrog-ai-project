import zipfile,xml.etree.ElementTree as E
from pathlib import Path
w=Path('work/r7');f=next(Path('C:/Users/石骐瑞/Doubao/chats/2026-12-05/new-chat').glob('奶蛙收集大作战-玩法与视觉升级规格书.docx'));n={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};t=lambda x:''.join(s.text or '' for s in x.findall('.//w:t',n));doc=E.fromstring(zipfile.ZipFile(f).read('word/document.xml'));ls=[]
for el in doc.find('w:body',n):
 if el.tag.endswith('}p'):ls.append(t(el))
 if el.tag.endswith('}tbl'):
  rows=[list(map(t,tr.findall('w:tc',n))) for tr in el.findall('w:tr',n)];ls+=[' | '.join(row) for row in rows]
(w/'compact.txt').write_text('\n'.join(filter(None,ls)),encoding='utf-8')
