import numpy as np, math, json, os
from glb import Prim,write
import trees as T
from trees import V,nz,smooth,LEAF
G=lambda x,y,w,h:((x+1.5)/1024,(y+1.5)/1024,(w-3)/1024,(h-3)/1024)
C=dict(grA=G(0,0,512,256),grB=G(512,0,512,256),grD=G(512,256,512,256),clo=G(0,256,256,256),dan=G(320,256,192,192),mdA=G(0,512,256,512),mdB=G(256,512,256,512),flA=G(512,512,256,256),flB=G(768,512,256,256),flW=G(512,768,256,256),flC=G(768,768,256,256))
MAN={}; A='vegGround'
def card(pr,p,az,w,h,cell,rng,lean=.2,seg=1,ntilt=.35,aob=.62,flip=None,col=(1,1,1)):
    u,v,cw,ch=C[cell]; s=V(math.cos(az),math.sin(az),0); f=V(-s[1],s[0],0); fl=rng.random()<.5 if flip is None else flip; vs=[];N=[];uv=[];K=[]; bow=rng.uniform(-.12,.12)*w
    for i in range(seg+1):
        t=i/seg
        for x in(-1,1):
            vs.append(p+s*x*w/2*(1+.06*t)+V(0,0,h*t)+f*(lean*h*t**1.5+bow*x*(1-t))); N.append(nz(V(0,0,1)+f*ntilt*(.4+t)+s*x*.18)); uv.append((u+cw*((x if not fl else -x)*.5+.5),v+ch*(1-t))); K.append(np.array(col)*(aob+(1-aob)*t))
    F=[]
    for i in range(seg): q=2*i; F+=[(q,q+1,q+3),(q,q+3,q+2)]
    a=np.array(vs); 
    if np.cross(a[1]-a[0],a[2]-a[0])@N[-1]<0: F=[(x,z,y) for x,y,z in F]
    pr.add(vs,N,uv,np.clip(K,0,1),F)
def flat(pr,p,r,cell,rng,tilt=.15,col=(1,1,1)):
    u,v,cw,ch=C[cell]; a=rng.uniform(0,6.28); n=nz(V(rng.normal(0,tilt),rng.normal(0,tilt),1)); x=nz(np.cross(V(-math.sin(a),math.cos(a),0),n)); y=np.cross(n,x)
    pr.add([p-x*r-y*r,p+x*r-y*r,p+x*r+y*r,p-x*r+y*r],[n]*4,[(u,v+ch),(u+cw,v+ch),(u+cw,v),(u,v)],col,[(0,1,2),(0,2,3)])
def strat(n,rng,m=.5):
    k=math.ceil(math.sqrt(n)); L=[((i+rng.uniform(.1,.9))/k-.5,(j+rng.uniform(.1,.9))/k-.5) for i in range(k) for j in range(k)]; rng.shuffle(L); return [(x*2*m,y*2*m) for x,y in L[:n]]
def grass():
    rng=np.random.default_rng(2); P=Prim(A)
    for i,(x,y) in enumerate(strat(98,rng)):
        g=.5+.5*math.sin(x*6.28+1)*math.sin(y*6.28+.5); h=rng.uniform(.062,.10)+.04*g*rng.random(); c='grA' if i%8<4 else 'grB' if i%8<7 else 'grD'; b=rng.uniform(.68,1.)
        card(P,V(x,y,-.008),rng.uniform(0,6.28),rng.uniform(.24,.34),h,c,rng,rng.uniform(.02,.24),1,aob=.40,col=(b*rng.uniform(.84,1),b,b*.95))
    for i,(x,y) in enumerate(strat(9,rng)): # single free standing blades
        h=rng.uniform(.09,.145); a=rng.uniform(0,6.28); d=V(math.cos(a),math.sin(a),0); s=V(-d[1],d[0],0); w=rng.uniform(.0028,.0045); k=int(rng.choice([0,1,2,3],p=[.35,.3,.22,.13])); u=(256+16*k+2)/1024; u2=(256+16*k+14)/1024; le=rng.uniform(.3,.9)*h; p=V(x,y,0); q=p+V(0,0,h*.62)+d*le*.35; t=p+V(0,0,h*.93)+d*le; n=nz(V(0,0,1)-d*.3)
        P.add([p-s*w,p+s*w,q-s*w*.85,q+s*w*.85,t],[n]*5,[(u,.499),(u2,.499),(u,.38),(u2,.38),((u+u2)/2,.26)],[(.6,)*3,(.6,)*3,(1,)*3,(1,)*3,(1,)*3],[(0,1,3),(0,3,2),(2,3,4)])
    for x,y in strat(8,rng,.42): flat(P,V(x,y,rng.uniform(.028,.045)),rng.uniform(.045,.075),'clo',rng,.2)
    flat(P,V(.27,-.31,.035),.085,'dan',rng,.1); 
    MAN['vegGrass']=write('vegGrass',[P])
