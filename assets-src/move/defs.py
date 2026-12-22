from car import *
def common(s,A,D,pB,pC,dx,qwin=True,zcap=.115,m=.075,Dl=None,wsh=.0):
    """A/D = front/rear x of side glass at belt, pB = B pillar x, pC = C pillar (rear door glass end), dx = rear door shut line x"""
    H=s.H;Dl=Dl if Dl is not None else D
    s.xm=(s.xa+s.xb)/2+.05;s.zlo=s.zf-.03;b0=s.belt+.045;b1=s.beltr+.045;be=lambda x:np.interp(x,[D,A],[b1,b0]);s.beltz=be
    top=lambda x:np.minimum(s.P(x)-m,H-zcap)
    xs=np.linspace(A,D,60);z=top(xs);ok=z>be(xs)+.012;up=[(x,zz) for x,zz in zip(xs[ok],z[ok])]
    if s.style!='sedan':
        lean=lambda zz:s.xr+s.tail(zz)+.10
        up=[(max(x,lean(zz)+(D-lean(be(D)))) ,zz) for x,zz in up]
    s.dlo=[(A,float(be(A)))]+up[::3]+[up[-1]]+[(D,float(be(D)))]
    g=.014;pan=[]
    band=lambda a,b:(lambda x,y,z:np.maximum(np.maximum(s.f_dlo(x,y,z)+g,x-a),b-x))
    P=[(9,pB+.035),(pB-.035,pC+.012)]+([(pC-.012,-9)] if qwin else [])
    s.panes=[band(a,b) for a,b in P]
    td=lambda x:np.minimum(s.P(x)-m+.035,H-zcap+.03)
    fx=np.linspace(A+.03,pB,14);s.doors=[[(pB,.30)]+[(pB,float(td(pB)))]+[(x,float(max(td(x),be(x)))) for x in fx[::-1]][1:-1]+[(A+.10,float(be(A))-.03),(s.xa-s.R-.115,.62),(s.xa-s.R-.13,.30)]]
    ar=s.xb+s.R+.10;rx=np.linspace(pB,pC+.0,8);s.doors.append([(pB,.30)]+[(pB,float(td(pB)))]+[(x,float(td(x))) for x in rx[1:]]+[(dx,float(be(dx))-.03),(dx,.80),(ar-.03,.60),(ar,.30)])
    s.handles=[(pB+.15,s.belt-.075),(dx+.17,s.beltr-.085)]
    s.seats=[(A+pB)/2-.18,pB-.52];s.wipers=[(.62,.02,.6),(-.02,-.60,.6)]
    s.mir=(A-.06,s.belt+.05)
    c=s.cw;zt=float(H-.075);zb=float(s.sz([c-.03],.0)[0])+.012
    s.wsx=0.;s.wspoly=[(-1,zb),(s.wsw[0],zb),(s.wsw[1],zt),(-1,zt)]
    s.lfpoly=s.__dict__.get('lfpoly_') or [(s.lampq[0],s.lampz[0]+.012),(s.lampq[0]+.02,s.lampz[1]-.012),(s.lampq[0]+.40,s.lampz[1]),(s.lampq[1],s.lampz[1]+.055),(s.lampq[1]-.05,s.lampz[0]+.075),(s.lampq[1]-.36,s.lampz[0]-.005)]
    q=s.lampq[0];s.proj=[q+.135,q+.30]
    s.lrpoly=s.__dict__.get('lrpoly_') or [(s.tq[0],s.tz[0]+.02),(s.tq[0]+.015,s.tz[1]-.005),(s.tq[1]-.14,s.tz[1]+.012),(s.tq[1],s.tz[1]-.012),(s.tq[1]-.13,s.tz[0]),(s.tq[0]+.3,s.tz[0]-.01)]
    s.revq=(max(s.tq[0],.42)+.05,max(s.tq[0],.42)+.20)
    s.hoodpoly=[(c+.06,-1),(s.xf-.19,-1),(s.xf-.30,.45),(s.xf-.45,.655),(c+.02,.735),(c-.10,.70)]
    s.fuel=(s.xb-.15,.80);s.hoodz=lambda x:99.
