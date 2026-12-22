from lib import *
from lib import C as K
pi=math.pi
def sweep(m,path,sec,st='steel',c='galv',closed=False,side=(0,1,0),crease=35,mat='st',flip=False,uvreg=None):
    """2d section (s,u) swept along a path; side axis fixed, up = tangent x side"""
    P=np.array(path,float); sec=np.array(sec,float); S=len(sec); T=nrm(np.gradient(P,axis=0)); sd=V3(side); c=m.var(c,.03); st=m.strip(st)
    U=nrm(np.cross(T,sd)); cum=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); idx=[(i,(i+1)%S) for i in range(S if closed else S-1)]
    e=np.array([sec[b]-sec[a] for a,b in idx]); en=nrm(np.stack([-e[:,1],e[:,0]],1))*(-1 if flip else 1); cs=math.cos(math.radians(crease)); u0=m.r.random()
    for k,(a,b) in enumerate(idx):
        j0=(k-1)%len(idx) if closed or k>0 else k; j1=(k+1)%len(idx) if closed or k<len(idx)-1 else k
        n0=nrm(en[k]+en[j0]) if en[k]@en[j0]>cs else en[k]; n1=nrm(en[k]+en[j1]) if en[k]@en[j1]>cs else en[k]
        V=[];N=[];al=[];ac=[];F=[]
        for i in range(len(P)):
            for q,n,w in((sec[a],n0,0),(sec[b],n1,np.linalg.norm(e[k]))): V.append(P[i]+sd*q[0]+U[i]*q[1]); N.append(sd*n[0]+U[i]*n[1]); al.append(cum[i]); ac.append(w)
        for i in range(len(P)-1): j=2*i; F+=[[j,j+2,j+3],[j,j+3,j+1]]
        a3=np.cross(V3(V[F[0][1]])-V[F[0][0]],V3(V[F[0][2]])-V[F[0][0]])
        if a3@N[0]<0: F=[f[::-1] for f in F]
        m.add(mat,V,N,m.uv(st,al,ac,u0=u0+.13*k),F,c)
def arc(c,r,a0,a1,n,plane='xz'):
    out=[]
    for i in range(n+1):
        a=math.radians(a0+(a1-a0)*i/n); q=[0,0,0]; q['xyz'.index(plane[0])]=r*math.cos(a); q['xyz'.index(plane[1])]=r*math.sin(a); out.append(V3(c)+q)
    return out
def fillet(pts,r,n=5):
    """round the corners of a polyline"""
    P=[V3(p) for p in pts]; o=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        u,v=nrm(a-b),nrm(c-b); k=math.acos(np.clip(u@v,-1,1))/2; d=min(r/math.tan(k),np.linalg.norm(a-b)*.49,np.linalg.norm(c-b)*.49); rr=d*math.tan(k); ce=b+nrm(u+v)*rr/math.sin(k); s,e=b+u*d-ce,b+v*d-ce; w=math.acos(np.clip(nrm(s)@nrm(e),-1,1))
        for i in range(n+1): t=i/n; o.append(ce+(math.sin((1-t)*w)*s+math.sin(t*w)*e)/math.sin(w))
    return o+[P[-1]]
def foot(m,x,y,r=.17):
    if m.near: m.lathe([(r,-.02),(r,.012),(r-.02,.02),(0,.022)],12,(x,y,0),st='conc',c='conc')
def shoe(m,x,y,w=.1):
    """galvanised post shoe with bolts"""
    foot(m,x,y)
    if not m.near: return
    for s in(1,-1): m.box((.006,w*.8,.2),(x+s*(w/2+.004),y,.12),st='steel',c='galv',ch=.001,ends=False); m.bolt((x+s*(w/2+.007),y,.17),(s,0,0),.013,seg=0); m.bolt((x+s*(w/2+.007),y,.09),(s,0,0),.013,seg=0)
def seat_belt(m,c,w=.42,d=.19,lod=0):
    x,y,z=c
    f=lambda u,v:(x+(u-.5)*d,y+(v-.5)*w,z+.05*(2*abs(v-.5))**2.2-.012*(2*abs(u-.5))**4)
    m.surf(f,4 if m.near else 1,8 if m.near else 2,'rubber','rubber',thick=.022 if m.near else 0)
    if m.near:
        for s in(1,-1):
            m.box((.12,.012,.05),(x,y+s*(w/2+.006),z+.03),st='steel',c='galv',ch=.002); m.tube(arc((x,y+s*(w/2+.004),z+.055),.022,0,180,5),.005,5,c='galv')
def stSwing(m):
    H=2.35; W=1.95; red='#a63a2c'
    for s in(1,-1):
        for t in(1,-1):
            a=(t*.82,s*W+s*.12,0); b=(t*.05,s*W-s*.02,H+.02); 
            m.tube([a,b],.062,12 if m.near else 4,'w7','#e8dcc8',split=[.12,.3,-.15,-.4]); foot(m,a[0],a[1],.19)
            if m.near:
                p=V3(a)+(V3(b)-a)*.04; q=V3(a)+(V3(b)-a)*.12; m.tube([p,q],.068,12,'steel','galv',caps=False); 
                for z in(.06,.10): c=V3(a)+(V3(b)-a)*z; m.bolt(c+V3((0,s*.069,0)),(0,s,0),.011)
        if m.near:
            m.tube([(-.52,s*(W+.075),.85),(.52,s*(W+.075),.85)],.04,8,'w7','#e8dcc8',split=[.1,-.1])
            for t in(1,-1): m.bolt((t*.52,s*(W+.12),.85),(0,s,0),.014,'black',cap=True)
            m.poly([(-.17,-.24),(.17,-.24),(.075,.09),(-.075,.09)],.008,(0,s*(W+.052),H-.02),np.array([[1,0,0],[0,0,1],[0,1,0]]).T,'steel','galv',.0015)
            for p in((-.11,-.19),(.11,-.19),(-.06,-.02),(.06,-.02)): m.bolt((p[0],s*(W+.057),H+p[1]),(0,s,0),.012)
    m.tube([(0,-W-.18,H+.02),(0,W+.18,H+.02)],.072,14 if m.near else 4,'w7','#e8dcc8',split=[.1,.35,1.1,1.6,2.1,2.7,3.2,-.35,-.1])
    if m.near:
        for s in(1,-1): m.lathe([(.078,-.006),(.078,.02),(.06,.03),(0,.032)],12,(0,s*(W+.18),H+.02),(0,s,0),'rubber','black')
    z=.46
    for k,yc in enumerate((-.92,.92)):
        for s in(1,-1):
            y=yc+s*.24; yt=yc+s*.27
            if m.near:
                m.tube([(0,yt-.02,H+.02),(0,yt+.02,H+.02)],.079,14,'steel','galv',caps=True); m.box((.03,.05,.035),(0,yt,H-.075),st='steel',c='galv',ch=.003); m.lathe([(.011,-.05),(.017,-.045),(.017,0),(.009,.01)],8,(0,yt,H-.095),st='steel',c='galv'); m.tube(arc((0,yt,H-.155),.02,0,360,8),.0055,5,c='galv',caps=False)
                m.bolt((0,yt,H+.098),(0,0,1),.012)
            m.chain((0,yt,H-.17 if m.near else H-.05),(0,y,z+.07),.034)
            if m.near: m.tube([(0,yt+(y-yt)*.62,H-.17-(H-.24-z)*.62),(0,y,z+.075)],.0165,8,'rubber','#26272b',caps=False)
        seat_belt(m,(0,yc,z))