def tall():
    rng=np.random.default_rng(6); P=Prim(A)
    for i,(x,y) in enumerate(strat(38,rng)): card(P,V(x,y,-.01),rng.uniform(0,6.28),rng.uniform(.24,.33),rng.uniform(.34,.54),'mdB' if i%5==0 else 'mdA',rng,rng.uniform(.08,.35),2,col=(rng.uniform(.88,1),1,.96))
    for i,(x,y) in enumerate(strat(22,rng)): card(P,V(x,y,-.01),rng.uniform(0,6.28),rng.uniform(.28,.38),rng.uniform(.14,.22),'grD' if i%3==0 else 'grA',rng,rng.uniform(.1,.4),1,aob=.5)
    MAN['vegGrassTall']=write('vegGrassTall',[P])
def flowers():
    rng=np.random.default_rng(12); P=Prim(A)
    for x,y in strat(25,rng,.47): flat(P,V(x,y,rng.uniform(.03,.07)),.17,'flC',rng,.12,(.62,.62,.6))
    for i,(x,y) in enumerate(strat(44,rng,.46)):
        z=math.sin(x*5.2+1.1)+math.sin(y*4.3-x*2); c='flA' if z>.35 else 'flW' if z<-.75 else 'flB'; a=rng.uniform(0,3.14); s=rng.uniform(.25,.34)
        for k in(0,1): card(P,V(x,y,-.03),a+k*1.57+rng.normal(0,.2),s,s*rng.uniform(.9,1.05),c,rng,.15,1,aob=.5)
    for i,(x,y) in enumerate(strat(14,rng,.45)): # tilted clumps seen from above
        z=math.sin(x*5.2+1.1)+math.sin(y*4.3-x*2); c='flA' if z>.35 else 'flW' if z<-.75 else 'flB'; card(P,V(x,y,.10),rng.uniform(0,6.28),.28,.16,c,rng,1.3,1,aob=.75)
    MAN['vegFlowers']=write('vegFlowers',[P])
def shrub():
    S=dict(seed=3,H=1.0,zb=.03,R=.54,peak=.42,p1=.42,p2=.62,lob=.34); 
    for near in(1,0):
        rng=np.random.default_rng(3); env=T.Env(S['zb'],S['H'],S['R'],S['peak'],S['p1'],S['p2'],S['lob'],3); brs=[]
        for i in range(13):
            a=i*2.4; el=math.radians(rng.uniform(38,82)); d=V(math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)); Q=T.grow(env,V(math.cos(a)*.05,math.sin(a)*.05,.05),d,1.6,.09,.10,.02,rng,rng.uniform(.72,1.12)); 
            if len(Q)<4: continue
            q=np.linspace(0,1,len(Q)); m=T.Br(Q,.013*(1-q*.8),1,None); brs.append(m)
            for k in range(8):
                t=.18+.8*k/8; p,dd,_=m.at(t); d2=nz(dd*.7+rng.normal(0,.6,3)+V(0,0,.1)); q2=T.grow(env,p,d2,.45,.07,.12,.02,rng,rng.uniform(.8,1.12))
                if len(q2)>2: brs.append(T.Br(q2,np.linspace(.006,.002,len(q2)),2,m))
        P=Prim('vegLeafBS'); O=dict(hollow=.0,cs=.035,lup=.35)
        T.tubes(P,brs,0,1.,(0,4 if near else 3,3,3),(0,0,.0 if near else 9,9),(1,3 if near else 6,3,3),1.,cm=(.62,.5,.42),strip=(3/1024,60/1024))
        T.crown_cards(P,env,brs,rng,900 if near else 190,.24 if near else .40,LEAF['shr'],O,.06 if near else .13,False,ell=V(0,0,.42),aov=(.38,1.),levels=(1,2),back=.06 if near else .33)
        MAN['vegShrub_near' if near else 'vegShrub_mid']=write('vegShrub_near' if near else 'vegShrub_mid',[P])
