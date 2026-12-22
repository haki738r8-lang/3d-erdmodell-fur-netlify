import numpy as np, math, sys, json, os
from glb import Prim,write,OUT
V=lambda *a:np.array(a,float); nz=lambda v:v/(np.linalg.norm(v)+1e-9)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
class Env:
    """crown envelope with natural lobes"""
    def __init__(s,zb,H,R,peak=.4,p1=.6,p2=.62,lob=.13,seed=0):
        s.zb,s.H,s.R,s.k,s.p1,s.p2=zb,H,R,peak,p1,p2; r=np.random.default_rng(seed); s.L=[(nz(r.normal(0,1,3)),r.uniform(2.2,5),r.uniform(0,6.28)) for _ in range(6)]; s.lob=lob
    def r(s,z,az):
        t=(z-s.zb)/(s.H-s.zb)
        if t<=0 or t>=1: return 0
        f=(t/s.k) if t<s.k else (1-t)/(1-s.k); f=(1-(1-f)**2)**(s.p1 if t<s.k else s.p2)
        d=V(math.cos(az),math.sin(az),(t-.5)*2.2); n=sum(math.sin(k@d*fq+ph) for k,fq,ph in s.L)/2.4
        return s.R*f*(1+s.lob*n)
    def depth(s,p): R=s.r(p[2],math.atan2(p[1],p[0])); return math.hypot(p[0],p[1])/R if R>1e-6 else 9
class Br:
    def __init__(s,P,r,lv,par=None): s.P=np.array(P);s.r=np.array(r);s.lv=lv;s.par=par; s.L=np.linalg.norm(np.diff(s.P,axis=0),axis=1).sum()
    def at(s,t): x=min(t,.9999)*(len(s.P)-1); i=int(x); f=x-i; return s.P[i]*(1-f)+s.P[i+1]*f, nz(s.P[i+1]-s.P[i]), s.r[i]*(1-f)+s.r[i+1]*f
def grow(env,p,d,L,step,wig,up,rng,scale,flat=0):
    P=[p]; d=nz(d); l=0; w=rng.normal(0,wig,3)
    while l<L:
        w=w*.55+rng.normal(0,wig,3); d=nz(d+w+V(0,0,up)); q=P[-1]+d*step
        if len(P)>1 and env.depth(q)>scale: break
        P.append(q); l+=step
    return P
def skeleton(S,seed):
    rng=np.random.default_rng(seed); env=Env(S['zb'],S['H'],S['R'],S['peak'],S.get('p1',.6),S.get('p2',.62),S.get('lob',.13),seed)
    H=S['H']; Ht=S['Ht']; n=int(Ht/.45); d=V(0,0,1); P=[V(0,0,0)]; w=V(0,0,0)
    for i in range(n):
        w=w*.6+rng.normal(0,S['tw']*(1 if i*.45>1.6 else .25),3)*V(1,1,0); d=nz(V(0,0,1)+w); P.append(P[-1]+d*Ht/n)
    P=np.array(P); t=np.linspace(0,1,len(P)); r=S['r0']*((1-t)**S.get('tp',.85)*.94+.06); 
    if 'fork' in S: k=S['fork']/Ht; r=np.where(t>k,r*(1-.35*smooth(k,k+.08,t)),r)
    out=[Br(P,r,0)]; tr=out[0]; az=rng.uniform(0,6)
    for i in range(S['n1']):
        f=(i+.5)/S['n1']; z0,z1=S['z1']; z=z0+(z1-z0)*f**S.get('zp',1); az+=2.4+rng.normal(0,.25); p,_,rr=tr.at(z/Ht)
        el=math.radians(S['el'][0]+(S['el'][1]-S['el'][0])*f+rng.normal(0,5)); d=V(math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el))
        Q=grow(env,p,d,99,.36,S['wig'],S['up'],rng,rng.uniform(.88,1.0))
        if len(Q)<3: continue
        L=(len(Q)-1)*.36; r1=min(rr*S.get('k1',.62),.010+.0145*L*S.get('thick',1)); q=np.linspace(0,1,len(Q)); out.append(Br(Q,r1*((1-q)**.8*.88+.12),1,tr))
    def subs(par,sp,ang,frac,lv,lmin,start):
        n=max(1,int(par.L/sp)); s=rng.choice([-1,1])
        for k in range(n):
            t=start+(1-start)*(k+rng.uniform(.25,.75))/n; p,d,rr=par.at(t); s=-s; a=math.radians(ang+rng.normal(0,8))
            sd=nz(np.cross(d,V(0,0,1))+1e-6); roll=rng.normal(0,.55); u=np.cross(sd,d); dd=d*math.cos(a)+(sd*s*math.cos(roll)+u*math.sin(roll+.15))*math.sin(a)
            L=max(lmin,par.L*(1-t*.62)*frac*rng.uniform(.75,1.15)); L=min(L,S.get('maxL%d'%lv,9)); st=.30 if lv==2 else .2
            Q=grow(env,p,dd,L,st,S['wig']*1.15,S['up']*1.2,rng,1.03)
            if len(Q)<3: continue
            l=(len(Q)-1)*st; r1=min(rr*.72,.005+.012*l); q=np.linspace(0,1,len(Q)); out.append(Br(Q,r1*((1-q)**.8*.85+.15),lv,par))
    for b in [b for b in out if b.lv==1]: subs(b,S['s2'],S['a2'],.5,2,.6,.16)
    # leader top carries secondaries too
    m=len(out); subs(tr,S['s2']*.8,48,.12,2,.9,max(.55,(S['z1'][1]-.5)/Ht))
    for b in [b for b in out if b.lv==2]: subs(b,S['s3'],S['a2'],.55,3,.35,.12)
    return env,out,rng
