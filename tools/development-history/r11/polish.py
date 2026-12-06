from pathlib import Path
p=Path(__file__).parent/'project';f=p/'scripts/PondLevel.gd';s=f.read_text('utf8');a=s.index(' for i in 28:',s.index('func _build_boundary()'));b=s.index('func pad_geometry',a);s=s[:a]+' # Horizon geometry is provided by the continuous ridge belts.\n\n'+s[b:];f.write_text(s,'utf8')
f=p/'scripts/ScenicAtlas.gd';s=f.read_text('utf8').replace(" for layer in 3: ridges(layer)",""" var lit_window=StandardMaterial3D.new();lit_window.albedo_color=Color('d9af75');lit_window.emission_enabled=true;lit_window.emission=Color('f6bd75');lit_window.emission_energy_multiplier=.45;mats['lanternpaper']=lit_window
 for layer in 3: ridges(layer)""").replace("'+d29956'","'lanternpaper'");s=s.replace("  beam(root,end,.19,'685d47');put('ell',end+Vector3.UP*.26,Vector3(4.4-.49*k,1.21-.115*k,3.2-.22*k),['405f51','53775f','718c69'][k%3],Vector3(.05,a,.08))", """  beam(root,end,.19,'685d47')
  var lateral=dir.cross(Vector3.UP)
  for sub in 4:
   var off=dir*(.55*cos(sub*2.7)) + lateral*(sub-1.5)*.51
   put('ell',end+off+Vector3.UP*(.20+.22*sin(sub*3.1+k)),Vector3(2.40-.26*k,1.35-.13*k,1.92-.18*k),['405f51','53775f','688666'][(k+sub)%3],Vector3(.12,a+sub*.52,.14))""");f.write_text(s,'utf8')
f=p/'scripts/PondKit.gd';s=f.read_text('utf8').replace("  put('box',Vector3(x*1.52,5.50,-7.2),Vector3(.92,.15,12.),'4a605d',Vector3(0,0,x*-.20))", """  put('box',Vector3(x*1.52,5.50,-7.2),Vector3(.20,.24,11.8),'80553e')
  for bay in 4:
   var zz=-11.325+bay*2.75
   for side in [-1,1]:
    put('box',Vector3(x*1.52,5.13,zz+side*.91),Vector3(.10,.10,.95),'ab8662',Vector3(side*.72,0,0))
  for zz in [-12.7,-4.45]:
   put('box',Vector3(x*.92,5.92,zz),Vector3(2.24,.15,1.26),'435e5a',Vector3(0,0,-x*.22))
   for rib in 9:put('cyl',Vector3(x*.95,6.02,zz-.54+rib*.135),Vector3(.056,2.13,.056),'72877b',Vector3(0,0,PI/2.-x*.22))
   put('cyl',Vector3(x*1.63,5.18,zz),Vector3(.43,.48,.43),'b76a4e');put('cyl',Vector3(x*1.63,4.90,zz),Vector3(.39,.07,.39),'c59d62')""");s=s.replace(' # Wooden cross slats', ''' # Upper latticework only: keep the walkable pavilion opening free.
 for face in 4:
  var q=Basis(Vector3.UP,face*PI/2.);var yaw=face*PI/2.
  for side in [-1,1]:
   for i in 4:
    var pos=Vector3(side*(1.34+.32*i),7.28,2.59)
    put('box',q*pos,Vector3(.065,.61,.09),'ae8156',Vector3(0,yaw,0))
   for dy in [-.27,.0,.27]:put('box',q*Vector3(side*1.81,7.28+dy,2.59),Vector3(1.34,.075,.105),'b88c62',Vector3(0,yaw,0))
 # Wooden cross slats''');f.write_text(s,'utf8')
