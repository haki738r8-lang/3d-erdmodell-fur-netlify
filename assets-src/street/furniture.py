from lib import *
from lib import C as K
from play import sweep,arc,fillet,foot,cr,log
import bpy
pi=math.pi; ANTH='#3d4347'
RXZ=np.array([[1,0,0],[0,0,1],[0,-1,0]]).T; RYZ=np.array([[0,1,0],[0,0,1],[1,0,0]]).T
def ph(m,name,keep,ratio,quad,tf,lampmat=None):
    """Poly Haven model: join, decimate, move its uv into one half of st_ph"""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE,f'ph/{name}/{name}.gltf'))
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH' or not keep(o.name): continue
        r=ratio(o.name) if callable(ratio) else ratio
        if r==0: continue
        bpy.context.view_layer.objects.active=o; w=o.modifiers.new('w','WELD'); w.merge_threshold=1e-5; d=o.modifiers.new('d','DECIMATE'); d.ratio=r; me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); uv=me.uv_layers[0].data; mw=np.array(o.matrix_world); buf={}
        co=[tuple(v.co) for v in me.vertices]; cn=me.corner_normals
        for t in me.loop_triangles:
            mt=me.materials[t.material_index].name if me.materials else ''; k='lampF' if lampmat and any(q in mt for q in lampmat) else 'stPH'; b=buf.setdefault(k,([],[],[]))
            for l,v in zip(t.loops,t.vertices): b[0].append(co[v]); b[1].append(tuple(cn[l].vector)); b[2].append(tuple(uv[l].uv))
        for k,(P,N,U) in buf.items():
            P=np.array(P)@mw[:3,:3].T+mw[:3,3]; N=np.array(N)@mw[:3,:3].T; P,N=tf(P,N); U=np.array(U); U[:,1]=1-U[:,1]; U=np.clip(U,.002,.998); U[:,0]=(U[:,0]+quad)/2; m.add(k,P,N,U,np.arange(len(P)).reshape(-1,3),(1,1,1),.6)
def stHydrant(m):
    if not m.near:
        c='#b23a2c'; m.lathe([(.12,0),(.085,.05),(.085,.52),(.12,.56),(.11,.70),(.05,.80),(.02,.88),(0,.89)],10,st='paint',c=c); m.lathe([(.10,0),(.10,.06),(0,.08)],10,(.08,0,.50),(1,0,0),'paint',c); m.lathe([(.05,0),(.045,.07),(0,.08)],6,(0,.09,.62),(0,1,0),'paint',c); m.lathe([(.05,0),(.045,.07),(0,.08)],6,(0,-.09,.62),(0,-1,0),'paint',c); return
    def tf(P,N): P=P.copy(); P[:,0]+=.3; Q=P.copy(); Q[:,0],Q[:,1]=-P[:,1],P[:,0]; M_=N.copy(); M_[:,0],M_[:,1]=-N[:,1],N[:,0]; return Q*1.12,M_
    r=(lambda n: .035 if 'chain' in n else .020 if n=='fire_hydrant' else .05) if m.near else (lambda n: 0 if 'chain' in n else .0012 if n=='fire_hydrant' else .003)
    ph(m,'fire_hydrant',lambda n:'aged' not in n,r,0,tf)
    if m.near: m.lathe([(.26,-.02),(.26,.012),(.24,.02),(0,.022)],16,st='conc',c='conc')
def stLampOld(m):
    if not m.near:
        b='#2a2c2e'; m.lathe([(.16,0),(.14,.12),(.09,.38),(.045,.55),(.035,2.9),(.06,3.1),(.03,3.2)],10,st='iron',c=b); m.box((.03,.70,.03),(0,0,2.78),st='iron',c=b)
        m.lathe([(.10,3.24),(.175,3.60)],4,st='iron',c=b,mat='lampF',phase=pi/4); m.lathe([(.23,3.60),(.10,3.78),(.05,3.92),(0,4.02)],4,st='iron',c=b,phase=pi/4); return
    s=1.04; ph(m,'street_lamp_01',lambda n:True,.0425 if m.near else .0045,1,lambda P,N:(P*s,N),['glass','bulb'])
    if m.near: m.lathe([(.30,-.02),(.30,.012),(.28,.02),(0,.022)],16,st='conc',c='conc')
def stLampModern(m):
    H=6.; c='#4a5054'
    m.lathe([(.084,-.02),(.084,1.15),(.066,1.2),(.040,H-.05),(.0,H-.045)] if m.near else [(.084,0),(.04,H)],16 if m.near else 5,st='steel',c='#a9b0b3')
    if m.near:
        m.lathe([(.22,-.02),(.22,.012),(.2,.02),(0,.022)],16,st='conc',c='conc'); m.lathe([(.10,.0),(.10,.03),(.086,.05)],16,st='rubber',c='black')
        m.surf(lambda u,v:(.0855*math.cos((u-.5)*1.15+pi/2),.0855*math.sin((u-.5)*1.15+pi/2),.62+.36*v),5,1,'steel','#9ba2a6'); 
        for z in(.61,.99): m.surf(lambda u,v:(.0858*math.cos((u-.5)*1.2+pi/2),.0858*math.sin((u-.5)*1.2+pi/2),z+.008*v),5,1,'rubber','black')
        m.bolt((0,.086,.70),(0,1,0),.012); m.plate((0,.0862,1.4),.05,.05,'warn',(0,1,0),off=-.006)
        m.lathe([(.07,2.38),(.072,2.39),(.072,2.44),(.07,2.45)],16,st='rubber',c='#e6e6df')
    m.tube(fillet([(0,0,H-.35),(0,0,H+.02),(.75,0,H+.10)],.16,6) if m.near else [(0,0,H-.1),(.75,0,H+.1)],.030,10,'steel','#a9b0b3',caps=False)
    if m.near: m.lathe([(.046,H-.40),(.05,H-.39),(.05,H-.30),(.032,H-.28)],14,st='steel',c='#a9b0b3')
    d=nrm(V3((.75,0,.08))); up=V3((-d[2],0,d[0])); o=V3((.72,0,H+.098)); R=np.stack([d,(0,1,0),up],1); L=.62
    if m.near:
        W=lambda t:.075+.085*max(0,min(1,t/.22))**.7-.03*max(0,(t-.75)/.25)**2; Z=lambda t:.035+.035*max(0,math.sin(pi*min(1,t*1.2+.1)))**.8*(1-.55*t)
        T=np.linspace(0,1,13); prof=[]
        P=[];nq=9
        f=lambda u,v:tuple(o+R@V3((u*L,W(u)*math.sin((v-.5)*pi)*1.0,Z(u)*math.cos((v-.5)*pi)**.75 if 0<v<1 else 0)))
        m.surf(f,14,nq,'paint',c); pts=[(t*L,W(t)) for t in T]+[(t*L,-W(t)) for t in T[::-1]]; m.poly(pts,.022,o-up*.011,R,'paint',c,.004)
        for i in range(7): t=.28+i*.07; m.box((.008,W(t)*1.3,.014),o+R@V3((t*L,0,Z(t)+.004)),R,'paint',c,.001,ends=False)
        m.lathe([(.032,-.03),(.04,-.02),(.04,.10),(.036,.11)],12,o-d*.02,d,'steel','#a9b0b3')
        g=[(.22*L,.09),(.24*L,.10),(.90*L,.10),(.92*L,.09),(.92*L,-.09),(.90*L,-.10),(.24*L,-.10),(.22*L,-.09)]; m.poly(g,.006,o-up*.0245,R,'paint',(1,1,1),0,mat='lampF')
        for s in(1,-1): m.bolt(o+R@V3((.18*L,s*.07,-.022)),-up,.008)
    else: m.box((L,.28,.07),o+R@V3((L/2,0,0)),R,'paint',c); m.quad([o+R@V3(q) for q in((.14,-.1,-.037),(.57,-.1,-.037),(.57,.1,-.037),(.14,.1,-.037))],'signP',mat='lampF',n=-up)