def stNestSwing(m):
    H=2.45;W=1.62; c='#7d8a3a'
    for s in(1,-1):
        for t in(1,-1):
            a,b=(t*.95,s*(W+.16),0),(t*.03,s*W,H); m.tube([a,b],.057,14 if m.near else 4,'paint',c,split=[.15,.3,-.12]); foot(m,a[0],a[1],.2)
            if m.near: q=V3(b)-a; m.tube([V3(a)+q*.012,V3(a)+q*.022],.085,14,'steel','galv')
        if m.near: m.lathe([(.075,-.07),(.075,.07),(.06,.085),(0,.09)],14,(0,s*(W+.02),H),(0,s,0),'steel','galv'); m.bolt((0,s*(W+.11),H),(0,s,0),.016)
    m.tube([(0,-W,H),(0,W,H)],.062,14 if m.near else 4,'steel','galv',split=[.12,.7,1,-1,-.7,-.12])
    z=.52; R=.58; ring=[(R*math.cos(a),R*math.sin(a),z) for a in np.arange(28 if m.near else 8)/(28 if m.near else 8)*2*pi]
    m.tube(ring,.034,10 if m.near else 4,'rope','#2f4f86',closed=True,caps=False,uscale=1)
    n=16 if m.near else 6; 
    P=[(0,0,z-.075)];N=[(0,0,1)];U=[(.5,.5)];F=[]
    for k,r in enumerate((.5,1.)):
        for i in range(n): a=2*pi*i/n; P.append((R*r*math.cos(a),R*r*math.sin(a),z-.075*(1-r*r))); N.append((-.2*r*math.cos(a),-.2*r*math.sin(a),1)); U.append((.5+.49*r*math.cos(a),.5+.49*r*math.sin(a)))
    for i in range(n): j=(i+1)%n; F+=[[0,1+i,1+j],[1+i,1+n+i,1+n+j],[1+i,1+n+j,1+j]]
    U=np.array(U); m.add('stA',P,N,m.region('web',U[:,0],U[:,1]),F,(1,1,1))
    for s in(1,-1):
        top=(0,s*.78,H-.17)
        if m.near:
            m.tube([(0,s*.78-.03,H),(0,s*.78+.03,H)],.07,14,'steel','galv'); m.box((.035,.05,.05),(0,s*.78,H-.08),st='steel',c='galv',ch=.004); m.lathe([(.012,-.07),(.02,-.06),(.02,0)],8,(0,s*.78,H-.1),st='steel',c='galv'); m.box((.05,.02,.06),top,st='steel',c='galv',ch=.004)
        for t in(1,-1):
            a=math.radians(52); e=(t*R*math.cos(a),s*R*math.sin(a),z+.02); q=V3(e)+(V3(top)-e)*.30; m.chain(top,q,.034)
            m.tube([q,e],.019 if m.near else .02,8,'rope2','#2f4f86')
            if m.near: m.tube([V3(e)+(V3(top)-e)*.0,V3(e)+(V3(top)-e)*.035],.045,8,'rubber','black'); m.tube([q-(V3(top)-e)*.012,q+(V3(top)-e)*.02],.024,8,'steel','galv')
def gable(m,x,z0,w,h,n,st,t=.022):
    R=np.array([[0,1,0],[0,0,1],[1,0,0]]).T
    for k in range(n):
        a,b=k/n,(k+1)/n; g=.003; wa,wb=w*(1-a)/2,max(w*(1-b)/2,.012); m.poly([(-wa,h*a+g),(wa,h*a+g),(wb,h*b-g),(-wb,h*b-g)],t,(x,0,z0),R,st,np.ones(3)*m.r.uniform(.93,1.05),.004)
        for s in(1,-1): m.bolt((x+np.sign(x)*t/2,s*(wb*.86),z0+h*(a+b)/2),(np.sign(x),0,0),.006,'galv',seg=0)
def slats(m,p0,p1,h,n,w,t,st,c,up=(0,0,1),ch=.004,out=(0,0,0),top=0.):
    """vertical boards between p0 and p1 (bottom centre line)"""
    p0,p1=V3(p0),V3(p1); d=nrm(p1-p0); 
    for i in range(n):
        p=p0+(p1-p0)*(i+.5)/n+V3(out); hh=h+m.r.uniform(-.004,.004)+(top*math.sin(pi*(i+.5)/n)); m.beam(p,p+V3(up)*hh,w,t,st,c,up=np.cross(d,up),ch=ch)