def tubes(pr,brs,uvx,scale,sides,rmin,every,flare=1.,cm=(1,1,1),strip=None):
    """bark tubes. strip=(u0,u1) for atlas strips"""
    for b in brs:
        if b.r[0]<rmin[b.lv]: continue
        n=sides[b.lv]; ev=every[b.lv]; 
        if n<3: continue
        P=b.P; idx=sorted(set(list(range(0,len(P)-1,ev))+[len(P)-1])); P=P[idx]; r=b.r[idx].copy()
        if b.lv==0 and flare>1: # root flare rings
            z=np.array([0,.12,.35,.8]); add=np.array([[np.interp(q,b.P[:,2],b.P[:,a]) for a in range(3)] for q in z]); keep=P[:,2]>1.; P=np.vstack([add,P[keep]]); r=np.concatenate([np.interp(z,b.P[:,2],b.r)*np.array([flare,1+(flare-1)*.55,1+(flare-1)*.2,1.03]),r[keep]])
        elif b.lv>0: r[0]*=1.18 # collar
        vs=[];ns=[];uv=[];col=[]; d0=nz(P[1]-P[0]); a=nz(np.cross(d0,V(.3,1,.1))); l=0; circ=max(1,round(2*math.pi*r[0]*.8/scale)) if strip is None else 1
        su=scale if strip is None else scale; ou=(b.P[0,0]*7+b.lv*.37)%1
        for i,p in enumerate(P):
            d=nz(P[min(i+1,len(P)-1)]-P[max(i-1,0)]); a=nz(a-d*(a@d)); c=np.cross(d,a); l+=np.linalg.norm(p-P[i-1]) if i else 0
            for k in range(n+1):
                t=2*math.pi*k/n; m=1.
                if b.lv==0 and flare>1: m=1+.16*math.sin(t*5+1.3)*max(0,1-p[2]/.55)*(flare-1)*2+.035*math.sin(t*3+p[2]*1.1)+.02*math.sin(t*4-p[2]*2.3)
                q=a*math.cos(t)+c*math.sin(t); vs.append(p+q*r[i]*m); ns.append(q); uv.append((ou+circ*k/n if strip is None else strip[0]+(strip[1]-strip[0])*(k/n),l/su+ou))
                ao=1. if b.lv==0 else .82+.18*min(1,l/.5)
                if b.lv==0: ao=.62+.38*smooth(0,.35,p[2])
                col.append(np.array(cm)*ao)
        F=[]
        for i in range(len(P)-1):
            for k in range(n): q=i*(n+1)+k; F+=[(q,q+1,q+n+2),(q,q+n+2,q+n+1)]
        pr.add(vs,ns,uv,col,F)
def pick(cands,n,rng,dmin):
    """poisson thinning, relaxes until n reached"""
    pts=np.array([c[0] for c in cands]); order=rng.permutation(len(cands)); sel=[]; used=np.zeros(len(cands),bool); d=dmin
    while len(sel)<n and d>.03:
        for i in order:
            if used[i]: continue
            if not sel or np.min(((np.array(sel_p)-pts[i])**2).sum(1))>d*d:
                used[i]=True; sel.append(i); 
                if len(sel)==1: sel_p=[pts[i]]
                else: sel_p.append(pts[i])
                if len(sel)>=n: break
        d*=.8
    return [cands[i] for i in sel]