def slatbench(m,back):
    L=1.8; teak='w6'; W=np.ones(3)
    if not m.near:
        m.box((.44,L,.04),(.0,0,.445),st=teak,c=W,skip='')
        for s in(1,-1): m.box((.40,.05,.43),(0,s*.62,.215),st='iron',c=K(ANTH),skip='z+z-')
        if back: R=np.stack([(-.26,0,.96),(0,1,0),(-.96,0,-.26)],1); m.box((.34,L,.035),(-.265,0,.69),R,teak,W)
        return
    xs=np.linspace(-.19,.20,5)
    zf=lambda x:.445+(.05*max(0,(x+.02)/.24)**2*-1 if 1 else 0)
    for x in xs: m.beam((x,-L/2,zf(x)),(x,L/2,zf(x)),.078,.038,teak,W,ch=.008,up=(.35*max(0,x),0,1))
    if back:
        for i in range(4): h=.54+.098*i; x=-.225-.26*(h-.5); m.beam((x,-L/2,h),(x,L/2,h),.030,.080,teak,W,ch=.008,up=(-.26,0,.96))
    for s in(1,-1):
        y=s*.64
        o=cr([(-.23,0),(-.16,0),(-.135,.05),(-.10,.20),(-.03,.31),(.06,.31),(.115,.2),(.135,.05),(.16,0),(.24,0),(.24,.018),(.19,.045),(.175,.12),(.16,.26),(.17,.36),(.23,.40),(.225,.42),(.0,.424),(-.21,.424),(-.23,.40),(-.17,.36),(-.17,.22),(-.19,.09),(-.23,.03)],1)
        m.poly(o,.045,(0,y,0),RXZ,'iron',ANTH,.007,crease=50)
        for x in(-.2,.2): m.bolt((x,y+.0,.02),(0,0,1),.010,seg=0)
        if back:
            b=cr([(-.235,.38),(-.17,.38),(-.17,.44),(-.20,.52),(-.285,.86),(-.30,.90),(-.335,.90),(-.335,.86),(-.255,.52),(-.24,.44)],1); m.poly(b,.045,(0,y,0),RXZ,'iron',ANTH,.007,crease=50)
            a=cr([(-.25,.60),(-.20,.625),(.0,.635),(.14,.62),(.19,.57),(.19,.43),(.225,.42),(.235,.57),(.19,.655),(.10,.675),(-.1,.675),(-.26,.65)],1); m.poly(a,.04,(0,y+s*.20,0),RXZ,'iron',ANTH,.007,crease=50); m.box((.04,.2,.03),(.2,y+s*.10,.42),st='iron',c=ANTH,ch=.004); m.box((.03,.2,.03),(-.245,y+s*.10,.61),st='iron',c=ANTH,ch=.004)
            for i in range(4): h=.54+.098*i; m.bolt((-.225-.26*(h-.5)+.0165,y,h),(1,0,.26),.008,seg=0)
        for x in (xs if not back else xs[1:4:2]): m.bolt((x,y,zf(x)+.0195),(0,0,1),.008,seg=0)
    m.box((.04,1.24,.03),(-.02,0,.33),st='iron',c=ANTH,ch=.004); m.bolt((0,.0,0),(0,0,-1),.001) if 0 else None
def stBench(m): slatbench(m,False)
def stBenchBack(m): slatbench(m,True)
def stBin(m):
    c='#3e4a45'
    if not m.near: m.lathe([(.21,.05),(.21,.82),(.23,.84),(.17,1.0),(0,1.03)],8,st='paint',c=c); return
    m.lathe([(.20,0),(.20,.03),(.17,.05),(.17,.06)],20,st='conc',c='conc'); m.lathe([(.185,.06),(.185,.80)],20,st='steel',c='#5b6265')
    n=18
    for i in range(n): a=2*pi*i/n; R=np.stack([(math.cos(a),math.sin(a),0),(-math.sin(a),math.cos(a),0),(0,0,1)],1); m.box((.006,.042,.74),(.212*math.cos(a),.212*math.sin(a),.45),R,'paint',c,.002,ends=False)
    for z in(.10,.45,.80): m.lathe([(.205,z-.016),(.2185,z-.016),(.2185,z+.016),(.205,z+.016)],24,st='paint',c=c)
    # hood on 3 posts with ash tray
    for i in range(3): a=2*pi*i/3+pi; m.box((.012,.05,.2),(.20*math.cos(a),.20*math.sin(a),.90),np.stack([(math.cos(a),math.sin(a),0),(-math.sin(a),math.cos(a),0),(0,0,1)],1),'paint',c,.002)
    m.lathe([(.232,.985),(.236,.99),(.236,1.0),(.20,1.045),(.12,1.075),(0,1.085)],24,st='paint',c=c); m.lathe([(0,.985),(.232,.985)][::-1],24,st='paint',c='#1d2220'); m.lathe([(.05,1.078),(.052,1.10),(.045,1.10),(.04,1.085),(0,1.083)],12,st='steel',c='galv')
    m.box((.008,.012,.05),(.221,.0,.62),st='steel',c='galv',ch=.001); m.surf(lambda u,v:(.2205*math.cos((u-.5)*.62),.2205*math.sin((u-.5)*.62),.64+.09*v),4,1,'paint','#d8702a')
def stBikeRack(m):
    n=3
    for i in range(n):
        y=(i-(n-1)/2)*.8
        m.tube(fillet([(-.38,y,-.02),(-.38,y,.82),(.38,y,.82),(.38,y,-.02)],.13,5) if m.near else [(-.38,y,0),(-.38,y,.82),(.38,y,.82),(.38,y,0)],.024,9,'steel','#cfd4d7',caps=False)
        if m.near:
            m.tube([(-.38,y,.38),(.38,y,.38)],.013,6,'steel','#cfd4d7')
            for s in(1,-1): m.lathe([(.075,0),(.075,.007),(.03,.009)],10,(s*.38,y,0),st='steel',c='galv'); [m.bolt((s*.38+.053*math.cos(a),y+.053*math.sin(a),.007),(0,0,1),.009,seg=0) for a in(.8,2.37,3.94,5.5)]
def stBollard(m):
    c=ANTH
    if m.near:
        m.lathe([(.095,0),(.095,.02),(.085,.035),(.075,.12),(.068,.13),(.068,.70),(.074,.71),(.074,.725),(.066,.735),(.066,.86),(.074,.87),(.074,.885),(.058,.90),(.052,.915),(.066,.94),(.07,.965),(.062,1.0),(.035,1.02),(0,1.026)],20,st='iron',c=c)
        m.lathe([(.0672,.755),(.0672,.84)],20,st='paint',c='#e9e9e2'); m.lathe([(.16,-.02),(.16,.008),(0,.012)],16,st='conc',c='conc')
    else: m.lathe([(.08,0),(.068,.75),(.0675,.86),(.06,1.),(0,1.02)],6,st='iron',c=c)
