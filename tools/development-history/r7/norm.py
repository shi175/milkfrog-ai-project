from pathlib import Path
w=Path('work/r7/game');
for p in [*w.glob('modes/*.gd'),*[w/'scripts'/(x+'.gd') for x in ['Main','PondLevel','PondKit','UI','Player','FollowCamera','Audio','Collectible']]]:
 s=p.read_text(encoding='utf-8-sig');p.write_text(s.replace('\t',' '),encoding='utf-8')
