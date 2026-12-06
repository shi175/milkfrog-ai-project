studio=bpy.data.collections.new('Studio | render only');S.collection.children.link(studio)
def stageobj(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    studio.objects.link(o)
def look(o,at):o.rotation_euler=(V(at)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,xyz,energy,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=xyz;look(o,(0,0,.9))
light('Key | softbox',(-3,-4,5),220,3.8);light('Fill | face',(3,-2,3),75,3);light('Rim | shoulders',(1.5,2.4,4.2),140,3)
cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Portrait'));studio.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=2.12;cam.location=(.8,-5,1.20);look(cam,(0,0,.89));S.camera=cam
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.003));floor=bpy.context.object;floor.name='Studio sweep';stageobj(floor)
m=bpy.data.materials.new('Studio | fog white');m.diffuse_color=(.80,.82,.79,1);floor.data.materials.append(m)
S.world=bpy.data.worlds.new('Diffuse daylight');S.world.use_nodes=True;bg=S.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.82,.85,.89,1);bg.inputs[1].default_value=.68
S.render.engine='CYCLES';S.cycles.samples=24;S.cycles.use_denoising=True;S.render.resolution_x=560;S.render.resolution_y=650;S.render.resolution_percentage=100
S.view_settings.view_transform='Standard';S.view_settings.look='None';S.view_settings.exposure=-.25;S.render.image_settings.file_format='PNG';S.render.film_transparent=False
path=S.world.node_tree.nodes.new('ShaderNodeLightPath');mx=S.world.node_tree.nodes.new('ShaderNodeMixShader');out=S.world.node_tree.nodes.get('World Output');sky=S.world.node_tree.nodes.new('ShaderNodeBackground');sky.inputs[0].default_value=(1,1,1,1);sky.inputs[1].default_value=1.18
for a,b in [(path.outputs['Is Camera Ray'],mx.inputs[0]),(bg.outputs[0],mx.inputs[1]),(sky.outputs[0],mx.inputs[2]),(mx.outputs[0],out.inputs[0])]:S.world.node_tree.links.new(a,b)
floor.is_shadow_catcher=True
bg.inputs[1].default_value=.48
for o in studio.objects:o.hide_set(True)
active(rig)
for sc in bpy.data.screens:
    for a in sc.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.overlay.show_overlays=False;sp.shading.type='MATERIAL';sp.shading.studiolight_rotate_z=0.5;sp.shading.color_type='VERTEX';sp.shading.light='STUDIO';sp.shading.show_shadows=True;sp.shading.show_cavity=False;sp.region_3d.view_distance=3.35;sp.region_3d.view_location=(0,0,.92);sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion();sp.region_3d.view_perspective='ORTHO'
S.sync_mode='FRAME_DROP';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MilkFrog.blend'),compress=True)
print('SAVED',len(body.data.vertices),'vertices on skin',flush=True)

