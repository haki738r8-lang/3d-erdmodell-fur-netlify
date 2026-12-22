"""far LOD atlas: 2x2 quadrants of 512: [paint/trim | glass / lampF | lampR]; in the last three every texel that is not that
material (taken from the exactly cut near mesh) is replaced by the nearest one that is, so coarse outlines never show bare paint"""
import json,struct,sys,os
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,binary_erosion
A='/home/user/erde/public/assets/'
def rd(f):
    b=bytearray(open(f,'rb').read());n=struct.unpack('<I',b[12:16])[0];return b,json.loads(b[20:20+n]),28+n
def acc(b,j,o,i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:'f4',5123:'u2',5125:'u4'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
    assert v.get('byteStride',0) in(0,c*int(t[1]));return np.frombuffer(b,'<'+t,a['count']*c,o+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
for n in sys.argv[1:]:
    b,j,o=rd(A+f'mv{n}_far.glb')
    done=j['images'][0]['uri'].endswith('_far.webp')
    im=Image.open(A+f'mv{n}.webp').convert('RGB');S=im.size[0];assert im.size==(S,S);nb,nj,no=rd(A+f'mv{n}_near.glb');mask={}
    for p in nj['meshes'][0]['primitives']:
        m=nj['materials'][p['material']]['name'];U=acc(nb,nj,no,p['attributes']['TEXCOORD_0'])*S;T=acc(nb,nj,no,p['indices']).reshape(-1,3);I=Image.new('1',(S,S));d=ImageDraw.Draw(I)
        for t in U[T]:d.polygon([tuple(q) for q in t],fill=1)
        mask[m]=np.array(I)
    src=np.array(im);out=Image.new('RGB',(1024,1024));lo=lambda a:Image.fromarray(a).resize((512,512),Image.BOX);out.paste(lo(src),(0,0));Q=dict(glass=(1,0),lampF=(0,1),lampR=(1,1))
    for m,q in Q.items():
        k=mask[m]|(mask['trim'] if m=='glass' else False);k=binary_erosion(k&~mask['paint'],iterations=2) if m=='glass' else binary_erosion(k,iterations=1)
        if not k.any():k=mask[m]|True
        i=distance_transform_edt(~k,return_distances=False,return_indices=True);out.paste(lo(src[i[0],i[1]]),(q[0]*512,q[1]*512))
    out.save(A+f'mv{n}_far.webp',quality=84,method=6);seen=set()
    for p in j['meshes'][0]['primitives']:
        q=Q.get(j['materials'][p['material']]['name'],(0,0));i=p['attributes']['TEXCOORD_0'];assert i not in seen;seen.add(i);a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];u=acc(b,j,o,i).astype(float)
        if done:u=u*2-np.floor(u*2)
        T=acc(b,j,o,p['indices']).reshape(-1,3);e1=u[T[:,1]]-u[T[:,0]];e2=u[T[:,2]]-u[T[:,0]];flat=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])<1e-9;K=np.ones((len(u),1));K[T[flat].ravel()]=0;K[T[~flat].ravel()]=1
        r=((np.clip(u,.001,.999)+np.array(q)*K)/2).astype('<f4');s=o+v.get('byteOffset',0)+a.get('byteOffset',0);b[s:s+r.nbytes]=r.tobytes()
        if 'min' in a:a['min']=r.min(0).tolist();a['max']=r.max(0).tolist()
    j['images'][0]['uri']=f'mv{n}_far.webp';J=json.dumps(j,separators=(',',':')).encode();J+=b' '*(-len(J)%4);R=b'glTF'+struct.pack('<II',2,12+8+len(J)+len(b)-(o-8))+struct.pack('<I4s',len(J),b'JSON')+J+bytes(b[o-8:])
    open(A+f'mv{n}_far.glb','wb').write(R);print(n,os.path.getsize(A+f'mv{n}_far.webp'))
