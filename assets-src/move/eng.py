"""Implicit-surface vehicle modeller: body = zero set of F(x,y,z); regions (glass, lamps...) are cut exactly along
2D signed-distance outlines; the detail sheet is baked from the same functions."""
import numpy as np, json, struct, os
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
from PIL import Image, ImageDraw, ImageFont
import meshoptimizer as mo, ctypes as ct
from meshoptimizer import simplifier as _sm
_f,_u=ct.POINTER(ct.c_float),ct.POINTER(ct.c_uint)
_sm.lib.meshopt_simplifyWithAttributes.argtypes=[_u,_u,ct.c_size_t,_f,ct.c_size_t,ct.c_size_t,_f,ct.c_size_t,_f,ct.c_size_t,ct.POINTER(ct.c_ubyte),ct.c_size_t,ct.c_float,ct.c_uint,_f]
_sm.lib.meshopt_simplifyWithAttributes.restype=ct.c_size_t
OUT='/home/user/erde/public/assets/'
def smax(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k; return np.maximum(a,b)+h*h*k*.25
def smin(a,b,k): return -smax(-a,-b,k)
def curve(kn,s=0,n=1200):
    kn=np.array(kn,float);t=np.linspace(kn[0,0],kn[-1,0],n);v=PchipInterpolator(kn[:,0],kn[:,1])(t)
    if s: v=gaussian_filter1d(v,s/((kn[-1,0]-kn[0,0])/n),mode='nearest')
    d=np.gradient(v,t)
    f=lambda x:np.interp(x,t,v); f.d=lambda x:np.interp(x,t,d); return f
def sdpoly(px,py,poly,r=0.):
    """signed distance to polygon (neg inside), rounded corners radius r (polygon given at its outer size)."""
    p=np.array(poly,float);p=p[np.hypot(*(p-np.roll(p,1,0)).T)>1e-6]
    if r:
        # inset polygon by r then subtract r
        a=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])
        if a<0:p=p[::-1]
        e=np.roll(p,-1,0)-p;l=np.hypot(*e.T)[:,None];n=np.stack([-e[:,1],e[:,0]],1)/l
        q=[]
        for i in range(len(p)):
            n0,n1=n[i-1],n[i];b=n0+n1;q.append(p[i]+b*r/max(np.dot(b,n1),.25))
        p=np.array(q)
    d=np.full(np.shape(px),1e9);s=np.ones(np.shape(px))
    for i in range(len(p)):
        a,b=p[i],p[i-1];ex,ey=b-a;wx=px-a[0];wy=py-a[1];t=np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey+1e-12),0,1)
        d=np.minimum(d,(wx-ex*t)**2+(wy-ey*t)**2)
        c1=py>=a[1];c2=py<b[1];c3=ex*wy>ey*wx
        s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)-r
def box(px,py,x0,x1,y0,y1,r=0.):
    cx,cy=(x0+x1)/2,(y0+y1)/2;qx=np.abs(px-cx)-(x1-x0)/2+r;qy=np.abs(py-cy)-(y1-y0)/2+r
    return np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
def grad(F,P,e=2e-3):
    g=np.stack([F(*(P+np.eye(3)[i]*e).T)-F(*(P-np.eye(3)[i]*e).T) for i in range(3)],-1)
    return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
def solve(F,O,D,t0,t1,n=90,first=False):
    """last (or first) sign change along O+tD from t0 (inside) to t1."""
    ts=np.linspace(t0,t1,n);S=np.stack([F(*(O+D*t).T) for t in ts])   # n,N
    if first: idx=np.argmax(S<=0,0);hit=S.min(0)<=0;a=ts[np.maximum(idx-1,0)];b=ts[idx]   # outside->inside
    else:
        ins=S<=0;idx=n-1-np.argmax(ins[::-1],0);hit=ins.any(0);a=ts[idx];b=ts[np.minimum(idx+1,n-1)]
    for _ in range(18):
        m=(a+b)/2;v=F(*(O+D*m[:,None]).T)<=0
        if first: b=np.where(v,m,b);a=np.where(v,a,m)
        else: a=np.where(v,m,a);b=np.where(v,b,m)
    return (a+b)/2,hit