def stTraffic(m):
    H=3.55; g='#6f7678'; b='#1c1e20'
    m.lathe([(.062,-.02),(.062,H),(0,H+.02)],12 if m.near else 5,st='steel',c='#aab0b2')
    def head(p,s,n,yaw,vis=True):
        q=np.eye(4); q[:3,:3]=rot('z',yaw); q[:3,3]=p; m.T=q; w=.36*s; h=.33*s
        if m.near:
            m.box((.17*s,w*.86,h*n),(0,0,h*n/2),st='paint',c=b,ch=.03*s)
            if s==1: 
                o=[(-.29,-.10),(.29,-.10),(.33,-.06),(.33,h*n+.06),(.29,h*n+.10),(-.29,h*n+.10),(-.33,h*n+.06),(-.33,-.06)]; m.poly(o,.008,(-.03,0,0),RYZ,'paint',b,.001); m.poly([(a*.995+(.0),z) for a,z in o],.002,(-.036,0,0),RYZ,'paint','white',0)
                for (y0,z0,y1,z1) in((-.325,-.06,-.325,h*n+.06),(.325,-.06,.325,h*n+.06)): m.box((.002,.022,z1-z0),(-.0245,y0*.955,(z0+z1)/2),st='paint',c='white',ch=0,skip='x-')
                for z in(-.082,h*n+.082): m.box((.002,.57,.022),(-.0245,0,z),st='paint',c='white',ch=0,skip='x-')
        else: 
            m.box((.17*s,w*.86,h*n),(0,0,h*n/2),st='paint',c=b); 
            if s==1: m.box((.008,.64,h*n+.2),(-.03,0,h*n/2),st='paint',c=b,skip='y+y-z+z-')
        names=['sigG','sigY','sigR'] if n==3 else ['sigG','sigR']
        for i,k in enumerate(names):
            z=h*(i+.5); r=.105*s; x=.085*s
            if m.near:
                m.lathe([(r*1.12,0),(r*1.12,.012),(r,.014)],12,(x,0,z),(1,0,0),'rubber',b); m.lathe([(r,.004),(r*.6,.024),(0,.031)],9,(x,0,z),(1,0,0),'paint',(1,1,1),80,mat=k,var=0)
                L=.20*s; f=lambda u,v:(x+L*v*(1-.62*(abs(2*u-1))**2.2),r*1.10*math.cos(pi*(-.12+1.24*u)),z+r*1.10*math.sin(pi*(-.12+1.24*u))); m.surf(f,7,1,'paint',b,thick=.004)
            else: m.lathe([(r,.004),(0,.02)],6,(x,0,z),(1,0,0),'paint',(1,1,1),mat=k); m.surf(lambda u,v:(x+.16*s*v,r*1.1*math.cos(pi*u),z+r*1.1*math.sin(pi*u)),2,1,'paint',b)
        m.T=np.eye(4)
    head((.20,0,2.42),1,3,0); head((0,.21,2.28),.72,2,90)
    if m.near:
        for z in(2.55,3.30): m.box((.17,.05,.035),(.07,0,z),st='steel',c='galv',ch=.003); m.lathe([(.068,z-.03),(.07,z-.028),(.07,z+.028),(.068,z+.03)],8,st='steel',c='galv')
        for z in(2.36,2.66): m.box((.045,.16,.03),(0,.08,z),st='steel',c='galv',ch=.003); m.lathe([(.067,z-.02),(.067,z+.02)],10,st='steel',c='galv')
        # push button box, door, base
        m.box((.085,.10,.22),(.09,0,1.05),st='paint',c='#e3ae18',ch=.014); m.box((.012,.075,.11),(.135,0,1.09),st='rubber',c='#1d1f21',ch=.003); m.lathe([(.024,0),(.022,.006),(0,.009)],14,(.133,0,.985),(1,0,0),'paint','#b5302a')
        m.surf(lambda u,v:(.0635*math.cos((u-.5)*1.1+pi),.0635*math.sin((u-.5)*1.1+pi),.45+.30*v),5,1,'steel','#949b9e'); m.lathe([(.12,0),(.12,.014),(.07,.02),(.066,.06)],12,st='steel',c='galv'); [m.bolt((.098*math.cos(a),.098*math.sin(a),.014),(0,0,1),.013,seg=0) for a in(.8,2.37,3.94,5.5)]; m.lathe([(.24,-.02),(.24,.008),(0,.01)],12,st='conc',c='conc')
        m.tube(fillet([(.03,.03,2.2),(.09,.04,2.28),(.14,.03,2.42)],.04,3),.011,6,'rubber','black')
def stBusStop(m):
    L,D,H=3.9,1.45,2.45; c='#474e52'; N=m.near
    px=[-L/2+.04,-L/6,L/6,L/2-.04]; xb,xf=-D/2+.05,D/2-.12
    for y in px:
        m.box((.07,.05,H),(xb,y,H/2),st='paint',c=c,ch=.004,skip='z-' if N else 'z-z+')
        if N: m.box((.14,.12,.012),(xb,y,.006),st='steel',c='galv',ch=.002); [m.bolt((xb+.055*t,y+s*.042,.012),(0,0,1),.009) for t in(1,-1) for s in(1,-1)]
    for y in(px[0],px[-1]): m.box((.07,.05,H),(xf,y,H/2),st='paint',c=c,ch=.004,skip='z-' if N else 'z-z+')
    # roof: frame, glass-free opaque deck with gutter, slight fall to the back
    if N:
        sec=[(-.03,-.05),(-.03,.05),(.03,.05),(.03,-.05)]
        for x in(-D/2-.05,D/2+.12): m.box((.05,L+.16,.10),(x,0,H+.05),st='paint',c=c,ch=.008)
        for y in(-L/2-.06,L/2+.06): m.box((D+.17,.04,.10),(.035,y,H+.05),st='paint',c=c,ch=.006)
        m.box((D+.12,L+.09,.018),(.035,0,H+.075),st='paint',c='#c9cdcb',ch=0); 
        for y in px: m.box((D+.12,.05,.06),(.035,y,H+.035),st='paint',c=c,ch=.004,ends=False)
        for y in(-1.3,0,1.3): m.box((.10,1.0,.02),(.1,y,H+.056),st='paint',c='#f0efe6',ch=.003)
        m.tube(fillet([(xb-.055,L/2-.10,H+.02),(xb-.055,L/2-.10,.06),(xb-.14,L/2-.10,.05)],.05,3),.022,8,'paint',c)
    else: m.box((D+.22,L+.16,.10),(.035,0,H+.05),st='paint',c=c)
    # glass
    def pane(a,b,z0,z1,off=(0,0,0)):
        a,b=V3((*a,0)),V3((*b,0)); m.quad([a+[0,0,z0],b+[0,0,z0],b+[0,0,z1],a+[0,0,z1]],'signP',mat='glass')
        d=nrm(b-a); n=np.cross(d,(0,0,1))
        if N:
            for t in(.12,.88):
                for z in(z0,z1): p=a+(b-a)*t; m.box((.05,.022,.05),p+V3((0,0,z)),np.stack([d,n,(0,0,1)],1),'steel','galv',.003)
            for z in (1.02,1.10): 
                q=[(a+(b-a)*t)+V3((0,0,z)) for t in np.linspace(.03,.97,13 if 0 else 2)]; [m.add('st',np.array([q[0],q[1],q[1]+[0,0,.03],q[0]+[0,0,.03]])+n*e*.0015,[n*e]*4,m.uv('paint',[0,1,1,0],[0,0,.03,.03]),[[0,1,2],[0,2,3]],K('#e8ecec'),0) for e in(1,-1)]
    for y0,y1 in zip(px,px[1:]): pane((xb,y0+.03),(xb,y1-.03),.18,2.2)
    pane((xb+.04,px[0]),(xf-.04,px[0]),.18,2.2)
    for z in((2.27,) if N else ()): m.box((.04,L-.1,.04),(xb,0,z),st='paint',c=c,ch=.003); [m.box((xf-xb,.03,.04),((xf+xb)/2,y,z),st='paint',c=c,ch=.003) for y in(px[0],px[-1])]
    # poster case on the +y end
    y=px[-1]; xm=(xb+xf)/2; w=1.02; m.box((w,.12,1.75),(xm,y,1.22),st='paint',c=c,ch=.012)
    for s in(1,-1): m.plate((xm,y+s*.0602,1.22),w-.14,1.6,'citymap',(0,s,0),uv=((0,1),(1,1),(1,0),(0,0)))
    if N:
        for s in(1,-1): [m.box((w-.06,.012,.04),(xm,y+s*.066,1.22+d),st='steel',c='#c6cbce',ch=.003) for d in(.82,-.82)]; [m.box((.04,.012,1.68),(xm+d,y+s*.066,1.22),st='steel',c='#c6cbce',ch=.003) for d in(.46,-.46)]
    # timetable case on the back, led display
    m.box((.05,.50,.70),(xb+.05,-1.3,1.5),st='paint',c=c,ch=.006); m.plate((xb+.0752,-1.3,1.5),.44,.63,'timetable',(1,0,0))
    if N: m.box((.10,.62,.36),(.25,.7,H-.21),st='paint',c='#202326',ch=.01); m.plate((.3005,.7,H-.21),.56,.31,'led',(1,0,0)); [m.tube([(.25,.7+s*.22,H-.04),(.25,.7+s*.22,H+.05)],.012,6,'steel','galv') for s in(1,-1)]
    # bench
    if N:
        for i in range(4): m.beam((xb+.18+i*.09,-1.05,.46),(xb+.18+i*.09,1.05,.46),.078,.032,'w6',(1.1,1.06,1.02),ch=.006,split=[.2,-.2])
        for y in(-.75,.0,.75): m.box((.40,.05,.05),(xb+.23,y,.42),st='steel',c='galv',ch=.004); m.box((.05,.05,.40),(xb+.30,y,.20),st='steel',c='galv',ch=.004); m.box((.12,.10,.01),(xb+.30,y,.005),st='steel',c='galv',ch=.002)
        for i in range(2): m.beam((xb+.08,-1.05,.68+.10*i),(xb+.08,1.05,.68+.10*i),.028,.085,'w6',(1.1,1.06,1.02),ch=.006,split=[.2,-.2])
        for y in(-.75,0,.75): m.box((.03,.04,.42),(xb+.055,y,.62),st='steel',c='galv',ch=.003)
    else: m.box((.36,2.1,.05),(xb+.31,0,.45),st='w6',c=np.ones(3))
    # H sign mast in front
    x,y=D/2+.0,-L/2-.35; m.tube([(x,y,-.02),(x,y,2.95)],.03,10,'steel','galv',split=[.15]); 
    n=20 if N else 8; A=np.arange(n)/n*2*pi
    for s in(1,-1):
        P=np.array([(x+.22*math.cos(a),y+s*.012,2.72+.22*math.sin(a)) for a in A]); m.add('stD',P,[(0,s,0)]*n,m.region('signH',.5-s*.49*np.cos(A),.5-.49*np.sin(A)),[[0,i,i+1] for i in range(1,n-1)],(1,1,1))
    if N: m.lathe([(.222,-.012),(.225,-.01),(.225,.01),(.222,.012)],20,(x,y,2.72),(0,1,0),'paint','#1c6b42'); foot(m,x,y,.15); m.box((.30,.02,.42),(x,y+.045,1.5),st='paint',c=c,ch=.004); m.plate((x,y+.0552,1.5),.27,.39,'timetable',(0,1,0)); m.box((.05,.05,.04),(x,y+.02,1.62),st='steel',c='galv',ch=.003); m.box((.05,.05,.04),(x,y+.02,1.38),st='steel',c='galv',ch=.003)
