# Small modelling kit: chamfered beams, tubes, lathes, extrusions on a shared trim sheet, ray-cast AO + grime in COLOR_0, plain GLB writer.
import numpy as np, math, json, struct, random, os
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'../../public/assets/')
REG=json.load(open(os.path.join(HERE,'regions.json')))
PXM=512/1024  # U or V per metre on the trim sheet
STRIP={**{f'w{i}':(i*64,64) for i in range(8)},'paint':(512,128),'steel':(640,96),'iron':(736,48),'rubber':(784,48),'rope':(832,32),'rope2':(864,32),'conc':(896,128)}
WOOD=['w0','w1','w2']; GREY=['w4','w5']
def lin(c):
    if isinstance(c,str): c=[int(c[i:i+2],16)/255 for i in (1,3,5)]
    c=np.array(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
RAL=dict(white='#e6e6df',green='#2f5a43',dkgreen='#1f3d31',red='#a82a22',blue='#2a5c98',yellow='#e8b414',anth='#3c4247',grey='#8a8f90',ltgrey='#b8bcba',black='#24262a',steel='#d5dadd',galv='#bcc2c5',iron='#33363a',rubber='#2e2f32',conc='#cfcbc0',orange='#d8702a',brown='#6a4a35',ropeblue='#30568c',ropered='#a23a30',ropebeige='#c8b48c')
def C(c): return lin(RAL.get(c,c) if isinstance(c,str) else c)
def V3(p): return np.array(p,float)
def nrm(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def frame(d,up=(0,0,1)):
    d=nrm(V3(d)); up=V3(up)
    if abs(d@up)>.98: up=np.array([1.,0,0]) if abs(d[0])<.9 else np.array([0,1.,0])
    s=nrm(np.cross(up,d)); u=np.cross(d,s); return d,s,u
def rot(axis,deg): return np.array(Matrix.Rotation(math.radians(deg),3,axis.upper() if isinstance(axis,str) else Vector(axis)))
class M:
    def __init__(s,name,lod=0): s.name=name; s.lod=lod; s.b={}; s.r=random.Random(name); s.T=np.eye(4); s.meta={}
    near=property(lambda s:s.lod==0)
    def add(s,mat,V,N,UV,F,c=(1,1,1),ao=1.,two=False):
        if two: s.add(mat,np.asarray(V,float)-.002*nrm(N),-np.asarray(N,float),UV,F,c,ao)
        V=np.asarray(V,float).reshape(-1,3); N=np.asarray(N,float).reshape(-1,3); R=s.T[:3,:3]
        V=V@R.T+s.T[:3,3]; N=nrm(N@R.T); c=np.asarray(c,float); c=np.broadcast_to(c,(len(V),3)).copy()
        F=np.asarray(F,int).reshape(-1,3)
        if len(F):   # winding follows the given normals
            g=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); w=np.sum(g*N[F].sum(1),1)<0; F=F.copy(); F[w]=F[w][:,::-1]
        s.b.setdefault(mat,[]).append((V,N,np.asarray(UV,float).reshape(-1,2),F,c,np.full(len(V),ao)))
    def var(s,c,k=.05): return np.asarray(C(c) if not isinstance(c,np.ndarray) else c)*(1+s.r.uniform(-k,k))
    def strip(s,st): return s.r.choice(st) if isinstance(st,(list,tuple)) else st
    def uv(s,st,along,across,span=None,u0=None,v0=None):
        """along/across in metres -> trim uv, the strip is mirrored so nothing bleeds"""
        y,h=STRIP[st]; pad=3; hm=(h-2*pad)/512; u0=s.r.random() if u0 is None else u0; v0=s.r.random()*hm if v0 is None else v0
        a=np.asarray(across,float); sp=(a.max()-a.min()) if span is None else span
        if sp>hm: q=(a-a.min())/max(sp,1e-9)*hm
        else: q=a-a.min()+min(v0,hm-sp)
        return np.stack([np.asarray(along,float)*PXM+u0,(y+pad+q*512)/1024],-1)
    # ---- box with chamfered edges, local frame R (columns = axes)
    def box(s,size,pos=(0,0,0),R=None,st='paint',c='white',ch=.004,wear=1.12,skip='',mat='st',ends=True,var=.05,flat=False,ao=1.):
        st=s.strip(st); c=s.var(c,var) if not isinstance(c,np.ndarray) else c; R=np.eye(3) if R is None else np.asarray(R); h=np.asarray(size,float)/2; pos=V3(pos)
        if s.lod: ch=0
        ch=min(ch,h.min()*.7); L=int(np.argmax(h)); u0=s.r.random()
        VV,NN,UU,FF,CC=[],[],[],[],[]
        def put(P,n,uv,col):
            i=sum(len(v) for v in VV); VV.append(np.asarray(P)); NN.append(np.asarray(n)); UU.append(uv); CC.append(np.tile(col,(len(P),1))); FF.append([[i,i+1,i+2],[i,i+2,i+3]] if len(P)==4 else [[i,i+1,i+2]])
        faces={}
        for ax in range(3):
            for sg in (1,-1):
                k='xyz'[ax]+('+' if sg>0 else '-')
                if k in skip: continue
                a,b=(ax+1)%3,(ax+2)%3
                P=np.zeros((4,3)); P[:,ax]=sg*h[ax]; q=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
                P[:,a]=q[:,0]*(h[a]-ch); P[:,b]=q[:,1]*(h[b]-ch)
                if sg<0: P=P[::-1]
                n=np.zeros((4,3)); n[:,ax]=sg
                g=L if L!=ax else (a if h[a]>=h[b] else b); o=3-ax-g
                put(P,n,s.uv(st,P[:,g]-h[g],P[:,o],u0=u0+ax*.31+(.17 if sg>0 else 0)),c); faces[k]=1
        if ch>1e-6:
            e=np.minimum(c*wear,1.)
            for ax in range(3):   # 4 edges parallel to ax
                a,b=(ax+1)%3,(ax+2)%3
                if not ends and ax!=L: continue
                for sa in (1,-1):
                    for sb in (1,-1):
                        if 'xyz'[a]+'+-'[sa<0] in skip or 'xyz'[b]+'+-'[sb<0] in skip: continue
                        P=np.zeros((4,3)); n=np.zeros((4,3)); l=h[ax]-ch
                        P[:,ax]=[-l,l,l,-l]; P[:2,a]=sa*h[a]; P[:2,b]=sb*(h[b]-ch); P[2:,a]=sa*(h[a]-ch); P[2:,b]=sb*h[b]; n[:2,a]=sa; n[2:,b]=sb
                        if sa*sb<0: P=P[::-1]; n=n[::-1]
                        put(P,n,s.uv(st,P[:,ax] if ax==L else P[:,ax]*.2,np.where(np.abs(n[:,a])>.5,0,ch*1.4),u0=u0),e)
            if ends:
                for sx in (1,-1):
                    for sy in (1,-1):
                        for sz in (1,-1):
                            sg=(sx,sy,sz)
                            if any('xyz'[i]+'+-'[sg[i]<0] in skip for i in range(3)): continue
                            P=np.array([[h[0],h[1]-ch,h[2]-ch],[h[0]-ch,h[1],h[2]-ch],[h[0]-ch,h[1]-ch,h[2]]])*np.array(sg); n=np.eye(3)*np.array(sg)
                            if sx*sy*sz<0: P=P[::-1]; n=n[::-1]
                            put(P,n,s.uv(st,P[:,L]*.2,[0,ch,ch],u0=u0),e)
        V_=np.concatenate(VV)@R.T+pos; s.add(mat,V_,np.concatenate(NN)@R.T,np.concatenate(UU),np.concatenate([np.asarray(f) for f in FF]),np.concatenate(CC),ao)
    def beam(s,p0,p1,w,h,st=WOOD,c=(1,1,1),up=(0,0,1),ch=.005,split=None,ends=True,skip='',var=.07,wear=1.1):
        """length p0->p1, h along up, w sideways; split adds loops so the AO stays local"""
        p0,p1=V3(p0),V3(p1); d,sd,u=frame(p1-p0,up); L=np.linalg.norm(p1-p0); R=np.stack([d,sd,u],1); c=s.var(c,var) if not isinstance(c,np.ndarray) else c; st=s.strip(st)
        if split is None or s.lod: s.box((L,w,h),(p0+p1)/2,R,st,c,ch,wear=wear,ends=ends,skip=skip); return
        # chamfered prism with rings
        ch=min(ch,min(w,h)*.35); ts=sorted({0.,L,*[t if t>=0 else L+t for t in split]})
        a,b=w/2,h/2; Q=np.array([[a,-b+ch],[a,b-ch],[a-ch,b],[-a+ch,b],[-a,b-ch],[-a,-b+ch],[-a+ch,-b],[a-ch,-b]]); FN=np.array([[1,0],[0,1],[-1,0],[0,-1]],float)
        u0=s.r.random(); v0=s.r.random()*.05
        for k in range(8):
            q0,q1=Q[k],Q[(k+1)%8]; n0,n1=(FN[k//2],)*2 if k%2==0 else (FN[k//2],FN[(k//2+1)%4]); m=len(ts)
            P=[];N=[];al=[];ac=[]
            for t in ts:
                for q,n in((q0,n0),(q1,n1)): P.append(p0+d*t+sd*q[0]+u*q[1]); N.append(sd*n[0]+u*n[1]); al.append(t); ac.append(0 if q is q0 else np.linalg.norm(q1-q0))
            F=[]
            for i in range(m-1): j=2*i; F+=[[j,j+2,j+3],[j,j+3,j+1]]
            s.add('st',P,N,s.uv(st,al,ac,u0=u0+.23*k,v0=v0),F,c if k%2==0 else np.minimum(c*wear,1))
        for t,sg in((0,-1),(L,1)):
            P=[p0+d*t+sd*q[0]+u*q[1] for q in Q]; F=[[0,i,i+1] for i in range(1,7)]; F=[f if sg>0 else f[::-1] for f in F]; F=[f[::-1] for f in F] if np.dot(np.cross(P[1]-P[0],P[2]-P[0]),d)<0 else F
            s.add('st',P,[d*sg]*8,s.uv(st,Q[:,0]*.3,Q[:,1],u0=u0),F,c*.86)
    def tube(s,path,r,n=8,st='steel',c='galv',caps=True,closed=False,taper=None,mat='st',var=.03,uscale=1.,split=None,smooth=True,phase=0.,ao=1.):
        P=[V3(p) for p in path]
        if split and s.near and len(P)==2:
            L=np.linalg.norm(P[1]-P[0]); d=(P[1]-P[0])/L; tt=sorted({0.,L,*[t if t>=0 else L+t for t in split]}); 
            if taper is not None: taper=[taper[0]+(taper[1]-taper[0])*t/L for t in tt]
            P=[P[0]+d*t for t in tt]
        if s.lod and n>4: n=4 if r<.09 else 6
        P=np.array(P); m=len(P); rr=np.full(m,r) if taper is None else np.asarray(taper,float); c=s.var(c,var) if not isinstance(c,np.ndarray) else c; st=s.strip(st)
        T=np.zeros_like(P)
        for i in range(m):
            a=P[(i-1)%m] if (closed or i>0) else P[i]; b=P[(i+1)%m] if (closed or i<m-1) else P[i]; d0=nrm(P[i]-a) if np.any(P[i]!=a) else 0; d1=nrm(b-P[i]) if np.any(P[i]!=b) else 0; T[i]=nrm(d0+d1)
        _,sd,u=frame(T[0]); rings=[]; nr=[]; seq=list(range(m))+([0] if closed else [])
        for k,i in enumerate(seq):
            if k: 
                ax=np.cross(T[seq[k-1]],T[i]); l=np.linalg.norm(ax)
                if l>1e-9: R=np.array(Matrix.Rotation(math.atan2(l,T[seq[k-1]]@T[i]),3,Vector(ax/l))); sd=R@sd; u=R@u
            a=np.arange(n+1)/n*2*math.pi+phase; dirs=np.cos(a)[:,None]*sd+np.sin(a)[:,None]*u
            f=1.
            if (closed or 0<i<m-1): 
                d0=nrm(P[i]-P[i-1]); cs=max(.35,math.sqrt(max(0,(1+d0@nrm(P[(i+1)%m]-P[i]))/2))); w=nrm(P[(i+1)%m]-P[i]-(P[i]-P[i-1])); 
                if cs<.999 and np.linalg.norm(P[(i+1)%m]-P[i]-(P[i]-P[i-1]))>1e-6: dirsP=dirs+np.outer(dirs@w,w)*(1/cs-1)
                else: dirsP=dirs
            else: dirsP=dirs
            rings.append(P[i]+dirsP*rr[i]); nr.append(dirs)
        cum=[0.]
        for k in range(1,len(seq)): cum.append(cum[-1]+np.linalg.norm(P[seq[k]]-P[seq[k-1]]))
        a=np.arange(n+1)/n; girth=2*math.pi*rr.max(); 
        if st.startswith('rope'): ac=np.tile(a*52/512,len(seq)); sp=None  # wraps the full strip once
        else: ac=np.tile(1-np.abs(2*a-1),len(seq))*girth/2
        al=np.repeat(cum,n+1)*uscale; F=[]
        for k in range(len(seq)-1):
            for j in range(n): i=k*(n+1)+j; F+=[[i,i+1,i+n+2],[i,i+n+2,i+n+1]]
        s.add(mat,np.concatenate(rings),np.concatenate(nr),s.uv(st,al,ac),F,c,ao)
        if caps and not closed:
            for e,sg in((0,-1),(m-1,1)):
                Q=rings[e][:n]; F=[[0,i,i+1] if sg>0 else [0,i+1,i] for i in range(1,n-1)]; q=nr[e][:n]
                s.add(mat,Q,[T[e]*sg]*n,s.uv(st,(q@sd)*rr[e],(q@u)*rr[e]),F,c*.9,ao)
    def lathe(s,prof,n=16,pos=(0,0,0),axis=(0,0,1),st='paint',c='white',crease=38,mat='st',var=.03,arc=(0,360),sx=1.,phase=0.,ao=1.,uscale=1.):
        """prof: [(radius, height)] bottom to top, outside surface; sharp profile corners get split normals"""
        if s.lod: n=max(4,min(8,n//2)) if n>6 else 4
        d,a1,a2=frame(axis) if tuple(axis)!=(0,0,1) else (V3((0,0,1)),V3((1,0,0)),V3((0,1,0))); prof=np.array(prof,float); m=len(prof); c=s.var(c,var) if not isinstance(c,np.ndarray) else c; st=s.strip(st); pos=V3(pos)
        if not tuple(axis)==(0,0,1): a2=np.cross(d,a1)
        dz=np.diff(prof,axis=0); keep=np.linalg.norm(dz,axis=1)>1e-9; sn=np.stack([dz[:,1],-dz[:,0]],1); sn=nrm(sn); cum=np.concatenate([[0],np.cumsum(np.linalg.norm(dz,axis=1))])
        vn=np.zeros((m-1,2,2)); cs=math.cos(math.radians(crease))
        for i in range(m-1):
            for e,j in((0,i-1),(1,i+1)):
                q=sn[i]
                if 0<=j<m-1 and sn[i]@sn[j]>cs: q=nrm(sn[i]+sn[j])
                vn[i,e]=q
        A=np.radians(np.linspace(arc[0],arc[1],n+1))+phase; full=abs(arc[1]-arc[0])>=360; R0=prof[:,0].max(); D=np.cos(A)[:,None]*a1*sx+np.sin(A)[:,None]*a2
        per=max(R0*2*math.pi*(arc[1]-arc[0])/360,1e-6); k=1-np.abs(2*np.arange(n+1)/n-1) if full else np.arange(n+1)/n*2
        u0,v0=s.r.random(),s.r.random()*.1; sp=cum[-1]
        # split tall profiles over the strip in mirrored steps
        y,h=STRIP[st]; hm=(h-6)/512
        for i in range(m-1):
            if not keep[i]: continue
            P=[];N=[];al=[];ac=[]
            for e in (0,1):
                r,z=prof[i+e]; P.append(pos+D*r+d*z); N.append(D*vn[i,e,0]+d*vn[i,e,1]); al.append(k*per/2*uscale); q=cum[i+e]; ac.append(np.full(n+1,q))
            l=cum[i+1]-cum[i]; ac=np.concatenate(ac)-cum[i]; al=np.concatenate(al)
            if sp<=hm: ac=ac+cum[i]; uv=s.uv(st,al,ac,u0=u0,v0=0) if False else np.stack([al*PXM+u0,(y+3+ac*512)/1024],-1)
            else: uv=s.uv(st,al,ac,u0=u0,v0=v0)
            F=[]
            for j in range(n):
                q=[j,j+1,j+n+2,j+n+1]
                if prof[i,0]>1e-6: F.append([q[0],q[1],q[2]] if prof[i+1,0]>1e-6 else [q[0],q[1],q[2]])
                if prof[i+1,0]>1e-6: F.append([q[0],q[2],q[3]])
            s.add(mat,np.concatenate(P),np.concatenate(N),uv,F,c,ao)
    def disc(s,pos,r,n=16,st='conc',c='conc',axis=(0,0,1)): s.lathe([(r,0),(0,0)],n,pos,axis,st,c)
    def ball(s,pos,r,n=8,m=5,st='paint',c='white',mat='st',sc=(1,1,1)):
        if s.lod: n,m=6,3
        T=s.T; Q=np.eye(4); Q[:3,3]=pos; Q[0,0],Q[1,1],Q[2,2]=sc; s.T=T@Q
        s.lathe([(r*math.sin(math.pi*i/m)*(0 if i in(0,m) else 1),-r*math.cos(math.pi*i/m)) for i in range(m+1)],n,st=st,c=c,crease=80,mat=mat); s.T=T
    def bolt(s,p,n,r=.011,c='galv',st='steel',cap=False,seg=6):
        """hex bolt with washer, or plastic cap (cap=True)"""
        if s.lod: return
        if seg==0: s.lathe([(r,0),(r*.8,r*.6),(0,r*.75)],5,p,n,'rubber' if cap else st,c,20)
        elif cap: s.lathe([(r*1.25,0),(r*1.2,r*.55),(r*.7,r*1.0),(0,r*1.1)],8,p,n,'rubber',c,60)
        else: s.lathe([(r*1.5,0),(r*1.5,.0025),(r,.0025),(r,r*.75),(0,r*.75)],seg,p,n,st,c,30)
    def poly(s,pts,th,pos=(0,0,0),R=None,st='paint',c='white',ch=.004,mat='st',var=.04,back=True,crease=40):
        """extruded outline (CCW, local xy), thickness along local z, chamfered on both rims"""
        pts=np.array(pts,float); 
        if np.sum(pts[:,0]*np.roll(pts[:,1],-1)-np.roll(pts[:,0],-1)*pts[:,1])<0: pts=pts[::-1]
        if s.lod: ch=0; 
        n=len(pts); R=np.eye(3) if R is None else np.asarray(R); pos=V3(pos); c=s.var(c,var) if not isinstance(c,np.ndarray) else c; st=s.strip(st)
        e=nrm(np.roll(pts,-1,0)-pts); en=np.stack([e[:,1],-e[:,0]],1); pn=nrm(en+np.roll(en,1,0)); ins=pts-pn*ch/np.maximum(.4,np.sum(pn*en,1))[:,None]
        tri=[t for t in tessellate_polygon([[Vector((*p,0)) for p in ins]])]; F=[]
        for t in tri:
            a,b,q=ins[list(t)]; F.append(list(t) if np.cross(np.append(b-a,0),np.append(q-a,0))[2]>0 else list(t)[::-1])
        w=lambda P2,z:(np.concatenate([P2,np.full((len(P2),1),z)],1))@R.T+pos
        L=0 if np.ptp(pts[:,0])>=np.ptp(pts[:,1]) else 1
        for z,sg in((th/2,1),(-th/2,-1)):
            if sg<0 and not back: continue
            s.add(mat,w(ins,z),[R@V3((0,0,sg))]*n,s.uv(st,ins[:,L],ins[:,1-L]),[f if sg>0 else f[::-1] for f in F],c)
        zs=[(-th/2,ins,-1),(-th/2+ch,pts,0),(th/2-ch,pts,0),(th/2,ins,1)] if ch else [(-th/2,pts,0),(th/2,pts,0)]
        cum=np.concatenate([[0],np.cumsum(np.linalg.norm(np.roll(pts,-1,0)-pts,axis=1))]); cs=math.cos(math.radians(crease)); u0=s.r.random()
        for i in range(n):
            j=(i+1)%n; ni=pn[i] if en[i]@en[i-1]>cs else en[i]; nj=pn[j] if en[i]@en[j]>cs else en[i]
            for k in range(len(zs)-1):
                P=[];N=[];z0,q0,f0=zs[k]; z1,q1,f1=zs[k+1]; edge=ch and k!=1
                for q,z,f,nn,ii in((q0,z0,f0,ni,i),(q0,z0,f0,nj,j),(q1,z1,f1,nj,j),(q1,z1,f1,ni,i)): P.append(R@np.array([*q[ii],z])+pos); N.append(R@(np.array([nn[0],nn[1],0]) if not f else np.array([0,0,f])))
                s.add(mat,P,N,s.uv(st,[cum[i],cum[i+1],cum[i+1],cum[i]],[z0,z0,z1,z1],u0=u0,v0=0),[[0,1,2],[0,2,3]],np.minimum(c*(1.1 if edge else 1),1))
    def surf(s,fn,nu,nv,st='paint',c='white',mat='st',thick=0.,var=.03,uvreg=None,us=(0,1),vs=(0,1),ao=1.,uvm=None):
        """parametric sheet fn(u,v)->xyz; thick>0 adds a back side and rims"""
        U=np.linspace(*us,nu+1); W=np.linspace(*vs,nv+1); P=np.array([[fn(u,v) for v in W] for u in U],float); e=1e-3
        N=np.array([[np.cross(V3(fn(u+e,v))-V3(fn(u-e,v)),V3(fn(u,v+e))-V3(fn(u,v-e))) for v in W] for u in U]); N=nrm(N); c=s.var(c,var) if not isinstance(c,np.ndarray) else c; st=s.strip(st)
        al=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P[:,nv//2],axis=0),axis=1))]); ac=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P[nu//2],axis=0),axis=1))])
        AL,AC=np.meshgrid(al,ac,indexing='ij'); F=[]
        for i in range(nu):
            for j in range(nv): k=i*(nv+1)+j; F+=[[k,k+nv+1,k+nv+2],[k,k+nv+2,k+1]]
        if uvreg: 
            UU,VV=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1),indexing='ij'); uv=s.region(uvreg,UU.ravel(),VV.ravel())
        else: uv=s.uv(st,AL.ravel(),AC.ravel())
        s.add(mat,P-0,N,uv,F,c,ao)
        if thick:
            B=P-N*thick; s.add(mat,B,-N,uv,[f[::-1] for f in F],c*.92,ao)
            idx=[(i,0) for i in range(nu+1)]+[(nu,j) for j in range(1,nv+1)]+[(i,nv) for i in range(nu-1,-1,-1)]+[(0,j) for j in range(nv-1,-1,-1)]
            for a,b in zip(idx,idx[1:]):
                q=[P[a],B[a],B[b],P[b]]; n=nrm(np.cross(q[1]-q[0],q[3]-q[0])); s.add(mat,q,[n]*4,s.uv(st,[0,0,.05,.05],[0,thick,thick,0]),[[0,1,2],[0,2,3]],np.minimum(c*1.08,1),ao)
    def region(s,n,u,v,pad=1.):
        k,(W,H)=('alpha',(1024,512)) if n in REG['alpha'] else ('detail',(1024,1024)); x,y,w,h=REG[k][n]
        if k=='alpha': pad=0
        return np.stack([(x+pad+np.asarray(u)*(w-2*pad))/W,(y+pad+np.asarray(v)*(h-2*pad))/H],-1)
    def quad(s,p,reg,c=(1,1,1),uv=((0,1),(1,1),(1,0),(0,0)),mat=None,n=None,ao=1.):
        """corners bottom-left, bottom-right, top-right, top-left seen from outside"""
        p=[V3(q) for q in p]; n=nrm(np.cross(p[1]-p[0],p[3]-p[0])) if n is None else n; a=np.array(uv,float)
        s.add(mat or ('stA' if reg in REG['alpha'] else 'stD'),p,[n]*4,s.region(reg,a[:,0],a[:,1]),[[0,1,2],[0,2,3]],np.asarray(c,float),ao)
    def plate(s,pos,w,h,reg,nrmal,up=(0,0,1),off=.001,c=(1,1,1),uv=None):
        f,r,u=frame(nrmal,up); r=nrm(np.cross(up if abs(np.dot(nrm(V3(up)),f))<.98 else (1,0,0),f)); u=np.cross(f,r); p=V3(pos)+f*off
        s.quad([p-r*w/2-u*h/2,p+r*w/2-u*h/2,p+r*w/2+u*h/2,p-r*w/2+u*h/2],reg,c,uv=uv or ((0,1),(1,1),(1,0),(0,0)))
    def chain(s,p0,p1,w=.032,cross=True):
        """two crossed alpha strips, 24 links per metre in the texture"""
        p0,p1=V3(p0),V3(p1); L=np.linalg.norm(p1-p0); d,a,b=frame(p1-p0); sc=L*(.031/w) if 0 else L; o=s.r.random()
        if s.lod: a=nrm(a+b); w*=1.2
        for k,q in enumerate([a,b] if cross and s.near else [a]):
            k0=o+k/24.; y0,y1=1/512,31/512; P=[p0-q*w/2,p0+q*w/2,p1+q*w/2,p1-q*w/2]; n=nrm(np.cross(d,q)); s.add('stA',P,[n]*4,[[k0,y0],[k0,y1],[k0+sc,y1],[k0+sc,y0]],[[0,1,2],[0,2,3]],(1,1,1))
    def rope(s,path,r=.009,n=5,c='ropebeige',st='rope',**k): s.tube(path,r,n if s.near else 3,st,c,caps=False,**k)
    def tris(s): return sum(len(p[3]) for v in s.b.values() for p in v)
    # ---- finish: AO by ray casting against the model itself + ground, grime near the ground, write glb
    def bake(s,rays=40,dist=.7,strength=.75,grime=.35,noao=('lampF','glass','sigR','sigY','sigG')):
        parts=[(k,p) for k,v in s.b.items() for p in v]; off=0; V=[];F=[]
        for k,p in parts:
            if k in noao or k=='stA': continue
            V.append(p[0]); F.append(p[3]+off); off+=len(p[0])
        g=np.array([[-30,-30,0],[30,-30,0],[30,30,0],[-30,30,0]],float); V.append(g); F.append(np.array([[0,1,2],[0,2,3]])+off); V=np.concatenate(V); F=np.concatenate(F)
        bv=BVHTree.FromPolygons(V.tolist(),F.tolist(),all_triangles=True); r=np.random.default_rng(1); u=r.random((rays,2)); ph=2*math.pi*(np.arange(rays)*.618%1); z=np.sqrt(1-(np.arange(rays)+.5)/rays); q=np.sqrt(1-z*z); H=np.stack([q*np.cos(ph),q*np.sin(ph),z],1); cache={}
        for k,p in parts:
            if k in noao: continue
            P,N,_,_,c,ao=p
            if ao[0]<=0: continue
            for i in range(len(P)):
                key=(*np.round(P[i],3),*np.round(N[i],2)); a=cache.get(key)
                if a is None:
                    n=N[i]; t=nrm(np.cross(n,(0,0,1) if abs(n[2])<.9 else (1,0,0))); b=np.cross(n,t); D=H@np.stack([t,b,n]); o=Vector(P[i]+n*.004+(0,0,.002 if P[i][2]<.001 else 0)); occ=0.; ins=0
                    for d in D:
                        h=bv.ray_cast(o,Vector(d),dist)
                        if h[0] is not None:
                            if h[1].dot(Vector(d))>0: ins+=1; occ+=.45
                            else: occ+=1-(h[3]/dist)**.8
                    a=cache[key]=1-strength*occ/rays
                f=1-ao[i]*(1-a); z=P[i][2]
                if k!='stA': 
                    g=grime*max(0,1-z/.28)*(1 if z>.004 else 1.1); c[i]=c[i]*(1-g)+g*c[i]*np.array([.55,.46,.36])
                c[i]*=f
    def save(s,extra=None):
        s.b={k:v for k,v in s.b.items() if v}
        order=['st','stD','stPH','stA','glass','lampF','sigR','sigY','sigG']; mats=[k for k in order if k in s.b]+[k for k in s.b if k not in order]
        TEX={'st':'st_trim.webp','stD':'st_detail.webp','stA':'st_alpha.webp','stPH':'st_ph.webp'}; tx=[]; bin_=b''; acc=[];bvw=[];prim=[];ml=[]
        def buf(a,tgt):
            nonlocal bin_
            bvw.append(dict(buffer=0,byteOffset=len(bin_),byteLength=a.nbytes,target=tgt)); bin_+=a.tobytes(); bin_+=b'\0'*(-len(bin_)%4); return len(bvw)-1
        tot=0; lo=np.full(3,1e9); hi=-lo
        for k in mats:
            V=np.concatenate([p[0] for p in s.b[k]]); N=np.concatenate([p[1] for p in s.b[k]]); UV=np.concatenate([p[2] for p in s.b[k]]); c=np.concatenate([p[4] for p in s.b[k]]); o=np.cumsum([0]+[len(p[0]) for p in s.b[k]]); F=np.concatenate([p[3]+o[i] for i,p in enumerate(s.b[k])])
            ar=np.concatenate([np.round(V,5),np.round(N,3),np.round(UV,5),np.round(np.clip(c,0,1),4)],1); uq,inv=np.unique(ar,axis=0,return_inverse=True); inv=inv.ravel(); F=inv[F]
            A=np.linalg.norm(np.cross(uq[F[:,1],:3]-uq[F[:,0],:3],uq[F[:,2],:3]-uq[F[:,0],:3]),axis=1); F=F[A>1e-9]
            used=np.unique(F); mp=np.zeros(len(uq),int); mp[used]=np.arange(len(used)); uq=uq[used]; F=mp[F]; tot+=len(F); n=nrm(uq[:,3:6]); lo=np.minimum(lo,uq[:,:3].min(0)); hi=np.maximum(hi,uq[:,:3].max(0)); at={}
            for nm,a,t in(('POSITION',uq[:,:3].astype('<f4'),'VEC3'),('NORMAL',n.astype('<f4'),'VEC3'),('TEXCOORD_0',uq[:,6:8].astype('<f4'),'VEC2')):
                d=dict(bufferView=buf(a,34962),componentType=5126,count=len(a),type=t)
                if nm=='POSITION': d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
                acc.append(d); at[nm]=len(acc)-1
            if k in TEX:
                a=np.concatenate([np.round(uq[:,8:11]*65535),np.full((len(uq),1),65535)],1).astype('<u2'); acc.append(dict(bufferView=buf(a,34962),componentType=5123,normalized=True,count=len(a),type='VEC4')); at['COLOR_0']=len(acc)-1
            idx=F.ravel().astype('<u2' if len(uq)<65535 else '<u4'); acc.append(dict(bufferView=buf(idx,34963),componentType=5123 if len(uq)<65535 else 5125,count=len(idx),type='SCALAR'))
            pbr=dict(metallicFactor=0,roughnessFactor=.75)
            if k in TEX:
                if TEX[k] not in tx: tx.append(TEX[k])
                pbr['baseColorTexture']=dict(index=tx.index(TEX[k]))
            else: pbr.update(roughnessFactor=.2,baseColorFactor=dict(glass=[.62,.74,.74,.26],lampF=[.93,.91,.84,1],sigR=[.42,.035,.03,1],sigY=[.5,.27,.03,1],sigG=[.03,.3,.17,1])[k])
            m=dict(name=k,pbrMetallicRoughness=pbr)
            if k=='stA': m.update(alphaMode='MASK',alphaCutoff=.4,doubleSided=True)
            if k=='glass': m.update(alphaMode='BLEND',doubleSided=True)
            ml.append(m); prim.append(dict(attributes=at,indices=len(acc)-1,material=len(ml)-1))
        g=dict(asset=dict(version='2.0',generator='street kit'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=s.name)],meshes=[dict(name=s.name,primitives=prim)],materials=ml,accessors=acc,bufferViews=bvw,buffers=[dict(byteLength=len(bin_))])
        if tx: g.update(textures=[dict(source=i,sampler=0) for i in range(len(tx))],images=[dict(uri=t,mimeType='image/webp') for t in tx],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=33071)])
        for d in g['images'] if tx else []: d.pop('mimeType')
        j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); fn=s.name+('_far' if s.lod else '')+'.glb'
        open(OUT+fn,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin_))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin_),b'BIN\0')+bin_)
        return dict(file=fn,triangles=tot,min=[round(float(x),3) for x in lo],max=[round(float(x),3) for x in hi],materials=mats,bytes=28+len(j)+len(bin_))