def crown_cards(pr,env,brs,rng,n,size,cells,S,dmin,win=False,ell=None,aov=(.42,1.),levels=(2,3),back=.06):
    c0=ell if ell is not None else V(0,0,env.zb+(env.H-env.zb)*.42); rad=V(env.R,env.R,(env.H-env.zb)*.55); C=[]
    for b in brs:
        if b.lv not in levels: continue
        k=max(2,int(b.L/S.get('cs',.16))); par=b.par.at(.75)[0] if b.par is not None else b.P[0]
        for i in range(k+1):
            t=(i+.35)/(k+.35); p,d,r=b.at(min(1,t)); dep=env.depth(p)
            if (dep<S.get('hollow',.42) and p[2]<env.H-1.2) : continue
            tip=t>.85; C.append((p,d,tip,b.lv,(b.P[0]+b.P[-1])/2))
        if b.lv==3 or b.L<.8: C.append((b.P[-1],nz(b.P[-1]-b.P[-2]),True,b.lv,(b.P[0]+b.P[-1])/2))
    sel=pick(C,n,rng,dmin)
    for p,d,tip,lv,cc in sel:
        out=nz((p-c0)/rad**2); up=V(0,0,1)
        if win: dd=nz(d*(1. if tip else .45)+out*(.15 if tip else .5)+V(0,0,S.get('wup',.25))+rng.normal(0,.22,3))
        else: dd=nz(d*(.9 if tip else .3)+out*.6+V(0,0,S.get('lup',.12))+rng.normal(0,.38,3))
        # face normal: mostly outwards/up so leaves present their face to the light and viewer
        f=nz(out*.55+up*(.45 if not win else .1)+rng.normal(0,.55,3)); sd=np.cross(dd,f)
        if np.linalg.norm(sd)<.15: sd=np.cross(dd,nz(rng.normal(0,1,3)))
        sd=nz(sd); f=np.cross(sd,dd)
        if f@out<0: sd=-sd; f=-f
        s=size*rng.uniform(.78,1.2); u0,v0,cw,ch,asp=cells[rng.integers(len(cells))]; w=s*asp
        b0=p-dd*s*back; bend=rng.uniform(.05,.2)*s*(0 if win else 1); tw=rng.normal(0,.12)*s
        q=[b0-sd*w/2+f*(-bend*.6+tw),b0+sd*w/2+f*(-bend*.6-tw),b0+sd*w/2+dd*s-f*(bend-tw),b0-sd*w/2+dd*s-f*(bend+tw)]
        if rng.random()<.5: uu=(u0,u0+cw)
        else: uu=(u0+cw,u0)
        T=[(uu[0],v0+ch),(uu[1],v0+ch),(uu[1],v0),(uu[0],v0)]
        cl=nz(p-cc+out*.4); N=[];K=[]; hue=rng.normal(0,1); br=rng.uniform(.84,1.0)
        for x in q:
            e=nz((x-c0)/rad**2); N.append(nz(e*.62+cl*.30+up*.30+f*.18))
            dep=min(1.05,env.depth(np.clip(x,-99,99)) if x[2]<env.H-.05 else 1); hz=np.clip((x[2]-env.zb)/(env.H-env.zb),0,1)
            top=smooth(.72,1,hz); dep=max(dep,top)
            ao=aov[0]+(aov[1]-aov[0])*smooth(.35,1.0,dep); ao*=.80+.20*smooth(0,.45,hz)
            K.append(np.clip(np.array([1+.05*hue,1.,1-.06*hue])*ao*br,0,1))
        pr.add(q,N,T,K,[(0,1,2),(0,2,3)] if (np.cross(q[1]-q[0],q[2]-q[0])@out)>0 else [(0,2,1),(0,3,2)])
