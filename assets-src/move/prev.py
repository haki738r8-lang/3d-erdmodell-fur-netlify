# prev.py out.png az el file.glb[:up] ... : renders each in a row grid ; up=y|z (format of file)
import bpy,sys,math,os
from mathutils import Vector
from PIL import Image
a=sys.argv[1:];out,az,el,W,H=a[0],float(a[1]),float(a[2]),int(a[3]),int(a[4]);fs=a[5:]
ims=[]
for f in fs:
    p=f.split(':');f=p[0];zup=len(p)>1 and 'z' in p[1];close=float(p[2]) if len(p)>2 else 1;az_=float(p[3]) if len(p)>3 else az;el_=float(p[4]) if len(p)>4 else el
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    S=bpy.context.scene
    ob=[o for o in S.objects if o.type=='MESH']
    if zup:
        for o in [o for o in S.objects if not o.parent]:
            o.rotation_mode='QUATERNION'; from mathutils import Quaternion
            o.matrix_world=__import__('mathutils').Matrix.Rotation(-math.pi/2,4,'X')@o.matrix_world
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    P=[]
    for o in ob:
        if o.hide_render or 'Icosphere' in o.name: o.hide_render=True;continue
        e=o.evaluated_get(dg);P+=[e.matrix_world@Vector(c) for c in e.bound_box]
    lo=Vector([min(v[i] for v in P) for i in range(3)]);hi=Vector([max(v[i] for v in P) for i in range(3)])
    c=(lo+hi)/2;r=(hi-lo).length/2
    for m in bpy.data.materials:
        n=m.name.lower()
        b=m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
        if b and 'paint' in n and os.environ.get('PAINT'):
            nt=m.node_tree;mx=nt.nodes.new('ShaderNodeVectorMath');mx.operation='MULTIPLY';mx.inputs[1].default_value=[float(x) for x in os.environ['PAINT'].split(',')];l=b.inputs['Base Color'].links
            if l:nt.links.new(l[0].from_socket,mx.inputs[0])
            nt.links.new(mx.outputs[0],b.inputs['Base Color']);b.inputs['Coat Weight'].default_value=.6;b.inputs['Roughness'].default_value=.25
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,lo.z-.002));pl=bpy.context.object
    m=bpy.data.materials.new('g');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.16,.16,.165,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9;pl.data.materials.append(m)
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];sk=nt.nodes.new('ShaderNodeTexSky')
    try: sk.sky_type='MULTIPLE_SCATTERING'
    except: pass
    sk.sun_elevation=math.radians(38);sk.sun_rotation=math.radians(200);sk.sun_size=math.radians(6) if hasattr(sk,'sun_size') else 0;sk.sun_intensity=.5
    nt.links.new(sk.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.13
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(cam);S.camera=cam;cam.data.lens=50
    A,E=math.radians(az_),math.radians(el_);d=Vector((math.cos(A)*math.cos(E),math.sin(A)*math.cos(E),math.sin(E)))
    cam.location=c+d*r*2.9/close;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    S.render.engine='CYCLES';S.cycles.samples=16;S.cycles.use_denoising=True;S.cycles.max_bounces=4;S.render.resolution_x=W;S.render.resolution_y=H;S.view_settings.view_transform='AgX'
    S.render.threads_mode='FIXED';S.render.threads=2
    S.render.filepath='/tmp/claude-0/s/334990732506/scratchpad/_p.png';bpy.ops.render.render(write_still=True);ims.append(Image.open(S.render.filepath).convert('RGB').copy())
n=2 if len(ims)>1 else 1;R=(len(ims)+n-1)//n;o=Image.new('RGB',(W*n,H*R))
for i,im in enumerate(ims):o.paste(im,(i%n*W,i//n*H))
o.save(out)