def stSlideTower(m):
    Z=1.5; a=.62; P=.105; Hp=2.62; LW=['w0','w1','w2']; blue='#2b6296'; red='#b13a2c'; ye='#dba51e'
    for sx in(1,-1):
        for sy in(1,-1): m.beam((sx*a,sy*a,.03),(sx*a,sy*a,Hp),P,P,LW,ch=.012,split=[.12,1.2,Z-.05,Z+.1,2.2]); shoe(m,sx*a,sy*a,P)
    if m.near:
        for s in(1,-1): 
            m.beam((-a-.05,s*(a+.0),Z-.09),(a+.05,s*a,Z-.09),.05,.13,LW,split=[.1,-.1]); m.beam((s*a,-a+.05,Z-.09),(s*a,a-.05,Z-.09),.05,.13,LW,split=[.1,-.1])
            for t in(1,-1): m.bolt((t*a,s*(a+.054),Z-.06),(0,s,0),.015,'black',cap=True); m.bolt((t*a,s*(a+.054),Z-.12),(0,s,0),.015,'black',cap=True)
            # knee braces
            m.beam((-a,s*a,.75),(-a+.5,s*a,Z-.15),.045,.07,LW,ch=.004); m.beam((s*a,-a,.75),(s*a,-a+.5,Z-.15),.045,.07,LW,ch=.004)
        for i in range(10): y=-a+.06+(2*a-.12)*(i+.5)/10; m.beam((-a-.06,y,Z-.012),(a+.06,y,Z-.012),.108,.028,LW,up=(0,0,1),ch=.004); [m.lathe([(.004,0),(0,.001)],5,(x,y,Z+.0025),st='steel',c='grey') for x in(-a,a)]
    else: m.box((2*a+.1,2*a+.1,.1),(0,0,Z-.05),st='w1',c=np.ones(3))
    # railings: +y boards, -y coloured panel with porthole
    y=a
    if m.near:
        for z in(Z+.12,Z+.78): m.beam((-a+.05,y,z),(a-.05,y,z),.04,.07,LW,split=[.08,-.08])
        slats(m,(-a+.07,y+.032,Z+.06),(a-.07,y+.032,Z+.06),.80,9,.095,.022,LW,(1,1,1),top=.05)
        for i in range(9): x=-a+.07+(2*a-.14)*(i+.5)/9; [m.bolt((x,y+.044,z),(0,1,0),.007,'galv',seg=0) for z in(Z+.12,Z+.78)]
        # porthole panel: ring of quads around a hole
        w,h=2*a-.12,.82; zc=Z+.47; R0=.19; n=24
        for yy,sg in((-a-.012,-1),(-a+.012,1)):
            pin=[(R0*math.cos(t),R0*math.sin(t)) for t in np.arange(n)/n*2*pi]; pout=[]
            for t in np.arange(n)/n*2*pi: cx,sx_=math.cos(t),math.sin(t); k=min((w/2)/max(abs(cx),1e-6),(h/2)/max(abs(sx_),1e-6)); pout.append((cx*k,sx_*k))
            for co in((w/2,h/2),(-w/2,h/2),(-w/2,-h/2),(w/2,-h/2)): i=min(range(n),key=lambda i:(pout[i][0]-co[0])**2+(pout[i][1]-co[1])**2); pout[i]=co
            V=np.array([(p[0],yy,zc+p[1]) for p in pin+pout]); F=[]
            for i in range(n): j=(i+1)%n; F+=[[i,n+i,n+j],[i,n+j,j]]
            if sg>0: F=[f[::-1] for f in F]
            m.add('st',V,[(0,sg,0)]*len(V),m.uv('paint',V[:,0],V[:,2]),F,K(blue)*(1 if sg<0 else .95))
        m.tube([(R0*math.cos(t),-a,zc+R0*math.sin(t)) for t in np.arange(n)/n*2*pi],.018,6,'rubber',ye,closed=True,caps=False)
        for s in(1,-1):
            m.beam((s*w/2,-a-.013,zc),(s*w/2-.0001*s,-a-.013,zc+.41),.001,.001) if 0 else None
            m.box((w,.026,.006),(0,-a,zc+s*(h/2+.001)),st='paint',c=blue,ch=.001,ends=False)
            for t in(-.28,.28): m.bolt((s*(w/2-.05),-a-.013,zc+t),(0,-1,0),.012,'black',cap=True); m.box((.03,.06,.05),(s*(w/2),-a+.03,zc+t),st='steel',c='galv',ch=.003)
    else:
        for i in range(6): x=-a+.1+(2*a-.2)*i/5; m.box((.11,.03,.82),(x,a,Z+.47),st='w0',c=np.ones(3)*m.r.uniform(.8,1.),skip='z-')
        for x in(-a,a):
            for s in(1,-1): m.box((.03,.24,.82),(x,s*.46,Z+.47),st='w2',c=np.ones(3)*.95,skip='z-')
            P=[(x,-a-.05,Hp-.04),(x,a+.05,Hp-.04),(x,0,Hp+.42)]; m.add('st',P,[(np.sign(x),0,0)]*3,m.uv('w1',[0,1.3,.65],[0,0,.1]),[[0,1,2]],(1,1,1),two=True)
        for i in range(4): m.box((2*a-.1,.03,.16),(0,a+.03,.5+.177*i),st='w1',c=np.ones(3)*m.r.uniform(.8,1),skip='x+x-')
        for x in(.95,1.9): m.tube([(x+.05,0,0),(x+.05,0,Z-(.62 if x<1 else 1.25))],.03,3,caps=False)
        for s,co,st in((1,np.ones(3),'w0'),(-1,blue,'paint'))[1:]: m.box((2*a-.1,.04,.82),(0,s*a,Z+.47),st=st,c=co if st!='paint' else K(co))
    # roof: two board planes, ridge along x
    for s in(1,-1):
        e=V3((0,s*(a+.24),Hp-.10)); r=V3((0,0,Hp+.44)); d=nrm(r-e); L=np.linalg.norm(r-e); nup=V3((0,s*(r-e)[2],abs((r-e)[1]))); nup=nrm(nup); n=8
        if m.near:
            for i in range(n):
                q=e+d*L*(i+.5)/n+nup*(.030+.004*(i%2)); m.beam(q-V3((a+.2,0,0)),q+V3((a+.2,0,0)),L/n+.022,.02,'paint',red,up=nup+d*-.13,ch=.004,var=.09)
            for x in(-a,a): m.beam(e+V3((x,0,0))+d*.02,r+V3((x,0,-.0)),.045,.08,LW,up=nup,split=[.15,-.1])
        else: q=(e+r)/2; m.quad([e+V3((-s*(a+.2),0,0)),e+V3((s*(a+.2),0,0)),r+V3((s*(a+.2),0,0)),r+V3((-s*(a+.2),0,0))],'board',K(red)); s_=m.b['stD'].pop(); m.b.pop('stD') if not m.b['stD'] else None; m.add('st',s_[0],s_[1],m.uv('paint',s_[0][:,0],s_[0][:,2]*1.4),s_[3],K(red),two=True)
    if m.near:
        for s in(1,-1): m.beam((-a-.21,s*.035,Hp+.475),(a+.21,s*.035,Hp+.475),.10,.018,'paint',ye,up=(0,s*.55,1),ch=.004)
        for x in(-a,a): m.beam((x,-a-.05,Hp-.05),(x,a+.05,Hp-.05),.05,.1,LW,split=[.1,-.1]); [m.bolt((x*1.09,sy*a,Hp-.05),(1 if x>0 else -1,0,0),.014,'black',cap=True) for sy in(1,-1)]
    # gable boards
    if m.near:
        for x in(-a-.035,a+.035): 
            gable(m,x,Hp+.0,2*a*.98,.40,4,LW)
    # ladder at -x, sloped
    x0,x1=-a-.62,-a-.06
    for s in(1,-1):
        m.beam((x0,s*.26,.02),(x1,s*.26,Z+.02),.045,.1,LW,up=(-1,0,.4),split=[.15,-.15],ch=.006)
        if m.near:
            m.tube(fillet([(x0+.235,s*.285,.64),(x0+.06,s*.30,.98),(x1-.02,s*.30,Z+.72),(-a+.0,s*.30,Z+.72),(-a+.0,s*.30,Z+.08)],.09,4),.0165,8,'paint',ye); foot(m,x0,s*.26,.12)
    n=6
    for i in range(n):
        t=(i+.75)/(n+.35); q=V3((x0+(x1-x0)*t,0,.02+Z*t)); 
        m.beam(q+V3((0,-.24,0)),q+V3((0,.24,0)),.13,.035,LW,up=(0,0,1),ch=.008) if m.near else m.box((.12,.46,.035),q,st='w1',c=np.ones(3),skip='y+y-x+')
        if m.near:
            for s in(1,-1): m.bolt(q+V3((0,s*.287,0)),(0,s,0),.010)
    # side boards at the ladder opening
    if m.near:
        for s in(1,-1): slats(m,(-a-.0,s*.36,Z+.06),(-a-.0,s*.56,Z+.06),.80,2,.09,.022,LW,(1,1,1)); slats(m,(a,s*.40,Z+.06),(a,s*.56,Z+.06),.80,2,.075,.022,LW,(1,1,1))
        for z in(Z+.12,Z+.78):
            for x in(-a,a):
                for s in(1,-1): m.beam((x-.03*np.sign(x),s*.33,z),(x-.03*np.sign(x),s*(a-.05),z),.035,.06,LW)
        m.tube([(a,-a+.05,Z+.92),(a,a-.05,Z+.92)],.017,8,'steel','galv')
    # slide
    N=18 if m.near else 4; path=[]
    for i in range(N+1):
        t=i/N; L=2.65; x=a-.02+L*t; 
        f=lambda t: 1-t; k=np.interp(t,[0,.12,.26,.72,.88,1],[0,.012,.115,.86,.985,1.]); path.append((x,k))
    xs=np.array([p[0] for p in path]); ks=np.array([p[1] for p in path])
    if m.near: ks=np.convolve(np.pad(ks,1,'edge'),[.25,.5,.25],'valid'); ks[0]=0
    zz=(Z+.0)-(Z-.30)*ks; path=[(x,0,z) for x,z in zip(xs,zz)]
    w=.25
    if m.near:
        sec=[(-w-.035,.150),(-w-.035,.172),(-w-.012,.185),(-w+.008,.172),(-w+.012,.05),(-w+.03,.014),(-w+.07,0),(w-.07,0),(w-.03,.014),(w-.012,.05),(w-.008,.172),(w+.012,.185),(w+.035,.172),(w+.035,.150)]
        sweep(m,path,sec,'steel','#dfe4e7',side=(0,1,0),flip=False); sweep(m,path,[(-w-.03,.150),(-w-.0,.15),(-w-.0,.03),(-w+.07,-.014),(w-.07,-.014),(w,.03),(w,.15),(w+.03,.15)],'steel','#aab0b4',side=(0,1,0),flip=True)
        for s in(1,-1):
            m.poly([(0,0),(.46,0),(.40,.30),(.20,.60),(0,.66)],.02,(a+.03,s*(w+.055),Z+.06),np.array([[1,0,0],[0,0,1],[0,-1,0]]).T,'paint',ye,.004); m.bolt((a+.08,s*(w+.066),Z+.14),(0,s,0),.011,'black',cap=True); m.bolt((a+.08,s*(w+.066),Z+.58),(0,s,0),.011,'black',cap=True)
            for i in(8,14): m.tube([(xs[i],s*(w+.01),0),(xs[i],s*(w+.01),zz[i]+.10)],.021,8,'steel','galv',split=[.1]); foot(m,xs[i],s*(w+.01),.1)
        for i in(8,14): m.tube([(xs[i],-w-.01,zz[i]-.035),(xs[i],w+.01,zz[i]-.035)],.018,8,'steel','galv')
        # climbing holds on the platform front, sand play panel below
        for i in range(5): m.beam((a+.0,-a+.05,.62+.0+i*.115),(a+.0,a-.05,.62+i*.115),.022,.108,LW,ch=.004) if i<0 else None
        for i in range(6): m.beam((-a+.05,a+.03,.45+.118*i),(a-.05,a+.03,.45+.118*i),.022,.112,LW,ch=.004,split=[.1,-.1])
        for i,(x,z) in enumerate([(-.4,.55),(.1,.62),(.42,.85),(-.15,.9),(-.45,1.05),(.25,1.1)]): m.ball((x,a+.055,z),.05,7,4,'rubber',[red,blue,ye][i%3],sc=(1,.55,.8))
    else: sweep(m,path,[(-w-.02,.17),(-w+.02,0),(w-.02,0),(w+.02,.17)],'steel','#dfe4e7'); sweep(m,path,[(-w-.02,.17),(-w+.02,-.01),(w-.02,-.01),(w+.02,.17)],'steel','#aab0b4',flip=True)
def stClimbNet(m):
    H=4.3; R=2.9; n=8; red='#a5352b'; lv=[.55,.95,1.35,1.75,2.15,2.55,2.95,3.3,3.62] if m.near else [.6,1.6,2.6]; k0=.0
    m.lathe([(.16,0),(.16,.02),(.085,.03),(.0835,.4),(.0835,H*.5),(.07,H*.5+.02),(.07,H-.02),(.05,H+.03),(0,H+.05)],14 if m.near else 4,st='steel',c='galv')
    if m.near:
        m.lathe([(.35,-.02),(.35,.012),(.33,.02),(0,.024)],18,st='conc',c='conc'); [m.bolt((.13*math.cos(a),.13*math.sin(a),.02),(0,0,1),.014) for a in np.arange(6)/6*2*pi]
        m.lathe([(.07,-.04),(.12,-.03),(.12,.03),(.07,.04)],14,(0,0,H-.08),st='steel',c='galv')
    A=np.arange(n)/n*2*pi+pi/n; r=.011 if m.near else .016
    pr=lambda a,z:V3((math.cos(a)*(R*(1-(z-.0)/(H-.08))**1.06+.05),math.sin(a)*(R*(1-z/(H-.08))**1.06+.05),z))
    sd=5 if m.near else 3
    for i,a in enumerate(A):
        zs=[.32]+lv+[H-.08] if m.near else [0,H-.1]
        m.rope([pr(a,z) for z in zs],r*1.25,sd,red)
        if m.near:
            e=pr(a,.02); f=pr(a,.32); m.lathe([(.16,-.02),(.16,.03),(.13,.045),(0,.05)],10,(e[0],e[1],0),st='conc',c='conc'); d=nrm(f-e); m.tube([e,e+d*.12],.007,5,'steel','galv'); m.tube([e+d*.10,e+d*.27],.015,6,'steel','galv'); m.tube([e+d*.27,e+d*.36],.007,5,'steel','galv')
            m.lathe([(.017,-.05),(.02,-.045),(.02,.045),(.015,.05)],6,f,d,'steel','galv')
        b=A[(i+1)%n]; mid=(a+b)/2 if b>a else (a+b+2*pi)/2
        for j,z in enumerate(lv):
            p,q=pr(a,z),pr(b,z); c=(p+q)/2; c[2]-=.02; 
            if m.near:
                m.rope([p,c,q],r,4,red); m.ball(p,.024,6,4,'rubber','black')
                if j and j<7: # vertical link rope making the mesh cells
                    c0=(pr(a,lv[j-1])+pr(b,lv[j-1]))/2; c0[2]-=.02; m.rope([c,c0],r*.9,4,red,var=0); m.ball(c,.021,6,3,'rubber','black')
                if j in(1,3,5): m.rope([p,V3((.08*math.cos(a),.08*math.sin(a),z+.10))],r*.95,4,red)
            else: m.rope([p,q],r,3,red)
        if m.near: # inner horizontal net ring
            for z in(1.35,2.15): m.rope([(pr(a,z)*[.5,.5,1]+[0,0,.05]),(pr(b,z)*[.5,.5,1]+[0,0,.05])],r*.9,4,red)