E32=1/32; 
def cel(x,y,w,h,W,H): i=1.5/1024; return (x/1024+i,y/1024+i,w/1024-2*i,h/1024-2*i,W/H)
LEAF=dict(lin=[cel(64,0,480,512,.95,1),cel(544,0,480,512,.95,1)],hor=[cel(64,512,480,512,.94,1),cel(544,512,480,512,.94,1)],
 pla=[cel(64,0,480,512,.94,1),cel(544,0,480,512,.94,1)],shr=[cel(64,512,480,512,.94,1),cel(544,512,480,512,.94,1)],
 fir=[cel(64,0,480,512,.94,1),cel(544,0,480,512,.94,1)],fro=cel(64,512,960,256,1,1),frd=cel(64,768,960,256,1,1),
 twA=[cel(128,0,448,512,.875,1)],twB=[cel(576,0,448,512,.875,1)],twC=[cel(128,512,448,512,.875,1)],twD=[cel(576,512,448,512,.875,1)])
def st(i,n): w={1:64,2:32,4:32}[n]; return ((i*w+3)/1024,((i+1)*w-3)/1024)
SP={
 'vegA':dict(seed=11,H=12.2,zb=2.5,R=4.3,peak=.40,p1=.5,p2=.52,lob=.10,Ht=10.6,tw=.05,r0=.21,n1=26,z1=(2.6,10.4),zp=1.0,el=(18,64),wig=.09,up=.035,s2=.75,a2=46,s3=.5,
   bark='vegBarkA',bs=1.1,atlas='vegLeafAC',strip=(0,2),leaf='lin',tw_='twA',wstrip=0,near=(3350,.80,.30),mid=(470,1.85,.7),wnear=(680,1.2,.4),wmid=(210,1.9,.7)),
 'vegB':dict(seed=23,H=16.2,zb=4.1,R=6.9,peak=.42,p1=.5,p2=.52,lob=.14,Ht=13.,fork=5.2,tw=.10,r0=.36,n1=19,z1=(4.1,12.4),zp=1.15,el=(16,62),wig=.13,up=.04,s2=1.15,a2=48,s3=.75,k1=.72,thick=1.25,
   bark='vegBarkB',bs=1.3,atlas='vegLeafBS',strip=(0,1),leaf='pla',tw_='twB',wstrip=1,near=(3150,1.29,.44),mid=(560,2.7,.95),wnear=(820,1.6,.55),wmid=(230,2.7,.95),flare=1.45),
 'vegC':dict(seed=5,H=14.2,zb=1.9,R=2.15,peak=.34,p1=.5,p2=.55,lob=.12,Ht=13.2,tw=.03,r0=.17,n1=34,z1=(2.0,12.6),zp=.95,el=(48,72),wig=.08,up=.05,s2=.6,a2=36,s3=.42,hollow=.3,wup=.7,lup=.45,
   bark='vegBarkC',bs=1.0,atlas='vegLeafAC',strip=(1,2),leaf='hor',tw_='twC',wstrip=2,near=(3000,.74,.26),mid=(430,1.6,.55),wnear=(600,1.12,.36),wmid=(185,1.75,.6)),
 'vegD':dict(seed=8,H=5.3,zb=2.05,R=1.25,peak=.38,p1=.55,p2=.6,lob=.18,Ht=4.7,tw=.03,r0=.045,n1=17,z1=(2.15,4.5),zp=1,el=(32,62),wig=.10,up=.05,s2=.3,a2=44,s3=.3,hollow=.12,maxL3=.6,wup=.35,cs=.05,
   bark='vegBarkA',bs=.8,atlas='vegLeafAC',strip=(0,2),leaf='lin',tw_='twD',wstrip=3,near=(1700,.42,.12),mid=(230,.85,.26),wnear=(300,.64,.17),wmid=(110,.95,.28),flare=1.25,stake=1),
}
MAN={}
def stake(pr,strip,near):
    """two larch posts, cross rail and rubber tie"""
    def box(a,b,w,c,n):
        d=nz(b-a); x=nz(np.cross(d,V(.2,1,.1))); y=np.cross(d,x); vs=[];ns=[];uv=[];F=[]
        for i,p in enumerate((a,b)):
            for k in range(n+1): t=2*math.pi*k/n; q=x*math.cos(t)+y*math.sin(t); vs.append(p+q*w); ns.append(q); uv.append((strip[0]+(strip[1]-strip[0])*k/n,np.linalg.norm(b-a)*i*.5))
        for k in range(n): F+=[(k,k+1,k+n+2),(k,k+n+2,k+n+1)]
        o=len(vs); vs.append(b+d*w*.25); ns.append(d); uv.append(((strip[0]+strip[1])/2,0)); 
        for k in range(n): F.append((n+1+k,n+2+k,o))
        pr.add(vs,ns,uv,c,F)
    n=8 if near else 4; W=(1.,.86,.62)
    for y in(-.42,.42): box(V(0,y,0),V(0,y,1.95),.036,W,n)
    box(V(.0,-.47,1.72),V(.0,.47,1.72),.026,W,n)
    if near:
        for y in(-.42,.42):
            box(V(.03,y,1.60),V(.05,y*.08,1.58),.011,(.12,.12,.12),4); box(V(-.03,y,1.60),V(-.05,y*.08,1.58),.011,(.12,.12,.12),4)
