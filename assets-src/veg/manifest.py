import json,glob,os
A='../../public/assets/'; M={}
for f in('trees','plants','far'): M.update(json.load(open(f'man_{f}.json')))
desc=dict(vegA='linden/maple, round crown',vegB='plane tree, wide crown, patchy bark',vegC='hornbeam/poplar, narrow',vegD='young street tree with stakes',vegP='fir',vegT='date palm')
sp={k:dict(label=v,height=M[k+'_near']['dimensions'][2],crownDiameter=max(M[k+'_near']['dimensions'][:2]),summer=[k+s for s in('_near.glb','_mid.glb','_far.glb')],winter=[(k+'w' if k in('vegA','vegB','vegC','vegD') else k)+s for s in('_near.glb','_mid.glb','_far.glb')]) for k,v in desc.items()}
notes={'vegHedge':'1 m module, tile along X with step 1.0; leaves overhang 6 cm at both ends','vegGrass':'1 x 1 m patch, step ~0.93 m, random Z rotation, scale .9-1.15; put a green ground below','vegGrassTall':'1 x 1 m meadow patch','vegFlowers':'1 x 1 m bed, rotate in 90 degree steps','vegD_near':'small tree, deliberately below 6k triangles'}
out=dict(area='veg',axes='Z up, metres, origin on the ground',lodDistances=dict(near=[0,35],mid=[35,140],far=[140,None],ground=[0,40]),
 shading='COLOR_0 (linear) = crown occlusion and tint, multiply with base colour. Leaf normals are crown normals: do NOT flip them on back faces. Far models: no shadow casting/receiving.',species=sp,models={k:dict(**v,**({'notes':notes[k]} if k in notes else {})) for k,v in M.items()})
json.dump(out,open(A+'veg.json','w'),indent=1)
t=sum(os.path.getsize(f) for f in glob.glob(A+'veg*')); print('total MB',t/1e6)
for k,v in M.items(): print(k,v['triangles'],v['dimensions'],v['bytes']//1024,'KB')
for k,v in M.items():
    for x in v['textures']: assert os.path.exists(A+x),x
    assert os.path.exists(A+v['file'])