def shell(F,x0,x1,zc,nth,nx,nph,rmax=4.):
    """half body (y>=0) as grid of rays from a core segment."""
    th=np.linspace(0,np.pi,nth)
    rows=[]
    for ph in np.linspace(0,np.pi/2,nph,endpoint=False): rows.append((x0,-np.cos(ph),np.sin(ph)))
    for x in np.linspace(x0,x1,nx): rows.append((x,0.,1.))
    for ph in np.linspace(np.pi/2,0,nph+1)[1:]: rows.append((x1,np.cos(ph),np.sin(ph)))
    O=[];D=[]
    for x,c,s in rows:
        O.append(np.tile([x,0,zc],(nth,1)));D.append(np.stack([np.full(nth,c),s*np.sin(th),s*np.cos(th)],1))
    O=np.concatenate(O).astype(float);D=np.concatenate(D);t,_=solve(F,O,D,0.02,rmax,130)
    P=O+D*t[:,None];P[np.abs(P[:,1])<1e-5,1]=0
    m=len(rows);i=np.arange((m-1)*nth).reshape(m-1,nth)[:,:-1].ravel()
    q=np.stack([i,i+1,i+nth+1,i+nth],1);T=np.concatenate([q[:,[0,2,1]],q[:,[0,3,2]]])
    return P,T
def clean(P,T):
    k=np.round(P*2e4).astype(np.int64);_,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
    P=P[ix];T=inv[T];ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]);return P,T[ok]
def cut(P,T,f,F=None):
    """split triangles along f(P)=0"""
    v=f(*P.T);v=np.where(np.abs(v)<4e-4,0,v)
    s=np.sign(v)[T];mix=(s.max(1)>0)&(s.min(1)<0)
    if not mix.any(): return P,T
    keep=T[~mix];M=T[mix];new=[];np_=[P];cache={};n=len(P);add=[]
    E=np.concatenate([M[:,[0,1]],M[:,[1,2]],M[:,[2,0]]]);E=np.sort(E,1);E=np.unique(E,axis=0);E=E[v[E[:,0]]*v[E[:,1]]<0]
    a,b=P[E[:,0]].copy(),P[E[:,1]].copy();va=v[E[:,0]].copy();vb=v[E[:,1]].copy()
    for _ in range(4):
        t=np.clip(va/(va-vb),.02,.98);m=a+(b-a)*t[:,None];vm=f(*m.T);sg=np.sign(vm)==np.sign(va)
        a=np.where(sg[:,None],m,a);va=np.where(sg,vm,va);b=np.where(sg[:,None],b,m);vb=np.where(sg,vb,vm)
        vb=np.where(vb==0,1e-12*-np.sign(va+1e-30),vb)
    Pn=np.concatenate([P,m]);d={(int(x),int(y)):n+i for i,(x,y) in enumerate(E)}
    S=lambda i:0 if v[i]==0 else (1 if v[i]>0 else -1)
    for t in M:
        t=[int(i) for i in t];poly={1:[],-1:[]}
        for i in range(3):
            i0,i1=t[i],t[(i+1)%3];s0,s1=S(i0),S(i1)
            if s0>=0:poly[1].append(i0)
            if s0<=0:poly[-1].append(i0)
            if s0*s1<0:
                k=d[(min(i0,i1),max(i0,i1))];poly[1].append(k);poly[-1].append(k)
        for p in poly.values():
            if len(p)==4:
                if np.sum((Pn[p[0]]-Pn[p[2]])**2)<=np.sum((Pn[p[1]]-Pn[p[3]])**2):new+=[[p[0],p[1],p[2]],[p[0],p[2],p[3]]]
                else:new+=[[p[0],p[1],p[3]],[p[1],p[2],p[3]]]
            elif len(p)==3:new.append(p)
    return Pn,np.concatenate([keep,np.array(new)])