def stSeesaw(m):
    L=1.55; Zb=.52; LW=['w0','w1']
    m.beam((-L,0,Zb),(L,0,Zb),.13,.13,'w3',ch=.014,split=[.3,.6,1.3,-1.3,-.6,-.3])
    if m.near:
        for s in(1,-1): m.lathe([(.055,-.004),(.055,.012),(0,.02)],10,(s*L,0,Zb),(s,0,0),'rubber','black')
    # pivot
    for s in(1,-1):
        m.beam((0,s*.12,0),(0,s*.12,Zb+.02),.13,.09,'w3',up=(1,0,0) if 0 else (0,1,0),ch=.01,split=[.1])
        if m.near: m.lathe([(.05,0),(.05,.01),(.02,.02),(0,.022)],12,(0,s*.166,Zb-.02),(0,s,0),'steel','galv'); m.bolt((0,s*.186,Zb-.02),(0,s,0),.014)
    if m.near: m.tube([(0,-.17,Zb-.02),(0,.17,Zb-.02)],.022,10,'steel','galv'); m.box((.4,.42,.05),(0,0,.0),st='conc',c='conc',ch=.01); m.box((.2,.145,.012),(0,0,Zb-.072),st='steel',c='galv',ch=.002)
    for s in(1,-1):
        x=s*(L-.24); sd=[(-.17,-.10),(-.10,-.15),(.10,-.15),(.17,-.10),(.17,.10),(.10,.15),(-.10,.15),(-.17,.10)]
        m.poly(sd,.035,(x,0,Zb+.083),st='rubber',c='#9c3228',ch=.01)
        hx=s*(L-.56)
        if m.near:
            m.tube(fillet([(hx,-.17,Zb+.33),(hx,-.045,Zb+.33),(hx,-.045,Zb+.07)],.03,4),.0125,8,'steel','galv'); m.tube(fillet([(hx,.17,Zb+.33),(hx,.045,Zb+.33),(hx,.045,Zb+.07)],.03,4),.0125,8,'steel','galv'); m.tube([(hx,-.05,Zb+.33),(hx,.05,Zb+.33)],.0125,8,'steel','galv')
            for t in(1,-1): m.tube([(hx,t*.09,Zb+.33),(hx,t*.19,Zb+.33)],.018,8,'rubber','#c23a2c'); m.tube([(x-s*.05,0,Zb-.06),(x-s*.05,t*.0,Zb-.06)],.01) if 0 else None
            m.box((.12,.14,.008),(hx,0,Zb+.069),st='steel',c='galv',ch=.001); [m.bolt((hx+dx,t*.055,Zb+.073),(0,0,1),.009) for dx in(-.04,.04) for t in(1,-1)]; [m.bolt((x+dx,0,Zb+.101),(0,0,1),.011,'black',cap=True) for dx in(-.08,.08)]
            # half buried tyre
            tx=s*(L-.12); m.tube([(tx+.0+.25*math.cos(a),0,.0+.25*math.sin(a)) for a in np.linspace(0,pi,13)],.085,10,'rubber','rubber',caps=False); 
            for a in np.linspace(.12,pi-.12,15): m.box((.05,.13,.012),(tx+.333*math.cos(a),0,.333*math.sin(a)),rot('y',90-math.degrees(a)),st='rubber',c='#232427',ch=.003,skip='z-')
        else: m.box((.6,.17,.3),(s*(L-.12),0,.15),st='rubber',c='rubber',skip='z-'); m.box((.02,.36,.3),(hx,0,Zb+.2),st='steel',c='galv',skip='z-y+y-')
def cr(pts,n=4):
    """closed Catmull-Rom"""
    P=np.array(pts,float); o=[]
    for i in range(len(P)):
        a,b,c,d=P[i-1],P[i],P[(i+1)%len(P)],P[(i+2)%len(P)]
        for k in range(n): t=k/n; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o
def stSpring(m):
    RX=np.array([[1,0,0],[0,0,1],[0,-1,0]]).T; RXm=np.array([[1,0,0],[0,0,1],[0,1,0]]).T; blue='#2d6aa5'; ye='#e0ac20'
    horse=[(-.40,.50),(-.42,.62),(-.36,.71),(-.22,.70),(-.05,.655),(.08,.68),(.17,.80),(.22,.93),(.27,1.015),(.30,1.06),(.335,1.01),(.42,.95),(.505,.865),(.50,.81),(.44,.80),(.38,.835),(.35,.80),(.36,.68),(.35,.56),(.40,.46),(.37,.40),(.29,.42),(.22,.47),(.02,.45),(-.18,.46),(-.26,.42),(-.33,.39),(-.38,.42)]
    o=cr(horse,2) if m.near else horse[::2]
    for s in((1,-1) if m.near else (0,)):
        y=s*.105; m.poly(o,.022 if m.near else .21,(0,y,0),RX,'paint',blue,.005,crease=50)
        if m.near:
            mane=cr([(.06,.72),(.12,.86),(.19,.99),(.265,1.065),(.27,.99),(.235,.90),(.20,.80),(.15,.71)],2); m.poly(mane,.016,(0,y+s*.018,0),RX if s<0 else RXm,'paint',ye,.004,crease=50,back=False)
            sad=cr([(-.20,.70),(-.02,.655),(.0,.56),(-.09,.52),(-.20,.56)],2); m.poly(sad,.016,(0,y+s*.018,0),RX if s<0 else RXm,'paint','#a8352b',.004,crease=50,back=False); tail=cr([(-.36,.69),(-.45,.70),(-.52,.60),(-.50,.45),(-.45,.50),(-.43,.58),(-.385,.61)],2); m.poly(tail,.014,(0,y+s*.012,0),RX if s<0 else RXm,'paint',ye,.004,crease=50,back=False)
            m.lathe([(.022,0),(.022,.004),(.018,.007),(0,.009)],12,(.375,y+s*.011,.915),(0,s,0),'paint','white'); m.lathe([(.011,0),(.009,.005),(0,.006)],10,(.379,y+s*.019,.912),(0,s,0),'rubber','black'); m.lathe([(.007,0),(.006,.002),(0,.003)],8,(.475,y+s*.011,.86),(0,s,0),'rubber','black')
            for p in((-.28,.52),(.26,.54),(.10,.60)): m.bolt((p[0],y+s*.011,p[1]),(0,s,0),.014,'black',cap=True,seg=0)
            # handle and foot rest
            m.tube([(.20,y,.80),(.20,y+s*.17,.80)],.013,8,'steel','galv'); m.tube([(.20,y+s*.045,.80),(.20,y+s*.165,.80)],.0185,10,'rubber','#26272b'); m.lathe([(.026,-.006),(.026,.006),(0,.01)],10,(.20,y+s*.17,.80),(0,s,0),'rubber','#26272b'); m.lathe([(.03,0),(.03,.006),(.014,.008)],10,(.20,y+s*.011,.80),(0,s,0),'steel','galv')
            m.tube([(.10,y,.47),(.10,y+s*.15,.47)],.015,8,'steel','galv'); m.box((.09,.12,.016),(.10,y+s*.09,.487),st='rubber',c='#26272b',ch=.005)
    if m.near:
        m.surf(lambda u,v:(-.20+.24*u,(v-.5)*.25,.685+.05*(2*u-1)**2*(1 if u<.5 else .3)-.012*(2*v-1)**4),5,3,'rubber','#26272b',thick=.025)
        for x,z in((-.28,.52),(.26,.54),(.10,.60)): m.tube([(x,-.1,z),(x,.1,z)],.016,8,'steel','galv')
        m.box((.34,.19,.012),(-.02,0,.452),st='steel',c='galv',ch=.002); m.box((.30,.03,.06),(-.02,.075,.475),st='steel',c='galv',ch=.002); m.box((.30,.03,.06),(-.02,-.075,.475),st='steel',c='galv',ch=.002)
        N=6*9; m.tube([(-.02+.098*math.cos(2*pi*i/9),.098*math.sin(2*pi*i/9),.045+.39*np.interp(i/N,[0,.1,.9,1],[0,.06,.94,1])) for i in range(N+1)],.0135,5,'paint','#c8372a')
        m.lathe([(.14,.02),(.14,.034),(.115,.036),(.115,.05),(0,.052)],18,(-.02,0,0),st='steel',c='galv'); m.lathe([(.12,0),(.12,.014),(0,.015)],16,(-.02,0,.43),st='steel',c='galv'); [m.bolt((-.02+.128*math.cos(a),.128*math.sin(a),.034),(0,0,1),.01) for a in np.arange(4)/4*2*pi+.78]
        m.box((.42,.42,.04),(-.02,0,0),st='conc',c='conc',ch=.008)
    else: m.lathe([(.1,0),(.1,.43)],8,(-.02,0,0),st='paint',c='#7c2a22')