def stPostBox(m):
    ye='#e9b20f'
    if m.near:
        o=[(-.19,.0),(.19,.0),(.19,.50)]+[(.19-.19*(1-math.cos(a))+0,.50+.075*math.sin(a)) for a in np.linspace(.3,pi/2,4)]+[(-.19+.19*(1-math.cos(a)),.50+.075*math.sin(a)) for a in np.linspace(pi/2,.3,4)]+[(-.19,.50)]
        m.poly(o,.62,(0,0,.72),RXZ,'paint',ye,.012,crease=45)
        for x in(.192,):
            for y in(-.155,.155):
                m.box((.03,.255,.035),(x+.012,y,1.155),st='paint',c=ye,ch=.006); m.box((.01,.225,.03),(x+.001,y,1.12),st='rubber',c='#17181a',ch=.001); m.box((.022,.235,.05),(x+.012,y,1.088),rot('y',-18),'paint',ye,.004)
            m.box((.012,.56,.30),(x+.003,0,.895),st='paint',c=ye,ch=.004); m.plate((x+.0095,-.13,.93),.21,.158,'postlabel',(1,0,0)); m.plate((x+.0095,.14,.93),.20,.133,'envelope',(1,0,0)); m.lathe([(.013,0),(.013,.004),(0,.005)],10,(x+.009,.24,.80),(1,0,0),'steel','galv')
        for s in(1,-1): m.plate((0,s*.31,1.0),.24,.16,'envelope',(0,s,0),off=.0008)
        m.box((.40,.64,.02),(0,0,.715),st='paint',c='#3a3f42',ch=.004)
        for s in(1,-1): m.box((.07,.07,.72),(0,s*.18,.35),st='paint',c='#3a3f42',ch=.006,skip='z-'); m.box((.17,.14,.012),(0,s*.18,.006),st='steel',c='galv',ch=.002); [m.bolt((a*.06,s*.18+b*.048,.012),(0,0,1),.008) for a in(1,-1) for b in(1,-1)]
    else:
        m.box((.38,.62,.55),(0,0,.99),st='paint',c=ye,skip='z-'); [m.box((.07,.07,.72),(0,s*.18,.36),st='paint',c='#3a3f42',skip='z-z+') for s in(1,-1)]; m.box((.02,.52,.03),(.19,0,1.12),st='rubber',c='#17181a',skip='x-'); m.plate((.19,.0,.92),.30,.20,'envelope',(1,0,0))
def stCharger(m):
    w='#dfe3e2'; H=1.62
    if m.near:
        o=[(-.12,0),(.12,0),(.14,.03),(.14,H-.16),(.12,H-.06),(.06,H),(-.10,H),(-.14,H-.05),(-.14,.03)]; m.poly(o,.40,(0,0,.10),RXZ,'paint',w,.016,crease=30); m.box((.30,.42,.10),(0,0,.05),st='conc',c='conc',ch=.012); m.box((.012,.28,.62),(.141,0,H-.28),st='paint',c='#1d2124',ch=.004)
        m.plate((.1475,0,H-.12),.16,.16,'display',(1,0,0)); m.plate((.1415,0,.62),.17,.17,'evicon',(1,0,0)); m.lathe([(.032,0),(.032,.004),(.026,.006),(0,.006)],16,(.147,0,H-.30),(1,0,0),'paint','#4fae7a')
        for s in(1,-1):
            m.lathe([(.05,0),(.052,.012),(.043,.016),(.036,.004),(0,.004)],18,(.147,s*.075,H-.44),(1,0,0),'rubber','#2a2d30'); [m.lathe([(.006,0),(.005,.006),(0,.006)],6,(.15,s*.075+.018*math.cos(a),H-.44+.018*math.sin(a)),(1,0,0),'steel','galv') for a in np.arange(6)/6*2*pi]
            m.box((.27,.004,.012),(0,s*.2,H-.62),st='paint',c='#2f9a63',ch=0); m.box((.27,.003,.9),(0,s*.2005,.62),st='paint',c=K(w)*.92,ch=.001)
        # cable and plug on the side
        m.box((.05,.06,.12),(.02,.225,H-.50),st='rubber',c='#24272a',ch=.01); m.tube([(.02,.25,H-.46),(.05,.262,H-.50),(.075,.262,H-.60)],.021,10,'rubber','#24272a',taper=[.028,.024,.018]); 
        P=[(.075,.262,H-.60),(.09,.265,H-.80),(.10,.268,.62),(.07,.27,.42),(.0,.27,.36),(-.07,.268,.44),(-.085,.262,.62),(-.06,.24,.80),(-.02,.20,.88)]; Q=[V3(p) for p in P]; S=[]
        for i in range(len(Q)-1):
            a,b,c_,d=Q[max(i-1,0)],Q[i],Q[i+1],Q[min(i+2,len(Q)-1)]
            for t in(0,.25,.5,.75): S.append(.5*(2*b+(c_-a)*t+(2*a-5*b+4*c_-d)*t*t+(3*b-a-3*c_+d)*t**3))
        m.tube(S,.0115,7,'rubber','#1f2224')
    else: m.box((.28,.40,H+.1),(0,0,(H+.1)/2),st='paint',c=w,skip='z-'); m.box((.01,.28,.62),(.142,0,H-.28),st='paint',c='#1d2124',skip='x-'); m.plate((.142,0,.62),.17,.17,'evicon',(1,0,0),off=.006)
