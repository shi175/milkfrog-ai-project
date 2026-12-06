extends SceneTree
func _initialize():call_deferred('run')
func run():
 var g=load('res://main.tscn').instantiate();root.add_child(g);g.records.set_value('modes/night','finished',true);g.select_mode('launch');await create_timer(2.).timeout;var orig=g.water_mat.shader.code
 for opt in ['old','noNormal','noSSR','flat','norm']:
  var st=orig;if opt=='noNormal':st=st.replace('NORMAL=n;','n=normalize(mat3(VIEW_MATRIX)*vec3(0.,1.,0.));NORMAL=n;')
  if opt=='noSSR':g.env_ref.ssr_enabled=false;st=st.replace('EMISSION=reflected','EMISSION=0.*reflected')
  if opt=='flat':st=st.replace('void fragment(){','void fragment(){').replace('ROUGHNESS=.24+.11*h;','ROUGHNESS=.8;').replace('METALLIC=.12+.63*fres;','METALLIC=0.;').replace('SPECULAR=.40;','SPECULAR=0.;')
  if opt=='norm':st=st.replace('render_mode cull_disabled;','render_mode unshaded;').replace('ALBEDO=mix(col,','ALBEDO=mix(col,').replace('ROUGHNESS=.24+.11*h;','ALBEDO=vec3(slope*2.+.5,.4);EMISSION=vec3(0.);ROUGHNESS=1.;')
  var sh=Shader.new();sh.code=st;g.water_mat.shader=sh;await create_timer(.48).timeout;await RenderingServer.frame_post_draw;root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]+'/'+opt+'.png')
 quit()