def stSandbox(m):
    A=1.5; h=.32; LW=['w0','w1','w2']; T=.12
    for k in range(4):
        q=np.eye(4); q[:3,:3]=rot('z',90*k); m.T=q
        if m.near:
            for j in range(2): m.beam((-A+(T if j else 0),-A+T/2,.08+j*.155),(A-(0 if j else T),-A+T/2,.08+j*.155),T,.15,['w7','w3'],ch=.02,split=[.15,-.15])
            for t in(-1,0,1): m.beam((-A-.022,-A+.047+(t+1)*.144,h+.02),(A+.022-.292,-A+.047+(t+1)*.144,h+.02),.138,.035,LW,ch=.006,split=[.2,-.2]) if t<1 and 1 else None
            for x in(-.8,0,.8): 
                m.tube([(x,-A-.035,-.05),(x,-A-.035,h-.03)],.035,8,'w7',(1,1,1)); m.bolt((x,-A-.07,.16),(0,-1,0),.011)
                for y in(.05,.1975): m.bolt((x,-A+y,h+.0375),(0,0,1),.007)
        else: m.box((2*A-.27,.27,h+.03),(-.135,-A+.135,h/2+.015),st='w0',c=np.ones(3),skip='z-x+')
    m.T=np.eye(4); I=A-.10; g=random.Random(5); heaps=[(-.55,.35,.24,.42),(.6,-.5,.15,.34),(.45,.65,.10,.3),(-.6,-.7,.08,.35)]; pits=[(.0,.1,.06,.3),(.9,.2,.05,.2),(-.1,-.7,.05,.22)]
    def z(x,y): 
        q=.17+.012*math.sin(5*x+1.3)*math.sin(4*y)+.007*math.sin(13*x+2)*math.cos(11*y+x*3)
        for a,b,c,r in heaps: d=math.hypot(x-a,y-b)/r; q+=c*max(0,1-d)**1.15 if d<1 else 0
        for a,b,c,r in pits: d=math.hypot(x-a,y-b)/r; q-=c*math.exp(-3*d*d)-.35*c*math.exp(-14*(d-1.05)**2)
        return q+.03*max(0,max(abs(x),abs(y))/I-.8)/.2
    n=26 if m.near else 4; P=[];N=[];U=[];F=[]
    X=np.linspace(-I,I,n+1); tri=lambda t:1-abs((t%2)-1)
    for i in range(n+1):
        for j in range(n+1): x,y=X[i],X[j]; P.append((x,y,z(x,y))); N.append((-(z(x+.02,y)-z(x-.02,y))/.04,-(z(x,y+.02)-z(x,y-.02))/.04,1)); U.append((.02+.96*tri(x/1.4+1),.02+.96*tri(y/1.4+1)))
    for i in range(n):
        for j in range(n): k=i*(n+1)+j; F+=[[k,k+n+1,k+n+2],[k,k+n+2,k+1]]
    U=np.array(U); m.add('stD',P,N,m.region('sand',U[:,0],U[:,1]),F,(1,.99,.97))
    if m.near:
        # bucket, sand cakes, shovel, sieve
        def bucket(p,c,tilt=None):
            T0=m.T; q=np.eye(4); q[:3,3]=p; q[:3,:3]=np.eye(3) if tilt is None else rot(*tilt); m.T=q
            m.lathe([(0,0),(.065,0),(.068,.006),(.088,.145),(.094,.145),(.094,.155),(.086,.155),(.064,.012),(0,.012)],16,st='paint',c=c); m.tube([(.092*math.cos(a),0.02*0,.148+.10*math.sin(a)) for a in np.linspace(0,pi,9)],.004,5,'paint','white'); m.T=T0
        bucket((.75,.95,z(.75,.95)-.015),'#c5362b'); bucket((-.95,-.1,z(-.95,-.1)+.075),'#2f77b5',('y',80))
        for x,y in((.25,-.25),(.42,-.15)): m.lathe([(.09,0),(.088,.01),(.066,.105),(.06,.115),(0,.118)],12,(x,y,z(x,y)-.01),st='conc',c='#d8be8e')
        p=V3((.62,-.48,z(.62,-.48)+.0)); d=nrm(V3((.5,.35,.75))); m.tube([p-d*.02,p+d*.20],.011,8,'paint','#e2b01e'); m.tube(arc(p+d*.21,.022,0,360,8),.006,5,'paint','#e2b01e'); m.box((.09,.075,.006),p-d*.05,np.stack(frame(d)[:3],1),st='paint',c='#e2b01e',ch=.002)
        for (x,y,c) in((-.2,.85,'#3a9a58'),(-.05,.95,'#d8702a')): m.lathe([(.055,0),(.058,.003),(.04,.045),(0,.05)],5,(x,y,z(x,y)),st='paint',c=c,crease=20)
def stCarousel(m):
    R=.95; red='#a8352b'; n=36 if m.near else 10; Zp=.14
    m.lathe([(R-.05,.05),(R-.005,.055),(R,.065),(R,Zp-.01),(R-.01,Zp),(R-.03,Zp+.002),(R-.031,Zp-.004),(.12,Zp-.004)] if m.near else [(R,.05),(R,Zp),(0,Zp)],n,st='steel',c='#c4c9cc')
    if m.near:
        for k in range(3): # raised chequer ribs
            for i in range(18+k*8): a=2*pi*i/(18+k*8)+k*.1; r=.42+k*.18; m.box((.055,.012,.004),(r*math.cos(a),r*math.sin(a),Zp-.002),rot('z',math.degrees(a)+(45 if i%2 else -45)),st='steel',c='#d8dcde',ch=.0015,skip='z-',ends=False)
        m.lathe([(R-.02,Zp-.001),(R-.02,Zp+.003),(R-.10,Zp+.003),(R-.10,Zp-.001)][::1],n,st='rubber',c='#2b2c30')
        m.lathe([(.35,0),(.35,.03),(.2,.05),(.12,.05)],18,st='steel',c='grey')
    m.lathe([(.075,Zp),(.075,Zp+.02),(.045,Zp+.03),(.045,.74),(.07,.76),(.07,.79),(0,.80)],14 if m.near else 4,st='steel',c='galv')
    W=[(.25*math.cos(a),.25*math.sin(a),.80) for a in np.arange(24 if m.near else 6)/(24 if m.near else 6)*2*pi]
    m.tube(W,.017,8,'steel','galv',closed=True,caps=False)
    if m.near:
        for i in range(4): a=i*pi/2; m.tube([(.05*math.cos(a),.05*math.sin(a),.775),(.25*math.cos(a),.25*math.sin(a),.80)],.012,7,'steel','galv')
    # bench ring in 4 segments with rails
    for k in range(4):
        a0,a1=k*90+12,k*90+78; ar=lambda r,z,q=10:[(r*math.cos(math.radians(a0+(a1-a0)*i/q)),r*math.sin(math.radians(a0+(a1-a0)*i/q)),z) for i in range(q+1)]
        if m.near:
            f=lambda u,v:((.56+.27*u)*math.cos(math.radians(a0+(a1-a0)*v)),(.56+.27*u)*math.sin(math.radians(a0+(a1-a0)*v)),.46); m.surf(f,2,10,'rubber','#2c5f96',thick=.03)
            B=ar(.88,.80); m.tube(fillet([(.88*math.cos(math.radians(a0)),.88*math.sin(math.radians(a0)),Zp)]+[B[0]],.01,1)+B[1:]+[(.88*math.cos(math.radians(a1)),.88*math.sin(math.radians(a1)),Zp)],.0175,8,'paint',red); m.tube(ar(.88,.62),.0135,8,'paint',red); 
            for t in(.12,.5,.88):
                a=math.radians(a0+(a1-a0)*t); q=lambda r,z:(r*math.cos(a),r*math.sin(a),z); m.tube(fillet([q(.60,Zp),q(.60,.415),q(.87,.415)],.05,3),.014,8,'steel','galv')
            for a in(a0,a1): a=math.radians(a); m.lathe([(.045,0),(.045,.006),(.02,.008)],10,(.88*math.cos(a),.88*math.sin(a),Zp),st='steel',c='galv')
        else:
            B=ar(.88,.80,2); m.tube([(B[0][0],B[0][1],Zp)]+B+[(B[-1][0],B[-1][1],Zp)],.02,3,'paint',red); f=lambda u,v:((.56+.27*u)*math.cos(math.radians(a0+(a1-a0)*v)),(.56+.27*u)*math.sin(math.radians(a0+(a1-a0)*v)),.46); m.surf(f,1,2,'rubber','#2c5f96')