def refine(P,T,f,l,it=2):
    """conforming edge bisection near the outline f=0 so that a coarse mesh can carry the cut"""
    for _ in range(it):
        E=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1);u,inv=np.unique(E,axis=0,return_inverse=True);inv=inv.ravel();m=(P[u[:,0]]+P[u[:,1]])/2;L=np.linalg.norm(P[u[:,0]]-P[u[:,1]],axis=1)
        k=(L>l)&(np.abs(f(*m.T))<np.minimum(L*.5,.49))
        if not k.any():break
        idx=np.full(len(u),-1);idx[k]=len(P)+np.arange(k.sum());P=np.concatenate([P,m[k]]);n=len(T);e=np.stack([idx[inv[:n]],idx[inv[n:2*n]],idx[inv[2*n:]]],1);o=[]
        for t,q in zip(T,e):
            c=(q>=0).sum()
            if c==0:o.append(t)
            elif c==3:o+=[[t[0],q[0],q[2]],[q[0],t[1],q[1]],[q[2],q[1],t[2]],[q[0],q[1],q[2]]]
            elif c==1:
                i=int(np.argmax(q>=0));a,b,d=t[i],t[(i+1)%3],t[(i+2)%3];o+=[[a,q[i],d],[q[i],b,d]]
            else:
                i=int(np.argmin(q>=0));a,b,d=t[i],t[(i+1)%3],t[(i+2)%3];m1,m2=q[(i+1)%3],q[(i+2)%3];o+=[[a,b,m1],[a,m1,m2],[m2,m1,d]]
        T=np.array(o)
    return P,T
def resimp(F,P,T,mat,target,err=.03):
    """second simplification that keeps material outlines (materials meet at duplicated vertices)"""
    N=grad(F,P);vk=np.stack([T.ravel(),np.repeat(mat,3)],1);u,inv=np.unique(vk,axis=0,return_inverse=True);inv=inv.ravel();VP=P[u[:,0]]
    TS=simplify(VP,np.concatenate([N[u[:,0]],u[:,1:]/4.],1),[.12,.12,.12,1.],inv.reshape(-1,3),target,err);return VP,TS,u[TS[:,0],1]
class Mesh:
    """collects primitives: mat -> list of (P,N,UV,T)"""
    def __init__(s):s.d={}
    def add(s,mat,P,N,UV,T):
        if len(T):s.d.setdefault(mat,[]).append((np.asarray(P,float),np.asarray(N,float),np.asarray(UV,float),np.asarray(T,int)))
    def mirror(s):
        o=Mesh()
        for k,l in s.d.items():
            for P,N,U,T in l:
                o.add(k,P,N,U,T);o.add(k,P*[1,-1,1],N*[1,-1,1],U,T[:,::-1])
        return o
    def merge(s,o):
        for k,l in o.d.items():s.d.setdefault(k,[]).extend(l)
        return s
    def pack(s):
        r={}
        for k,l in s.d.items():
            n=0;A=[[],[],[],[]]
            for P,N,U,T in l:
                A[0].append(P);A[1].append(N);A[2].append(U);A[3].append(T+n);n+=len(P)
            P,N,U,T=[np.concatenate(a) for a in A]
            key=np.concatenate([np.round(P*1e4),np.round(N*60),np.round(U*4096)],1).astype(np.int64)
            _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);T=inv.ravel()[T]
            ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])
            r[k]=(P[ix],N[ix],U[ix],T[ok])
        return r
    def tris(s):return sum(len(x[3]) for l in s.d.values() for x in l)
def simplify(P,A,W,T,target,err):
    dst=np.zeros(T.size,np.uint32);
    n=mo.simplify_with_attributes(dst,T.ravel().astype(np.uint32),P.astype(np.float32).copy(),A.astype(np.float32).copy(),np.array(W,np.float32),target_index_count=int(target)*3,target_error=err)
    return dst[:n].reshape(-1,3).astype(int)
MATS={'paint':dict(baseColorFactor=[1,1,1,1],metallicFactor=.35,roughnessFactor=.28),
 'glass':dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.06),
 'lampF':dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.12),
 'lampR':dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.18),
 'trim':dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.6)}
