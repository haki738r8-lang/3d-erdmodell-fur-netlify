# skin.py out W H item... ; item=id@anim,phase,az,el,zoom
import sys,json,struct;from rast import *
LAST={}
def q2m(q):x,y,z,w=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def pose(path,anim,ph):
    b=open(path,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bn=b[28+n:]
    def acc(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];sz=np.dtype(t).itemsize*c;st=v.get('byteStride',sz);o=v.get('byteOffset',0)+a.get('byteOffset',0)
        r=np.stack([np.frombuffer(bn,t,c,o+i*st) for i in range(a['count'])]) if st!=sz else np.frombuffer(bn,t,a['count']*c,o).reshape(-1,c)
        r=r.astype(np.float64);return r/{'u1':255,'i1':127,'<i2':32767,'<u2':65535}.get(t,1) if a.get('normalized') else r
    N=j['nodes'];T=[dict(t=np.array(x.get('translation',[0,0,0.])),r=np.array(x.get('rotation',[0,0,0,1.])),s=np.array(x.get('scale',[1,1,1.]))) for x in N]
    A=next(a for a in j['animations'] if a['name']==anim);dur=max(j['accessors'][s['input']]['max'][0] for s in A['samplers']);t=ph*dur
    for c in A['channels']:
        s=A['samplers'][c['sampler']];ti=acc(s['input'])[:,0];v=acc(s['output']);k=min(max(np.searchsorted(ti,t)-1,0),max(len(ti)-2,0));f=np.clip((t-ti[k])/(ti[k+1]-ti[k]),0,1) if len(ti)>1 else 0;a=v[k];b_=v[min(k+1,len(v)-1)]
        if c['target']['path']=='rotation' and a@b_<0:b_=-b_
        q=a*(1-f)+b_*f;T[c['target']['node']][c['target']['path'][0]]=q/np.linalg.norm(q) if c['target']['path']=='rotation' else q
    G={}
    def go(i,P):
        M=np.eye(4);M[:3,:3]=q2m(T[i]['r'])*T[i]['s'];M[:3,3]=T[i]['t'];G[i]=P@M;[go(c,G[i]) for c in N[i].get('children',[])]
    for r in j['scenes'][0]['nodes']:go(r,np.eye(4))
    LAST.update(G=G,n={x.get('name'):i for i,x in enumerate(N)});sk=j['skins'][0];ib=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);LAST['hf']=next((ib[i][:3,:3]@np.array([0,0,1.]) for i,x in enumerate(sk['joints']) if N[x]['name']=='head'),None);JM=np.stack([G[x]@ib[i] for i,x in enumerate(sk['joints'])]);out=[]
    for p in j['meshes'][0]['primitives']:
        at=p['attributes'];P=acc(at['POSITION']);Nn=acc(at['NORMAL']);J=acc(at['JOINTS_0']).astype(int);W=acc(at['WEIGHTS_0']);M=(JM[J]*W[...,None,None]).sum(1);P2=np.einsum('nij,nj->ni',M[:,:3,:3],P)+M[:,:3,3];N2=np.einsum('nij,nj->ni',M[:,:3,:3],Nn)
        im=Image.open(os.path.join(os.path.dirname(path),j['images'][0]['uri'])).convert('RGBA');im=np.asarray(im).astype(np.float32)/255
        T_=acc(p['indices']).reshape(-1,3).astype(np.int64);U=acc(at['TEXCOORD_0']);out.append(('person',P2,N2,U,T_,im[...,:3]**2.2,np.ones(3)));
        # alpha: drop triangles that are mostly transparent (previewer has no alpha test)
        c=U[T_].mean(1);h=im.shape[0];al=im[np.clip((c[:,1]*h).astype(int),0,h-1),np.clip((c[:,0]*h).astype(int),0,h-1),3];out[-1]=(*out[-1][:4],T_[al>.4],*out[-1][5:])
    return out,dur
if __name__=='__main__':
    W,H=int(sys.argv[2]),int(sys.argv[3]);I=[]
    for it in sys.argv[4:]:
        i,o=it.split('@');o=o.split(',');m,_=pose(f'/home/user/erde/public/assets/{i}.glb',o[0],float(o[1]));I.append(render('',float(o[2]),float(o[3]),float(o[4]),W,H,[1,1,1],True,2,m))
    n=4;o=Image.new('RGB',(W*n,H*((len(I)+n-1)//n)))
    for i,im in enumerate(I):o.paste(im,(i%n*W,i//n*H))
    o.save('/tmp/claude-0/s/334990732506/scratchpad/'+sys.argv[1])