def stRecycling(m):
    for s,c,lab,d in((-1,'#2f7a4c','bunt',.0),(1,'#cfd6d4','weiss',0)):
        y=s*.86; R=.76
        if not m.near: m.lathe([(.70,.05),(R,.25),(R,.9),(.55,1.45),(0,1.65)],10,(0,y,0),st='paint',c=c); [m.lathe([(.11,0),(0,.01)],5,(.70,y+t*.22,1.12),(1,0,.35),'rubber','black') for t in(1,-1)]; continue
        pr=[(.66,.06),(.70,.07),(.735,.20),(R,.24),(R,.27),(.752,.285),(.752,.61),(.765,.62),(.765,.65)]; dome=lambda t:(.752*math.cos(t)**.72,.66+.96*math.sin(t)**1.0); T=np.linspace(.08,1.40,7); pr+=[dome(t) for t in T]+[(.14,1.615),(.13,1.64),(0,1.645)]
        m.lathe(pr,24,(0,y,0),st='paint',c=c,crease=42); m.lathe([(.60,0),(.60,.07)],16,(0,y,0),st='rubber',c='#33383b')
        for i in range(8):  # moulded vertical ribs
            a=2*pi*(i+.5)/8; m.tube([(1.0*dome(t)[0]*math.cos(a),y+dome(t)[0]*math.sin(a),dome(t)[1]) for t in np.linspace(.02,1.30,5)],.022,4,'paint',c,caps=False)
        for a in(0,.0) if 0 else (-.42,0.0,.42):
            if a==0: continue
            t=.50; r,z=dome(t); n=nrm(V3((math.cos(a),math.sin(a),.55))); p=V3((r*math.cos(a),y+r*math.sin(a),z)); m.lathe([(.145,-.05),(.145,.02),(.12,.045),(.103,.04),(.098,-.0)],12,p,n,'paint',c); m.lathe([(.10,.004),(.0,-.004)],12,p,n,'rubber','#141517'); 
            for k in range(6): b=k*pi/3; m.lathe([(.0,.012),(.0,.012)],3,p,n) if 0 else None
        R1=.754; W=.62; P=[];U=[];F=[];Nn=[]
        for i in range(7):
            for k in(0,1): a=(i/6-.5)*W/R1; P.append((R1*math.cos(a),y+R1*math.sin(a),.31+.27*k)); Nn.append((math.cos(a),math.sin(a),0)); U.append((i/6,1-k))
        for i in range(6): j=2*i; F+=[[j,j+2,j+3],[j,j+3,j+1]]
        U=np.array(U); m.add('stD',P,Nn,m.region(lab,U[:,0],U[:,1]),F,(1,1,1))
        m.tube([(0,y,1.62),(0,y,1.72)],.02,8,'steel','galv'); m.tube([(.07*math.cos(a),y,1.77+.055*math.sin(a)) for a in np.arange(8)/8*2*pi],.013,4,'steel','galv',closed=True,caps=False)
def stCabinet(m):
    c='#9a9f9b'; W,D,H=1.10,.34,1.28
    if not m.near: m.box((D,W,H-.1),(0,0,.10+(H-.1)/2),st='paint',c=c,skip='z-z+'); m.box((D+.05,W+.05,.06),(0,0,H+.02),st='paint',c=c); m.box((D-.03,W-.04,.12),(0,0,.06),st='conc',c='conc',skip='z-z+'); m.plate((D/2,-W/4,H*.78),.09,.09,'warn',(1,0,0),off=.004); return
    m.box((D-.03,W-.03,.13),(0,0,.06),st='conc',c='conc',ch=.008); m.box((D-.02,W-.02,H-.14),(0,0,.12+(H-.14)/2),st='paint',c=c,ch=.006)
    for s in(1,-1):
        y=s*W/4; w=W/2-.012; m.box((.022,w,H-.18),(D/2-.004,y,.13+(H-.18)/2+.0),st='paint',c=c,ch=.005)
        for i in range(7): yy=y-w/2+.06+i*(w-.12)/6; m.box((.012,.026,H-.42),(D/2+.008,yy,.18+(H-.42)/2),st='paint',c=c,ch=.005,skip='x-')
        for i in range(8): yy=-W/2+.08+i*(W-.16)/7; m.box((.012,.05,H-.28),(-D/2+.008,yy,.18+(H-.28)/2),st='paint',c=c,ch=.005,skip='x+') if s>0 else None
        m.plate((D/2+.0072,y,H-.115),.17,.085,'louvre',(1,0,0),c=K(c)*2.6)
        for z in(.30,H-.28): m.tube([(D/2+.006,s*(W/2-.006),z-.04),(D/2+.006,s*(W/2-.006),z+.04)],.009,6,'steel','galv')
        for i in range(3): m.box((D-.12,.012,.03),(0,s*(W/2-.006),.45+i*.28),st='paint',c=c,ch=.004)
    # roof with drip edge
    m.poly([(-D/2-.035,0),(D/2+.045,0),(D/2+.045,.03),(D/2+.02,.05),(-D/2-.02,.075),(-D/2-.035,.06)],W+.07,(0,0,H-.02),RXZ,'paint',c,.006,crease=25)
    m.box((.018,.03,.15),(D/2+.014,-.035,.76),st='rubber',c='#2a2d2e',ch=.005); m.box((.03,.022,.10),(D/2+.032,-.035,.77),st='steel',c='galv',ch=.005); m.lathe([(.012,0),(.012,.004),(0,.005)],10,(D/2+.023,-.035,.70),(1,0,0),'steel','galv')
    m.plate((D/2+.0072,-W/4-.0,.90),.1,.1,'warn',(1,0,0),off=.0085) ; m.box((.004,.16,.05),(D/2+.0145,W/4,.93),st='paint',c='white',ch=.0005)
def stSign(m):
    H=2.75; m.tube([(0,0,-.02),(0,0,H)],.03,12,'steel','galv',split=[.12,2.0]); S=.60; x=.045
    if m.near:
        foot(m,0,0,.16); m.lathe([(.032,0),(.028,.012),(0,.018)],12,(0,0,H),st='rubber',c='black')
        rr=.05; q=[]
        for cx,cy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)): q+=[(cx*(S/2-rr)+rr*math.cos(math.radians(a0+t)),cy*(S/2-rr)+rr*math.sin(math.radians(a0+t))) for t in(0,30,60,90)]
        m.poly(q,.003,(x,0,H-.36),RYZ,'steel','#b4babd',.0005); q=np.array(q); P=np.stack([np.full(len(q),x+.0022),q[:,0],q[:,1]+H-.36],1); m.add('stD',P,[(1,0,0)]*len(q),m.region('signP',.5+q[:,0]/S*.985,.5-q[:,1]/S*.985),[[0,i,i+1] for i in range(1,len(q)-1)],(1,1,1))
        m.box((.003,.44,.22),(x,0,H-.80),st='steel',c='#b4babd',ch=.0005); m.plate((x+.0016,0,H-.80),.436,.218,'subsign',(1,0,0),off=.0006)
        for z in(H-.20,H-.52,H-.74,H-.86):
            m.lathe([(.032,z-.014),(.0345,z-.014),(.0345,z+.014),(.032,z+.014)],12,st='steel',c='galv'); m.box((.014,.10,.028),(.037,0,z),st='steel',c='galv',ch=.002); [m.bolt((x+.0025,s*.04,z),(1,0,0),.006) for s in(1,-1)]; m.bolt((-.034,0,z),(-1,0,0),.008)
    else: m.plate((x,0,H-.36),S,S,'signP',(1,0,0)); q=m.b['stD'][0]; m.box((.003,.44,.22),(x,0,H-.80),st='paint',c='white',skip='y+y-z+z-'); m.box((.003,S,S),(x-.004,0,H-.36),st='steel',c='galv',skip='y+y-z+z-')
