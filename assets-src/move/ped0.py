import bpy,sys
for n in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f'dec/{n}.glb')
    print('##',n)
    for o in bpy.data.objects:
        if o.type=='MESH':print(o.name,len(o.data.polygons),[round(x,3) for x in o.dimensions],o.parent.name if o.parent else None,[m.name for m in o.data.materials],[round(v,3) for v in o.scale])
        elif o.type=='ARMATURE':print('ARM',o.name,[b.name for b in o.data.bones],o.scale[:],o.rotation_quaternion[:])
    for a in bpy.data.actions:print(a.name,a.frame_range[:])