def setd(s,**k):
    s.__dict__.update(k)
def sedan():
    L=4.76;xf=L/2;xr=-xf;cw=xf-1.30
    s=Car('Sedan',L=L,cw=cw,deck=1.04,bl0=xr+.60,sunroof=None,chrome=1,fin=-.95,platez=.60,fplz=.50,wsw=(.66,.535),
      roof=[(xr,.70),(xr+.36,.95),(xr+.66,1.09),(xr+1.15,1.30),(xr+1.60,1.412),(-.10,1.44),(cw-1.05,1.42),(cw-.75,1.355),(cw-.36,1.17),(cw,.97),(cw+.35,.78),(cw+1,.4)])
    common(s,cw-.10,xr+.98,-.02,xr+1.30,xr+1.13)
    zd=float(s.sz([xr+.62],0.)[0]);setd(s,blx=xr+1.7,blpoly=[(-1,zd+.035),(.62,zd+.045),(.50,s.H-.085),(-1,s.H-.085)],trunkpoly=[(xr-.1,-1),(xr-.1,.63),(xr+.55,.66),(xr+.60,-1)],tgpoly=[(-1,.50),(.55,.50),(.63,.75),(.66,1.3),(-1,1.3)])
    return s
def rearset(s,xr,zb,wb,wt,zt=None,tg=(.50,.70)):
    zt=zt or s.H-.17
    setd(s,blx=xr+.9,blpoly=[(-1,zb),(wb,zb),(wt,zt),(-1,zt)],trunkpoly=None,tgpoly=[(-1,tg[0]),(tg[1]-.06,tg[0]),(tg[1],.72),(tg[1],zb),(wt+.06,s.H-.075),(-1,s.H-.075)])
def hatch():
    L=4.27;xf=L/2;xr=-xf;cw=xf-1.20
    s=Car('Hatch',L=L,W=1.80,H=1.47,wb=2.63,fo=.86,style='hatch',cw=cw,sunroof=None,chrome=.25,fin=xr+.62,platez=.58,fplz=.49,plate='B XT 507',wsw=(.655,.53),tg=(.07,.40),belt=.94,beltr=1.0,spokes=5,noseh=.72,tz=(.74,.97),tq=(.52,1.22),gst='mesh',drl='ring',grz=(.60,.685),lampq=(.66,1.40),lampz=(.60,.74),
      roof=[(xr-.4,1.36),(xr,1.375),(xr+.30,1.405),(xr+.9,1.45),(-.10,1.47),(cw-1.0,1.445),(cw-.72,1.375),(cw-.35,1.185),(cw,.98),(cw+.35,.78),(cw+1,.4)])
    common(s,cw-.10,xr+.50,-.06,xr+.98,xr+.86);rearset(s,xr,1.045,.60,.50);return s
def kombi():
    L=4.78;xf=L/2;xr=-xf;cw=xf-1.28
    s=Car('Kombi',L=L,W=1.83,H=1.47,wb=2.82,fo=.88,style='kombi',cw=cw,sunroof=(-.55,.45),chrome=1,fin=xr+.75,platez=.63,fplz=.50,plate='HH LP 2290',wsw=(.66,.53),tg=(.07,.50),belt=.93,beltr=.99,rails=(xr+.45,cw-.95),railY=.565,tz=(.80,.925),tq=(.40,1.36),gst='hbar',drl='top',lampz=(.585,.725),
      roof=[(xr-.4,1.345),(xr,1.365),(xr+.40,1.40),(xr+1.2,1.45),(-.10,1.47),(cw-1.05,1.445),(cw-.75,1.375),(cw-.36,1.18),(cw,.97),(cw+.35,.78),(cw+1,.4)])
    common(s,cw-.10,xr+.42,-.02,xr+1.28,xr+1.13);rearset(s,xr,1.045,.61,.50);return s
