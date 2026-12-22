import json,os
B=json.load(open('built.json')); OUT='../../public/assets/'
N=dict(stSwing='swing direction x, 2 seats',stNestSwing='swing direction x',stSlideTower='slide runs out towards +x, ladder at -x; tower centre is the origin',stClimbNet='8 sided rope pyramid, 4.3 m',stSeesaw='beam along x',stSpring='horse, head towards +x',stSandbox='3 x 3 m, closed top boards',stCarousel='1.9 m',stClimbFrame='arch along x, ring/rope gantry on +y',stBalance='course along x, 5.7 m',stPlayhouse='door at +x',stTableTennis='long side x, net along y',stGoal='7.32 x 2.44 m, opening faces +x, net is alpha mask; goal line at x=+1.0',stBasket='board faces +x; board plane at x=0, pole at x=-1.2, rim 3.05 m',
stLampModern='pole at origin, arm to +x, light point about [1.05,0,6.1]',stLampOld='light point about [0,0,3.45]',stBench='seat length along y, no back',stBenchBack='faces +x, length along y',stBin='opening all round',stBikeRack='3 hoops spaced .8 m along y, hoops lie in xz',stBollard='',stHydrant='',stTraffic='vehicle head faces +x (towards the traffic), pedestrian head faces +y',stBusStop='open side +x (towards the road), length along y, stop sign at -y end',stPostBox='slots face +x',stCharger='sockets face +x',stRecycling='pair along y, holes face +x',stCabinet='doors face +x',stSign='faces +x (parking sign)',stFountain='3.9 m',stFence='1 m module x -.5..+.5, post at x=-.5; add one more post or module at the end',stFenceWood='1 m module x -.5..+.5, pickets towards +y, post at x=-.5',stWall='1 m module x -.5..+.5, brick pattern tiles, height 1.595',stTableSet='chairs at -x and +x',stParasol='',stManhole='flat disc at z=.006, use on roads/pavement with a small height offset',stTrash='fronts face about +x')
near={k:(30 if B[k]['near']['triangles']>1500 else 25) for k in B}
o=dict(area='street',axes='vertices Z up, +X forward, metres, origin on the ground',textures=['st_trim.webp','st_detail.webp','st_alpha.webp','st_ph.webp'],
 materials=dict(st='trim atlas x COLOR_0',stD='detail atlas x COLOR_0 (signs, bricks, sand, manhole)',stPH='Poly Haven scans x COLOR_0',stA='alpha mask .4, double sided (nets, chains)',glass='BLEND, no texture',lampF='luminaire, make emissive at night',sigR='signal red',sigY='signal yellow',sigG='signal green'),
 note='COLOR_0 (uint16 normalised, linear) holds paint colour, baked ambient occlusion and ground grime. It must be multiplied with the base colour.',models={})
for k,v in B.items():
    a,b=v['near'],v['far']
    o['models'][k]=dict(file=a['file'],triangles=a['triangles'],dimensions=[round(y-x,2) for x,y in zip(a['min'],a['max'])],min=a['min'],max=a['max'],materials=a['materials'],lod=[dict(file=a['file'],triangles=a['triangles'],maxDistance=near[k]),dict(file=b['file'],triangles=b['triangles'],maxDistance=250)],notes=N[k])
    assert b['triangles']<=.12*a['triangles'],k
json.dump(o,open(OUT+'street.json','w'),indent=1); print(len(o['models']),sum(v['near']['triangles'] for v in B.values()),sum(v['far']['triangles'] for v in B.values()))
import struct,re
def bytes_(): return sum(os.path.getsize(OUT+f) for f in os.listdir(OUT) if re.match(r'st[A-Z_]',f))
exp={'stSwing','stSlideTower','stClimbNet','stSeesaw','stSpring','stSandbox','stCarousel','stClimbFrame','stNestSwing','stBalance','stPlayhouse','stTableTennis','stGoal','stBasket','stLampModern','stLampOld','stBench','stBenchBack','stBin','stBikeRack','stBollard','stHydrant','stTraffic','stBusStop','stPostBox','stCharger','stRecycling','stCabinet','stSign','stFountain','stFence','stFenceWood','stWall','stTableSet','stParasol','stManhole','stTrash'}
print('missing',exp-set(B)); 
import numpy as np
for k in B:
    for t in('near','far'):
        d=open(OUT+B[k][t]['file'],'rb').read(); assert struct.unpack('<I',d[8:12])[0]==len(d); j=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+j]); b=d[28+j:]
        assert len(g['nodes'])==1==len(g['meshes'])
        for a in g['accessors']:
            v=g['bufferViews'][a['bufferView']]; assert v['byteOffset']+v['byteLength']<=len(b)
            if a['componentType']==5126: x=np.frombuffer(b,'<f4',v['byteLength']//4,v['byteOffset']); assert np.isfinite(x).all(),k
        for i in g.get('images',[]): assert os.path.exists(OUT+i['uri'])
print('MB',bytes_()/1e6)
open(OUT+'CREDITS-street.txt','w').write('''Street furniture and playground set (stX.glb, st_*.webp)
Models: own work, built with scripts in assets-src/street, except the two below.

Poly Haven (https://polyhaven.com), licence CC0 1.0. Credit is not required, given as courtesy.
Models (decimated, textures packed into st_ph.webp): fire_hydrant (stHydrant), street_lamp_01 (stLampOld)
Textures (cropped, recoloured and packed into st_trim.webp / st_detail.webp):
'''+'\n'.join(f'  {t}  https://polyhaven.com/a/{t}' for t in ['hinoki_planks','wood_planks_grey','brown_planks_09','coated_pine','green_metal_rust','rubberized_track','concrete_wall_008','gravel_concrete','granular_concrete','stone_wall_03','sand_01','playground_sand','rock_wall_17'])+'''
  fire_hydrant  https://polyhaven.com/a/fire_hydrant
  street_lamp_01  https://polyhaven.com/a/street_lamp_01
Signs, posters, timetable and labels: own drawings, no brands. Lettering rendered with a system font (Liberation Sans / DejaVu Sans).
''')