def write_glb(path,mesh,tex,name,alpha=None):
    pk=mesh.pack();buf=b'';views=[];acc=[];prims=[];mats=[];tot=0;lo=[];hi=[]
    def put(a,target):
        nonlocal buf
        buf+=b'\0'*(-len(buf)%4);views.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=target));buf+=a.tobytes();return len(views)-1
    for m in sorted(pk,key=lambda k:['paint','glass','lampF','lampR','trim'].index(k) if k in MATS else 9):
        P,N,U,T=pk[m];P=P.astype('<f4');N=(N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)).astype('<f4');U=U.astype('<f4')
        I=T.ravel().astype('<u2' if len(P)<65535 else '<u4');b=len(acc);tot+=len(T);lo.append(P.min(0));hi.append(P.max(0))
        acc+=[dict(bufferView=put(P,34962),componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()),
              dict(bufferView=put(N,34962),componentType=5126,count=len(P),type='VEC3'),
              dict(bufferView=put(U,34962),componentType=5126,count=len(P),type='VEC2'),
              dict(bufferView=put(I,34963),componentType=5123 if I.dtype.itemsize==2 else 5125,count=len(I),type='SCALAR')]
        prims.append(dict(attributes=dict(POSITION=b,NORMAL=b+1,TEXCOORD_0=b+2),indices=b+3,material=len(mats)))
        p=dict(MATS.get(m,MATS['trim']));p['baseColorTexture']=dict(index=0);mats.append(dict(name=m,pbrMetallicRoughness=p))
    buf+=b'\0'*(-len(buf)%4)
    j=dict(asset=dict(version='2.0',generator='erde move builder'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=name)],meshes=[dict(name=name,primitives=prims)],
       materials=mats,textures=[dict(source=0,sampler=0)],images=[dict(uri=tex,mimeType='image/webp')],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))])
    s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(s)+len(buf))+struct.pack('<II',len(s),0x4E4F534A)+s+struct.pack('<II',len(buf),0x004E4942)+buf)
    lo=np.min(lo,0);hi=np.max(hi,0);return dict(triangles=tot,dimensions=[round(float(v),3) for v in hi-lo],min=[round(float(v),3) for v in lo],bytes=os.path.getsize(path),primitives=[m['name'] for m in mats])
# ---------------------------------------------------------------- generic hard parts
def lathe(prof,seg,uvf,axis='y',caps=False,smooth=True):
    """prof: list of (radius, offset along axis). returns P,N,UV,T (axis y, circle in xz)."""
    prof=np.array(prof,float);n=len(prof);a=np.linspace(0,2*np.pi,seg+1);d=np.gradient(prof,axis=0)
    P=[];N=[];U=[];T=[]
    for i in range(n-1):
        p0,p1=prof[i],prof[i+1];e=p1-p0;nn=np.array([-e[1],e[0]]);l=np.hypot(*nn);nn=nn/max(l,1e-9)
        def vn(k):
            if not smooth:return nn
            if k==0 or k==n-1:return nn
            e0=prof[k]-prof[k-1];e1=prof[k+1]-prof[k];n0=np.array([-e0[1],e0[0]])/max(np.hypot(*e0),1e-9);n1=np.array([-e1[1],e1[0]])/max(np.hypot(*e1),1e-9)
            if np.dot(n0,n1)<.5:return nn
            s=n0+n1;return s/np.hypot(*s)
        b=sum(len(x) for x in P)
        for p,m,tv in((p0,vn(i),i),(p1,vn(i+1),i+1)):
            P.append(np.stack([p[0]*np.cos(a),np.full(seg+1,p[1]),p[0]*np.sin(a)],1));N.append(np.stack([m[0]*np.cos(a),np.full(seg+1,m[1]),m[0]*np.sin(a)],1))
            U.append(np.array([uvf(p[0],p[1],t,tv) for t in a]))
        k=np.arange(seg);s1=seg+1
        t=np.concatenate([np.stack([b+k,b+k+1,b+s1+k+1],1),np.stack([b+k,b+s1+k+1,b+s1+k],1)]);T.append(t)
    P=np.concatenate(P);N=np.concatenate(N);U=np.concatenate(U);T=np.concatenate(T)
    return fixw(P,N,U,T)