def stFountain(m):
    R=1.75; st='#e6ddcb'; n=40 if m.near else 10
    def rock(pr,n,c=st,**k):
        """lathe in the stone texture of the detail atlas"""
        i0=len(m.b.get('st',[])); m.lathe(pr,n,st='conc',c=c,**k); L=m.b['st'][i0:]; del m.b['st'][i0:]
        for V,N,U,F,cc,ao in L:
            a=np.arctan2(V[:,1],V[:,0]); per=max(1,round(np.hypot(V[:,0],V[:,1]).max()*2*pi/.8)); 
            tri=lambda t:1-np.abs(np.mod(t,2)-1)
            # continuous angle along the ring
            k=len(V)//2; t=np.tile(np.arange(k)/(k-1),2); h=np.concatenate([np.zeros(k),np.full(k,min(1,np.linalg.norm(V[k]-V[0])/.8))]); off=m.r.random()*(1-h.max()); q=2*per*t; 
            m.add('stD',V,N,m.region('stone',.02+.96*tri(q),.02+.96*(off+h)),F,cc,ao[0])
    if m.near:
        rock([(R+.18,-.02),(R+.18,.10),(R+.16,.12),(R,.12)],n); rock([(R-.02,.12),(R-.0,.16),(R-.06,.20),(R-.06,.40),(R-.02,.45),(R+.05,.47),(R+.06,.50),(R+.06,.545),(R+.04,.56),(R-.22,.56),(R-.24,.545),(R-.24,.18)],n)
        m.lathe([(R-.23,.20),(0,.20)],n,st='conc',c='#7f8a84')
        rock([(.34,.18),(.34,.30),(.30,.34),(.20,.38),(.155,.46),(.145,.62),(.17,.78),(.24,.86),(.25,.90),(.20,.92)],20); rock([(.18,.90),(.30,.95),(.56,1.04),(.70,1.13),(.735,1.17),(.735,1.20),(.70,1.21),(.66,1.18),(.50,1.10),(.1,1.08)],32); rock([(.11,1.08),(.11,1.2),(.07,1.26),(.06,1.42),(.09,1.50),(.09,1.53),(.05,1.60),(.0,1.63)],14)
        for i in range(12): # rim joints
            a=2*pi*i/12+.13; m.box((.33,.006,.004),((R-.09)*math.cos(a),(R-.09)*math.sin(a),.5595),rot('z',math.degrees(a)),'conc','#57534b',0,skip='z-'); m.box((.004,.006,.34),((R+.0)*math.cos(a)-.06*math.cos(a),(R-.06)*math.sin(a),.30),rot('z',math.degrees(a)),'conc','#57534b',0)
        for i in range(8): # lion-less spouts: bronze pipes with falling water
            a=2*pi*i/8; d=V3((math.cos(a),math.sin(a),0)); m.lathe([(.022,-.03),(.022,.04),(.017,.04),(.016,.02),(0,.02)],10,d*.73+[0,0,1.165],d,'iron','#7a5a34')
            P=[];U=[];F=[]; sd=np.cross(d,(0,0,1))
            for k in range(7): t=k/6*.415; c=d*(.77+.55*t)+V3((0,0,1.165-4.9*t*t-.0*t)); w=.012+.012*k/6; P+=[c-sd*w,c+sd*w]; U+=[(.1,k/6),(.4,k/6)]
            for k in range(6): j=2*k; F+=[[j,j+2,j+3],[j,j+3,j+1]]
            U=np.array(U); m.add('st',P,[d]*len(P),m.uv('steel',U[:,1],U[:,0]*.1),F,K('#dbe6ea'),0,two=True)
    else: rock([(R+.18,0),(R+.06,.12),(R+.06,.55),(R-.22,.55),(R-.22,.40)],20); rock([(.30,.38),(.15,.6),(.70,1.16),(.68,1.18),(.1,1.1),(.07,1.55),(0,1.6)],12)
    def water(r,z,n,per):
        nr=3 if m.near else 1; P=[(0,0,z)];U=[(.5,.5)];F=[]
        tri=lambda t:1-abs((t%2)-1)
        for k in range(1,nr+1):
            for i in range(n): a=2*pi*i/n; q=r*k/nr; x,y=q*math.cos(a),q*math.sin(a); P.append((x,y,z)); U.append((x,y))
        for i in range(n): F.append([0,1+i,1+(i+1)%n])
        for k in range(1,nr):
            for i in range(n): a=1+(k-1)*n+i; b=1+(k-1)*n+(i+1)%n; F+=[[a,a+n,b+n],[a,b+n,b]]
        U=np.array(U); U[0]=0; U=.5+U/(2*r)*.97; m.add('stD',P,[(0,0,1)]*len(P),m.region('water',U[:,0],U[:,1]),F,(.72,.80,.80),.5)
    water(R-.235,.43,n,1); water(.67,1.185,24 if m.near else 6,1)
def stFence(m):
    c='#2f3437'
    if not m.near: 
        for z in(.12,.92): m.box((1,.03,.02),(0,0,z),st='paint',c=c,skip='x+x-y-z-' if 0 else 'x+x-z-')
        m.quad([(-.5,0,.0),(.5,0,.0),(.5,0,1.),(-.5,0,1.)],'bars',K('#3a4043')); m.box((.05,.05,1.04),(-.5,0,.52),st='paint',c=c,skip='z-z+x-x+'); return
    for z in(.12,.92): m.box((1,.034,.010),(0,0,z),st='paint',c=c,ch=.0,skip='x+x-')
    for i in range(8): x=-.5+(i+1)/9+.0; m.tube([(x,0,.05),(x,0,.99)],.0085,4,'paint',c,caps=False,phase=pi/4); m.lathe([(.0125,0),(.0,.04)],4,(x,0,.985),st='paint',c=c)
    m.box((.05,.05,1.04),(-.5,0,.52),st='paint',c=c,ch=.004,skip='z-',ends=False); m.lathe([(.036,0),(.036,.012),(.012,.03),(0,.034)],8,(-.5,0,1.04),st='paint',c=c)