def suv():
    L=4.52;xf=L/2;xr=-xf;cw=xf-1.18
    s=Car('SUV',L=L,W=1.87,H=1.67,wb=2.69,fo=.89,R=.365,tw=.235,zf=.22,style='suv',cw=cw,sunroof=(-.65,.35),chrome=.8,fin=xr+.68,platez=.70,fplz=.56,plate='S UV 1183',wsw=(.68,.555),tg=(.06,.36),hood=1.06,cowl=1.12,belt=1.09,beltr=1.14,noseh=.86,shoulder=1.0,clad=.06,rails=(xr+.42,cw-.90),railY=.60,lampz=(.77,.875),lampq=(.58,1.36),grz=(.52,.83),tz=(.98,1.085),tq=(-1.,1.34),gst='vbar',drl='low',kf=.17,
      roof=[(xr-.4,1.56),(xr,1.575),(xr+.30,1.605),(xr+1.0,1.65),(-.10,1.67),(cw-.95,1.64),(cw-.66,1.565),(cw-.33,1.36),(cw,1.11),(cw+.35,.88),(cw+1,.4)])
    common(s,cw-.10,xr+.42,-.05,xr+1.05,xr+.90);rearset(s,xr,1.20,.62,.52,tg=(.60,.72));return s
def van():
    L=5.25;xf=L/2;xr=-xf;cw=xf-.80
    s=Car('Van',L=L,W=1.96,H=1.97,wb=3.28,fo=.93,R=.345,tw=.215,zf=.20,style='van',cw=cw,sunroof=None,chrome=.0,fin=None,platez=.86,fplz=.47,plate='F VN 7316',wsw=(.755,.625),tg=(.035,.13),hood=1.09,cowl=1.17,belt=1.10,beltr=1.10,noseh=.86,shoulder=1.03,lampz=(.72,.885),lampq=(.60,1.30),grz=(.60,.80),tz=(.92,1.42),tq=(.74,1.12),kf=.17,kr=.05,gst='hbar',drl='low',gwb=.955,gwr=.80,rk=.13,tb=3400,hk=[(xf-.45,1.09),(xf-.18,.99)],
      roof=[(xr-.4,1.90),(xr,1.915),(xr+.30,1.94),(xr+1.0,1.965),(.3,1.97),(cw-1.0,1.945),(cw-.72,1.88),(cw-.40,1.62),(cw,1.20),(cw+.30,.95),(cw+1,.4)])
    s.lfpoly_=[(.60,.735),(.62,.80),(.95,.875),(1.24,.93),(1.30,.90),(1.12,.74),(.80,.715)]
    s.lrpoly_=[(.80,.90),(.80,1.44),(1.03,1.44),(1.06,1.40),(1.06,.94),(1.02,.90)]
    common(s,cw-.13,xr+.30,.62,-.85,-.86,zcap=.21,m=.15)
    # sliding door + long side windows instead of a hinged rear door
    s.doors[1]=[(.60,.32),(.60,1.80),(-.62,1.80),(-.62,.32)];s.handles=[(.62+.16,1.0),(.46,1.0)];s.seats=[.95,.0,-.95,-1.8];s.wipers=[(.60,.02,.6),(-.05,-.62,.6)];s.fuel=(1.02,.62)
    rearset(s,xr,1.12,.74,.70,zt=1.74,tg=(.50,.79));s.revq=(.84,.93);return s
if __name__=='__main__':
    import time;R={}
    for n in sys.argv[1:]:
        t=time.time();i=globals()[n]().make();R[n]=i;json.dump(i,open(f'info_{n}.json','w'),indent=1);print('t',round(time.time()-t,1))
