# render.py out.png W H camx camy camz tx ty tz [fov] -- name:x:y:rot ...   (reads the written glb files, so it also checks them)
import bpy,sys,struct,json,numpy as np,math,os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/assets/')
i=sys.argv.index('--'); a=sys.argv[1:i]; items=sys.argv[i+1:]; W,H=int(a[1]),int(a[2]); cam=list(map(float,a[3:9])); fov=float(a[9]) if len(a)>9 else 45
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; mats={}
def mat(m,g):
    n=m['name']
    if n in mats: return mats[n]
    x=mats[n]=bpy.data.materials.new(n); x.use_nodes=True; t=x.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.55 if n!='glass' else .05; p=m['pbrMetallicRoughness']
    if 'baseColorTexture' in p:
        im=bpy.data.images.load(OUT+g['images'][g['textures'][p['baseColorTexture']['index']]['source']]['uri'],check_existing=True); tn=t.nodes.new('ShaderNodeTexImage'); tn.image=im; vc=t.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Col'; mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
        t.links.new(tn.outputs[0],mx.inputs[6]); t.links.new(vc.outputs[0],mx.inputs[7]); t.links.new(mx.outputs[2],b.inputs['Base Color'])
        if m.get('alphaMode')=='MASK': q=t.nodes.new('ShaderNodeMath'); q.operation='GREATER_THAN'; q.inputs[1].default_value=.4; t.links.new(tn.outputs[1],q.inputs[0]); t.links.new(q.outputs[0],b.inputs['Alpha'])
    else: b.inputs['Base Color'].default_value=p['baseColorFactor']; b.inputs['Alpha'].default_value=p['baseColorFactor'][3]
    if n=='lampF': b.inputs['Emission Color'].default_value=(1,.9,.7,1); b.inputs['Emission Strength'].default_value=.4
    return x
def load(f,x,y,r):
    d=open(OUT+f+'.glb','rb').read(); jl=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+jl]); B=d[28+jl:]
    def ac(i):
        q=g['accessors'][i]; v=g['bufferViews'][q['bufferView']]; t={5126:'<f4',5123:'<u2',5125:'<u4'}[q['componentType']]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[q['type']]; return np.frombuffer(B,t,q['count']*n,v['byteOffset']).reshape(-1,n)
    for p in g['meshes'][0]['primitives']:
        P=ac(p['attributes']['POSITION']); N=ac(p['attributes']['NORMAL']); U=ac(p['attributes']['TEXCOORD_0']).copy(); U[:,1]=1-U[:,1]; I=ac(p['indices']).reshape(-1,3)
        me=bpy.data.meshes.new(f); me.from_pydata(P.tolist(),[],I.tolist()); uv=me.uv_layers.new(); uv.data.foreach_set('uv',U[I.ravel()].ravel())
        if 'COLOR_0' in p['attributes']: c=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); c.data.foreach_set('color',(ac(p['attributes']['COLOR_0'])/65535.).ravel())
        me.polygons.foreach_set('use_smooth',[True]*len(I)); me.normals_split_custom_set_from_vertices(N.tolist()); me.materials.append(mat(g['materials'][p['material']],g)); o=bpy.data.objects.new(f,me); o.location=(x,y,0); o.rotation_euler=(0,0,math.radians(r)); sc.collection.objects.link(o)
def simple(name,col):
    x=bpy.data.materials.new(name); x.use_nodes=True; x.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*col,1); x.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9; return x
for it in items:
    q=it.split(':')
    if q[0]=='REF': bpy.ops.mesh.primitive_cube_add(size=1,location=(float(q[1]),float(q[2]),.9)); o=bpy.context.object; o.scale=(.25,.45,1.8); o.data.materials.append(simple('ref',(.5,.25,.2))); continue
    load(q[0],float(q[1]),float(q[2]),float(q[3]) if len(q)>3 else 0)
bpy.ops.mesh.primitive_plane_add(size=300); g=bpy.context.object; gm=simple('gr',(.3,.28,.25)); t=gm.node_tree; ns=t.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=60; ns.inputs['Detail'].default_value=8; tc=t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['Object'],ns.inputs['Vector']); cr=t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.14,.135,.125,1); cr.color_ramp.elements[1].color=(.33,.31,.28,1); t.links.new(ns.outputs[0],cr.inputs[0]); t.links.new(cr.outputs[0],t.nodes['Principled BSDF'].inputs['Base Color']); g.data.materials.append(gm)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.75,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.75
s=bpy.data.lights.new('s','SUN'); s.energy=2.7; s.angle=.06; s.color=(1,.94,.85); o=bpy.data.objects.new('s',s); o.rotation_euler=(math.radians(48),0,math.radians(38)); sc.collection.objects.link(o)
from mathutils import Vector
c=bpy.data.cameras.new('c'); c.angle=math.radians(fov); o=bpy.data.objects.new('c',c); o.location=cam[:3]; o.rotation_euler=(Vector(cam[3:])-Vector(cam[:3])).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o); sc.camera=o
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP',16)); sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.cycles.transparent_max_bounces=12; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=-.25
sc.render.filepath=os.path.abspath(a[0]); bpy.ops.render.render(write_still=True)