def broad(n):
    S=SP[n]; env,brs,rng0=skeleton(S,S['seed']); fl=S.get('flare',1.55); 
    for w in ('','w'):
        rng=np.random.default_rng(S['seed']+(50 if w else 0)); atlas='vegTwig' if w else S['atlas']; k,ns=S['strip'] if not w else (S['wstrip'],4); sp=st(k,ns); cells=LEAF[S['tw_'] if w else S['leaf']]
        small=S['H']<7; g='wnear' if w else 'near'
        # near
        B=Prim(S['bark'],False); 
        if w: tubes(B,brs,0,S['bs'],(12,6,3,3),(0,0,.004,.005),(1,2,3,4),fl)
        else: tubes(B,brs,0,S['bs'],(12,6,3,3),(0,0,.016 if not small else .005,.05),(1,2,3,3),fl)
        if small: stake(B,(0,.35),True)
        L=Prim(atlas); N,sz,dm=S[g]; crown_cards(L,env,brs,rng,N,sz,cells,S,dm,bool(w),aov=(.62,1) if w else (.48,1.))
        MAN[n+w+'_near']=write(n+w+'_near',[B,L])
        # mid
        M=Prim(atlas); N,sz,dm=S['wmid' if w else 'mid']
        if w: tubes(M,brs,0,S['bs']*3,(6,3,3,0),(0,0,.026 if not small else .009,9),(3,5,9,9),1.4,strip=sp)
        else: tubes(M,brs,0,S['bs']*3,(6,3,0,0),(0,.03 if not small else .01,9,9),(3,5,9,9),1.4,strip=sp)
        if small: stake(M,sp,False)
        crown_cards(M,env,brs,rng,N,sz,cells,S,dm,bool(w),aov=(.62,1) if w else (.48,1.),back=.25 if w else .30)
        MAN[n+w+'_mid']=write(n+w+'_mid',[M])
