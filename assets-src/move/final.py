import json,glob,os,struct
from rast import load
from skin import pose,LAST
import numpy as np
A='/home/user/erde/public/assets/';J=lambda f:json.load(open(f))
def chk(f,skinned=False):
    b=open(f,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);assert struct.unpack('<I',b[8:12])[0]==len(b);assert len(j['meshes'])==1
    if not skinned:assert len(j['nodes'])==1 and set(j['nodes'][0])<={'mesh','name'}
    t=0
    for p in j['meshes'][0]['primitives']:
        assert set(p['attributes'])<={'POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0'},p;t+=j['accessors'][p['indices']]['count']//3;assert j['accessors'][p['indices']]['componentType'] in(5123,5125)
    for i in j['images']:
        assert os.path.exists(A+i['uri']);from PIL import Image as I_;w,h=I_.open(A+i['uri']).size;assert max(w,h)<=1024 and w&(w-1)==0 and h&(h-1)==0,(i,w,h)
    P=[j['accessors'][p['attributes']['POSITION']] for p in j['meshes'][0]['primitives']];lo=np.min([p['min'] for p in P],0);hi=np.max([p['max'] for p in P],0)
    return dict(file=os.path.basename(f),triangles=t,dimensions=[round(float(x),3) for x in hi-lo],min=[round(float(x),3) for x in lo],bytes=len(b),primitives=[j['materials'][p['material']]['name'] for p in j['meshes'][0]['primitives']]),j
V={};notes=dict(Sedan='four-door saloon',Hatch='five-door compact',Kombi='estate, roof rails, glass roof',SUV='SUV, black cladding, full-width tail light',Van='passenger van, sliding door shut lines on both sides',Truck='7.5 t box truck; cab = paint, box body stays white (trim)',Bus='12 m low-floor city bus; doors on the right (-Y); LED destination',Tram='30 m five-module bidirectional tram, one rigid mesh; +X end has lampF, -X end lampR; pantograph top at 4.7 m',Bike='parked on kickstand, leans 5 deg; far has no lamps')
info={'Sedan':'sedan','Hatch':'hatch','Kombi':'kombi','SUV':'suv','Van':'van','Truck':'truck','Bus':'bus','Tram':'tram'}
for n in notes:
    e=dict(notes=notes[n],lod={})
    for l in('near','far'):e['lod'][l],j_=chk(A+f'mv{n}_{l}.glb');e['lod'][l]['texture']=j_['images'][0]['uri']
    if n in info:
        w=J(f'info_{info[n]}.json').get('wheels')
        if w:e['wheelRadius'],e['axlesX']=w['radius'],w['x']
    V['mv'+n]=e
P={};desc={1:'man, navy puffer jacket, beanie, jeans',2:'dark-skinned man, olive parka, scarf',3:'older man, grey hair, charcoal wool coat, scarf',4:'woman, long hair, red coat, white scarf, gloves',5:'dark-skinned woman, cream long puffer, red beanie, tights',6:'grey-haired man, green sweater, chinos, scarf',7:'blonde woman, teal jacket, backpack',8:'woman, black hair, camel coat, blue scarf'}
for i in range(1,9):
    f=A+f'mvPed{i}.glb';e,j=chk(f,True);q=J(f'ped/mvPed{i}.json');Q=[]
    for ph in np.linspace(0,1,49):
        pose(f,'walk',ph);Q.append([LAST['G'][LAST['n'][b]][:3,3].copy() for b in('ball_l','ball_r')])
    Q=np.array(Q);v=-np.diff(Q[:,:,2],axis=0)/(q['anim']['walk']/48);m=np.mean([np.median(v[v[:,k]>.4,k]) for k in(0,1)]);names=[a['name'] for a in j['animations']];assert sorted(names)==['idle','walk']
    e.update(texture=f'mvPed{i}.webp',walkSpeed=round(float(m),3),walkDuration=q['anim']['walk'],idleDuration=q['anim']['idle'],joints=q['joints'],notes=desc[i]);P[f'mvPed{i}']=e
pf,_=chk(A+'mvPedFar.glb')
M=dict(area='move',axes=dict(vehicles='Z up, +X forward, metres, origin on ground at centre',mvPed='EXCEPTION: standard glTF Y up, +Z forward, skinned (JOINTS_0 u8, WEIGHTS_0 normalized u8), clips "walk" (in place, loop) and "idle" (loop)',mvPedFar='Z up, +X forward, static'),
 materials=dict(paint='multiply with the car colour (neutral near-white base, only dark lines/AO in the texture)',glass='opaque dark glass, interior silhouettes painted in the texture; add sky reflection from the normal',lampF='headlights, use as emissive mask at night',lampR='tail lights incl. reversing/indicator segments',trim='everything else, never tint',person='alphaMode MASK .4, double sided (hair)'),vehicles=V,pedestrians=P,mvPedFar=dict(**pf,texture='mvPedFar.webp',notes='coat primitive is "paint" and can be tinted per person'))
json.dump(M,open(A+'move.json','w'),indent=1,ensure_ascii=False)
for k,e in V.items():print(k,e['lod']['near']['triangles'],e['lod']['near']['dimensions'],e['lod']['far']['triangles'],e['lod']['near']['primitives'],e['lod']['far']['primitives'])
for k,e in P.items():print(k,e['triangles'],e['walkSpeed'],e['walkDuration'],e['idleDuration'])
print('far',pf);fs=glob.glob(A+'mv*')+[A+'move.json'];print('MB',sum(map(os.path.getsize,fs))/1e6,len(fs))
