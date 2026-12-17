"""Run in Blender. Render actual original mesh; no imported reference geometry."""
import bpy,bmesh,json,math,hashlib
from pathlib import Path
from mathutils import Vector
R=Path('fieldline-s84').resolve();D=json.loads((R/'model_source.json').read_text());P=R/'previews';P.mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials):bpy.data.materials.remove(m)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
collection=bpy.data.collections.new('FIELDLINE_S84_ORIGINAL');scene.collection.children.link(collection)
def xyz(a):return (a[0],-a[2],a[1])
def game(a):return (a[0],a[2],-a[1])
tex=bpy.data.images.load(str(R/'textures/fieldline_s84.png'));tex.name='fieldline_s84_single_256_atlas';tex.pack()
mat=bpy.data.materials.new('S84 / single pixel atlas');mat.use_nodes=True;mat.diffuse_color=(.23,.33,.26,1)
node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=tex;node.interpolation='Closest';node.extension='EXTEND'
bs=mat.node_tree.nodes.get('Principled BSDF');mat.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color']);mat.node_tree.links.new(node.outputs['Alpha'],bs.inputs['Alpha']);bs.inputs['Roughness'].default_value=.83
if 'Specular IOR Level' in bs.inputs:bs.inputs['Specular IOR Level'].default_value=.18
if hasattr(mat,'surface_render_method'):mat.surface_render_method='DITHERED'
elif hasattr(mat,'blend_method'):mat.blend_method='HASHED'
mat.use_backface_culling=False
root=bpy.data.objects.new('S84_MODEL_ROOT',None);collection.objects.link(root)
groupobj={}
for name,g in D['groups'].items():
 o=bpy.data.objects.new(name,None);collection.objects.link(o);o.parent=root;o.location=xyz(g['pivot']);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.15;groupobj[name]=o
meshes=[]
for ob in D['objects']:
 vertices=[xyz(v) for v in ob['vertices']];mesh=bpy.data.meshes.new(ob['name']+'_mesh');mesh.from_pydata(vertices,[],ob['faces']);mesh.update()
 uv=mesh.uv_layers.new(name='UVMap')
 for poly,coords in zip(mesh.polygons,ob['uv']):
  for li,coord in zip(poly.loop_indices,coords):uv.data[li].uv=coord
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
 o=bpy.data.objects.new(ob['name'],mesh);collection.objects.link(o);o.data.materials.append(mat)
 o.parent=groupobj[ob['group']];o.matrix_parent_inverse.identity();o.location=-o.parent.location
 meshes.append(o)
 for face in o.data.polygons:face.use_smooth=False
 o['assembly']=ob['group'];o['source']='Original procedural geometry'
bpy.context.view_layer.update()
pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
mins=[min(p[i] for p in pts) for i in range(3)];maxs=[max(p[i] for p in pts) for i in range(3)]
# Exact check of each source vertex, not only approximate bounding dimensions.
for o,source in zip(meshes,D['objects']):
 for v,q in zip(o.data.vertices,source['vertices']):assert ((o.matrix_world@v.co)-Vector(xyz(q))).length<2e-6,(o.name,v.index)
for g in groupobj.values():g['purpose']=D['groups'][g.name]['purpose']
# Corrected outward normals and UVs, while retaining native IV game coordinates.
def obj_export(filename,items,origin=(0,0,0)):
 lines=['# Original Fieldline S84; +Y up +Z front','mtllib fieldline_s84.mtl'];index=1;origin=Vector(origin)
 for o in items:
  lines.append('o '+o.name);mesh=o.data
  for poly in mesh.polygons:
   vertices=[Vector(game(o.matrix_world@mesh.vertices[v].co))-origin for v in poly.vertices]
   normal=game(poly.normal);uv=[mesh.uv_layers.active.data[i].uv for i in poly.loop_indices]
   for v in vertices:lines.append('v '+' '.join(f'{a:.7f}' for a in v))
   for t in uv:lines.append('vt '+' '.join(f'{a:.8f}' for a in t))
   for _ in vertices:lines.append('vn '+' '.join(f'{a:.7f}' for a in normal))
   lines.append('usemtl atlas');lines.append('f '+' '.join(f'{k}/{k}/{k}' for k in range(index,index+len(vertices))));index+=len(vertices)
 (R/filename).write_text('\n'.join(lines)+'\n')