def stFenceWood(m):
    st=['w0','w1','w2']
    if not m.near: m.box((1,.022,.86),(0,.02,.52),st='w1',c=np.array([.92,.93,.95]),skip='x+x-z-'); m.box((.09,.09,1.0),(-.5,-.045,.5),st='w3',c=np.ones(3),skip='z-y+'); return
    for z in(.26,.76): m.box((1,.04,.075),(0,0,z),st='w3',c=np.ones(3),ch=0,skip='x+x-')
    n=8; R=np.stack([(1,0,0),(0,1,0),(0,0,1)],1)
    for i in range(n):
        x=-.5+(i+.5)/n; h=.86+m.r.uniform(-.004,.004); w=.047; z0=.08; t=.02
        c=np.ones(3)*m.r.uniform(.86,1.04); o=[(-w,0),(w,0),(w,h-.05),(0,h),(-w,h-.05)]; P=[];N=[];U=[];F=[]; u0=m.r.random(); s=m.strip(st)
        P+=[(x+a,.02+t,z0+b) for a,b in o]; N+=[(0,1,0)]*5; P+=[(x+a,.02,z0+b) for a,b in o]; N+=[(0,-1,0)]*5; F+=[[0,1,2],[0,2,3],[0,3,4],[5,6,7],[5,7,8],[5,8,9]]
        uv=m.uv(s,[b for a,b in o]*2,[a for a,b in o]*2,u0=u0); m.add('st',P,N,uv,F,c)
        for a,b in((1,2),(2,3),(3,4),(4,0)):
            A,B=o[a],o[b]; nn=nrm((B[1]-A[1],0,-(B[0]-A[0]))); m.add('st',[(x+A[0],.02,z0+A[1]),(x+B[0],.02,z0+B[1]),(x+B[0],.02+t,z0+B[1]),(x+A[0],.02+t,z0+A[1])],[nn]*4,m.uv(s,[A[1],B[1],B[1],A[1]],[0,0,t,t],u0=u0),[[0,1,2],[0,2,3]],np.minimum(c*.95,1))
        for z in(.26,.76): m.lathe([(.0045,0),(0,.0015)],4,(x+(.012 if z<.5 else -.012),.02+t,z),(0,1,0),'steel','#8d9294')
    m.box((.09,.09,1.0),(-.5,-.045,.5),st='w3',c=np.ones(3),ch=.008,skip='z-',ends=False); m.box((.11,.11,.018),(-.5,-.045,1.008),st='steel',c='galv',ch=0)
def stWall(m):
    T=.24; H=1.5
    for s in(1,-1):
        P=[(-.5,s*T/2,0),(.5,s*T/2,0),(.5,s*T/2,H),(-.5,s*T/2,H)]; m.add('stD',P,[(0,s,0)]*4,m.region('brick',np.array([0,1,1,0]),np.array([1,1,0,0])),[[0,1,2],[0,2,3]],(1,1,1),.6)
    for e in(1,-1): m.add('stD',[(e*.5,-T/2,0),(e*.5,T/2,0),(e*.5,T/2,H),(e*.5,-T/2,H)],[(e,0,0)]*4,m.region('brick',np.array([0,.24,.24,0]),np.array([1,1,0,0])),[[0,1,2],[0,2,3]],(.9,.9,.9),.3)
    if m.near:
        # single bricks standing proud for a real silhouette, joints at the brick grid of the texture
        g=random.Random(3); ch=H/20
        for s in(1,-1):
            for k in range(6):
                r=g.randrange(1,18); c=g.randrange(0,3); x0=-.5+(c+(.5 if r%2 else 0))/4; u0=(x0+.5+.006); u1=u0+.238; v0=(r*ch+.006)/H; v1=v0+.066/H; d=.006+.006*g.random(); y=s*T/2; z1=H*(1-v0); z0=H*(1-v1); xa,xb=(-.5+u0,-.5+u1)
                if xb>.5: continue
                A=[(xa,z0),(xb,z0),(xb,z1),(xa,z1)]; uv=[(u0,v1),(u1,v1),(u1,v0),(u0,v0)]; m.add('stD',[(a,y+s*d,z) for a,z in A],[(0,s,0)]*4,m.region('brick',*np.array(uv).T),[[0,1,2],[0,2,3]],(1,1,1))
                for i in range(4): j=(i+1)%4; e=np.array(A[j])-A[i]; nn=(e[1],0,-e[0]); m.add('stD',[(A[i][0],y,A[i][1]),(A[j][0],y,A[j][1]),(A[j][0],y+s*d,A[j][1]),(A[i][0],y+s*d,A[i][1])],[nrm(nn)]*4,m.region('brick',*np.array([uv[i],uv[j],uv[j],uv[i]]).T),[[0,1,2],[0,2,3]],(.8,.8,.8))
        for k in range(2):
            x=-.25+.5*k; m.poly([(-.17,0),(.17,0),(.17,.045),(0,.095),(-.17,.045)],.494,(x,0,H),RYZ,'conc','#d6d0c4',.005,crease=20)
        for s in(1,-1): m.box((1,.02,.10),(0,s*(T/2+.008),.05),st='conc',c='#a9a59a',ch=0,skip='x+x-z-')
        m.box((1,.30,.004),(0,0,H-.001),st='conc',c='#4d4a44',ch=0,skip='x+x-')
    else:
        for s in(1,-1): m.add('st',[(-.5,s*.17,H+.03),(.5,s*.17,H+.03),(.5,0,H+.095),(-.5,0,H+.095)],[(0,s*.3,.95)]*4,m.uv('conc',[0,1,1,0],[0,0,.17,.17]),[[0,1,2],[0,2,3]],K('#d6d0c4')); m.add('st',[(-.5,s*.17,H-.01),(.5,s*.17,H-.01),(.5,s*.17,H+.03),(-.5,s*.17,H+.03)],[(0,s,0)]*4,m.uv('conc',[0,1,1,0],[0,0,.04,.04]),[[0,1,2],[0,2,3]],K('#c0baae'))
def stTableSet(m):
    fr='#3a4044'; W=np.ones(3)
    if m.near:
        n=8
        for i in range(n): y=-.35+.0875*(i+.5)-.0; hw=.35; m.beam((-hw,y,.725),(hw,y,.725),.080,.022,'w6',W,ch=.004,ends=False)
        m.lathe([(.022,.03),(.022,.70)],8,st='paint',c=fr); 
        for k in range(4): a=k*pi/2+.785; d=V3((math.cos(a),math.sin(a),0)); m.tube([d*.02+[0,0,.10],d*.28+[0,0,.035],d*.31+[0,0,.0]],.014,6,'paint',fr,caps=False); m.box((.40,.03,.012),d*.18+[0,0,.706],rot('z',math.degrees(a)),'paint',fr,.0) 
    else: m.box((.7,.7,.03),(0,0,.725),st='w6',c=np.array(W)); m.tube([(0,0,0),(0,0,.71)],.03,3,'paint',fr,caps=False)
    for s in(1,-1):
        T=np.eye(4); T[:3,:3]=rot('z',0 if s<0 else 172); T[:3,3]=(s*.72,.03*s,0); m.T=T  # chair looks to the table
        if m.near:
            for i in range(5): x=-.16+.082*i; m.beam((x,-.21,.445),(x,.21,.445),.068,.018,'w6',W,ch=.003,ends=False)
            for i in range(4): z=.56+.085*i; x=-.215-.20*(z-.45); m.beam((x,-.21,z),(x,.21,z),.016,.062,'w6',W,ch=.003,ends=False,up=(-.2,0,1))
            for t in(1,-1): y=t*.20; m.tube([(.21,y,.0),(-.19,y,.43),(-.30,y,.87)],.0105,5,'paint',fr); m.tube([(-.22,y*.93,0),(.18,y*.93,.43)],.0105,5,'paint',fr,caps=False)
            m.tube([(.0,-.2,.225),(.0,.2,.225)],.008,4,'paint',fr,caps=False)
        else: m.box((.40,.42,.02),(0,0,.445),st='w6',c=np.array(W),skip='x+x-y+y-'); R=np.stack([(-.2,0,.98),(0,1,0),(-.98,0,-.2)],1); m.box((.34,.42,.016),(-.26,0,.69),R,'w6',np.array(W),skip='x+x-y+y-'); [m.tube([(x,t*.2,0),(-x*.9,t*.2,.44)],.012,3,'paint',fr,caps=False) for x in(.2,-.2) for t in(1,-1)]
    m.T=np.eye(4)