def conifer(n='vegP'):
    rng=np.random.default_rng(4); H=14.3; 
    for near in(1,0):
        T=Prim('vegBarkP',False) if near else Prim('vegLeafPT'); L=Prim('vegLeafPT') if near else T
        z=np.linspace(0,H*.985,26); P=np.array([[.05*math.sin(q*.5),.04*math.cos(q*.7)-.04,q] for q in z]); r=.21*(1-z/H)**.9+.012; tubes(T,[Br(P,r,0)],0,.9 if near else 2.7,(12 if near else 6,),(0,),(1 if near else 4,),1.5,strip=None if near else st(0,2))
        rng=np.random.default_rng(4); zz=1.75; whorl=0; 
        while zz<H-.35:
            t=(zz-1.0)/(H-1.0); R=3.05*(1-t)**.80*(.74+.26*min(1,t/.10))+.12; k=(int(rng.integers(8,11)) if near else 7) if t<.85 else (7 if near else 5); a0=rng.uniform(0,6.28)
            for i in range(k):
                az=a0+6.283*i/k+rng.normal(0,.15); l=R*rng.uniform(.78,1.13); h=zz+rng.normal(0,.09); el=math.radians(-24+62*t**.9+rng.normal(0,6)); o=V(math.cos(az),math.sin(az),0); c=V(-o[1],o[0],0)
                m=5 if near else 2; Q=[V(0,0,h)]
                for j in range(m): e=el+math.radians(26)*((j+.5)/m)**1.5; Q.append(Q[-1]+(o*math.cos(e)+V(0,0,math.sin(e)))*l/m)
                # 1 sagging spine card (2 halves drooping) + hanging side sprays
                w=l*.80*(1 if t<.8 else .8); cl=LEAF['fir'][rng.integers(2)]; u0,v0,cw,ch,_=cl; vs=[];N=[];uv=[];K=[]; br=rng.uniform(.85,1.); sg=rng.uniform(.12,.22)
                for j,q in enumerate(Q):
                    f=j/m; dd=nz(Q[min(j+1,m)]-Q[max(j-1,0)]); up=nz(np.cross(dd,c)); up=up if up[2]>0 else -up
                    for x in(-1,0,1):
                        p=q+c*x*w/2-V(0,0,1)*abs(x)*w*sg; vs.append(p); N.append(nz(up*.75+o*.55*(.4+f)+c*x*.45)); uv.append((u0+cw*(.5+x*.5),v0+ch*(1-f))); ao=.36+.64*smooth(.05,.85,f); K.append(np.array([1,1,1])*ao*br)
                F=[]
                for j in range(m):
                    for x in(0,1): q=j*3+x; F+=[(q,q+3,q+4),(q,q+4,q+1)]
                a=np.array(vs); tr=np.cross(a[F[0][1]]-a[F[0][0]],a[F[0][2]]-a[F[0][0]]); 
                if tr[2]<0: F=[(x,z_,y) for x,y,z_ in F]
                L.add(vs,N,uv,K,F)
                ns=max(2,int(l/.42)) if near else 1
                for j in range(ns): # hanging / side sprays give volume
                    f=.22+.76*(j+rng.uniform(.2,.8))/ns; x=f*m; ii=min(int(x),m-1); p=Q[ii]+(Q[ii+1]-Q[ii])*(x-ii); s=1 if j%2 else -1
                    d=nz(o*.75+c*s*rng.uniform(.2,.9)-V(0,0,rng.uniform(.25,.9))); sz=min(1.25,(.40+.30*l))*rng.uniform(.8,1.15)*(1 if near else 1.7); sd=nz(np.cross(d,nz(o*.5+V(0,0,1)*.7+rng.normal(0,.4,3)))); nn=nz(o+V(0,0,.75)); fc=np.cross(sd,d)
                    if fc@nn<0: sd=-sd
                    u0,v0,cw,ch,_=LEAF['fir'][rng.integers(2)]; b=p-d*sz*.05; q=[b-sd*sz*.45,b+sd*sz*.45,b+sd*sz*.45+d*sz,b-sd*sz*.45+d*sz]; ao=(.45+.5*f)*rng.uniform(.8,1.); G=[(0,1,2),(0,2,3)]
                    if np.cross(q[1]-q[0],q[2]-q[0])@nn<0: G=[(0,2,1),(0,3,2)]
                    L.add(q,[nz(nn+sd*.35*x) for x in(-1,1,1,-1)],[(u0,v0+ch),(u0+cw,v0+ch),(u0+cw,v0),(u0,v0)],[np.ones(3)*ao*.9]*2+[np.ones(3)*ao]*2,G)
            zz+=(.50-.20*t)*(1 if near else 1.6); whorl+=1
        for i in range(4 if near else 2): # leader tip
            a=math.pi*i/(4 if near else 2); c=V(math.cos(a),math.sin(a),0); u0,v0,cw,ch,_=LEAF['fir'][1]; b=V(P[-1][0],P[-1][1],H-1.15); q=[b-c*.42,b+c*.42,b+c*.42+V(0,0,1.25),b-c*.42+V(0,0,1.25)]
            L.add(q,[nz(c*x+V(0,0,.8)) for x in(-1,1,1,-1)],[(u0,v0+ch),(u0+cw,v0+ch),(u0+cw,v0),(u0,v0)],[(.9,)*3]*4,[(0,1,2),(0,2,3)])
        MAN[n+('_near' if near else '_mid')]=write(n+('_near' if near else '_mid'),[T,L] if near else [T])
