from pathlib import Path
p=Path(__file__).parent/'project';f=p/'scripts/PondKit.gd';s=f.read_text('utf8');s=s.replace(' var m=StandardMaterial3D.new();var hex=', ''' if c in ['977257','a58162','aa7954','ca9c64','897159','927c62','715844','80553e']:
  var wood=ShaderMaterial.new();wood.shader=preload('res://shaders/timber.gdshader');wood.set_shader_parameter('timber',Color(c));mats[c]=wood;return wood
 var m=StandardMaterial3D.new();var hex=''');f.write_text(s,'utf8')
f=p/'shaders/pond.gdshader';s=f.read_text('utf8').replace('float fres=pow', '''float cell=abs(sin(p.x*2.7+p.y*.92+h*4.+TIME*.49)+sin(p.y*3.1-p.x*.75-h*3.-TIME*.32));float lace=(1.-smoothstep(.018,.19+fwidth(cell),cell))*(1.-smoothstep(.12,1.,thick));col+=vec3(.083,.075,.030)*lace*(1.-night);float fres=pow''');f.write_text(s,'utf8')
f=p/'shaders/morning.gdshader';s=f.read_text('utf8').replace('smoothstep(.075,.0,length(fract(star)-.5))','(1.-smoothstep(.0,.075,length(fract(star)-.5)))');f.write_text(s,'utf8')