def stClimbFrame(m):
    g='#2e7a4c'; ye='#dca41e'; W=.45; n=16 if m.near else 4; R=2.6; cx=1.55
    # arched ladder: two arcs with rungs, straight legs
    base=[]
    def pt(t):  # flat-topped arch
        a=pi*(1-t); return V3((cx*np.sign(math.cos(a))*abs(math.cos(a))**.8,0,2.15*abs(math.sin(a))**.62))
    ts=np.linspace(0,1,81); Q=np.array([pt(t) for t in ts]); cum=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]); L=cum[-1]
    at=lambda s:V3([np.interp(s,cum,Q[:,i]) for i in range(3)])
    N=26 if m.near else 5
    for s in(1,-1):
        m.tube([at(L*i/N)+V3((0,s*W,0)) for i in range(N+1)],.024,10,'paint',g)
        for e in(1,-1):
            foot(m,e*cx,s*W,.14)
            if m.near: m.lathe([(.055,.02),(.055,.028),(.028,.032),(.028,.05)],12,(e*cx,s*W,0),st='steel',c='galv')
    k=19 if m.near else 7
    for i in range(k):
        q=at(.3+(L-.6)*i/(k-1)); m.tube([q-V3((0,W,0)),q+V3((0,W,0))],.0165,8,'steel' if q[2]>1.8 else 'paint','galv' if q[2]>1.8 else ye,caps=False)
        if m.near:
            for s in(1,-1): m.tube([q+V3((0,s*(W-.045),0)),q+V3((0,s*(W-.018),0))],.0225,8,'rubber','black'); m.bolt(q+V3((0,s*(W+.022),0)),(0,s,0),.010,'black',cap=True)
    if m.near:
        # hanging rings and a climbing rope on a side gantry
        m.tube(fillet([(.35,W,2.12),(.35,1.55,2.12),(.35,1.55,0)],.18,5),.024,10,'paint',g); m.tube(fillet([(-.55,W,2.12),(-.55,1.55,2.12),(-.55,1.55,0)],.18,5),.024,10,'paint',g); m.tube([(-.55,1.40,2.12),(.35,1.40,2.12)],.02,8,'paint',g)
        for x in(.35,-.55): foot(m,x,1.55,.14)
        m.tube([(-.55,1.55,.9),(.35,1.55,.9)],.0165,8,'steel','galv'); m.tube([(-.55,1.55,1.35),(.35,1.55,1.35)],.0165,8,'steel','galv')
        for y in(.85,1.13):
            m.box((.9,.04,.04),(-.1,y,2.12),st='paint',c=g,ch=.004) if y<1 else m.tube([(-.55,y,2.12),(.35,y,2.12)],.018,8,'paint',g)
        for x in(-.35,.15): m.chain((x,.85,2.1),(x,.85,1.62),.03); m.tube([(x+.0,.85+.075*math.cos(a),1.545+.075*math.sin(a)) for a in np.arange(14)/14*2*pi],.012,7,'steel','galv',closed=True,caps=False)
        m.rope([(-.1,1.13,2.1),(-.1,1.13,1.2),(-.09,1.14,.35)],.015,7,'ropebeige'); [m.ball((-.1,1.13,z),.035,8,5,'rope','ropebeige') for z in(1.7,1.25,.8,.36)]
def log(m,p,r,h,st='w7',c=(1,1,1),n=14):
    n=n if m.near else 6; m.lathe([(r*1.02,-.03),(r,.12),(r*.985,h-.02),(r*.94,h)] if m.near else [(r,0),(r,h)],n,p,st=st,c=np.array(c,float)*np.ones(3),uscale=.3)
    # vertical grain: overwrite uv with u along z
    V,N,U,F,c_,a=m.b['st'][-1]
    for i in range(1,(3 if m.near else 1)+1):
        V,N,U,F,c_,a=m.b['st'][-i]; an=np.arctan2(V[:,1]-p[1],V[:,0]-p[0]); y,hh=STRIP[st]; t=1-np.abs((an+pi)/pi-1); m.b['st'][-i]=(V,N,np.stack([V[:,2]*PXM+hash(p)%97/97,(y+3+t*(hh-6))/1024],-1),F,c_,a)
    A=np.arange(n)/n*2*pi; P=[(p[0],p[1],h)]+[(p[0]+r*.94*math.cos(a),p[1]+r*.94*math.sin(a),h) for a in A]; P=np.array(P)
    if not m.near: P[1:,:2]=V3(p)[:2]+(P[1:,:2]-V3(p)[:2])/.94
    U=np.array([(.45,.52)]+[(.45+.45*math.cos(a),.52+.45*math.sin(a)) for a in A]); m.add('stD',P,[(0,0,1)]*(n+1),m.region('endgrain',U[:,0],U[:,1]),[[0,1+i,1+(i+1)%n] for i in range(n)],(.86,.84,.80))
def stBalance(m):
    # beam, stumps, rope walk, along x (5.6 m)
    for x in(-2.55,-.75): log(m,(x,-.0,0),.11,.40)
    m.tube([(-2.85,0,.47),(-.45,0,.47)],.095,14 if m.near else 5,'w7',(1.,1,1),split=[.15,.45,-.45,-.15])
    if m.near:
        for x in(-2.55,-.75): m.tube([(x-.03,0,.47),(x+.03,0,.47)],.099,14,'steel','galv'); [m.box((.05,.008,.2),(x,s*.105,.38),st='steel',c='galv',ch=.001) for s in(1,-1)]; [m.bolt((x,s*.112,.32),(0,s,0),.011) for s in(1,-1)]
    for i,(x,y,r,h) in enumerate(((-.05,.16,.13,.34),(.36,-.14,.15,.46),(.78,.18,.12,.28),(1.17,-.10,.14,.40))): log(m,(x,y,0),r,h)
    for s in(-1,1):
        for x in(1.62,2.8):
            if s==1 or 1: log(m,(x,s*.0+(.0 if s<0 else .0),0),.085,1.25) if s<0 else None
    if m.near:
        n=10; m.tube([(1.62+1.18*i/n,0,.34-.045*math.sin(pi*i/n)) for i in range(n+1)],.024,8,'rope','ropebeige',caps=False); m.tube([(1.62+1.18*i/n,0,1.12-.07*math.sin(pi*i/n)) for i in range(n+1)],.013,7,'rope2','ropebeige',caps=False)
        for x in(1.62,2.8):
            for z in(.34,1.12): m.tube([(x,0,z-.03),(x,0,z+.03)],.092,14,'steel','galv',caps=False); m.bolt((x+(.09 if x>2 else -.09),0,z),(1 if x>2 else -1,0,0),.011)
    else: m.rope([(1.62,0,.32),(2.8,0,.32)],.024); m.rope([(1.62,0,1.08),(2.8,0,1.08)],.014)
