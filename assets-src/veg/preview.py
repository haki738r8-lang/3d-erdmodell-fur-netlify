# render shipped GLBs in Cycles with sun+sky. args: out samples w h cam(x,y,z) target(x,y,z) lens items name:x:y[:rot]
import warnings; warnings.simplefilter("ignore")
import bpy,sys,math,numpy as np
from mathutils import Vector
import os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from glb import read,OUT
def load(name,x=0,y=0,rot=0,emit=False,sc=1,x0=[{}]):
    ob=[]
    for k,p in enumerate(read(name)):
        key=(name,k,emit); 
        if key not in x0[0]:
            me=bpy.data.meshes.new(name); me.from_pydata(p['v'].tolist(),[],p['f'].tolist()); li=p['f'].ravel(); uv=p['t'][li].copy(); uv[:,1]=1-uv[:,1]; me.uv_layers.new(name='UV').data.foreach_set('uv',uv.astype('f4').ravel())
            ca=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.c_[p['c'],np.ones(len(p['c']))].astype('f4').ravel()); me.shade_smooth(); me.normals_split_custom_set_from_vertices(p['n'].tolist())
            m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); o=n.new('ShaderNodeOutputMaterial'); t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(OUT+p['tex'],check_existing=True); t.image.alpha_mode='CHANNEL_PACKED'
            c=n.new('ShaderNodeVertexColor'); c.layer_name='Col'; mu=n.new('ShaderNodeVectorMath'); mu.operation='MULTIPLY'; l.new(t.outputs[0],mu.inputs[0]); l.new(c.outputs[0],mu.inputs[1])
            if emit:
                b=n.new('ShaderNodeEmission'); A=n.new('ShaderNodeAmbientOcclusion'); A.samples=2; A.inputs['Distance'].default_value=1.1; r=n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.1; r.inputs['From Max'].default_value=.8; r.inputs['To Min'].default_value=.55; r.inputs['To Max'].default_value=1.12; r.clamp=True; q=n.new('ShaderNodeVectorMath'); q.operation='SCALE'; l.new(A.outputs['AO'],r.inputs['Value']); l.new(mu.outputs[0],q.inputs[0]); l.new(r.outputs[0],q.inputs['Scale']); l.new(q.outputs[0],b.inputs[0]); s=b
            else:
                b=n.new('ShaderNodeBsdfDiffuse'); l.new(mu.outputs[0],b.inputs[0]); s=b
                if p['mask']: # unflipped normals + a little translucency, like a game foliage shader
                    ge=n.new('ShaderNodeNewGeometry'); at=n.new('ShaderNodeVectorMath'); at.operation='SCALE'; mm=n.new('ShaderNodeMath'); mm.operation='MULTIPLY_ADD'; mm.inputs[1].default_value=-2; mm.inputs[2].default_value=1; l.new(ge.outputs['Backfacing'],mm.inputs[0]); l.new(ge.outputs['Normal'],at.inputs[0]); l.new(mm.outputs[0],at.inputs['Scale']); l.new(at.outputs[0],b.inputs['Normal'])
                    tl=n.new('ShaderNodeBsdfTranslucent'); l.new(mu.outputs[0],tl.inputs[0]); mz=n.new('ShaderNodeMixShader'); mz.inputs[0].default_value=.28; l.new(b.outputs[0],mz.inputs[1]); l.new(tl.outputs[0],mz.inputs[2]); s=mz
            if p['mask']:
                tr=n.new('ShaderNodeBsdfTransparent'); ms=n.new('ShaderNodeMixShader'); g=n.new('ShaderNodeMath'); g.operation='GREATER_THAN'; g.inputs[1].default_value=.4; l.new(t.outputs['Alpha'],g.inputs[0]); l.new(g.outputs[0],ms.inputs[0]); l.new(tr.outputs[0],ms.inputs[1]); l.new(s.outputs[0],ms.inputs[2]); s=ms
            l.new(s.outputs[0],o.inputs[0]); me.materials.append(m); x0[0][key]=me
        q=bpy.data.objects.new(name,x0[0][key]); q.location=(x,y,0); q.rotation_euler=(0,0,rot); q.scale=(sc,)*3; bpy.context.scene.collection.objects.link(q); ob.append(q)
    return ob
def scene(samples,w,h,transparent=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); load.__defaults__[-1][0].clear(); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=samples; s.cycles.use_denoising=False; s.cycles.transparent_max_bounces=48; s.cycles.max_bounces=2; s.render.threads_mode='FIXED'; s.render.threads=2
    s.render.resolution_x=w; s.render.resolution_y=h; s.view_settings.view_transform='Standard'; s.render.film_transparent=transparent; s.render.image_settings.color_mode='RGBA' if transparent else 'RGB'; return s
def world(s,sun=3.2,sky=.95,el=42,az=200):
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.50,.66,.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=sky
    l=bpy.data.lights.new('s','SUN'); l.energy=sun; l.angle=.01; l.color=(1,.94,.84); o=bpy.data.objects.new('s',l); e=math.radians(el);a=math.radians(az); d=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); s.collection.objects.link(o)
def box(x,y,sz,col,z=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,(z if z is not None else sz[2]/2))); o=bpy.context.object; o.scale=sz; m=bpy.data.materials.new('b'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(*col,1); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0; o.data.materials.append(m)
def cam(s,p,t,lens=35):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.clip_end=5000; o=bpy.data.objects.new('c',c); o.location=p; o.rotation_euler=(Vector(p)-Vector(t)).to_track_quat('Z','Y').to_euler(); s.collection.objects.link(o); s.camera=o
if __name__=='__main__':
    a=sys.argv; f=lambda q:tuple(map(float,q.split(','))); s=scene(int(a[2]),int(a[3]),int(a[4])); world(s); box(0,0,(4000,4000,.02),(.16,.16,.16),-.012); cam(s,f(a[5]),f(a[6]),float(a[7]))
    for it in a[8:]:
        q=it.split(':'); 
        if q[0]=='man': box(float(q[1]),float(q[2]),(.45,.28,1.8),(.6,.08,.06))
        elif q[0]=='wall': box(0,float(q[2]),(200,.3,float(q[1])),(.55,.5,.42))
        elif q[0]=='lawn': box(float(q[1]),float(q[2]),(float(q[3]),float(q[4]),.01),(.045,.05,.02),.004)
        else: load(q[0],float(q[1]),float(q[2]),float(q[3]) if len(q)>3 else 0)
    s.render.filepath=os.path.abspath(a[1]); bpy.ops.render.render(write_still=True)