def palm(n='vegT'):
    for near in(1,0):
        rng=np.random.default_rng(9); T=Prim('vegBarkT',False) if near else Prim('vegLeafPT'); L=Prim('vegLeafPT') if near else T; H=7.6
        sp=None if near else st(1,2); z=np.linspace(0,H,53 if near else 6); P=np.array([[.35*(q/H)**2,.05*math.sin(q),q] for q in z]); r=.19+.05*np.exp(-z/.5)+.035*smooth(H-1.1,H-.2,z)
        if near: r=r+.016*(np.arange(len(z))%2)  # ring scars
        tubes(T,[Br(P,r,0)],0,.9 if near else 2.7,(14 if near else 7,),(0,),(1,),1.25,strip=sp)
        top=P[-1]
        if near: # boots: cut leaf bases in a spiral
            for i in range(84):
                a=i*2.399; h=H-1.35+1.45*i/84; c=V(np.interp(h,z,P[:,0]),0,h); o=V(math.cos(a),math.sin(a),0); s=V(-o[1],o[0],0); rr=np.interp(h,z,r)*.92; b=c+o*rr; tp=b+o*(.10+.05*(i/84))+V(0,0,.20+.08*(i/84)); w=.075
                vs=[b-s*w-V(0,0,.02),b+s*w-V(0,0,.02),tp+s*w*.62,tp-s*w*.62,b+o*.055-V(0,0,.05),tp+o*.03-V(0,0,.01)]
                u=rng.random(); k=np.array([1.,.86,.62])*rng.uniform(.6,1.)
                T.add(vs,[nz(o-s*.7),nz(o+s*.7),nz(o+s*.6+V(0,0,.3)),nz(o-s*.6+V(0,0,.3)),nz(o-V(0,0,.3)),nz(o+V(0,0,.5))],[(u,0),(u+.15,0),(u+.13,.3),(u+.02,.3),(u+.075,0),(u+.075,.3)],k,[(0,4,5),(0,5,3),(4,1,2),(4,2,5),(3,5,2)])
        NF=74 if near else 40
        for i in range(NF+(12 if near else 6)):
            dead=i>=NF; f=(i/NF) if not dead else 0; az=i*2.399+rng.normal(0,.12); o=V(math.cos(az),math.sin(az),0); c=V(-o[1],o[0],0)
            el=math.radians(-28+112*f**.85+rng.normal(0,5)) if not dead else math.radians(-58+rng.normal(0,8)); l=(3.5-.7*max(0,f-.75)*4)*rng.uniform(.88,1.06)*(1 if not dead else .8); m=9 if near else 4; p=top+V(0,0,-.25+.35*f)+o*.12; Q=[p]
            sag=math.radians(rng.uniform(55,85))*(1-.35*f) if not dead else math.radians(28)
            for j in range(m): e=max(-1.5,el-sag*((j+.5)/m)**1.5); Q.append(Q[-1]+(o*math.cos(e)+V(0,0,math.sin(e)))*l/m)
            u0,v0,cw,ch,_=LEAF['frd' if dead else 'fro']; roll=rng.normal(0,.35); br=rng.uniform(.8,1.); 
            for lay in ((0,1) if near and not dead else (0,)): # 2 leaflet planes (V) => plumose
                vs=[];N=[];uv=[];K=[]; vee=(.55 if lay==0 else -.10); wd=.92*(1 if not dead else .7)*(1 if lay==0 else .9)
                for j,q in enumerate(Q):
                    t=j/m; dd=nz(Q[min(j+1,m)]-Q[max(j-1,0)]); up=nz(np.cross(dd,c)); up=up if up@V(0,0,1)>0 or up@(-o)>0 else -up
                    rl=roll*t; cc=c*math.cos(rl)+up*math.sin(rl); uu=np.cross(dd,cc); uu=uu if uu@up>0 else -uu
                    for x in(-1,0,1):
                        a_=math.atan(vee); vs.append(q+cc*x*wd/2*math.cos(a_)+uu*abs(x)*wd/2*math.sin(a_)); N.append(nz(uu*.8+V(0,0,.45)+o*.25-cc*x*.25)); uv.append((u0+cw*t,v0+ch*(.5+.5*x))); ao=(.42+.58*smooth(0,.6,t))*(.72+.28*smooth(-.1,.5,f)); K.append(np.array([1+.06*(1-f),1,.95])*ao*br)
                F=[]
                for j in range(m):
                    for x in(0,1): q=j*3+x; F+=[(q,q+3,q+4),(q,q+4,q+1)]
                a=np.array(vs); tr=np.cross(a[F[0][1]]-a[F[0][0]],a[F[0][2]]-a[F[0][0]])
                if tr@np.array(N[0])<0: F=[(x,z_,y) for x,y,z_ in F]
                L.add(vs,N,uv,np.clip(K,0,1),F)
        MAN[n+('_near' if near else '_mid')]=write(n+('_near' if near else '_mid'),[T,L] if near else [T])
if __name__=='__main__':
    for n in sys.argv[1:] or [*SP,'vegP','vegT']: conifer() if n=='vegP' else palm() if n=='vegT' else broad(n)
    f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'man_trees.json'); o=json.load(open(f)) if os.path.exists(f) else {}; o.update(MAN); json.dump(o,open(f,'w'),indent=1)