def stParasol(m):
    H=2.55; R=1.5; c='#e4dac2'; n=8; N=m.near
    m.tube([(0,0,.05),(0,0,H+.05)],.024,12,'w6',(1.1,1.05,1.),split=[.4,1.2,2.1]) if N else m.tube([(0,0,0),(0,0,H)],.026,3,'w6',(1,1,1),caps=False)
    A=np.arange(n)/n*2*pi+pi/n; top=V3((0,0,H)); E=[V3((R*math.cos(a),R*math.sin(a),H-.52)) for a in A]
    for i in range(n):
        a,b=E[i],E[(i+1)%n]
        if N:
            f=lambda u,v:(top+(a*(1-v)+b*v-top)*max(u,.001)) - V3((0,0,.055*math.sin(pi*v)*u*u+.05*math.sin(pi*u)))
            nu,nv=4,3; m.surf(f,nu,nv,'rubber',c,var=.02); q=m.b['st'][-1]; m.add('st',q[0]-[0,0,.004],-q[1],q[2],q[3],q[4]*.82)
            g=lambda u,v:f(1,u)-V3((0,0,.14*v+.02*v*abs(math.sin(4*pi*u))))+nrm(V3(((a+b)/2)*[1,1,0]))*.003; m.surf(g,4,1,'rubber',c,var=.02); q=m.b['st'][-1]; m.add('st',q[0]-q[1]*.004,-q[1],q[2],q[3],q[4]*.8)
            m.tube([top-[0,0,.03],(top+a)/2-[0,0,.035+.05],a-[0,0,.012]],.008,4,'w6',(1,1,1),caps=False); m.tube([(0,0,H-.62),(top+a)/2-[0,0,.10]],.007,3,'w6',(1,1,1),caps=False); m.lathe([(.012,-.01),(0,.02)],5,a-[0,0,.012],nrm(a-top),'w6',(1,1,1))
        else: m.add('st',[top,a,b],[nrm(np.cross(a-top,b-top))]*3,m.uv('rubber',[0,1,1],[0,0,.1]),[[0,1,2]],K(c),two=True)
    if N:
        m.lathe([(.05,-.02),(.05,.0),(.03,.03),(.018,.06),(.025,.09),(0,.12)],12,(0,0,H+.02),st='w6',c=(1,1,1)); m.lathe([(.04,H-.66),(.045,H-.65),(.045,H-.60),(.03,H-.58)],12,st='w6',c=(1,1,1))
        for s in(0,1): m.box((.9,.08,.05),(0,0,.04+.0*s),rot('z',45+90*s),'steel','#50575a',.004)
        for k in range(4): m.box((.40,.40,.05),(.215*(1 if k%2 else -1),.215*(1 if k//2 else -1),.09),st='conc',c='#a9a59c',ch=.008)
        m.lathe([(.035,.06),(.035,.42),(.028,.43)],12,st='steel',c='#50575a'); m.tube([(.035,0,.36),(.075,0,.36)],.008,6,'steel','galv'); m.ball((.085,0,.36),.018,8,5,'rubber','black')
    else: m.box((.82,.82,.10),(0,0,.06),st='conc',c='#a9a59c',skip='z-')
def stManhole(m):
    n=36 if m.near else 4; R=.36 if m.near else .40; A=np.arange(n)/n*2*pi; P=[(0,0,.006)]+[(R*math.cos(a),R*math.sin(a),.006) for a in A]
    U=np.array([(.5,.5)]+[(.5+.49*math.cos(a),.5-.49*math.sin(a)) for a in A]); m.add('stD',P,[(0,0,1)]*(n+1),m.region('manhole',U[:,0],U[:,1]),[[0,1+i,1+(i+1)%n] for i in range(n)],(1.35,1.32,1.28),0)
def stTrash(m):
    def bin_(x,y,rz,c,lid,label):
        q=np.eye(4); q[:3,:3]=rot('z',rz); q[:3,3]=(x,y,0); m.T=q; N=m.near
        W0,W1,D0,D1,z0,z1=.38,.48,.38,.50,.09,.94
        if N:
            # tapered body with rounded corners as swept rounded rectangles
            ring=lambda w,d,r,k=3:[(sx*(d/2-r)+r*math.cos(math.radians(a0+90*i/k)),sy*(w/2-r)+r*math.sin(math.radians(a0+90*i/k))) for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for i in range(k+1)]
            lv=[(W0,D0,z0),(W0+.012,D0+.012,z0+.03),(W1-.012,D1-.012,z1-.10),(W1+.02,D1+.02,z1-.095),(W1+.05,D1+.05,z1-.045),(W1+.05,D1+.05,z1)]; col=m.var(c,.03)
            for (w,d,z),(w2,d2,z2) in zip(lv,lv[1:]):
                a=np.array(ring(w,d,.05)); b=np.array(ring(w2,d2,.05)); n=len(a); cum=np.concatenate([[0],np.cumsum(np.linalg.norm(np.roll(b,-1,0)-b,axis=1))]); nn=nrm(np.roll(b,-1,0)-b); vn=nrm(np.stack([nn[:,1],-nn[:,0]],1)+np.roll(np.stack([nn[:,1],-nn[:,0]],1),1,0)); sl=-(np.linalg.norm(b-a,axis=1).mean())/max(z2-z,.001); sl=max(-1.5,min(1.5,sl)) if w2>=w else .5
                P=[(*a[i%n],z) for i in range(n+1)]+[(*b[i%n],z2) for i in range(n+1)]; Nn=[(*vn[i%n],sl*.6) for i in range(n+1)]*2; F=[]
                for i in range(n): F+=[[i,i+1,n+2+i],[i,n+2+i,n+1+i]]
                m.add('st',P,Nn,m.uv('paint',np.tile(cum[:n+1],2),np.repeat([0,z2-z],n+1)),F,col)
            f=lambda u,v:(-.30+.60*u,(v-.5)*.55,z1+.004+.055*math.sin(pi*min(1,u*.93+.07))**.6*(1-abs(2*v-1)**4*.55)); m.surf(f,5,4,'paint',lid,thick=.014)
            m.tube([(-.31,-.22,z1+.0),(-.31,.22,z1+.0)],.014,6,'paint',c); [m.box((.07,.03,.04),(-.285,s*.2,z1-.01),st='paint',c=c,ch=.005) for s in(1,-1)]; m.box((.03,.22,.02),(.30,0,z1-.0),st='paint',c=lid,ch=.004)
            for s in(1,-1): m.lathe([(0,-.022),(.10,-.022),(.10,.022),(.07,.018),(.03,.012),(0,.024)],11,(-.20,s*.215,.10),(0,s,0),'rubber','#232527')
            m.tube([(-.20,-.2,.10),(-.20,.2,.10)],.01,5,'steel','galv',caps=False); m.box((.34,.36,.03),(.0,0,.085),st='paint',c=c,ch=.004); m.box((.04,.30,.09),(.16,0,.045),st='paint',c=c,ch=.006)
            m.plate((.2415,.0,.62),.17,.136,label,(1,0,-.07),off=.006)
        else: m.box((.45,.44,.85),(0,0,.515),st='paint',c=c,skip='z-z+'); m.box((.60,.55,.05),(0,0,.965),st='paint',c=lid,skip='z-'); [m.box((.18,.04,.18),(-.2,s*.23,.09),st='rubber',c='#232527',skip='z-') for s in(1,-1)]
        m.T=np.eye(4)
    bin_(0,-.32,3,'#3b4044','#33373a','binlabel'); bin_(.02,.33,-5,'#3b4044','#2f68a5','binlabel')
ALL=[stLampModern,stLampOld,stBench,stBenchBack,stBin,stBikeRack,stBollard,stHydrant,stTraffic,stBusStop,stPostBox,stCharger,stRecycling,stCabinet,stSign,stFountain,stFence,stFenceWood,stWall,stTableSet,stParasol,stManhole,stTrash]
