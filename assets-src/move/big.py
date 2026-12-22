from car import *
class R_:  # region
    def __init__(s,f,mat,dep,pt,ch=None,side=0):s.f,s.mat,s.dep,s.pt,s.ch,s.side=f,mat,dep,pt,ch,side
G=lambda c,f:np.where(c,f,.5)
def layer(C,sd,c,px,soft=.004):
    a=np.clip(.5-sd/max(px,soft),0,1)[:,None];return C*(1-a)+np.array(c)*a
class Big:
    """y>=0 half bodies; self.side=+1 left / -1 right (regions may differ)"""
    arches=[];extra=[];cutq=.42;SX=1.
    def sx(s,x,z):return Car.sx(s,x,z)
    def ex(s,y,z,front=True):
        y=np.atleast_1d(np.asarray(y,float));z=np.broadcast_to(np.asarray(z,float),y.shape);g=1. if front else -1.;m=(s.xf if front else -s.xr)+.1
        O=np.stack([np.zeros_like(y)+g*m,y,z],1);t,h=solve(s.F,O,np.tile([-g,0,0],(len(y),1)),0,1.8,90,first=True);return g*(m-t)
    def archf(s,x,z):
        d=np.full(np.shape(x),9.)
        for xc,zc,R in s.arches:d=np.minimum(d,np.hypot(x-xc,z-zc)-R)
        return d
    def regs(s):return [r for r in s.R if r.side in(0,s.side)]
    def half(s,side,names_uv,n=(150,120,40),target=3500,err=.0015,far=False):
        s.side=side;x0,x1,zc=s.core;P,T=shell(s.F,x0,x1,zc,n[1],n[0],n[2],s.rmax);P,T=clean(P,T)
        if s.quarter:
            P,T=cut(P,T,lambda x,y,z:x);c=P[T].mean(1);T=T[c[:,0]>0]
        if s.arches:
            P,T=cut(P,T,lambda x,y,z:np.where(np.abs(y)>.2,s.archf(x,z),.5));yi=s.hw-s.cutq;P,T=cut(P,T,lambda x,y,z:np.abs(y)-yi)
            c=P[T].mean(1);T=T[~((s.archf(c[:,0],c[:,2])<0)&(c[:,1]>yi)&(c[:,2]<1.25))]
        R=[r for r in s.regs() if not(far and r.mat=='trim' and abs(r.dep)>=.01)]
        for r in R:P,T=cut(P,T,r.f)
        for f in s.chartcuts:P,T=cut(P,T,f)
        P,T=clean(P,T);c=P[T].mean(1);N=grad(s.F,P);d=np.zeros(len(P))
        for r in R:
            v=r.f(*P.T)
            if r.dep:d=np.where(v<-1e-4,r.dep*np.clip(-v/(.012 if abs(r.dep)<.012 else .02),0,1),d)
        Q=P-N*d[:,None];fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
        ml=['paint','trim'];mat=np.zeros(len(T),int);CN=s.cnames;ch=s.pick(c,fn)
        fl=CN.index('floor');mat[ch==fl]=1
        for r in R:
            if r.mat not in ml:ml.append(r.mat)
            i=r.f(*c.T)<0;mat[i]=ml.index(r.mat)
            if r.ch is not None:ch[i&(ch!=fl)]=np.asarray(r.ch(c[i&(ch!=fl)]) if callable(r.ch) else CN.index(r.ch))
        key=mat*16+ch;vk=np.stack([T.ravel(),np.repeat(key,3)],1);u,inv=np.unique(vk,axis=0,return_inverse=True);TT=inv.reshape(-1,3);VP=Q[u[:,0]];VN=N[u[:,0]];VK=u[:,1]
        TS=simplify(VP,np.concatenate([VN,VK[:,None]/8.],1),[.35,.35,.35,1.],TT,target,err);M=Mesh();tk=VK[TS[:,0]]
        for k in np.unique(tk):
            t=TS[tk==k];ids,inv=np.unique(t.ravel(),return_inverse=True);PP=VP[ids];cn=CN[k%16]
            U=np.tile([s.pu.sw(cn if cn in SW else 'floor')],(len(PP),1)) if cn in('floor','body') else s.sheet.uv(cn if cn in s.sheet.ch else cn+('L' if side>0 else 'R'),PP)
            M.add(ml[k//16],PP,VN[ids],U,inv.reshape(-1,3))
        if side<0:
            o=Mesh()
            for k,l in M.d.items():
                for P,N,U,T in l:o.add(k,P*[1,-1,1],N*[1,-1,1],U,T[:,::-1])
            M=o
        return M
    def bake(s):
        for n,c in s.sheet.ch.items():
            s.side=-1 if n[-1]=='R' else 1;x0,y0,w,h=c['r'];a=c['w'];U=a[0]+(np.arange(w)+.5)/w*(a[1]-a[0]);V=a[3]-(np.arange(h)+.5)/h*(a[3]-a[2]);uu,vv=[q.ravel() for q in np.meshgrid(U,V)]
            if n[0]=='s':O=np.stack([uu,np.full(uu.size,s.hw+.05),vv],1);D=[0,-1.,0];t1=.8
            elif n[0]=='f':O=np.stack([np.full(uu.size,s.xf+.05),uu,vv],1);D=[-1.,0,0];t1=1.6
            else:O=np.stack([np.full(uu.size,s.xr-.05),uu,vv],1);D=[1.,0,0];t1=1.6
            t,hit=solve(s.F,O,np.tile(D,(uu.size,1)),0,t1,60,first=True);P=O+np.array(D)*t[:,None];px=max((a[1]-a[0])/w,(a[3]-a[2])/h)
            x,y,z=P.T;C=s.color(P,px,n)
            for r in s.regs():
                fv=r.f(x,y,z);al=np.clip(1.3-fv/px,0,1)[:,None]
                if al.max()>0:C=C*(1-al)+r.pt(x,y,z,fv,px,n)*al
            C=C.reshape(h,w,3);hit=hit.reshape(h,w)
            if not hit.all() and hit.any():i=distance_transform_edt(~hit,return_distances=False,return_indices=True);C=C[i[0],i[1]]
            s.sheet.im[y0:y0+h,x0:x0+w]=C
        s.sheet.im[784:1024,600:1024]=partsheet(s.plate,600,784)
    def line(s,C,f,px,w=.003,c=.07):return C*(1-(np.clip((w+px*.6-np.abs(f))/px,0,1)*min(1,(2*w+px*.2)/px)*(1-c))[:,None])
    def farkeep(s,r):
        if r.mat[0]=='l':return r.dep!=-.004
        return r.f in s.farglass
    farglass=()
    def farhalf(s,side,target=260,target2=260,n=(110,70,24),lamps=True):
        s.side=side;x0,x1,zc=s.core;P,T=shell(s.F,x0,x1,zc,n[1],n[0],n[2],s.rmax);P,T=clean(P,T)
        if s.quarter:P,T=cut(P,T,lambda x,y,z:x);c=P[T].mean(1);T=T[c[:,0]>0]
        N=grad(s.F,P);T=simplify(P,N,[.25]*3,T,target,.5);P,T=clean(P,T)
        rs=[r for r in s.regs() if s.farkeep(r)];CN=s.cnames
        for r in rs:P,T=refine(P,T,r.f,.18 if r.mat[0]=='l' else .5,1);P,T=cut(P,T,r.f)
        P,T=clean(P,T);c=P[T].mean(1);tag=np.zeros(len(T),int)
        for i,r in enumerate(rs):tag[r.f(*c.T)<0]=i+1 if r.mat[0]=='l' or r.ch!=getattr(s,'sidech',None) else 15
        P,T,tag=resimp(s.F,P,T,tag,target2)
        for f in s.chartcuts:
            P2=[];T2=[];M2=[]
            for m in np.unique(tag):
                q,t=cut(P,T[tag==m],f);T2.append(t+sum(len(a) for a in P2));P2.append(q);M2.append(np.full(len(t),m))
            P=np.concatenate(P2);T=np.concatenate(T2);tag=np.concatenate(M2)
        N=grad(s.F,P);c=P[T].mean(1);fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12);ch=s.pick(c,fn);mat=np.zeros(len(T),int);mat[ch==0]=1;ml=['paint','trim','lampF','lampR','glass']
        for i,r in enumerate(rs):
            j=(tag==i+1);mat[j]=ml.index(r.mat if r.mat[0]=='l' else 'glass');ch[j]=CN.index(r.ch) if isinstance(r.ch,str) else ch[j]
        j=tag==15;mat[j]=4;ch[j]=s.sidech(c[j]) if j.any() else ch[j]
        M=Mesh();key=mat*16+ch
        for k in np.unique(key):
            t=T[key==k];ids,inv=np.unique(t.ravel(),return_inverse=True);PP=P[ids];cn=CN[k%16]
            U=np.tile([s.pu.sw(cn)],(len(PP),1)) if cn in('floor','body') else s.sheet.uv(cn if cn in s.sheet.ch else cn+('L' if side>0 else 'R'),PP)
            M.add(ml[k//16],PP,N[ids],U,inv.reshape(-1,3))
        if side<0:
            o=Mesh()
            for k,l in M.d.items():
                for P,N,U,T in l:o.add(k,P*[1,-1,1],N*[1,-1,1],U,T[:,::-1])
            M=o
        return M
    def liner(s,far=False,yi=None):
        M=Mesh();n=8 if far else 20
        for xc,zc,R in s.arches:
            a0=np.arcsin(np.clip((s.zf-zc)/R,-1,1));a=np.linspace(a0,np.pi-a0,n);x=xc+R*np.cos(a);z=zc+R*np.sin(a);yo=s.sx(x,z)-.002;yi=np.full(n,s.hw-s.cutq)
            P=np.concatenate([np.stack([x,yo,z],1),np.stack([x,yi,z],1),[[xc,s.hw-s.cutq,zc]]]);k=np.arange(n-1);T=np.concatenate([np.stack([k,k+1,k+n+1],1),np.stack([k,k+n+1,k+n],1),np.stack([k+n,k+n+1,np.full(n-1,2*n)],1)])
            N=np.array([xc,0,zc])-P;N[:,1]=0;N[-1]=[0,1,0];N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);M.add('trim',*fixw(P,N,np.tile([s.pu.sw('floor')],(len(P),1)),T))
        return M
    def plates(s,M,zf,zr,xf=None,xr=None):
        for fr,zc,xo in((True,zf,xf),(False,zr,xr)):
            if zc is None:continue
            xx=xo if xo is not None else (max if fr else min)(np.concatenate([s.ex([0.,.25],zc+q,fr) for q in(-.056,.056)]))
            g=1 if fr else -1;xx=xx+g*.014;w=.26;h=.056;P=np.array([(xx,g*w,zc+h),(xx,-g*w,zc+h),(xx,-g*w,zc-h),(xx,g*w,zc-h)]);r=s.pu.rect(0 if fr else 210,98,208,44)
            # viewer in front (looking to -g*x) sees +y*(-g)... : left edge of text is at y=-g*w
            U=np.array([(r[2],r[1]),(r[0],r[1]),(r[0],r[3]),(r[2],r[3])]);M.add('trim',*fixw(P,np.tile([[g,0,0.]],(4,1)),U,np.array([[0,1,2],[0,2,3]])));k=s.pu.sw('black');M.add('trim',*boxm((xx-g*.008,0,zc),(.014,w*2+.02,h*2+.018),(*k,*k)))
    def save(s,near,far):
        s.tex='mv'+s.name+'.webp';im=(lin2s(s.sheet.im)*255+.5).astype(np.uint8);Image.fromarray(im).save(OUT+s.tex,quality=86,method=6);n=s.name
        i=dict(near=write_glb(OUT+f'mv{n}_near.glb',near,s.tex,f'mv{n}_near'),far=write_glb(OUT+f'mv{n}_far.glb',far,s.tex,f'mv{n}_far'));print(n,{k:(v['triangles'],v['dimensions'],v['bytes']) for k,v in i.items()},os.path.getsize(OUT+s.tex));return i
def windows(x,y,z,f,px,v,z0,z1,xs,pole=True):
    """painted interior behind side glazing"""
    n=len(x);t=np.clip((z-z0)/(z1-z0),0,1)[:,None];C=np.array([.075,.090,.095])*(.45+.8*t)
    u=(x/.78)%1-.5;C=layer(C,np.maximum(sdpoly(u*.78,z,[(-.17,z0-.5),(-.20,z0+.42),(-.09,z0+.45),(.02,z0-.5)],.05),z-(z0+.5)),(.020,.024,.040),px,.012)
    C=layer(C,np.abs(z-(z1-.13))-.022,(.26,.27,.26),px,.01)
    if pole:C=layer(C,np.abs(((x+.4)/1.56)%1-.5)*1.56-.016,(.17,.13,.02),px,.01);C=layer(C,np.abs(z-(z1-.30))-.012,(.15,.12,.02),px,.01)
    e=np.clip(1+f/.03,0,1)[:,None];return C*(1-.75*e)
def flat(c):return lambda x,y,z,f,px,v:np.tile([c],(len(x),1)).astype(float)
class Bus(Big):
    name='Bus';plate='B VB 1207';quarter=False;rmax=4.;core=(-4.7,4.7,1.55);hw=1.275;zf=.30;H=3.02
    def __init__(s):
        s.xf=6.;s.xr=-6.;s.xa=3.3;s.xb=-2.6;s.Rw=.485;s.arches=[(s.xa,.485,.565),(s.xb,.485,.565)];s.pu=PUV(600,784)
        s.rake=curve([(0,.12),(.35,.05),(.60,.0),(.95,.015),(1.3,.05),(2.2,.17),(2.8,.27),(3.2,.36)],.03);s.back=curve([(0,.10),(.4,.03),(.8,0),(2.,.02),(3.2,.10)],.03)
        q=lambda x,y:np.abs(y)-(x-s.xf)*.55;s.q=q;sd=lambda *a:(lambda x,y,z:G(np.abs(y)>.8,box(x,z,*a)))
        R=[];z0,z1=1.06,2.52
        R.append(R_(lambda x,y,z:z-(s.zf+.05),'trim',0,flat((.02,.02,.02))))
        R.append(R_(sd(-5.35,4.62,z0,z1,.07),'trim',.004,flat((.012,.012,.012)),s.sidech,1));R.append(R_(sd(-5.35,3.95,z0,z1,.07),'trim',.004,flat((.012,.012,.012)),s.sidech,-1))
        def pn(a,b,side,zz=(z0+.035,z1-.035)):
            f=sd(a+.022,b-.022,*zz,.045);R.append(R_(f,'glass',.006,lambda x,y,z,f_,px,v,zz=zz:windows(x,y,z,f_,px,v,zz[0],zz[1],0),s.sidech,side))
        e=np.linspace(-5.33,4.60,8)
        for a,b in zip(e[:-1],e[1:]):pn(a,b,1)
        for a,b in((-5.33,-4.75),(-3.42,-2.08),(-2.08,-.76),(.56,2.2),(2.2,3.93)):pn(a,b,-1)
        s.doors=[(4.66,.62),(-.10,.65),(-4.09,.62)]
        for xc,h in s.doors:
            R.append(R_(sd(xc-h-.03,xc+h+.03,.355,2.56,.05),'trim',.018,flat((.014,.014,.014)),s.sidech,-1))
            for g in(-1,1):
                a,b=(xc-h,xc-.012) if g<0 else (xc+.012,xc+h)
                def pt(x,y,z,f,px,v,a=a,b=b):
                    C=windows(x,y,z,f,px,v,.42,2.48,0,False);C=layer(C,np.abs(z-1.0)-.014,(.20,.15,.02),px,.01);C=layer(C,np.hypot(x-(a+b)/2,z-1.52)-.065,(.10,.22,.10),px);return layer(C,np.maximum(np.abs(z-.50)-.09,np.abs(x-(a+b)/2)-.2),(.035,.035,.035),px)
                R.append(R_(sd(a+.035,b-.035,.42,2.48,.06),'glass',.022,pt,s.sidech,-1))
        # driver's window (left) / windscreen
        R.append(R_(sd(4.68,5.55,.98,2.40,.10),'glass',.006,lambda x,y,z,f,px,v:windows(x,y,z,f,px,v,1.0,2.4,0,False),s.sidech,1))
        s.f_ws=lambda x,y,z:G(x>s.xf-.75,box(q(x,y),z,-3,1.275,.90,2.90,.12));R.append(R_(s.f_ws,'glass',.006,s.p_ws,'fr'))
        s.f_lf=lambda x,y,z:G(x>s.xf-.9,sdpoly(q(x,y),z,[(.70,.54),(.74,.70),(1.28,.76),(1.42,.72),(1.36,.60),(1.10,.53)],.025));R.append(R_(s.f_lf,'lampF',.006,s.p_lf,'fr'))
        s.f_lg=lambda x,y,z:G(x>s.xf-.6,box(np.abs(y),z,-3,.62,.47,.56,.02));R.append(R_(s.f_lg,'trim',.02,flat((.012,.012,.012)),'fr'))
        s.f_bw=lambda x,y,z:G(x<s.xr+.6,box(np.abs(y),z,-3,.93,1.62,2.50,.10));R.append(R_(s.f_bw,'glass',.006,lambda *a:windows(a[0],a[1],a[2],a[3],a[4],a[5],1.62,2.5,0,False)*.8,'re'))
        s.f_eg=lambda x,y,z:G(x<s.xr+.6,box(np.abs(y),z,-3,.72,.86,1.42,.04));R.append(R_(s.f_eg,'trim',.012,s.p_louver,'re'))
        qr=lambda x,y:np.abs(y)+(x-s.xr)*.6
        s.f_lr=lambda x,y,z:G(x<s.xr+.6,box(qr(x,y),z,1.03,1.20,.80,1.50,.04));R.append(R_(s.f_lr,'lampR',-.012,s.p_lr,'re'))
        R.append(R_(lambda x,y,z:G(x<s.xr+.5,box(np.abs(y),z,.94,1.12,2.62,2.70,.02)),'lampR',-.004,flat((.30,.01,.01)),'re'))
        s.f_sg=sd(-5.75,-4.95,.62,.92,.03);R.append(R_(s.f_sg,'trim',.006,s.p_louver,s.sidech,1))
        s.farglass=[R[1].f,R[2].f,s.f_ws,s.f_bw]+[r.f for r in R if r.dep==.018];s.R=R;s.cnames=['floor','body','s1','s2','fr','re'];s.chartcuts=[lambda x,y,z:x]
        zt=3.05;ch={}
        for i,(n,a,b) in enumerate((('s1L',-.02,6.02),('s2L',-6.02,.02),('s1R',-.02,6.02),('s2R',-6.02,.02))):ch[n]=dict(ax=(0,2),w=(a,b,.28,zt),r=(0,i*180,1024,180))
        ch['fr']=dict(ax=(1,2),w=(0,1.29,.28,zt),r=(0,720,300,304));ch['re']=dict(ax=(1,2),w=(0,1.29,.28,zt),r=(300,720,300,304));s.sheet=Sheet(ch)
    def sidech(s,c):return np.where(c[:,0]>0,2,3)
    def F(s,x,y,z):
        ay=np.abs(y);r=ay/s.hw;a=s.archf(x,z);side=ay-(s.hw-.055*np.clip((z-1.0)/2,0,1)**1.6-.02*np.clip((.75-z)/.4,0,1)**2+.012*np.exp(-((a-.02)/.03)**2))
        fr=(x-(s.xf-s.rake(z)-.16*r**3))/np.sqrt(1+(.48/s.hw*r**2)**2);re=(s.xr+s.back(z)+.06*r**4)-x;top=z-(s.H-.045*r**2)
        B=smax(side,top,.30);B=smax(B,fr,.34);B=smax(B,re,.22);return smax(B,s.zf-z,.06)
    def pick(s,c,fn):
        sd=np.abs(fn[:,1])*1.2;f=np.maximum(fn[:,0],0);b=np.maximum(-fn[:,0],0);t=np.maximum(fn[:,2],0);fl=np.maximum(-fn[:,2],0);k=np.stack([fl,t,sd,f,b],1).argmax(1)
        return np.array([0,1,9,4,5])[k]*(k!=2)+np.where(k==2,s.sidech(c),0)
    def p_ws(s,x,y,z,f,px,v):
        ay=np.abs(y);C=np.array([.05,.06,.064])*(.6+.7*np.clip((z-1)/1.7,0,1)[:,None]);C=layer(C,box(ay,z,-1,2,2.60,3.2,.001),(.008,.008,.008),px);C=layer(C,z-(1.12-.05*ay),(.014,.014,.014),px,.02)
        C=layer(C,box(ay,z,.42,.92,0,1.75,.12),(.016,.018,.028),px,.02);C=layer(C,np.abs(np.hypot(ay-.66,(z-1.22)*1.5)-.24)-.014,(.01,.01,.01),px,.01);C=layer(C,np.abs(ay-.10)-.014,(.13,.10,.02),px,.01)
        e=np.clip(1+(f+.05)/.05,0,1)[:,None];return C*(1-.9*e)+.006*e
    def p_lf(s,x,y,z,f,px,v):
        q=s.q(x,y);C=np.tile([[.045,.047,.05]],(len(x),1)).astype(float)
        for qc,R in((.86,.068),(1.05,.068)):
            r=np.hypot(q-qc,z-.635);C=layer(C,r-R,(.45,.46,.48),px);C=layer(C,r-R*.82,(.30,.33,.36),px);C=layer(C,r-R*.42,(.95,.97,1.),px)
        C=layer(C,box(q,z,1.16,1.34,.60,.68,.02),(.55,.24,.03),px);C=layer(C,np.maximum(np.abs(f+.014)-.007,.64-z),(.95,.97,1.),px);return C
    def p_lr(s,x,y,z,f,px,v):
        C=np.tile([[.22,.006,.008]],(len(x),1)).astype(float);C=layer(C,np.minimum(np.abs(((z-.8)/.175)%1-.5)*-.175+.080,9)*-1+0*z-0+.0 if False else np.abs(((z-.8)/.175)%1)*.175-.010,(.03,.03,.03),px)
        C=layer(C,box(np.abs(y),z,0,2,1.16,1.315,.01),(.50,.20,.03),px);C=layer(C,box(np.abs(y),z,0,2,.985,1.14,.01),(.55,.55,.55),px);return C*(.75+.3*((np.floor(z/.02)+np.floor(y/.02))%2))[:,None]
    def p_louver(s,x,y,z,f,px,v):w=(z/.055)%1;return np.array([.008,.008,.008])+(.045*np.clip(1-np.abs(w-.6)/.3,0,1))[:,None]*np.ones(3)
    def color(s,P,px,v):
        x,y,z=P.T;ay=np.abs(y);C=np.full((len(x),3),.86);C*=(1-.28*np.exp(-np.clip(z-s.zf,0,9)/.12)*1)[:,None];C*=(1-.35*np.exp(-np.clip(s.archf(x,z),0,9)/.03)*(ay>.7))[:,None]
        if v[0]=='s':C=layer(C,s.archf(x,z),(.012,.012,.012),px)
        d=np.clip((.85-z)/.5,0,1)*.28;C*=1-d[:,None]*np.array([.7,.85,1.]);rng=np.random.default_rng(1);C*=1-.02*rng.random((len(x),1))
        if v[0]=='s':
            C=s.line(C,np.where(np.abs(x)<5.5,z-.96,1),px)
            for xx in(-5.0,-3.75,-1.45,-.95 if s.side>0 else 9,.75,1.55,2.35,4.15 if s.side>0 else 9,5.0 if s.side>0 else 9):C=s.line(C,np.where(z<.96,x-xx,1),px)
            C=s.line(C,z-2.62,px,.002,.35)
            for xx in np.arange(-5.4,5.5,1.8):C=layer(C,box(x,z,xx-.05,xx+.05,.86,.895,.008),(.55,.22,.03),px)
            if s.side>0:C=s.line(C,box(x,z,1.75,2.05,.60,.86,.03),px)
        if v=='re':
            C=s.line(C,box(ay,z,-1,.88,.62,1.52,.05),px);C=layer(C,box(ay,z,-1,.30,.60,.76,.02),(.1,.1,.1),px);C=layer(C,box(ay,z,.80,1.0,.45,.52,.02),(.32,.01,.01),px)
        if v=='fr':C=s.line(C,np.where(ay<1.15,z-.80,1),px);C=s.line(C,np.where((z<.80)&(z>.44),ay-.66,1),px)
        return C
    def make(s):
        s.bake();text='12  Hauptbahnhof';im=Image.new('L',(420,56),0);d=ImageDraw.Draw(im);f=font(44)
        w=d.textlength(text,font=f);d.text(((420-w)/2,1),text,font=f,fill=255);a=np.asarray(im)/255.;yy,xx=np.mgrid[0:56,0:420];a=a*(.55+.45*((xx%3!=0)&(yy%3!=0)));s.sheet.im[724:780,602:1022]=.006+a[...,None]*np.array([.95,.42,.03])
        M=s.half(1,0,(230,130,44),3900).merge(s.half(-1,0,(230,130,44),4300));pu=s.pu;sw=pu.sw;L=s.liner().mirror();M.merge(L)
        fr=Mesh();W=wheel(pu,s.Rw,.29,style='front',seg=36,Ri=.29);Wr=wheel(pu,s.Rw,.29,style='rear',seg=36,Ri=.29);H=Mesh()
        for xc,Q in((s.xa,W),(s.xb,Wr)):
            for p in Q:H.add('trim',*moved(p,t=(xc,s.hw-.145-.045,s.Rw)))
        # mirrors: arm + housing
        zc=2.72;y=1.10;x=float(s.ex([y],zc)[0]);H.add('trim',*tube([(x-.05,y,zc),(x+.16,y+.10,zc+.02),(x+.26,y+.22,zc-.04),(x+.26,y+.25,zc-.22)],.018,sw('black'),7));H.add('trim',*ellipsoid((x+.25,y+.25,zc-.42),(.055,.105,.21),lambda q:sw('black'),14,9,3.4))
        g=np.array([(x+.193,y+.25+a*.085,zc-.42+b*.175) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]);H.add('trim',*fixw(g,np.tile([[-1.,0,0]],(4,1)),np.tile([sw('mirror')],(4,1)),np.array([[0,1,2],[0,2,3]])))
        # roof pods
        for xc,l,w,h in((1.9,2.4,1.5,.22),(-2.2,2.9,1.6,.25),(4.5,1.0,1.2,.10)):M.add('paint',*ellipsoid((xc,0,s.H-.02),(l/2,w/2,h),lambda q:sw('body'),24,10,6.));
        for xc in(1.4,2.4,-1.6,-2.8):M.add('trim',*paint(rl([(.26,.0),(.25,.012),(.001,.010)],18,lambda *a:(0,0)),sw('black')));m=M.d['trim'].pop();P,N,U,T=m;zt=s.H-.02+(.22 if xc>0 else .25)-.004;M.add('trim',*fixw(np.stack([P[:,0]+xc,P[:,2],P[:,1]+zt],1),np.stack([N[:,0],N[:,2],np.abs(N[:,1])],1),U,T))
        # wipers
        for y0,y1 in((.95,.12),(-.05,-.90)):
            zs=[.93,.98,1.03,1.08];ys=np.linspace(y0,y1,4);pts=[(s.ex([abs(a)],b)[0]+.03,a,b) for a,b in zip(ys,zs)];M.add('trim',*tube(pts,.012,sw('black'),5));M.add('trim',*tube([pts[0],(pts[0][0]+.012,(y0+y1)/2,.98),pts[2]],.010,sw('black'),5))
        # destination display
        x0=float(s.ex([.0],2.66)[0])+.004;x1=float(s.ex([.0],2.84)[0])+.004;w=.72;xw0=float(s.ex([w],2.66)[0])+.004;xw1=float(s.ex([w],2.84)[0])+.004;r=(602.5/S,724.5/S,1021.5/S,779.5/S)
        P=[];U=[]
        for i,yy in enumerate(np.linspace(-w,w,9)):
            u=r[0]+(r[2]-r[0])*i/8
            for z in(2.66,2.84):P.append((float(s.ex([abs(yy)],z)[0])+.004,yy,z));U.append((u,r[3] if z<2.7 else r[1]))
        T=[];[T.extend([[2*i,2*i+2,2*i+3],[2*i,2*i+3,2*i+1]]) for i in range(8)];M.add('trim',*fixw(np.array(P),np.tile([[.98,0,.2]],(18,1)),np.array(U),np.array(T)))
        M.merge(H.mirror());s.plates(M,.515,.68)
        s2=s.farhalf(1,300,270).merge(s.farhalf(-1,300,290));H=Mesh()
        for xc in(s.xa,s.xb):
            for p in farwheel(pu,s.Rw,.29,10):H.add('trim',*moved(p,t=(xc,s.hw-.135,s.Rw)))
        s2.merge(H.mirror())
        for xc,l,w,h in((1.9,2.4,1.5,.2),(-2.2,2.9,1.6,.23)):s2.add('paint',*boxm((xc,0,s.H+h/2-.03),(l*.95,w*.95,h),(*sw('body'),*sw('body'))))
        i=s.save(M,s2);i['wheels']=dict(radius=s.Rw,x=[s.xa,s.xb]);return i
if __name__=='__main__':
    for n in sys.argv[1:]:i=globals()[n]().make();json.dump(i,open(f'info_{n.lower()}.json','w'),indent=1)