def stPlayhouse(m):
    L,W,H=.80,.62,1.18; LW=['w0','w1','w2']; ch=.004; red='#a63a2c'; gr='#38705a'
    if not m.near:
        for s in(1,-1): m.box((2*L,.03,H),(0,s*W,H/2+.05),st='w1',c=np.ones(3),skip='z-z+')
        m.box((.03,2*W,H),(-L,0,H/2+.05),st='w2',c=np.ones(3),skip='z-z+'); [m.box((.03,.38,H),(L,s*.43,H/2+.05),st='w2',c=np.ones(3),skip='z-z+y+y-') for s in(1,-1)]
        for s in(1,-1):
            m.box((.52,.02,.36),(0,s*(W+.012),.86),st='rubber',c='#1a1712',skip='z-'); m.box((.62,.03,.05),(0,s*(W+.02),.69),st='paint',c='white'); m.box((.62,.03,.05),(0,s*(W+.02),1.06),st='paint',c='white')
            for t in(1,-1): m.box((.21,.03,.4),(t*.42,s*(W+.02),.86),st='paint',c=gr)
            for t in(-1,-.5,0,.5,1): m.box((2*L,.012,.012),(0,s*(W+.018),.62+t*.96/2),st='w3',c=np.ones(3)*.35,skip='x+x-y-y+') if 0 else None
        for x in(-L,L): P=[(x,-W,H+.05),(x,W,H+.05),(x,0,H+.62)]; n=(np.sign(x),0,0); m.add('st',P,[n]*3,m.uv('w1',[0,1,.5],[0,0,.1]),[[0,1,2]],(1,1,1),two=True)
        for s in(1,-1): P=[(-L-.15,s*(W+.18),H-.10),(L+.15,s*(W+.18),H-.10),(L+.15,0,H+.66),(-L-.15,0,H+.66)]; m.add('st',P,[(0,s*.76,.65)]*4,m.uv('paint',[0,2,2,0],[0,0,.2,.2]),[[0,1,2],[0,2,3]],K(red),two=True)
        return
    for sx in(1,-1):
        for sy in(1,-1): m.beam((sx*L,sy*W,0),(sx*L,sy*W,H+.04),.08,.08,LW,ch=.008,split=[.12,-.1])
    m.box((2*L,2*W,.05),(0,0,.05),st='w1',c=np.ones(3)*.8,skip='z-') 
    for i in range(9): m.beam((-L+.04,-W+.07+i*.138,.085),(L+.1,-W+.07+i*.138,.085),.13,.022,LW,ch=ch,split=[.1,-.25])
    nb=9; bh=H/nb
    def wall(p,d,ln,holes,out):
        """horizontal boards from p along d; holes=[(u0,u1,row0,row1)]"""
        p,d,out=V3(p),V3(d),V3(out)
        for i in range(nb):
            seg=[(0,ln)]
            for u0,u1,r0,r1 in holes:
                if r0<=i<r1: seg=[(a,u0) for a,b in seg if u0-a>.02]+[(u1,b) for a,b in seg if b-u1>.02]
            for a,b in seg: z=.09+bh*(i+.5); m.beam(p+d*a+V3((0,0,z)),p+d*b+V3((0,0,z)),.022,bh-.004,LW,ch=.006,split=[.1,-.1] if b-a>.5 else None); [m.bolt(p+d*t+out*.0115+V3((0,0,z)),out,.0055,'galv',seg=0) for t in((a+.03),(b-.03))] if 1 else None
    wall((-L,W+.035,0),(1,0,0),2*L,[(.5,1.1,4,7)],(0,1,0)); wall((-L,-W-.035,0),(1,0,0),2*L,[(.5,1.1,4,7)],(0,-1,0)); wall((-L-.035,-W,0),(0,1,0),2*W,[(.42,.82,4,7)],(-1,0,0)); wall((L+.035,-W,0),(0,1,0),2*W,[(.38,.90,0,9)],(1,0,0))
    # window frames, shutters, sill
    for s in(1,-1):
        y=s*(W+.05); z0,z1=.09+bh*4,.09+bh*7; x0,x1=-L+.5,-L+1.1
        for a,b in(((x0-.03,y,z0),(x1+.03,y,z0)),((x0-.03,y,z1),(x1+.03,y,z1)),((x0,y,z0),(x0,y,z1)),((x1,y,z0),(x1,y,z1))): m.beam(a,b,.03,.05,'paint','white',up=(0,0,1) if a[2]==b[2] else (1,0,0),ch=.004)
        m.beam(((x0+x1)/2,y-.01*s,z0),((x0+x1)/2,y-.01*s,z1),.02,.025,'paint','white',up=(1,0,0)); m.beam((x0,y-.01*s,(z0+z1)/2),(x1,y-.01*s,(z0+z1)/2),.02,.025,'paint','white')
        for t in(1,-1): 
            xs=x0-.15 if t<0 else x1+.15; m.box((.21,.018,z1-z0),(xs,y+s*.004,(z0+z1)/2),st='paint',c=gr,ch=.005); [m.box((.17,.012,.03),(xs,y+s*.016,(z0+z1)/2+d),st='paint',c=gr,ch=.003) for d in(-.13,.13)]; [m.bolt((xs+t*-.09,y+s*.014,(z0+z1)/2+d),(0,s,0),.007,'galv') for d in(-.13,.13)]
        m.beam((x0-.06,y+s*.03,z0-.035),(x1+.06,y+s*.03,z0-.035),.10,.022,LW,ch=.005)
    for y in(-W+.38,-W+.90): m.beam((L+.05,y,.09),(L+.05,y,H+.09),.03,.05,'paint','white',up=(0,1,0),ch=.004)
    m.beam((L+.05,-W+.355,H-.0),(L+.05,-W+.925,H-.0),.03,.05,'paint','white',ch=.004)
    # gables
    for x in(-L-.035,L+.035):
        gable(m,x,H+.09,2*W+.04,.56,5,LW)
        m.lathe([(.07,0),(.07,.012),(.05,.014),(.05,.004),(0,.004)],14,(x+np.sign(x)*.011,-0,H+.28),(np.sign(x),0,0),'paint','#dba51e')
    # roof boards
    for s in(1,-1):
        e=V3((0,s*(W+.20),H-.07)); r=V3((0,0,H+.72)); d=nrm(r-e); ln=np.linalg.norm(r-e); nup=nrm(V3((0,s*(r-e)[2],abs((r-e)[1])))); n=8
        for i in range(n): q=e+d*ln*(i+.5)/n+nup*.03; m.beam(q-V3((L+.17,0,0)),q+V3((L+.17,0,0)),ln/n+.025,.018,'paint',red,up=nup-d*.14,ch=.004,split=[.2,-.2],var=.09)
        for x in(-L-.09,0,L+.09): m.beam(e+V3((x,0,0)),r+V3((x,0,-.01)),.04,.06,LW,up=nup)
        m.beam((-L-.18,s*.035,H+.755),(L+.18,s*.035,H+.755),.10,.016,'paint',red,up=(0,s*.7,1),ch=.004)
    # bench + table inside, counter outside
    m.box((.26,2*W-.1,.03),(-L+.2,0,.38),st='w1',c=np.ones(3),ch=.006); [m.box((.2,.03,.28),(-L+.2,y,.23),st='w2',c=np.ones(3),ch=.004) for y in(-.4,.4)]
def stTableTennis(m):
    L,W,H=2.74,1.525,.76; c='conc'
    m.box((L,W,.08),(0,0,H-.041),st='conc',c='conc',ch=.012); 
    e=.012; m.quad([(-L/2+e,W/2-e,H),(-L/2+e,-W/2+e,H),(L/2-e,-W/2+e,H),(L/2-e,W/2-e,H)] if 0 else [(-L/2+e,-W/2+e,H),(L/2-e,-W/2+e,H),(L/2-e,W/2-e,H),(-L/2+e,W/2-e,H)],'ttop')
    if m.near:
        for s in(1,-1):
            RX=np.array([[0,1,0],[0,0,1],[1,0,0]]).T
            prof=[(-.62,0),(.62,0),(.62,.07)]+[(.42+.2*math.cos(a)*.4,.07+.0+.25*math.sin(a)) for a in np.linspace(.4,1.4,4)]+[(.40,.45),(.44,.56),(.54,.64),(.54,.68),(-.54,.68),(-.54,.64),(-.44,.56),(-.40,.45)]+[(-.42-.2*math.cos(a)*.4,.07+.25*math.sin(a)) for a in np.linspace(1.4,.4,4)]+[(-.62,.07)]
            m.poly(prof,.14,(s*.82,0,0),RX,'conc','conc',.014)
        m.box((1.5,.12,.10),(0,0,.42),st='conc',c='conc',ch=.012)
        # perforated steel net
        y0=W/2+.10; m.box((.006,2*y0,.135),(0,0,H+.09),st='steel',c='#d0d5d8',ch=.001); m.tube([(0,-y0,H+.16),(0,y0,H+.16)],.009,8,'steel','galv')
        for i in range(30):
            y=-y0+.06+i*(2*y0-.12)/29
            for k,z in enumerate((.05,.085,.12)):
                for s in(1,-1): q=.009; yy=y+(.0225 if k%2 else 0); m.lathe([(q,0),(0,.0001)],5,(s*.0032,min(yy,y0-.03),H+z),(s,0,0),'rubber','#1c1d1f',ao=.2)
        for s in(1,-1): m.box((.05,.012,.2),(0,s*(W/2+.008),H-.0),st='steel',c='galv',ch=.002); m.bolt((0,s*(W/2+.014),H-.05),(0,s,0),.012); [m.box((.05,.06,.012),(0,s*(W/2-.12+.0),H+.016),st='steel',c='galv',ch=.002)]; m.bolt((0,s*(W/2-.12),H+.022),(0,0,1),.01)
    else:
        for s in(1,-1): m.box((.14,.95,.7),(s*.82,0,.35),st='conc',c='conc',skip='z-z+')
        m.quad([(0,-.86,H),(0,.86,H),(0,.86,H+.15),(0,-.86,H+.15)],'board',K('galv')); q=m.b['stD'].pop(); m.add('st',q[0],q[1],m.uv('steel',q[0][:,1],q[0][:,2]),q[3],K('galv'),two=True)
