import json,struct,numpy as np,os
NOMIP=('vegTwig','vegFarW') # mip-mapped alpha would turn fine twigs into leaf-like blobs
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/assets/')
class Prim:
    def __init__(s,tex,mask=True,rough=.85): s.tex=tex;s.mask=mask;s.rough=rough;s.v=[];s.n=[];s.t=[];s.c=[];s.f=[];s.k=0
    def add(s,v,n,t,c,f):
        v=np.asarray(v,'f4').reshape(-1,3); s.v.append(v); s.n.append(np.asarray(n,'f4').reshape(-1,3)); s.t.append(np.asarray(t,'f4').reshape(-1,2))
        c=np.asarray(c,'f4'); c=np.broadcast_to(c,(len(v),3)) if c.ndim==1 else c; s.c.append(c); s.f.append(np.asarray(f,'u4').reshape(-1,3)+s.k); s.k+=len(v)
    def arr(s): return [np.concatenate(x) for x in (s.v,s.n,s.t,s.c,s.f)]
def write(name,prims,double=True):
    B=b'';bv=[];ac=[];pr=[];mats=[];texs=[];tri=0;lo=np.full(3,9e9);hi=-lo
    def view(b,target):
        nonlocal B
        B+=b'\0'*(-len(B)%4); bv.append(dict(buffer=0,byteOffset=len(B),byteLength=len(b),target=target)); B+=b; return len(bv)-1
    for p in prims:
        v,n,t,c,f=p.arr(); n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); tri+=len(f); lo=np.minimum(lo,v.min(0));hi=np.maximum(hi,v.max(0))
        c4=np.concatenate([np.clip(c,0,1)*255+.5,np.full((len(c),1),255.)],1).astype('u1'); it='<u2' if len(v)<65535 else '<u4'
        at={}
        for k,a,ct,ty,nm in(('POSITION',v.astype('<f4'),5126,'VEC3',0),('NORMAL',n.astype('<f4'),5126,'VEC3',0),('TEXCOORD_0',t.astype('<f4'),5126,'VEC2',0),('COLOR_0',c4,5121,'VEC4',1)):
            d=dict(bufferView=view(a.tobytes(),34962),componentType=ct,count=len(a),type=ty)
            if nm:d['normalized']=True
            if k=='POSITION':d['min']=v.min(0).tolist();d['max']=v.max(0).tolist()
            ac.append(d);at[k]=len(ac)-1
        ac.append(dict(bufferView=view(f.astype(it).tobytes(),34963),componentType=5123 if it=='<u2' else 5125,count=f.size,type='SCALAR'))
        if p.tex not in texs:texs.append(p.tex)
        m=dict(name=p.tex,pbrMetallicRoughness=dict(baseColorTexture=dict(index=texs.index(p.tex)),metallicFactor=0,roughnessFactor=p.rough))
        if p.mask:m.update(alphaMode='MASK',alphaCutoff=.4,doubleSided=double)
        mats.append(m);pr.append(dict(attributes=at,indices=len(ac)-1,material=len(mats)-1))
    B+=b'\0'*(-len(B)%4)
    g=dict(asset=dict(version='2.0',generator='erde veg'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=name)],meshes=[dict(name=name,primitives=pr)],materials=mats,
      textures=[dict(source=i,sampler=1 if texs[i] in NOMIP else 0) for i in range(len(texs))],images=[dict(uri=t+'.webp',mimeType='image/webp') for t in texs],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497),dict(magFilter=9729,minFilter=9729,wrapS=10497,wrapT=10497)],
      accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(B))])
    j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    open(OUT+name+'.glb','wb').write(struct.pack('<III',0x46546c67,2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(B),0x4e4942)+B)
    print(f'{name:16s} tris {tri:6d}  {28+len(j)+len(B):8d} B  size {np.round(hi-lo,2)}',flush=True)
    return dict(file=name+'.glb',triangles=tri,dimensions=[round(float(x),2) for x in hi-lo],bytes=28+len(j)+len(B),min=[round(float(x),2) for x in lo],max=[round(float(x),2) for x in hi],textures=[t+'.webp' for t in texs],drawCalls=len(prims))
def read(name):
    b=open(OUT+name+'.glb','rb').read(); jl=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+jl]); B=b[28+jl:]; o=[]
    ct={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'};w={'VEC4':4,'VEC3':3,'VEC2':2,'SCALAR':1}
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]; return np.frombuffer(B,ct[a['componentType']],a['count']*w[a['type']],v['byteOffset']).reshape(a['count'],-1)
    for p in g['meshes'][0]['primitives']:
        m=g['materials'][p['material']]; o.append(dict(v=acc(p['attributes']['POSITION']),n=acc(p['attributes']['NORMAL']),t=acc(p['attributes']['TEXCOORD_0']),c=acc(p['attributes']['COLOR_0'])[:,:3]/255.,f=acc(p['indices']).reshape(-1,3),tex=g['images'][g['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['uri'],mask=m.get('alphaMode')=='MASK'))
    return o