def fixw(P,N,U,T):
    c=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);f=np.einsum('ij,ij->i',c,N[T].sum(1))<0;T=T.copy();T[f]=T[f][:,::-1];return P,N,U,T
def boxm(c,s,uv,R=None,bev=0.):
    """box centre c size s, uv=(u0,v0,u1,v1) applied to every face; optional 3x3 rotation; bev = chamfer on normals only"""
    P=[];N=[];U=[];T=[]
    for ax in range(3):
        for sg in(-1,1):
            u,v=[i for i in range(3) if i!=ax];b=len(P)
            for a,bb in((-1,-1),(1,-1),(1,1),(-1,1)):
                p=np.zeros(3);p[ax]=sg;p[u]=a;p[v]=bb;P.append(p*np.array(s)/2);n=np.zeros(3);n[ax]=sg;N.append(n);U.append([uv[0] if a<0 else uv[2],uv[3] if bb<0 else uv[1]])
            T+=[[b,b+1,b+2],[b,b+2,b+3]]
    P=np.array(P);N=np.array(N)
    if R is not None:P=P@np.array(R).T;N=N@np.array(R).T
    return fixw(P+np.array(c),N,np.array(U),np.array(T))
def ellipsoid(c,s,uvf,nu=12,nv=8,p=2.6):
    """superellipsoid; uvf(unit point)->uv"""
    a=np.linspace(0,2*np.pi,nu+1);b=np.linspace(-np.pi/2,np.pi/2,nv+1);A,B=np.meshgrid(a,b);sp=lambda v:np.sign(v)*np.abs(v)**(2/p)
    u=np.stack([sp(np.cos(B))*sp(np.cos(A)),sp(np.cos(B))*sp(np.sin(A)),sp(np.sin(B))],-1).reshape(-1,3)
    n=np.sign(u)*np.abs(u)**(p-1)/np.array(s);n/=np.linalg.norm(n,axis=1,keepdims=True);i=np.arange((nv)*(nu+1)).reshape(nv,nu+1)[:,:-1].ravel()
    T=np.concatenate([np.stack([i,i+1,i+nu+2],1),np.stack([i,i+nu+2,i+nu+1],1)]);P=u*np.array(s)/1.+np.array(c)
    ar=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1);T=T[ar>1e-9]
    return fixw(P,n,np.array([uvf(q) for q in u]),T)
def tube(pts,r,uv,seg=6,cap=True):
    pts=np.array(pts,float);P=[];N=[];T=[];tg=np.gradient(pts,axis=0);up=np.array([.13,.21,.97])
    r=np.broadcast_to(r,(len(pts),))
    for i,(p,t) in enumerate(zip(pts,tg)):
        t=t/np.linalg.norm(t);u=np.cross(up,t);u/=np.linalg.norm(u);v=np.cross(t,u)
        for a in np.linspace(0,2*np.pi,seg,endpoint=False):
            n=u*np.cos(a)+v*np.sin(a);P.append(p+n*r[i]);N.append(n)
    for i in range(len(pts)-1):
        for k in range(seg):
            a,b=i*seg+k,i*seg+(k+1)%seg;T+=[[a,b,b+seg],[a,b+seg,a+seg]]
    if cap:
        for i,s in((0,-1),(len(pts)-1,1)):
            t=tg[i]/np.linalg.norm(tg[i])*s;b=len(P)
            for k in range(seg):P.append(P[i*seg+k]);N.append(t)
            for k in range(1,seg-1):T.append([b,b+k,b+k+1])
    P=np.array(P);return fixw(P,np.array(N),np.tile([uv],(len(P),1)),np.array(T))
def moved(m,R=None,t=(0,0,0),mir=None):
    P,N,U,T=m;P=P.copy();N=N.copy()
    if R is not None:P=P@np.array(R).T;N=N@np.array(R).T
    P=P+np.array(t)
    if R is not None and np.linalg.det(np.array(R))<0:T=T[:,::-1]
    return P,N,U,T
def rot(ax,a):
    c,s=np.cos(a),np.sin(a);return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
def font(sz):
    for f in('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):return ImageFont.truetype(f,sz)
    return ImageFont.load_default(sz)