def netquad(m,a,b,c,d,nu,nv,sag=0,sn=(0,0,-1),cell=.12):
    """net patch grid a-b bottom, d-c top; every patch shows up to 8x8 meshes"""
    a,b,c,d=map(V3,(a,b,c,d)); lu=(np.linalg.norm(b-a)+np.linalg.norm(c-d))/2; lv=(np.linalg.norm(d-a)+np.linalg.norm(c-b))/2; cu,cv=max(1,round(lu/nu/cell)),max(1,round(lv/nv/cell)); cu,cv=min(cu,8),min(cv,8); n=nrm(np.cross(b-a,d-a)); f=lambda u,v:(a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v+V3(sn)*sag*16*u*(1-u)*v*(1-v)
    for i in range(nu):
        for j in range(nv): P=[f((i+x)/nu,(j+y)/nv) for x,y in((0,0),(1,0),(1,1),(0,1))]; m.quad(P,'net',(1,1,1),uv=((0,cv/8),(cu/8,cv/8),(cu/8,0),(0,0)),n=n,ao=.35)
def stGoal(m):
    W=3.66; H=2.44; D0,D1=.9,2.0; r=.055; x=D1/2; n=16 if m.near else 4   # opening at +x
    if m.near:
        m.tube(fillet([(x,-W-r,0),(x,-W-r,H+r),(x,W+r,H+r),(x,W+r,0)],.03,1),r,n,'paint','#eceee9')
        for s in(1,-1):
            m.lathe([(.075,.0),(.075,.02),(.058,.025)],14,(x,s*(W+r),0),st='rubber',c='black',crease=20); y=s*(W+r)
            m.tube(fillet([(x-.02,y,H+r),(x-D0,y,H+r-.02),(x-D1,y,.03)],.16,5),.021,8,'steel','galv'); m.tube(fillet([(x-.03,y,.03),(x-D1,y,.03)],.05,2),.02,8,'steel','galv')
            m.box((.12,.07,.07),(x-.04,y,H+r-.01),st='steel',c='galv',ch=.008); m.bolt((x-.06,y+s*.036,H+r),(0,s,0),.011); m.box((.12,.07,.06),(x-.05,y,.03),st='steel',c='galv',ch=.008)
            for z in np.arange(.2,2.4,.24): m.box((.02,.02,.025),(x-.055,s*(W-.0),z),st='rubber',c='#dfe0da',ch=.003,ends=False)
        m.tube([(x-D1,-W-r,.03),(x-D1,W+r,.03)],.02,8,'steel','galv',split=[1,3,5]); m.tube([(x-D0,-W-r,H+r-.02),(x-D0,W+r,H+r-.02)],.012,6,'steel','galv')
        for y in np.arange(-3.5,3.6,.35): m.box((.02,.025,.02),(x-.055,y,H-.0+.03),st='rubber',c='#dfe0da',ch=.003,ends=False)
        for y in(-2.4,0,2.4): m.tube(fillet([(x-D1-.03,y,-.0),(x-D1-.03,y,.07),(x-D1+.05,y,.07),(x-D1+.05,y,0)],.03,3),.008,6,'steel','galv')
        nets=(8,1,3)
    else:
        m.tube([(x,-W-r,0),(x,-W-r,H+r),(x,W+r,H+r),(x,W+r,0)],r,4,'paint','#eceee9',caps=False); [m.tube([(x,s*(W+r),H),(x-D0,s*(W+r),H),(x-D1,s*(W+r),.02)],.022,3,'steel','galv',caps=False) for s in(1,-1)]; nets=(8,1,3)
    a=nets[0] if m.near else 7
    netquad(m,(x-D0,W,H+.02),(x-D0,-W,H+.02),(x-.05,-W,H+.03),(x-.05,W,H+.03),a,1,.0); netquad(m,(x-D1,W,.04),(x-D1,-W,.04),(x-D0,-W,H+.02),(x-D0,W,H+.02),a,3 if m.near else 2,.10,(1,0,.1))
    for s in(1,-1): y=s*W; netquad(m,(x-D1,y,.04),(x-.05,y,.04),(x-.05,y,H+.02),(x-D0,y,H+.02),2 if m.near else 1,3 if m.near else 1,.04,(0,s,0))
def stBasket(m):
    # board faces +x, pole behind (-x)
    px=-1.2; bx=0.; anth='#3b4a52'
    m.tube([(px,0,0),(px,0,3.35)],.07,16 if m.near else 4,'steel','galv',split=[.15,2.5,3.]); foot(m,px,0,.3)
    if m.near:
        m.lathe([(.16,.02),(.16,.035),(.075,.04),(.075,.10)],16,(px,0,0),st='steel',c='galv'); [m.bolt((px+.125*math.cos(a),.125*math.sin(a),.035),(0,0,1),.014) for a in np.arange(4)/4*2*pi+.78]
        m.tube([(px,0,.35),(px,0,1.9)],.10,16,'rubber','#2c5f96'); m.lathe([(.078,0),(.07,.03),(0,.04)],16,(px,0,3.35),st='rubber',c='black')
        for z in(2.9,3.25): m.beam((px,0,z),(bx-.06,0,z+.0),.05,.07,'steel','galv',split=[.12,-.1],ch=.006)
        m.beam((px,0,2.35),(bx-.35,0,2.88),.04,.05,'steel','galv',ch=.004); 
        for s in(1,-1): m.beam((bx-.045,s*.35,2.75),(bx-.045,s*.35,3.65),.04,.04,'steel','galv',up=(1,0,0),ch=.003); m.tube([(px+.02,s*.05,3.27),(bx-.05,s*.60,3.62)],.014,7,'steel','galv')
        for z in(2.9,3.25): m.beam((bx-.045,-.4,z),(bx-.045,.4,z),.04,.05,'steel','galv',ch=.003); [m.bolt((bx+.013,s*.35,z),(1,0,0),.012) for s in(1,-1)]
        m.box((.026,1.5,.9),(bx-.012,0,3.27),st='paint',c='#e6e6df',ch=.004)
    else: m.beam((px,0,3.1),(bx,0,3.1),.05,.35,'steel','galv',ends=False); m.box((.026,1.5,.9),(bx-.012,0,3.27),st='paint',c='#e6e6df')
    m.plate((bx+.0012,0,3.27),1.48,.88,'board',(1,0,0))
    rz=3.05; R=.228; cx=bx+.15+R
    m.tube([(cx+R*math.cos(a),R*math.sin(a),rz) for a in np.arange(24 if m.near else 6)/(24 if m.near else 6)*2*pi],.0105,8 if m.near else 3,'paint','#d6541f',closed=True,caps=False)
    if m.near:
        m.box((.012,.22,.16),(bx+.008,0,rz-.03),st='paint',c='#d6541f',ch=.002); [m.bolt((bx+.014,y,rz-.03+z),(1,0,0),.01) for y in(-.08,.08) for z in(-.05,.05)]
        for s in(1,-1): m.tube([(bx+.01,s*.08,rz-.005),(cx-R*.75,s*R*.66,rz-.004)],.0085,7,'paint','#d6541f'); m.tube([(bx+.01,s*.05,rz-.09),(cx-R*.9,s*R*.42,rz-.01)],.0075,7,'paint','#d6541f')
        for i in range(12): a=2*pi*(i+.5)/12; m.tube([(cx+R*math.cos(a),R*math.sin(a),rz-.008),(cx+(R-.004)*math.cos(a),(R-.004)*math.sin(a),rz-.032)],.0035,4,'steel','galv')
    n=16 if m.near else 5; P=[];N=[];U=[];F=[]; pr=[(R*.985,-.028),(R*.80,-.16),(R*.66,-.30),(R*.63,-.42)] if m.near else [(R,-.02),(R*.63,-.42)]
    for k,(r,z) in enumerate(pr):
        for i in range(n+1): a=2*pi*i/n; P.append((cx+r*math.cos(a),r*math.sin(a),rz+z)); N.append((math.cos(a),math.sin(a),-.2)); U.append((i/n,k/(len(pr)-1)))
    for k in range(len(pr)-1):
        for i in range(n): j=k*(n+1)+i; F+=[[j,j+n+1,j+n+2],[j,j+n+2,j+1]]
    U=np.array(U); m.add('stA',P,N,m.region('bnet',U[:,0],U[:,1]),F,(1,1,1))
ALL=[stSwing,stNestSwing,stSlideTower,stClimbNet,stSeesaw,stSpring,stSandbox,stCarousel,stClimbFrame,stBalance,stPlayhouse,stTableTennis,stGoal,stBasket]
