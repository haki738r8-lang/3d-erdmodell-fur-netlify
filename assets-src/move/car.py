from cars import *
class Car:
    def __init__(s,name,**k):
        d=dict(L=4.75,W=1.83,H=1.44,wb=2.82,fo=.88,R=.325,tw=.215,zf=.17,hood=.93,cowl=.99,belt=.93,beltr=.98,noseh=.70,plate='M KA 4821',style='sedan',exh=None,fin=None,clad=0,rails=0,spokes=5,
               ws0=None,ws1=None,rr=None,shoulder=.86,lampz=(.60,.725),lampq=(.60,1.44),grz=(.44,.665),tz=(.76,.90),tq=(.42,1.36),gwb=None,gwr=None,kf=.20,kr=.12)
        d.update(k);d.setdefault('gst','mesh');d.setdefault('drl','low');s.__dict__.update(d);s.name=name;s.hw=s.W/2;s.xf=s.L/2;s.xr=-s.L/2;s.xa=s.xf-s.fo;s.xb=s.xa-s.wb;s.zw=s.R
        s.build_profiles()
    def build_profiles(s):
        H=s.H;hw=s.hw;xf,xr=s.xf,s.xr
        z=lambda t:t   # inset of side wall by height
        s.ins=curve([(.0,.10),(s.zf,.062),(.27,.018),(.40,.026),(.55,.022),(s.shoulder-.17,.007),(s.shoulder-.085,.0),(s.shoulder-.055,.002),(s.shoulder-.01,.020),(s.shoulder+.05,.046),(s.shoulder+.14,.088),(1.3,.2),(2.5,.3)],.007)
        s.tp=curve([(xr-.5,.16),(xr,.075),(xr+.45,.022),(xr+1.0,0),(xf-1.25,0),(xf-.6,.028),(xf-.2,.07),(xf+.4,.18)],.04)
        nz=s.noseh
        s.nose=curve([(0,.16),(.20,.075),(.30,.020),(.42,0),(.52,.004),(nz-.08,.028),(nz,.062),(nz+.08,.15),(nz+.2,.42),(nz+.8,1.6)],.015)
        s.P_kn=s.P=None
        c=s.cw   # cowl x (windshield base)
        if s.style=='sedan':
            s.Ht=curve([(xr-.4,.90),(xr,s.deck),(xr+.25,s.deck+.005),(s.bl0,s.deck-.03),(0,s.belt),(c,s.cowl),(c+.35,s.hood+.02),(xf-.55,s.hood-.06),(xf-.2,nz+.09),(xf,nz),(xf+.5,nz-.3)],.03)
            s.tail=curve([(0,.17),(.20,.10),(.32,.03),(.45,0),(.60,.0),(.70,.02),(.80,.055),(s.deck-.03,.05),(s.deck+.05,.03),(2,.03)],.012)
        else:
            s.Ht=curve([(xr-.4,s.beltr),(xr,s.beltr),(0,s.belt),(c,s.cowl)]+(s.__dict__.get('hk') or [(c+.35,s.hood+.02),(xf-.55,s.hood-.06),(xf-.2,nz+.09)])+[(xf,nz),(xf+.5,nz-.3)],.03)
            t0,t1=s.tg   # tailgate lean: x at belt, x at roof
            s.tail=curve([(0,.17),(.20,.10),(.32,.03),(.45,0),(.60,.004),(.70,.03),(.80,.045),(s.beltr-.05,t0),(s.beltr+.05,t0+.02),((s.beltr+H)/2,(t0+t1)/2+.01),(H-.10,t1),(H+.3,t1+.25)],.015)
        s.P=curve(s.roof,.035)
        gb=s.gwb or hw-.085;gr=s.gwr or hw-.27
        zb=s.belt-.05;s.gw=curve([(zb-.5,gb+.06),(zb,gb),(zb+(H-zb)*.5,gb-(gb-gr)*.40),(H-.08,gr),(H+.2,gr-.14)],.02)
        s.tg_=curve([(xr-.5,.22),(xr,.13),(xr+.7,.045),(xr+1.6,0),(c-.9,0),(c-.1,.05),(c+.8,.18)],.05)
    # --- implicit body
    def arch(s,x,z):
        R=s.R+.055
        return np.minimum(np.hypot(x-s.xa,z-s.zw),np.hypot(x-s.xb,z-s.zw))-R
    def F(s,x,y,z):
        ay=np.abs(y);r=ay/s.hw
        a=s.arch(x,z);fl=.016*np.exp(-((a-.018)/.040)**2)
        crease=.0
        side=ay-(s.hw-s.ins(z)-s.tp(x)+fl)
        d=s.Ht.d(x);top=(z-(s.Ht(x)-.055*r**2.2))/np.sqrt(1+d*d)
        fr=(x-(s.xf-s.nose(z)-s.kf*r**2.6))/np.sqrt(1+(s.kf*2.6/s.hw*r**1.6)**2)
        re=((s.xr+s.tail(z)+s.kr*r**2.8)-x)/np.sqrt(1+(s.kr*2.8/s.hw*r**1.8)**2)
        B=smax(side,top,.055);B=smax(B,fr,.13);B=smax(B,re,.11) if s.style=='sedan' else B;B=smax(B,s.zf-z,.05)
        px=x+.13*ay**2*(x>0)-(0 if s.style!='sedan' else .14)*ay**2*(x<=0)
        d=s.P.d(px);gt=(z-(s.P(px)-.035*r**2))/np.sqrt(1+d*d)
        gs=(ay-s.gw(z)+s.tg_(x))*.96
        G=smax(gt,gs,s.__dict__.get('rk',.10))
        G=G+np.clip(s.belt-z,0,9);U=smin(B,G,.025);return U if s.style=='sedan' else smax(U,re,.10)
    def sx(s,x,z,side=1):  # y of skin at (x,z)
        x=np.atleast_1d(np.asarray(x,float));z=np.broadcast_to(np.asarray(z,float),x.shape)
        O=np.stack([x,np.zeros_like(x)+1.4,z],1);t,h=solve(s.F,O,np.tile([0,-1.,0],(len(x),1)),0,1.4,60,first=True);return 1.4-t
    def sz(s,x,y):
        x=np.atleast_1d(np.asarray(x,float));y=np.broadcast_to(np.asarray(y,float),x.shape)
        O=np.stack([x,y,np.zeros_like(x)+3.],1);t,h=solve(s.F,O,np.tile([0,0,-1.],(len(x),1)),0,2.6,90,first=True);return 3.-t
    def ex(s,y,z,front=True):
        y=np.atleast_1d(np.asarray(y,float));z=np.broadcast_to(np.asarray(z,float),y.shape);g=1. if front else -1.
        O=np.stack([np.zeros_like(y)+g*3.4,y,z],1);t,h=solve(s.F,O,np.tile([-g,0,0],(len(y),1)),0,3.,90,first=True);return g*(3.4-t)
    # --- region outlines
    def qf(s,x,y):return np.abs(y)-(x-s.xf)
    def qr(s,x,y):return np.abs(y)+(x-s.xr)
    def setup(s):
        R=[];gate=lambda c,f:np.where(c,f,.5)
        sd=lambda poly,r:(lambda x,y,z:gate(np.abs(y)>.4,sdpoly(x,z,poly,r)))
        s.f_ws=lambda x,y,z:gate(x>s.wsx,sdpoly(np.abs(y),z,s.wspoly,.05))
        s.f_bl=lambda x,y,z:gate(x<s.blx,sdpoly(np.abs(y),z,s.blpoly,.05))
        s.f_dlo=sd(s.dlo,.045)
        s.f_lf=lambda x,y,z:gate(x>s.xf-1.1,sdpoly(s.qf(x,y),z,s.lfpoly,.018))
        s.f_lr=lambda x,y,z:gate(x<s.xr+1.1,sdpoly(s.qr(x,y),z,s.lrpoly,.015))
        g=s.grz;w=s.lampq[0]-.045
        s.f_gr=lambda x,y,z:gate(x>s.xa,sdpoly(np.abs(y),z,[(-1,g[1]),(w-.03,g[1]),(w,g[1]-.03),(w-.11,g[0]),(-1,g[0])],.02))
        s.f_in=lambda x,y,z:gate(x>s.xa+.2,box(np.abs(y),z,-1,.60,.235,.355,.03))
        s.f_sv=lambda x,y,z:gate(x>s.xa+.2,sdpoly(s.qf(x,y),z,[(.70,.24),(1.06,.24),(1.10,.44),(1.02,.44),(.90,.36),(.70,.355)],.02))
        s.f_df=lambda x,y,z:gate(x<s.xb-.2,np.where(z<.6,z-(.335-.0*y),z-.3))
        s.f_cl=lambda x,y,z:np.minimum(z-(s.zf+.075),np.where(np.abs(y)>.4,s.arch(x,z)-s.clad,.5)) if s.clad else z-(s.zf+.035)
    def cuts(s):
        c=[]
        for f,m,dep in s.regions:c.append(f)
        return c
    def charts(s):
        m=s.xm;zt=s.H+.02
        side=lambda a,b,y:dict(ax=(0,2),w=(a,b,s.zlo,zt),r=(0,y,1024,312))
        top=dict(ax=(0,1),w=(s.xr-.03,s.xf+.03,0,s.hw+.03),r=(0,624,1024,160))
        return dict(sf=side(m-.02,s.xf+.03,0),sr=side(s.xr-.03,m+.02,312),top=top,fr=dict(ax=(1,2),w=(0,s.hw+.02,s.zlo,zt),r=(0,784,300,240)),re=dict(ax=(1,2),w=(0,s.hw+.02,s.zlo,zt),r=(300,784,300,240)))
    # --- colours
    def color(s,P,px,view):
        x,y,z=P.T;ay=np.abs(y);n=len(x);C=np.full((n,3),.86)
        ln=lambda f,w=.0022,c=.045:np.clip((w+px*.6-np.abs(f))/px,0,1)[:,None]*min(1,(2*w+px*.2)/px)*(1-c)
        def line(f,w=.0022,dark=.05):
            nonlocal C
            C=C*(1-ln(f,w,dark)); C=C*(1-.10*np.exp(-np.abs(f)/.012)[:,None])
        def fill(f,col):
            nonlocal C
            a=np.clip(.5-f/px,0,1)[:,None];C=C*(1-a)+np.broadcast_to(np.asarray(col,float),C.shape)*a
        # soft occlusion: sills, arches, under bumpers
        ao=1-.30*np.exp(-np.clip(z-s.zf,0,9)/.10);ar=s.arch(x,z);ao*=1-.35*np.exp(-np.clip(ar,0,9)/.022)*(ay>.4);C=C*ao[:,None]
        rng=np.random.default_rng(3);C*=1-.02*rng.random((n,1))
        # road dirt low on the flanks
        dirt=np.clip((.42-z)/.25,0,1)*.22;C=C*(1-dirt[:,None]*np.array([.75,.85,1.]))
        if view[0]=='s':
            fill(np.where(ay>.3,ar+.03,1),(.012,.012,.012))
            for d in s.doors:line(sdpoly(x,z,d,.05))
            line(np.where(x<s.xb+.6,box(x,z,s.fuel[0]-.075,s.fuel[0]+.075,s.fuel[1]-.07,s.fuel[1]+.07,.025),1),.0016)
            # bumper joints
            line(np.where((z>.33)&(z<s.lampz[0]),x-(s.xa+s.R+.13-(z-.5)*.10),1),.0018);line(np.where((z>.33)&(z<s.tz[0]),x-(s.xb-s.R-.12+(z-.5)*.10),1),.0018)
            line(np.where((x>s.xa+.0)&(x<s.xf-.1)&(ay>.4),z-(s.hoodz(x)),1),.0022)
            for hx,hz in s.handles:  # recess shade behind handle
                e=np.hypot((x-hx)/.085,(z-hz)/.032);C=C*(1-.35*np.clip(1.25-e,0,1)**.7)[:,None]
            # rubbing: soft character line shade
        if view=='top':
            q=s.hoodpoly;line(np.where(x>0,sdpoly(x,ay,q,.04),1))
            if s.style=='sedan':line(np.where(x<s.blx,sdpoly(x,ay,s.trunkpoly,.04),1))
            for yy in(.30,.62):line(np.where(x>s.cw+.12,ay-yy-(x-s.cw)*-.05,1),.003,.80)
            if s.style!='sedan' and s.sunroof:fill(box(x,ay,s.sunroof[0],s.sunroof[1],-1,.42,.05),(.02,.022,.026))
        if view!='sr':fill(np.where(z<s.cowl+.05,sdpoly(x,ay,[(s.cw-.1,-1),(s.cw+.035,-1),(s.cw-.10,s.hw-.13),(s.cw-.22,s.hw-.12)],.01),1),(.02,.02,.02))
        if view!='sf' and s.style!='sedan':line(np.where(x<s.xr+.6,sdpoly(ay,z,s.tgpoly,.05),1))
        if view=='re':
            if s.style=='sedan':line(np.where(x<s.blx,sdpoly(ay,z,s.tgpoly,.05),1))
            fill(box(ay,z,-1,.29,s.platez-.085,s.platez+.085,.02),(.10,.10,.10));line(np.where(ay<.42,z-(s.platez+.10),1),.004,.1)
            fill(np.where(z<.62,box(ay,z,-1,.62,.37,.375,.001),1),(.3,.3,.3))
            fill(box(ay,z,.55,.72,.42,.445,.01),(.30,.01,.01))
        if view=='fr':
            line(np.where(z>s.lampz[1]-.02,z-(s.noseh+.035-.02*(ay/s.hw)**2),1),.0025)
            for a in(.32,.72):fill(np.hypot(ay-a,z-.415)-.011,(.05,.05,.05))
        # regions
        for (f,mat,dep),pt in zip(s.regions,s.painters):
            fv=f(x,y,z);a=np.clip((1.3 if mat!='paint' else .5)-fv/px,0,1)[:,None]
            if a.max()>0:C=C*(1-a)+pt(x,y,z,fv,px,view)*a
        return C
    def p_flat(s,c):return lambda x,y,z,f,px,v:np.tile([c],(len(x),1)).astype(float)
    def p_dlo(s,x,y,z,f,px,v):
        c=np.full((len(x),3),.013);a=np.clip(1-np.abs(f+.006)/ (.004+px*.5),0,1)[:,None]*.35*s.chrome;return c*(1-a)+a*np.array([.6,.6,.62])
    def p_side(s,x,y,z,f,px,v):
        C=np.zeros((len(x),3));t=np.clip((z-s.belt)/(s.H-s.belt),0,1)[:,None];C[:]=np.array([.085,.10,.105])*(.55+.75*t)  # daylight through far windows
        lo=np.clip(1-(z-s.belt)/.10,0,1)[:,None];C=C*(1-.7*lo)
        def f_(sd,c,soft=.012):
            nonlocal C;a=np.clip(.5-sd/max(px,soft),0,1)[:,None];C=C*(1-a)+np.array(c)*a
        for sx in s.seats:
            zt=s.belt+ (s.H-s.belt)*.52
            f_(sdpoly(x,z,[(sx+.02,.5),(sx-.13,zt),(sx-.24,zt),(sx-.16,.5)],.05),(.017,.016,.016));f_(sdpoly(x,z,[(sx-.13,zt+.025),(sx-.155,zt+.17),(sx-.235,zt+.17),(sx-.225,zt+.025)],.03),(.015,.015,.015))
        sw=s.seats[0]+.50;f_(np.abs(sdpoly(x,z,[(sw+.03,s.belt-.12),(sw-.07,s.belt+.13),(sw-.10,s.belt+.12),(sw,s.belt-.13)],.012))-.006,(.012,.012,.012),.006)
        e=np.clip(1+f/.02,0,1)[:,None];return C*(1-.5*e)
    def p_ws(s,x,y,z,f,px,v):
        z0,z1=s.wspoly[0][1],s.H;t=np.clip((z-z0)/(z1-z0),0,1)[:,None];ay=np.abs(y);C=np.array([.055,.066,.070])*(.55+.9*t)
        def f_(sd,c,soft=.012):
            nonlocal C;a=np.clip(.5-sd/max(px,soft),0,1)[:,None];C=C*(1-a)+np.array(c)*a
        zt=z0+(z1-z0)*.55;f_(box(ay,z,.14,.60,0,zt,.10),(.018,.018,.018));f_(box(ay,z,.25,.48,zt-.02,zt+.13,.04),(.016,.016,.016))
        f_(z-(z0+.09-.05*(ay/.7)**2),(.014,.014,.014));f_(np.abs(np.hypot((ay-.37)/1.,(z-z0-.06)*1.25)-.155)-.010,(.010,.010,.010),.006)
        f_(box(ay,z,-1,.10,z1-.18,z1-.12,.02),(.010,.010,.011));e=np.clip(1+(f+.02)/.02,0,1)[:,None];return C*(1-.85*e)+.008*e
    def p_bl(s,x,y,z,f,px,v):
        C=s.p_ws(x,y,z,f,px,v)*.7;h=np.abs((z*1.0/.032)%1-.5)<.06;return np.where((h&(f<-.04))[:,None],C+.02,C)
    def p_grille(s,x,y,z,f,px,v):
        u=(np.abs(y)/.030)%1;w=(z/.021)%1;C=np.full((len(x),3),.009);b=np.abs(w-.5)<.17
        if s.gst=='mesh':C[b]=.040;C[np.abs(u-.5)<.10]=.026
        elif s.gst=='hbar':
            w=(z/.048)%1;C=C+(.10*np.clip(1-np.abs(w-.5)/.22,0,1)**.6)[:,None]*np.where(np.abs(w-.62)<.08,2.6,1.)[:,None]
        else:
            u=(np.abs(y)/.052)%1;C=C+(.12*np.clip(1-np.abs(u-.5)/.24,0,1)**.6)[:,None]
        a=np.clip(1-np.abs(f+.008)/(.007),0,1)[:,None]*s.chrome;C=C*(1-a)+a*np.array([.5,.5,.52])
        return C
    def p_intake(s,x,y,z,f,px,v):
        C=np.full((len(x),3),.008);k=((np.abs(y)/.034+np.floor(z/.02)*.5)%1);C[(np.abs(k-.5)<.12)|(np.abs((z/.02)%1-.5)<.12)]=.030;return C
    def p_lf(s,x,y,z,f,px,v):
        q=s.qf(x,y);z0,z1=s.lampz;h=z1-z0;C=np.tile(np.array([.045,.048,.052]),(len(x),1));C+=(.05*(np.sin(q*420)>.2)*(z<z0+h*.35))[:,None]
        def f_(sd,c,soft=.003):
            nonlocal C;a=np.clip(.5-sd/max(px,soft),0,1)[:,None];C=C*(1-a)+np.array(c)*a
        zc=z0+h*.52
        for i,qc in enumerate(s.proj):
            r=np.hypot((q-qc)*.88,z-zc-.01*i);R=h*.33
            f_(r-R-.007,(.42,.43,.45));f_(r-R,(.05,.05,.055));f_(r-R*.78,(.42,.46,.50));f_(np.hypot((q-qc)*.88+R*.25,z-zc-.01*i-R*.25)-R*.33,(.95,.97,1.));f_(np.abs(r-R*.60)-.0015,(.16,.17,.18))
        w=(.95,.97,1.)
        if s.drl=='low':f_(np.maximum(np.abs(f+.013)-.006,z-(z0+h*.30)),w)
        elif s.drl=='top':f_(np.maximum(np.abs(f+.014)-.0075,(z0+h*.62)-z),w)
        else:
            for qc in s.proj:f_(np.abs(np.hypot((q-qc)*.88,z-zc)-h*.33-.008)-.0045,w)
            f_(np.maximum(np.abs(z-zc)-.004,s.proj[1]+.07-q)+np.where(f>-.01,1,0),w);f_(np.maximum(np.abs(f+.013)-.006,s.lampq[1]-.22-q),(.62,.30,.05))
        e=np.clip(1+f/.004,0,1)[:,None];return C*(1-.8*e)
    def p_lr(s,x,y,z,f,px,v):
        q=s.qr(x,y);C=np.tile(np.array([.21,.006,.008]),(len(x),1));C*=(.8+.35*((np.floor(q/.011)+np.floor(z/.011))%2))[:,None]
        def f_(sd,c,soft=.003):
            nonlocal C;a=np.clip(.5-sd/max(px,soft),0,1)[:,None];C=C*(1-a)+np.array(c)*a
        z0,z1=s.tz;h=z1-z0
        f_(np.abs(f+.022)-.0075,(.75,.035,.03));f_(box(q,z,s.revq[0],s.revq[1],z0+h*.34,z0+h*.58,.008),(.55,.55,.56));f_(box(q,z,s.revq[1]+.02,s.revq[1]+.20,z0+h*.34,z0+h*.58,.008),(.50,.20,.03))
        e=np.clip(1+f/.004,0,1)[:,None];return C*(1-.75*e)
    # --- build
    def finish_setup(s):
        fl=s.p_flat
        s.regions=[(s.f_cl,'trim',0),(s.f_df,'trim',0),(s.f_dlo,'trim',.002),(s.f_ws,'glass',.004),(s.f_bl,'glass',.004)]+[(f,'glass',.005) for f in s.panes]+[(s.f_gr,'trim',.022),(s.f_in,'trim',.03),(s.f_sv,'trim',.018),(s.f_lf,'lampF',.004),(s.f_lr,'lampR',-.004)]
        s.painters=[fl((.022,.022,.023)),fl((.022,.022,.023)),s.p_dlo,s.p_ws,s.p_bl]+[s.p_side]*len(s.panes)+[s.p_grille,s.p_intake,s.p_intake,s.p_lf,s.p_lr]
    def disp(s,P):
        f=[(r[0](*P.T),r[2]) for r in s.regions];d=np.zeros(len(P))
        for v,dep in f:
            if dep: d=np.where(v<-1e-4,dep*np.clip(-v/ (.010 if abs(dep)<.01 else .016),0,1),d)
        return d
    def body(s,dens=1.,target=5200,err=.0012,far=False):
        nx,nth,nph=(int(150*dens),int(120*dens),int(46*dens))
        P,T=shell(s.F,s.xr+.80,s.xf-.80,.62,nth,nx,nph);P,T=clean(P,T)
        ar=lambda x,y,z:np.where(np.abs(y)>s.hw-.33,s.arch(x,z),.5)
        P,T=cut(P,T,lambda x,y,z:np.where(np.abs(y)>.2,s.arch(x,z),.5));P,T=cut(P,T,lambda x,y,z:np.abs(y)-(s.hw-.33))
        c=P[T].mean(1);T=T[~((s.arch(c[:,0],c[:,2])<0)&(c[:,1]>s.hw-.33)&(c[:,2]<1.0))]
        for f,m,dep in s.regions:
            if far and dep in(.03,.018,.022):continue
            P,T=cut(P,T,f)
        P,T=cut(P,T,lambda x,y,z:x-s.xm);P,T=clean(P,T)
        c=P[T].mean(1);mat=np.zeros(len(T),int);names=['paint']
        for i,(f,m,dep) in enumerate(s.regions):
            if m not in names:names.append(m)
            mat[f(*c.T)<0]=names.index(m)
        N=grad(s.F,P);d=s.disp(P);Q=P-N*d[:,None]
        fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
        wv=np.stack([np.abs(fn[:,1])*1.35,np.maximum(fn[:,2],0)*1.05,np.maximum(fn[:,0],0),np.maximum(-fn[:,0],0),np.maximum(-fn[:,2],0)],1);ch=wv.argmax(1)
        CH=['s','top','fr','re','floor'];mat[ch==4]=names.index('trim');st=(fn[:,0]<-.30)&(c[:,0]<s.xr+.5)&(np.abs(fn[:,1])<.6)&(ch==1)&(s.style!='sedan');ch[st]=3
        # panes of screens stay on one chart
        for f,k in((s.f_ws,2),(s.f_bl,3)):ch[(f(*c.T)<0)]=k
        for f,k in((s.f_gr,2),(s.f_in,2),(s.f_dlo,0)):ch[(f(*c.T)<0)&(ch!=4)]=k
        for f in s.panes:ch[f(*c.T)<0]=0
        side=(ch==0);ch2=ch.copy();ch2[side]=np.where(c[side,0]>s.xm,0,5)
        key=mat*8+ch2
        # weld per (vertex,key)
        vk=np.stack([T.ravel(),np.repeat(key,3)],1);u,inv=np.unique(vk,axis=0,return_inverse=True);TT=inv.reshape(-1,3);VP=Q[u[:,0]];VN=N[u[:,0]];VK=u[:,1]
        TS=simplify(VP,np.concatenate([VN,VK[:,None]/8.],1),[.35,.35,.35,1.],TT,target,err)
        # far lod & flips guard
        M=Mesh();CN=['sf','top','fr','re','floor','sr']
        tk=VK[TS[:,0]]
        for k in np.unique(tk):
            t=TS[tk==k];ids,inv=np.unique(t.ravel(),return_inverse=True);PP=VP[ids];NN=VN[ids];cn=CN[k%8]
            U=np.tile([s.pu.sw('floor')],(len(PP),1)) if cn=='floor' else s.sheet.uv(cn,PP)
            M.add(names[k//8],PP,NN,U,inv.reshape(-1,3))
        return M
    def farbody(s,target=250,target2=212):
        P,T=shell(s.F,s.xr+.80,s.xf-.80,.62,70,80,26);P,T=clean(P,T);N=grad(s.F,P);T=simplify(P,N,[.25]*3,T,target,.5);P,T=clean(P,T)
        for f,l in((s.f_lf,.16),(s.f_lr,.16),(s.f_dlo,.30),(s.f_ws,.40),(s.f_bl,.40)):P,T=refine(P,T,f,l,1);P,T=cut(P,T,f)
        P,T=clean(P,T);c=P[T].mean(1);mat=np.zeros(len(T),int)
        for f,m in((s.f_dlo,4),(s.f_ws,5),(s.f_bl,6),(s.f_lf,2),(s.f_lr,3)):mat[f(*c.T)<0]=m
        P,T,mat=resimp(s.F,P,T,mat,target2)
        n0=len(P);tag=mat;P2=[];T2=[];M2=[]
        for m in np.unique(tag):
            q,t=cut(P,T[tag==m],lambda x,y,z:x-s.xm);T2.append(t+sum(len(a) for a in P2));P2.append(q);M2.append(np.full(len(t),m))
        P=np.concatenate(P2);T=np.concatenate(T2);tag=np.concatenate(M2);N=grad(s.F,P);c=P[T].mean(1);fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
        ch=np.stack([np.abs(fn[:,1])*1.35,np.maximum(fn[:,2],0)*1.05,np.maximum(fn[:,0],0),np.maximum(-fn[:,0],0),np.maximum(-fn[:,2],0)],1).argmax(1)
        ch[tag==4]=0;ch[tag==5]=2;ch[tag==6]=3;ch[(tag==2)&(ch!=0)]=2;ch[(tag==3)&(ch!=0)]=3
        ml=['paint','trim','lampF','lampR','glass'];mat=np.minimum(np.where((ch==4),1,tag),4);CN=['s','top','fr','re','floor','sf','sr'];i=ch==0;ch[i]=np.where(c[i,0]>s.xm,5,6)
        M=Mesh();key=mat*8+ch
        for k in np.unique(key):
            t=T[key==k];ids,inv=np.unique(t.ravel(),return_inverse=True);PP=P[ids];cn=CN[k%8];M.add(ml[k//8],PP,N[ids],np.tile([s.pu.sw('floor')],(len(PP),1)) if cn=='floor' else s.sheet.uv(cn,PP),inv.reshape(-1,3))
        return M
    def bake(s):
        for n,c in s.sheet.ch.items():
            x0,y0,w,h=c['r'];a=c['w'];U=a[0]+(np.arange(w)+.5)/w*(a[1]-a[0]);V=a[3]-(np.arange(h)+.5)/h*(a[3]-a[2]);uu,vv=np.meshgrid(U,V);uu=uu.ravel();vv=vv.ravel()
            if n[0]=='s':O=np.stack([uu,np.full(uu.size,s.hw+.05),vv],1);D=[0,-1.,0];t1=.95;ns=64
            elif n=='top':O=np.stack([uu,vv,np.full(uu.size,s.H+.05)],1);D=[0,0,-1.];t1=s.H-.3;ns=70
            elif n=='fr':O=np.stack([np.full(uu.size,s.xf+.05),uu,vv],1);D=[-1.,0,0];t1=s.L*.55;ns=90
            else:O=np.stack([np.full(uu.size,s.xr-.05),uu,vv],1);D=[1.,0,0];t1=s.L*.5;ns=90
            D=np.tile(D,(uu.size,1));t,hit=solve(s.F,O,D,0,t1,ns,first=True);P=O+D*t[:,None]
            px=max((a[1]-a[0])/w,(a[3]-a[2])/h);C=s.color(P,px,n);C=C.reshape(h,w,3);hit=hit.reshape(h,w)
            if not hit.all():
                i=distance_transform_edt(~hit,return_distances=False,return_indices=True);C=C[i[0],i[1]]
            s.sheet.im[y0:y0+h,x0:x0+w]=C
        s.sheet.im[784:1024,600:1024]=partsheet(s.plate,600,784)
    def liner(s,far=False):
        M=Mesh();n=9 if far else 22;R=s.R+.055
        for xc in(s.xa,s.xb):
            a0=np.arcsin(np.clip((s.zf+.0-s.zw)/R,-1,1));a=np.linspace(a0,np.pi-a0,n);x=xc+R*np.cos(a);z=s.zw+R*np.sin(a);yo=s.sx(x,z)-.001;yi=np.full(n,s.hw-.33)
            P=np.concatenate([np.stack([x,yo,z],1),np.stack([x,yi,z],1),[[xc,s.hw-.33,s.zw]]]);k=np.arange(n-1);T=np.concatenate([np.stack([k,k+1,k+n+1],1),np.stack([k,k+n+1,k+n],1),np.stack([k+n,k+n+1,np.full(n-1,2*n)],1)])
            c=np.array([xc,0,s.zw]);N=c-P;N[:,1]=0;N[-1]=[0,1,0];N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);P,N,U,T=fixw(P,N,np.tile([s.pu.sw('floor')],(len(P),1)),T);M.add('trim',P,N,U,T)
        return M
    def mirror_(s,far=False):
        M=Mesh();x,z=s.mir;y=float(s.sx([x],z)[0]);sw=s.pu.sw;b=lambda q:sw('body') if q[2]>-.35 else sw('black')
        sz=(.075,.105,.070) if s.style!='van' else (.075,.10,.13);c=(x+.02,y+.135,z+.035+(.05 if s.style=='van' else 0))
        E=ellipsoid(c,sz,lambda q:sw('body'),*((14,9) if not far else (6,4)),p=3.);P,N,U,T=E
        if far:M.add('paint',*E);return M
        # flatten the rear face for the glass
        cx=c[0]-sz[0]*.62;P=P.copy();fl=P[:,0]<cx;P[fl,0]=cx;tc=P[T].mean(1);rear=(P[T][:,:,0]<=cx+1e-6).all(1);low=tc[:,2]<c[2]-.33*sz[2]
        M.add('paint',P,N,U,T[~rear&~low]);M.add('trim',P,N,np.tile([sw('black')],(len(P),1)),T[~rear&low]);N2=np.tile([[-1.,0,0]],(len(P),1));M.add('trim',P,N2,np.tile([sw('black')],(len(P),1)),T[rear])
        a=np.linspace(0,2*np.pi,20,endpoint=False);q=np.sign(np.cos(a))*np.abs(np.cos(a))**.7,np.sign(np.sin(a))*np.abs(np.sin(a))**.7
        G=np.stack([np.full(20,cx-.002),c[1]+q[0]*sz[1]*.84,c[2]+q[1]*sz[2]*.82],1);M.add('trim',*fixw(G,np.tile([[-1.,0,0]],(20,1)),np.tile([sw('mirror')],(20,1)),np.array([[0,i,i+1] for i in range(1,19)])))
        M.add('trim',*tube([(x+.015,y-.03,z-.035),(x+.02,y+.03,z-.03),(x+.02,y+.09,z+.0)],[.028,.022,.022],sw('black'),6))
        return M
    def details(s):
        M=Mesh();pu=s.pu;sw=pu.sw
        for hx,hz in s.handles:
            xs=np.linspace(hx-.10,hx+.10,7);y=s.sx(xs,hz);off=np.array([.0,.020,.030,.032,.030,.020,.0]);rad=[.009,.012,.0125,.0125,.0125,.012,.009];M.add('paint',*tube(np.stack([xs,y+off,np.full(7,hz)],1),rad,sw('body'),8))
        # wipers on the windscreen
        if s.wipers:
            for y0,y1,l in s.wipers:
                zs=np.array([s.wspoly[0][1]-.005,s.wspoly[0][1]+.022,s.wspoly[0][1]+.05,s.wspoly[0][1]+.075]);ys=np.linspace(y0,y1,4);pts=[]
                for a,b in zip(ys,zs):pts.append((s.ex([abs(a)],b)[0]+.018,a,b+.004))
                s.asym.add('trim',*tube(pts,[.009,.006,.006,.005],sw('black'),5));s.asym.add('trim',*tube([(pts[0][0]+.0,ys[0]-.02,zs[0]-.02),(pts[0][0]+.004,(ys[0]+ys[-1])/2,(zs[0]+zs[-1])/2+.004),(pts[2][0],ys[2],zs[2])],.007,sw('black'),5))
        # plates
        for fr in(True,False):
            zc=s.fplz if fr else s.platez;x=np.concatenate([s.ex([0.,.25],zc+q,fr) for q in(-.056,0,.056)]);xx=(max(x) if fr else min(x));g=1 if fr else -1;w=.26;h=.056;xx=xx+g*(.012 if fr else .006)
            P=np.array([(xx,-g*-w*1,zc+h),(xx,-g*w,zc+h),(xx,-g*w,zc-h),(xx,-g*-w,zc-h)]);r=pu.rect(0 if fr else 210,98,208,44)
            # reader's left is +y for the front viewer? viewer looks along -g x: his left is y = +g... 
            U=np.array([(r[2],r[1]),(r[0],r[1]),(r[0],r[3]),(r[2],r[3])]);
            s.asym.add('trim',*fixw(P,np.tile([[g,0,0.]],(4,1)),U,np.array([[0,1,2],[0,2,3]])));s.asym.add('trim',*boxm((xx-g*.008,0,zc),(.014,w*2+.02,h*2+.018),(*sw('black'),*sw('black'))))
        if s.fin:
            x=s.fin;z=float(s.sz([x],0.)[0]);P=np.array([(x+.09,0,z-.004),(x-.06,.020,z-.012),(x-.06,-.020,z-.012),(x-.075,0,z+.045)]);T=[[0,3,1],[0,2,3],[1,3,2]];PP=P[np.array(T).ravel()];NN=np.repeat(np.cross(PP[1::3]-PP[::3],PP[2::3]-PP[::3]),3,0);c=P.mean(0);NN=np.where(np.einsum('ij,ij->i',NN,PP-c)[:,None]<0,-NN,NN);NN/=np.linalg.norm(NN,axis=1,keepdims=True)
            s.asym.add('paint',*fixw(PP,NN,np.tile([sw('body')],(9,1)),np.arange(9).reshape(-1,3)))
        if s.rails:
            xs=np.linspace(s.rails[0],s.rails[1],9);ys=np.full(9,s.railY);zz=s.sz(xs,ys);h=np.array([.0,.03,.034,.034,.034,.034,.034,.03,0]);M.add('trim',*tube(np.stack([xs,ys,zz+h],1),.013,sw('gunmetal' if s.clad else 'grey'),7))
        # exhaust
        if s.exh:
            y=s.exh;x=s.ex([y],.27,False)[0];M.add('trim',*tube([(x+.16,y,.262),(x-.035,y,.262)],.030,sw('chrome'),12,False));M.add('trim',*tube([(x-.020,y,.262),(x-.024,y,.262)],.027,sw('floor'),12))
        return M
    def make(s,plate_uv=True):
        s.setup();s.finish_setup();s.pu=PUV(600,784);s.sheet=Sheet(s.charts());s.bake();s.tex='mv'+s.name+'.webp'
        im=(lin2s(s.sheet.im)*255+.5).astype(np.uint8);Image.fromarray(im).save(OUT+s.tex,quality=86,method=6)
        info={}
        s.asym=Mesh();M=s.body(target=s.__dict__.get('tb',3300));nb=M.tris();M.merge(s.liner()).merge(s.mirror_()).merge(s.details())
        W=wheel(s.pu,s.R,s.tw,s.spokes)
        for xc in(s.xa,s.xb):
            y=float(s.sx([xc],s.zw+s.R+.075)[0])-s.tw/2-.022
            for p in W:M.add('trim',*moved(p,t=(xc,y,s.zw)))
        M=M.mirror().merge(s.asym);info['near']=write_glb(OUT+f'mv{s.name}_near.glb',M,s.tex,f'mv{s.name}_near')
        s.asym=Mesh();F=s.farbody();F.merge(s.mirror_(True))
        for xc in(s.xa,s.xb):
            y=float(s.sx([xc],s.zw+s.R+.075)[0])-s.tw/2-.022
            for p in farwheel(s.pu,s.R,s.tw,12):F.add('trim',*moved(p,t=(xc,y+.02,s.zw)))
        F=F.mirror();info['far']=write_glb(OUT+f'mv{s.name}_far.glb',F,s.tex,f'mv{s.name}_far')
        info['wheels']=dict(radius=s.R,x=[round(s.xa,3),round(s.xb,3)]);print(s.name,'half body',nb,{k:(v['triangles'],v['dimensions'],v['bytes']) for k,v in info.items() if k in('near','far')},os.path.getsize(OUT+s.tex));return info
