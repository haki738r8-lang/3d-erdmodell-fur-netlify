import bpy,sys
import numpy as np
from mathutils import Vector
for n in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f'dec/{n}.glb')
    S=bpy.context.scene;r=bpy.data.objects['Human.rig'];act=bpy.data.actions['walk'];r.animation_data.action=act
    try:r.animation_data.action_slot=act.slots[0]
    except Exception as e:print(e)
    print(n,S.render.fps)
    for t in r.animation_data.nla_tracks:t.mute=True
    f0,f1=act.frame_range;L=[]
    for i in range(33):
        f=f0+(f1-f0)*i/32;S.frame_set(int(f),subframe=f%1);L.append([list(r.matrix_world@r.pose.bones[b].head) for b in('foot_l','ball_l','foot_r','ball_r','pelvis','head')])
    L=np.array(L);dt=(f1-f0)/32/S.render.fps;print('dur',(f1-f0)/S.render.fps);
    v=np.diff(L[:,:,1],axis=0)/dt
    for k in(1,3):print('ball z',L[:,k,2].round(3),'\nvy',v[:,k].round(2))
    print('pelvis',L[0,4],L[-1,4],L[:,4,1].min(),L[:,4,1].max())
    r.data.pose_position='REST';bpy.context.view_layer.update()
    for b in('upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','head','neck_01','spine_03','pelvis'):print(b,[round(x,3) for x in r.data.bones[b].head_local],end=' ')
    for o in bpy.data.objects:
        if o.type=='MESH':
            m=o.data.materials[0] if o.data.materials else None
            if m and m.node_tree:print(o.name,[x.image.name for x in m.node_tree.nodes if x.type=='TEX_IMAGE'],getattr(m,'blend_method',None),len(o.data.vertices))
