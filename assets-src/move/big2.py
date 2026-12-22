from big import *
class Tram(Big):
    """bidirectional five-module low-floor tram, built from one quarter"""
    name='Tram';plate='        2417';quarter=True;rmax=4.5;core=(-.6,13.2,1.75);hw=1.20;zf=.20;H=3.30;arches=[]
    def __init__(s):
        s.xf=15.;s.xr=-15.;s.pu=PUV(600,784);s.J=[3.0,9.0]
        s.rake=curve([(0,.55),(.25,.28),(.55,.10),(.85,.0),(1.05,.02),(1.4,.16),(2.0,.52),(2.6,.95),(3.0,1.28),(3.5,1.8)],.05)
        q=lambda x,y,z:np.abs(y)-(x-(s.xf-s.rake(z)))*.5;s.q=q;sd=lambda *a:(lambda x,y,z:G(np.abs(y)>.7,box(x,z,*a)));R=[]
        R.append(R_(lambda x,y,z:z-.34,'trim',0,flat((.02,.02,.02))))
        # bellows between modules
        for j in s.J:R.append(R_(lambda x,y,z,j=j:np.maximum(np.abs(x-j)-.23,.30-z),'trim',.07,s.p_bellow,s.sidech))
        z0,z1=1.02,2.62;blk=flat((.012,.012,.012))
        bays=[(0,2.72),(3.28,8.72),(9.28,12.95)];s.dr=[0.0,6.0,11.1]
        for a,b in bays:R.append(R_(sd(a-9 if a==0 else a,b,z0,z1,.08 if a else .0),'trim',.004,blk,s.sidech))
        def pn(a,b,zz=(z0+.03,z1-.03)):R.append(R_(sd(a+.018,b-.018,*zz,.05),'glass',.006,lambda x,y,z,f,px,v,zz=zz:windows(x,y,z,f,px,v,zz[0],zz[1],0),s.sidech))
        for a,b in((.72,2.70),(3.30,5.28),(6.72,8.70),(9.30,10.38),(11.82,12.93)):pn(a,b)
        for xc in s.dr:
            h=.66;R.append(R_(sd(xc-h-.03,xc+h+.03,.36,2.70,.05),'trim',.018,blk,s.sidech))
            for g in((1,) if xc==0 else (-1,1)):
                a,b=(xc-h,xc-.012) if g<0 else (xc+.012,xc+h)
                def pt(x,y,z,f,px,v,a=a,b=b):
                    C=windows(x,y,z,f,px,v,.42,2.62,0,False);C=layer(C,np.hypot(x-(a+b)/2,z-1.35)-.055,(.10,.24,.10),px);C=layer(C,np.maximum(np.abs(z-1.62)-.05,np.abs(x-(a+b)/2)-.16),(.5,.5,.5),px);return layer(C,np.maximum(np.abs(z-.50)-.09,np.abs(x-(a+b)/2)-.2),(.035,.035,.035),px)
                R.append(R_(sd(a+.035,b-.035,.44,2.62,.07),'glass',.022,pt,s.sidech))
        # cab side window + windscreen
        R.append(R_(lambda x,y,z:G(np.abs(y)>.7,sdpoly(x,z,[(13.05,1.06),(14.40,1.06),(14.22,1.34),(13.60,2.22),(13.30,2.56),(13.05,2.60)],.07)),'glass',.006,lambda x,y,z,f,px,v:windows(x,y,z,f,px,v,1.06,2.6,0,False),s.sidech))
        s.f_ws=lambda x,y,z:G(x>12.4,box(q(x,y,z),z,-3,1.13,1.10,3.02,.14));R.append(R_(s.f_ws,'glass',.006,s.p_ws,'fr'))
        s.f_lf=lambda x,y,z:G(x>13.2,sdpoly(q(x,y,z),z,[(.62,.70),(.70,.84),(1.10,.95),(1.36,.99),(1.33,.90),(1.12,.76),(.90,.69)],.02));R.append(R_(s.f_lf,'lampF',.006,s.p_lf,'fr'))
        s.farglass=[r.f for r in R if r.dep in(.004,)]+[s.f_ws]+[r.f for r in R if r.dep==.018];s.R=R;s.cnames=['floor','body','s1','s2','fr'];s.chartcuts=[lambda x,y,z:x-7.45];zt=3.34
        s.sheet=Sheet(dict(s1=dict(ax=(0,2),w=(-.02,7.47,.18,zt),r=(0,0,1024,330)),s2=dict(ax=(0,2),w=(7.43,15.02,.18,zt),r=(0,330,1024,330)),fr=dict(ax=(1,2),w=(0,1.22,.18,zt),r=(0,664,300,360))))
    def sidech(s,c):return np.where(c[:,0]<7.45,2,3)
    def F(s,x,y,z):
        ay=np.abs(y);r=ay/s.hw;pl=.20*np.clip((np.abs(x)-12.6)/2.4,0,1)**2
        side=ay-(s.hw-pl-.05*np.clip((z-1.1)/2,0,1)**1.7-.05*np.clip((.8-z)/.6,0,1)**2);fr=(np.abs(x)-(s.xf-s.rake(z)-.34*r**2.6))/np.sqrt(1+(.34*2.6/s.hw*r**1.6)**2+s.rake.d(z)**2)
        top=z-(s.H-.05*r**2);B=smax(side,top,.30);B=smax(B,fr,.30);return smax(B,s.zf-z,.08)
    def pick(s,c,fn):
        sd=np.abs(fn[:,1])*1.25;f=np.maximum(fn[:,0],0)*1.25;t=np.maximum(fn[:,2],0);fl=np.maximum(-fn[:,2],0);k=np.stack([fl,t,sd,f],1).argmax(1);k=np.where((k==1)&(c[:,2]<3.12),3,k);return np.where(k==2,s.sidech(c),np.array([0,1,9,4])[k])
    def p_bellow(s,x,y,z,f,px,v):
        w=(x/.058)%1;return (.012+.045*np.abs(w-.5)*2)[:,None]*np.ones(3)
    def p_ws(s,x,y,z,f,px,v):
        ay=np.abs(y);C=np.array([.045,.055,.06])*(.6+.8*np.clip((z-1.1)/1.7,0,1)[:,None]);C=layer(C,z-(1.36-.05*ay),(.013,.013,.013),px,.02);C=layer(C,box(ay,z,-1,.26,0,1.92,.12),(.016,.018,.028),px,.02);C=layer(C,box(ay,z,-1,.14,1.95,2.18,.05),(.015,.015,.016),px,.02)
        C=layer(C,box(ay,z,-1,2,2.60,3.3,.001),(.008,.008,.008),px);e=np.clip(1+(f+.05)/.05,0,1)[:,None];return C*(1-.9*e)+.006*e
    def p_lf(s,x,y,z,f,px,v):
        q=s.q(x,y,z);C=np.tile([[.045,.047,.05]],(len(x),1)).astype(float)
        for qc,zc in((.80,.775),(.96,.81)):
            r=np.hypot(q-qc,z-zc);C=layer(C,r-.052,(.45,.46,.48),px);C=layer(C,r-.043,(.30,.33,.36),px);C=layer(C,r-.024,(.95,.97,1.),px)
        C=layer(C,np.maximum(np.abs(f+.013)-.007,.84-z+(q-.7)*.12),(.95,.97,1.),px);return C
    def color(s,P,px,v):
        x,y,z=P.T;C=np.full((len(x),3),.86);C*=(1-.25*np.exp(-np.clip(z-.34,0,9)/.12))[:,None];d=np.clip((.85-z)/.5,0,1)*.28;C*=1-d[:,None]*np.array([.7,.85,1.])
        rng=np.random.default_rng(1);C*=1-.02*rng.random((len(x),1))
        if v[0]=='s':
            C=s.line(C,np.where(x<13.6,z-.90,1),px)
            for xx in(1.7,2.55,3.5,4.3,5.1,6.9,7.7,8.5,9.5,10.2,12.0,12.9):C=s.line(C,np.where(z<.90,x-xx,1),px)
            C=s.line(C,z-2.74,px,.002,.35)
            for xx in(2.1,4.7,7.3,9.85,12.45):C=layer(C,box(x,z,xx-.05,xx+.05,.80,.84,.008),(.55,.22,.03),px)
        if v=='fr':
            ay=np.abs(y);C=s.line(C,np.where(ay<1.1,z-1.03,1),px);C=s.line(C,np.where(ay<1.1,z-.62,1),px);C=layer(C,box(ay,z,-1,.20,.36,.55,.03),(.02,.02,.02),px)
        return C
    def make(s):
        s.bake();im=Image.new('L',(420,56),0);d=ImageDraw.Draw(im);f=font(44);t='7  Marktplatz';w=d.textlength(t,font=f);d.text(((420-w)/2,1),t,font=f,fill=255);a=np.asarray(im)/255.;yy,xx=np.mgrid[0:56,0:420];a=a*(.55+.45*((xx%3!=0)&(yy%3!=0)));s.sheet.im[724:780,602:1022]=.006+a[...,None]*np.array([.95,.42,.03])
        # rear lamp tile (red version of the front lamp) at 310..590 , 940..1000
        yy,xx=np.mgrid[0:60,0:280];c=np.zeros((60,280,3));c[:]=(.26,.007,.009);c*=(.75+.35*(((xx//6)+(yy//6))%2))[...,None];c[22:36,20:260]=(.75,.035,.03);s.sheet.im[940:1000,310:590]=c
        pu=s.pu;sw=pu.sw;Q=s.half(1,0,(260,120,44),4300);q4=Mesh();q4.merge(Q.mirror())
        H=Mesh()  # quarter hardware: bogies, roof boxes, mirror camera
        for xc in(1.05,):pass
        W=wheel(pu,.31,.12,style='rear',seg=20,Ri=.27)
        def bogie(M,xc):
            for dx in(-.9,.9):
                for p in(W[0],W[2],W[3]):M.add('trim',*moved(p,t=(xc+dx,.76,.31)))
            M.add('trim',*boxm((xc,.80,.34),(2.3,.10,.16),(*sw('gunmetal'),*sw('gunmetal'))));M.add('trim',*boxm((xc,.80,.20),(.7,.12,.12),(*sw('grey'),*sw('grey'))))
        bogie(H,12.0);b0=Mesh();bogie(b0,0.);
        rb=lambda M,xc,l,w,h,m='paint',c='body':M.add(m,*ellipsoid((xc,0,s.H-.03),(l/2,w/2,h),lambda q:sw(c),20,8,7.))
        R=Mesh();rb(R,6.,2.1*2,1.75,.30);rb(R,11.0,2.6,1.6,.26);b=Mesh();rb(b,0,4.4,1.7,.24)
        F=Mesh()
        for xc in(5.2,6.8,10.5):
            P,N,U,T=paint(rl([(.30,.0),(.29,.014),(.001,.012)],18,lambda *a:(0,0)),sw('black'));zt=s.H-.03+(.30 if xc<9 else .26)-.004;F.add('trim',*fixw(np.stack([P[:,0]+xc,P[:,2],P[:,1]+zt],1),np.stack([N[:,0],N[:,2],np.abs(N[:,1])],1),U,T))
        # display + wiper + number, on the front
        w=.62;P=[];U=[];r=(602.5/S,724.5/S,1021.5/S,779.5/S);z0,z1=2.70,2.88
        for i,yy in enumerate(np.linspace(-w,w,9)):
            for z in(z0,z1):P.append((float(s.ex([abs(yy)],z)[0])+.006,yy,z));U.append((r[0]+(r[2]-r[0])*i/8,r[3] if z==z0 else r[1]))
        T=[];[T.extend([[2*i,2*i+2,2*i+3],[2*i,2*i+3,2*i+1]]) for i in range(8)];F.add('trim',*fixw(np.array(P),np.tile([[.8,0,.6]],(18,1)),np.array(U),np.array(T)))
        pts=[(float(s.ex([abs(a)],b)[0])+.03,a,b) for a,b in((.0,1.12),(.02,1.45),(.05,1.75),(.08,2.05))];F.add('trim',*tube(pts,.012,sw('black'),5));F.add('trim',*tube([(float(s.ex([0.12],b)[0])+.035,.12,b) for b in(1.25,1.65,2.05,2.35)],.010,sw('black'),4))
        # side camera arm / mirror
        H.add('trim',*tube([(13.75,1.02,2.42),(13.85,1.17,2.46),(13.87,1.30,2.46)],.022,sw('black'),6));H.add('trim',*ellipsoid((13.87,1.34,2.36),(.05,.075,.14),lambda q:sw('black'),12,8,3.4))
        def rear(M):  # rotate 180 deg about z ; front lamps become tail lamps
            o=Mesh()
            for k,l in M.d.items():
                for P,N,U,T in l:
                    if k=='lampF':
                        z=P[:,2];ay=np.abs(P[:,1]);U=np.stack([(312+276*np.clip((ay-.55)/.62,0,1))/S,(942+56*np.clip((1.0-z)/.32,0,1))/S],1);k2='lampR'
                    else:k2=k
                    o.add(k2,P*[-1,-1,1],N*[-1,-1,1],U,T)
            return o
        half=q4;half.merge(H.mirror()).merge(R).merge(F);M=Mesh();M.merge(half).merge(rear(half)).merge(b0.mirror()).merge(b)
        # pantograph on module 2
        zt=s.H+.27;X=2.05
        gr=(*sw('grey'),*sw('grey'));pn=Mesh();pn.add('trim',*boxm((X-.0,0,s.H+.22),(1.2,1.1,.06),gr))
        for g in(-1,1):pn.add('trim',*tube([(X+.45,g*.42,zt),(X-.55,g*.30,zt+.55)],.03,sw('gunmetal'),6));pn.add('trim',*tube([(X-.55,g*.30,zt+.55),(X+.25,g*.22,zt+1.12)],.02,sw('gunmetal'),6))
        for dx in(-.14,.14):pn.add('trim',*tube([(X+.25+dx,-.85,zt+1.0),(X+.25+dx,-.62,zt+1.13),(X+.25+dx,0,zt+1.15),(X+.25+dx,.62,zt+1.13),(X+.25+dx,.85,zt+1.0)],.018,sw('black'),6))
        pn.add('trim',*tube([(X-.55,-.32,zt+.55),(X-.55,.32,zt+.55)],.025,sw('gunmetal'),6));M.merge(pn)
        f=s.farhalf(1,230,125).mirror();fr=Mesh()
        for xc,l,h in((6.,4.2,.28),(11.,2.6,.24)):fr.add('paint',*boxm((xc,0,s.H+h/2-.03),(l,1.7,h),(*sw('body'),*sw('body'))))
        f.merge(fr);Fm=Mesh();Fm.merge(f).merge(rear(f));Fm.add('paint',*boxm((0,0,s.H+.09),(4.4,1.7,.24),(*sw('body'),*sw('body'))));return s.save(M,Fm)
class Truck(Big):
    """7.5 t delivery box truck; cab from the implicit modeller, box body and chassis built from parts"""
    name='Truck';plate='DO LK 5530';quarter=False;rmax=3.;core=(-.35,.35,1.45);hw=1.09;zf=.52;H=2.62;cutq=.36
    X=2.72   # cab centre in vehicle frame
    def __init__(s):
        s.xf=.98;s.xr=-.92;s.Rw=.40;s.arches=[(.02,.40,.50)];s.pu=PUV(600,784)
        s.rake=curve([(0,.12),(.5,.07),(.75,.01),(1.0,.0),(1.35,.03),(1.6,.10),(2.1,.34),(2.45,.56),(2.8,.85)],.03);q=lambda x,y,z:np.abs(y)-(x-(s.xf-s.rake(z)))*.6;s.q=q;R=[]
        R.append(R_(lambda x,y,z:z-(s.zf+.07),'trim',0,flat((.022,.022,.022))))
        sg=[(.80,1.34),(.70,1.48),(.52,1.86),(.36,2.26),(-.42,2.28),(-.46,2.22),(-.46,1.30)];s.sg=sg
        R.append(R_(lambda x,y,z:G(np.abs(y)>.6,sdpoly(x,z,sg,.06)),'glass',.007,s.p_side_,'s1'))
        s.f_ws=lambda x,y,z:G(x>.1,box(q(x,y,z),z,-3,1.03,1.40,2.30,.10));R.append(R_(s.f_ws,'glass',.006,s.p_ws,'fr'))
        s.f_gr=lambda x,y,z:G(x>.4,box(np.abs(y),z,-3,.66,.92,1.24,.04));R.append(R_(s.f_gr,'trim',.02,s.p_gr,'fr'))
        s.f_bp=lambda x,y,z:G(x>.40,z-.86);R.append(R_(s.f_bp,'trim',0,s.p_bp))
        s.f_lf=lambda x,y,z:G(x>.2,sdpoly(q(x,y,z),z,[(.70,.90),(.72,1.12),(1.06,1.18),(1.20,1.14),(1.17,.94),(1.10,.90)],.025));R.append(R_(s.f_lf,'lampF',.006,s.p_lf,'fr'))
        s.farglass=[s.f_ws,R[1].f];s.R=R;s.cnames=['floor','body','s1','fr','re'];s.chartcuts=[];zt=2.66
        s.sheet=Sheet(dict(s1=dict(ax=(0,2),w=(-.95,1.0,.50,zt),r=(0,0,460,512)),fr=dict(ax=(1,2),w=(0,1.11,.50,zt),r=(464,0,280,512)),re=dict(ax=(1,2),w=(0,1.11,.50,zt),r=(748,0,272,512))))
    def F(s,x,y,z):
        ay=np.abs(y);r=ay/s.hw;side=ay-(s.hw-.10*np.clip((z-1.35)/1.2,0,1)**1.4-.03*np.clip((.9-z)/.4,0,1)**2-.05*np.clip((x-.3)/.7,0,1)**2+.02*np.exp(-((s.archf(x,z)-.03)/.035)**2));fr=(x-(s.xf-s.rake(z)-.15*r**2.8))/np.sqrt(1+(.15*2.8/s.hw*r**1.8)**2+s.rake.d(z)**2)
        top=z-(s.H-.06*r**2-.10*np.clip((x-.0)/.5,0,1)**2);B=smax(side,top,.22);B=smax(B,fr,.18);B=smax(B,s.xr-x,.08);return smax(B,s.zf-z,.05)
    def pick(s,c,fn):return np.stack([np.maximum(-fn[:,2],0),np.maximum(fn[:,2],0),np.abs(fn[:,1])*1.2,np.maximum(fn[:,0],0)*1.15,np.maximum(-fn[:,0],0)],1).argmax(1)
    def p_side_(s,x,y,z,f,px,v):
        C=np.array([.075,.09,.095])*(.5+.7*np.clip((z-1.3)/1.,0,1)[:,None]);C=layer(C,sdpoly(x,z,[(-.10,1.0),(-.22,1.86),(-.40,1.86),(-.36,1.0)],.06),(.018,.018,.018),px,.012);C=layer(C,box(x,z,-.40,-.26,1.88,2.08,.03),(.016,.016,.016),px,.012);C=layer(C,x+.42-.0-(x>9),(.02,.02,.02),px)
        C=layer(C,np.abs(x-.42)-.012,(.012,.012,.012),px);e=np.clip(1+f/.025,0,1)[:,None];return C*(1-.85*e)
    def p_ws(s,x,y,z,f,px,v):
        ay=np.abs(y);C=np.array([.05,.06,.064])*(.6+.7*np.clip((z-1.4)/.9,0,1)[:,None]);C=layer(C,z-(1.56-.05*ay),(.014,.014,.014),px,.02);C=layer(C,box(ay,z,.24,.74,0,1.95,.12),(.018,.018,.018),px,.02);C=layer(C,box(ay,z,.38,.60,1.95,2.14,.05),(.016,.016,.016),px,.02)
        C=layer(C,np.abs(np.hypot(ay-.49,(z-1.56)*1.5)-.21)-.012,(.01,.01,.01),px,.01);C=layer(C,2.18-z,(.012,.012,.012),px,.02);e=np.clip(1+(f+.03)/.03,0,1)[:,None];return C*(1-.9*e)+.006*e
    def p_gr(s,x,y,z,f,px,v):w=(z/.078)%1;C=np.full((len(x),3),.008);C+=(.09*np.clip(1-np.abs(w-.5)/.26,0,1)**.6)[:,None];return C
    def p_bp(s,x,y,z,f,px,v):
        ay=np.abs(y);C=np.full((len(x),3),.034);C=layer(C,box(ay,z,-1,.50,.60,.70,.02),(.008,.008,.008),px);r=np.hypot(ay-.82,z-.70);C=layer(C,r-.055,(.2,.2,.21),px);C=layer(C,r-.045,(.45,.46,.48),px);return s.line(C,np.where(ay>.6,ay-.64,1),px)
    def p_lf(s,x,y,z,f,px,v):
        q=s.q(x,y,z);C=np.tile([[.045,.047,.05]],(len(x),1)).astype(float)
        for qc,R in((.80,.068),(.955,.062)):
            r=np.hypot(q-qc,z-1.02);C=layer(C,r-R,(.45,.46,.48),px);C=layer(C,r-R*.82,(.30,.33,.36),px);C=layer(C,r-R*.42,(.95,.97,1.),px)
        C=layer(C,box(q,z,1.05,1.15,.96,1.10,.02),(.55,.24,.03),px);C=layer(C,np.maximum(np.abs(f+.014)-.006,1.06-z),(.95,.97,1.),px);return C
    def color(s,P,px,v):
        x,y,z=P.T;C=np.full((len(x),3),.86);C*=(1-.28*np.exp(-np.clip(z-s.zf,0,9)/.1))[:,None];C*=(1-.35*np.exp(-np.clip(s.archf(x,z),0,9)/.03)*(np.abs(y)>.6))[:,None];C*=1-(np.clip((1.05-z)/.5,0,1)*.25)[:,None]*np.array([.7,.85,1.])
        if v=='s1':
            C=layer(C,s.archf(x,z),(.012,.012,.012),px);C=s.line(C,sdpoly(x,z,[(.86,1.26),(.74,1.50),(.40,2.36),(-.56,2.38),(-.56,.72),(-.52,.68),(-.50,.90),(-.40,1.02),(.50,1.02),(.62,.98),(.82,.98)],.04),px);C=layer(C,box(x,z,-.46,-.28,1.13,1.19,.02),(.03,.03,.03),px);C=layer(C,box(x,z,-.80,-.68,1.02,1.10,.01),(.55,.22,.03),px)
        if v=='fr':C=s.line(C,np.where(np.abs(y)<1.0,z-1.33,1),px);C=s.line(C,np.where((np.abs(y)<.9)&(z<1.33),np.abs(y)-.70,1),px)
        return C
    def make(s):
        s.bake();pu=s.pu;sw=pu.sw;I=s.sheet.im
        # box side tile 0..1024 x 516..780 : 5.1 m x 2.35 m white composite panels, aluminium rails, rivets, dirt ; rear doors 0..590 x 784..1024
        def panel(w,h,W,H_,rear=False):
            yy,xx=np.mgrid[0:h,0:w];X=xx/w*W;Z=(1-yy/h)*H_;C=np.full((h,w,3),.80);px=max(W/w,H_/h)
            def ly(sd,c,soft=.003):
                nonlocal C;a=np.clip(.5-sd/max(px,soft),0,1)[...,None];C=C*(1-a)+np.array(c)*a
            if not rear:
                for k in range(1,5):ly(np.abs(X-W*k/5)-.003,(.35,.35,.35))
            else:
                ly(np.abs(X-W/2)-.008,(.04,.04,.04))
                for g in(-1,1):
                    for o in(.18,.42):
                        xc=W/2+g*o;ly(np.abs(X-xc)-.014,(.50,.51,.53));[ly(np.maximum(np.abs(X-xc)-.045,np.abs(Z-zz)-.03),(.25,.25,.26)) for zz in(.35,.95,1.9)];ly(np.maximum(np.abs(X-xc-g*.09)-.10,np.abs(Z-.95)-.014),(.42,.43,.45))
                    for zz in(.25,.8,1.4,2.05):ly(np.maximum(np.abs(X-W/2-g*(W/2-.08))-.07,np.abs(Z-zz)-.022),(.35,.35,.36))
            e=np.minimum(np.minimum(X,W-X),np.minimum(Z,H_-Z));ly(e-.055,(.46,.47,.49));ly(np.abs(e-.055)-.003,(.12,.12,.12));riv=np.hypot((X+.05)%.10-.05,e-.028);ly(np.where(e<.05,np.abs((np.where(np.minimum(X,W-X)<np.minimum(Z,H_-Z),Z,X))%.12-.06),1)-.0-.0+np.abs(e-.028)-.010,(.30,.30,.31))
            rng=np.random.default_rng(5);st=gaussian_filter1d(gaussian_filter1d(rng.random((h,w)),1.2,axis=1),h*.18,axis=0);st=(st-st.min())/(st.max()-st.min());C*=(1-.16*st*np.clip(1.2-Z/H_,0,1)-.25*np.clip(.35-Z,0,1))[...,None];return C
        I[516:780]=panel(1024,264,5.12,2.34);I[784:1024,0:590]=panel(590,240,2.42,2.34,True)
        cab=s.half(1,0,(130,130,44),2700).mirror().merge(s.liner().mirror());M=Mesh()
        H=Mesh();x,z=.62,1.72;y=float(s.sx([x],z)[0])
        H.add('trim',*tube([(x,y-.03,2.16),(x+.12,y+.14,2.16),(x+.12,y+.20,2.05)],.016,sw('black'),6));H.add('trim',*tube([(x,y-.03,1.50),(x+.12,y+.14,1.50),(x+.12,y+.20,1.60)],.016,sw('black'),6));H.add('trim',*ellipsoid((x+.12,y+.20,1.83),(.055,.105,.27),lambda q:sw('black'),14,9,3.6))
        g=np.array([(x+.064,y+.20+a*.085,1.83+b*.235) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]);H.add('trim',*fixw(g,np.tile([[-1.,0,0]],(4,1)),np.tile([sw('mirror')],(4,1)),np.array([[0,1,2],[0,2,3]])))
        xs=np.linspace(-.46,-.28,5);yy=s.sx(xs,1.16);H.add('trim',*tube(np.stack([xs,yy+np.array([0,.025,.03,.025,0]),np.full(5,1.16)],1),.012,sw('black'),7));H.add('trim',*boxm((-.62,1.03,.60),(.34,.08,.05),(*sw('gunmetal'),*sw('gunmetal'))))
        cab.merge(H.mirror())
        for y0,y1 in((.80,.10),(-.02,-.72)):
            zs=[1.37,1.42,1.47,1.52];ys=np.linspace(y0,y1,4);pts=[(float(s.ex([abs(a)],b)[0])+.025,a,b) for a,b in zip(ys,zs)];cab.add('trim',*tube(pts,.009,sw('black'),5));cab.add('trim',*tube([pts[0],(pts[0][0]+.0,(y0+y1)/2,1.40),pts[2]],.008,sw('black'),4))
        s.plates(cab,.72,None)
        def shift(m,dx):
            o=Mesh()
            for k,l in m.d.items():
                for P,N,U,T in l:o.add(k,P+[dx,0,0],N,U,T)
            return o
        M.merge(shift(cab,s.X))
        def cargo(M,far=False):
            x0,x1,yw,zb,zt=-3.42,1.70,1.21,1.02,3.36;f=lambda a,b,c,d:(a/S,b/S,c/S,d/S);sr=f(1,517,1023,779);rr=f(1,785,589,1023)
            quad=lambda p,n,uv:M.add('trim',*fixw(np.array(p,float),np.tile([n],(4,1)).astype(float),np.array([(uv[0],uv[3]),(uv[2],uv[3]),(uv[2],uv[1]),(uv[0],uv[1])]),np.array([[0,1,2],[0,2,3]])))
            quad([(x0,-yw,zb),(x1,-yw,zb),(x1,-yw,zt),(x0,-yw,zt)],(0,-1,0),sr);quad([(x1,yw,zb),(x0,yw,zb),(x0,yw,zt),(x1,yw,zt)],(0,1,0),sr);quad([(x0,yw,zb),(x0,-yw,zb),(x0,-yw,zt),(x0,yw,zt)],(-1,0,0),rr);quad([(x1,-yw,zb),(x1,yw,zb),(x1,yw,zt),(x1,-yw,zt)],(1,0,0),f(420,540,600,740));w=(*sw('body'),)*2;quad([(x0,-yw,zt),(x1,-yw,zt),(x1,yw,zt),(x0,yw,zt)],(0,0,1),w);b=(*sw('floor'),)*2;quad([(x0,-yw,zb),(x1,-yw,zb),(x1,yw,zb),(x0,yw,zb)],(0,0,-1),b)
            if far:M.add('trim',*boxm((-.9,0,.78),(4.9,2.2,.44),b));return
            k=(*sw('rim'),)*2;gm=(*sw('gunmetal'),)*2;bl=(*sw('black'),)*2;fl=b
            for g in(-1,1):
                for zz in(zb,zt):M.add('trim',*boxm(((x0+x1)/2,g*yw,zz),(x1-x0+.03,.05,.07),k))
                for xx in(x0,x1):M.add('trim',*boxm((xx,g*yw,(zb+zt)/2),(.06,.05,zt-zb),k));
                M.add('trim',*boxm((-.6,g*.42,.86),(5.6,.09,.24),gm))
                # side underrun guard, tool box / tank, mudguards
                for zz in(.55,.80):M.add('trim',*boxm((-.30,g*1.12,zz),(1.9,.035,.10),k))
                for xx in(-1.1,-.3,.5):M.add('trim',*boxm((xx,g*1.08,.76),(.05,.05,.52),gm))
                a=np.linspace(.15,np.pi-.15,14);P=np.concatenate([np.stack([-2.02+.50*np.cos(a),np.full(14,g*yy),.40+.50*np.sin(a)],1) for yy in(1.17,.62)]);i=np.arange(13);T=np.concatenate([np.stack([i,i+1,i+15],1),np.stack([i,i+15,i+14],1)]);N=np.concatenate([np.stack([np.cos(a),0*a,np.sin(a)],1)]*2);U=np.tile([sw('black')],(28,1));M.add('trim',*fixw(P,N,U,T));M.add('trim',*fixw(P-N*.012,-N,U,T));M.add('trim',*boxm((-2.53,g*.90,.42),(.02,.55,.34),bl))
                # tail lamps
                M.add('lampR',*boxm((x0+.03,g*.92,.80),(.05,.40,.13),(*sw('red'),)*2));M.add('trim',*boxm((x0+.045,g*.92,.80),(.05,.44,.17),bl));M.add('lampR',*boxm((x0-.002,g*.80,.80),(.02,.10,.10),(*sw('white'),)*2));M.add('lampR',*boxm((x0-.002,g*1.06,.80),(.02,.10,.10),(*sw('amber'),)*2));M.add('lampR',*boxm((x0-.02,g*1.12,zt-.06),(.03,.08,.04),(*sw('red'),)*2))
                for xx in(1.2,-.2,-1.35,-3.1):M.add('trim',*boxm((xx,g*(yw+.012),zb-.0),(.10,.015,.035),(*sw('amber'),)*2))
            M.add('trim',*boxm((x0+.05,0,.52),(.09,2.2,.12),k));M.add('trim',*boxm((x0+.35,0,.72),(.6,.9,.12),gm));M.add('trim',*boxm((x0-.01,0,.96),(.07,2.3,.06),bl))
            M.add('trim',*tube([(-.95,.86,.70),(.25,.86,.70)],.24,sw('grey'),18));M.add('trim',*boxm((.0,-.84,.72),(.9,.42,.42),bl));M.add('trim',*boxm((x1+.06,0,2.95),(.16,1.3,.52),(*sw('body'),)*2))
            for xx in(-.85,.12):M.add('trim',*tube([(xx-.02,.86,.70),(xx+.02,.86,.70)],.248,sw('black'),18,False))
            M.add('trim',*tube([(-2.02,-.95,.40),(-2.02,.95,.40)],.09,sw('gunmetal'),8));M.add('trim',*tube([(s.X+.02,-.8,.40),(s.X+.02,.8,.40)],.07,sw('gunmetal'),8))
        cargo(M);s.plates(M,None,.60) if False else None
        # rear plate
        w,h,xx,zc=.26,.056,-3.43,.60;P=np.array([(xx,w,zc+h),(xx,-w,zc+h),(xx,-w,zc-h),(xx,w,zc-h)]);r=pu.rect(210,98,208,44);M.add('trim',*fixw(P,np.tile([[-1.,0,0]],(4,1)),np.array([(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])]),np.array([[0,1,2],[0,2,3]])));M.add('trim',*boxm((xx+.012,0,zc),(.02,.56,.14),(*sw('black'),)*2))
        H=Mesh();Wf=wheel(pu,s.Rw,.22,style='front',seg=36,Ri=.235);Wr=wheel(pu,s.Rw,.22,style='rear',seg=36,Ri=.235)
        for p in Wf:H.add('trim',*moved(p,t=(s.X+.02,.93,s.Rw)))
        for p in Wr:H.add('trim',*moved(p,t=(-2.02,1.03,s.Rw)))
        H.add('trim',*moved(paint(lathe([(s.Rw-.02,-.10),(s.Rw,-.07),(s.Rw,.07),(s.Rw-.02,.10)][::-1],24,lambda *a:(0,0)),sw('rubber')),t=(-2.02,.77,s.Rw)));M.merge(H.mirror())
        f=shift(s.farhalf(1,200,150,(70,70,24)).mirror(),s.X);cargo(f,True);H=Mesh()
        for xc,y in((s.X+.02,1.0),(-2.02,1.02)):
            for p in farwheel(pu,s.Rw,.22,14):H.add('trim',*moved(p,t=(xc,y,s.Rw)))
        for g in(-1,1):f.add('lampR',*boxm((-3.42,g*.92,.80),(.05,.42,.15),(*sw('red'),)*2))
        f.merge(H.mirror());i=s.save(M,f);i['wheels']=dict(radius=s.Rw,x=[s.X+.02,-2.02]);return i
if __name__=='__main__':
    for n in sys.argv[1:]:i=globals()[n]().make();json.dump(i,open(f'info_{n.lower()}.json','w'),indent=1)