def hedge():
    rng=np.random.default_rng(5); P=Prim('vegLeafBS'); hx,hy,H=.5,.30,1.2
    # opaque dark core
    a,b,h=.5,.20,1.08
    def quad(q,n): P.add(q,[n]*4,[(.01,.01),(.05,.01),(.05,.2),(.01,.2)],(.10,.17,.05),[(0,1,2),(0,2,3)])
    quad([V(-a,-b,0),V(a,-b,0),V(a,-b,h),V(-a,-b,h)],V(0,-1,.3)); quad([V(a,b,0),V(-a,b,0),V(-a,b,h),V(a,b,h)],V(0,1,.3)); quad([V(-a,-b,h),V(a,-b,h),V(a,b,h),V(-a,b,h)],V(0,0,1)); quad([V(a,-b,0),V(a,b,0),V(a,b,h),V(a,-b,h)],V(1,0,.3)); quad([V(-a,b,0),V(-a,-b,0),V(-a,-b,h),V(-a,b,h)],V(-1,0,.3))
    def leafcard(p,n,s,ao,flush):
        up=V(0,0,1) if abs(n[2])<.5 else V(math.cos(rng.uniform(0,6.28)),math.sin(rng.uniform(0,6.28)),0); d=nz(up*rng.choice([-.4,1,1])+rng.normal(0,.95,3)+n*(.10 if flush else rng.uniform(.2,.75))); f=nz(n+rng.normal(0,.22 if flush else .5,3)); sd=nz(np.cross(d,f)); f=np.cross(sd,d)
        if f@n<0: sd=-sd; f=-f
        w=s*.94; b=p-d*s*.5; q=[b-sd*w/2,b+sd*w/2,b+sd*w/2+d*s,b-sd*w/2+d*s]
        q=[V(np.clip(x[0],-.56,.56),x[1],max(.0,x[2])) for x in q]
        u0,v0,cw,ch,_=LEAF['shr'][rng.integers(2)]; hue=rng.normal(0,.04); G=[(0,1,2),(0,2,3)]
        if np.cross(q[1]-q[0],q[2]-q[0])@n<0: G=[(0,2,1),(0,3,2)]
        K=[np.clip(np.array([1+hue,1,1-hue])*ao*(.62+.38*smooth(0,.6,x[2])),0,1) for x in q]
        P.add(q,[nz(n*.9+V(0,0,.35)+f*.25+V(0,(x[1]/hy)*.4,0)) for x in q],[(u0,v0+ch),(u0+cw,v0+ch),(u0+cw,v0),(u0,v0)],K,G)
    def face(n,nu,nv,fn,s,ao,flush):
        for i in range(nu):
            for j in range(nv): leafcard(fn((i+rng.uniform(.15,.85))/nu,(j+rng.uniform(.15,.85))/nv),n,s*rng.uniform(.85,1.15),ao*rng.uniform(.82,1.),flush)
    for s in(-1,1):
        n=V(0,s,0); face(n,5,6,lambda u,v:V(u-.5,s*.235,.04+v*1.08),.30,.55,True); face(n,8,9,lambda u,v:V(u-.5,s*(.285+rng.normal(0,.012)),.03+v*1.13),.20,1.,False)
    face(V(0,0,1),5,3,lambda u,v:V(u-.5,(v-.5)*.5,1.12),.28,.62,True); face(V(0,0,1),9,6,lambda u,v:V(u-.5,(v-.5)*.60,1.165+rng.normal(0,.008)),.19,1.,False)
    for s in(-1,1): face(V(s,0,0),4,7,lambda u,v:V(s*.505,(u-.5)*.52,.05+v*1.10),.25,.95,True)
    MAN['vegHedge']=write('vegHedge',[P])
grass();tall();flowers();shrub();hedge()
json.dump(MAN,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'man_plants.json'),'w'),indent=1)