obj_export('fieldline_s84.obj',meshes)
obj_export('fieldline_s84_body.obj',[o for o in meshes if not o['assembly'].startswith('wheel_')])
obj_export('fieldline_s84_wheel.obj',[o for o in meshes if o['assembly']=='wheel_front_left'],D['groups']['wheel_front_left']['pivot'])
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.cycles.max_bounces=6;scene.cycles.transparent_max_bounces=8
scene.render.resolution_x=1600;scene.render.resolution_y=1120;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='Standard'
try:scene.view_settings.look='Medium High Contrast'
except TypeError:scene.view_settings.look='None'
scene.view_settings.exposure=0;scene.view_settings.gamma=1
world=bpy.data.worlds.new('Studio world') if not scene.world else scene.world;scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.63,.70,.72,1);world.node_tree.nodes['Background'].inputs[1].default_value=.45
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.438));floor=bpy.context.object;floor.name='STUDIO_floor'
fmat=bpy.data.materials.new('STUDIO_floor_mat');fmat.use_nodes=True;fmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.205,.238,.225,1);fmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1;floor.data.materials.append(fmat)
def area(name,loc,power,size,target):
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('STUDIO_key',(4,-4.5,8),1300,6,(0,-1,.6));area('STUDIO_fill',(-5,-2,4),800,5,(0,-1,.7));area('STUDIO_rim',(1,5,7),1700,5,(0,-.7,.8))
camdata=bpy.data.cameras.new('S84_VIEW_CAMERA');cam=bpy.data.objects.new('S84_VIEW_CAMERA',camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type='ORTHO';camdata.ortho_scale=6.8;camdata.lens=45
def view(filename,loc,target,scale=6.8):
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 scene.render.filepath=str(P/filename);bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
for o in list(groupobj.values())+meshes:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(R/'fieldline_s84.glb'),export_format='GLB',use_selection=True,export_animations=False,export_yup=True)
view('front_three_quarter.png',(6.7,-8.5,4.9),(0,-1.15,.71),6.9)
view('rear_three_quarter.png',(-5.8,6.3,3.9),(0,-.70,.67),6.6)
view('side_profile.png',(7,-1.15,1.05),(0,-1.15,.78),6.2)
groupobj['door_left'].rotation_euler[2]=-math.radians(66);groupobj['door_right'].rotation_euler[2]=math.radians(66);groupobj['hood'].rotation_euler[0]=-math.radians(45)
view('open_parts.png',(6.5,-7.7,5.4),(0,-1.2,.70),7.1)
for name in ['door_left','door_right','hood']:groupobj[name].rotation_euler=(0,0,0)
cam.location=(6.7,-8.5,4.9);cam.rotation_euler=(Vector((0,-1.15,.71))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=6.9
bpy.ops.wm.save_as_mainfile(filepath=str(R/'fieldline_s84.blend'))
receipt={'blender_version':bpy.app.version_string,'world_bounds_min':mins,'world_bounds_max':maxs,'mesh_objects':len(meshes),'groups':len(groupobj),'renderer':'Blender Cycles CPU, actual mesh and single PNG atlas','game_runtime_tested':False,'all_source_vertex_world_positions_verified':True,'files':{p.relative_to(R).as_posix():{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in R.rglob('*') if p.is_file()}}
(R/'render_receipt.json').write_text(json.dumps(receipt,indent=2));print('BLENDER_ASSET_RENDER_COMPLETE',json.dumps({k:v for k,v in receipt.items() if k!='files'}))
