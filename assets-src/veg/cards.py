# render foliage cards (albedo * soft AO, transparent) from scanned leaves on modelled 3D twigs
import warnings; warnings.simplefilter("ignore")
import bpy, math, sys, numpy as np
from mathutils import Vector, Matrix
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.samples=SAMP; s.cycles.use_denoising=False; s.render.film_transparent=True; s.cycles.transparent_max_bounces=32
    s.render.threads_mode='FIXED'; s.render.threads=2; s.cycles.max_bounces=0
    s.view_settings.view_transform='Standard'; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; s.cycles.filter_width=1.2
    return s
SAMP=20
def mat(img=None,col=(.2,.15,.1),ao=.12,aomin=.42):
    m=bpy.data.materials.new('m'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    o=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); A=n.new('ShaderNodeAmbientOcclusion'); A.inputs['Distance'].default_value=ao; A.samples=4
    r=n.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=aomin; r.inputs['From Min'].default_value=.15; l.new(A.outputs['AO'],r.inputs['Value'])
    at=n.new('ShaderNodeVertexColor'); at.layer_name='Col'
    mx=n.new('ShaderNodeVectorMath'); mx.operation='SCALE'; m2=n.new('ShaderNodeVectorMath'); m2.operation='MULTIPLY'
    if img:
        t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(img,check_existing=True); l.new(t.outputs['Color'],m2.inputs[0]); 
    else: m2.inputs[0].default_value=col
    l.new(at.outputs['Color'],m2.inputs[1]); l.new(m2.outputs[0],mx.inputs[0]); l.new(r.outputs[0],mx.inputs['Scale']); l.new(mx.outputs[0],e.inputs[0])
    if img:
        tr=n.new('ShaderNodeBsdfTransparent'); ms=n.new('ShaderNodeMixShader'); g=n.new('ShaderNodeMath'); g.operation='GREATER_THAN'; g.inputs[1].default_value=.5
        l.new(t.outputs['Alpha'],g.inputs[0]); l.new(g.outputs[0],ms.inputs[0]); l.new(tr.outputs[0],ms.inputs[1]); l.new(e.outputs[0],ms.inputs[2]); l.new(ms.outputs[0],o.inputs[0])
    else: l.new(e.outputs[0],o.inputs[0])
    return m
class Geo:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.m=[];s.c=[]
    def add(s,vs,fs,uvs,mi,c):
        b=len(s.v); s.v+=vs
        for f in fs: s.f.append([b+i for i in f]); s.uv+=[uvs[i] for i in f]; s.m.append(mi); s.c+=[c]*len(f)
    def build(s,mats):
        me=bpy.data.meshes.new('g'); me.from_pydata(s.v,[],s.f); u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',np.array(s.uv,'f4').ravel())
        me.polygons.foreach_set('material_index',s.m); ca=me.color_attributes.new('Col','FLOAT_COLOR','CORNER'); ca.data.foreach_set('color',np.array([(*c,1) for c in s.c],'f4').ravel())
        for m in mats: me.materials.append(m)
        o=bpy.data.objects.new('g',me); bpy.context.scene.collection.objects.link(o); return o
R=np.random.default_rng(1)
V=lambda *a:np.array(a,float)
nz=lambda v:v/(np.linalg.norm(v)+1e-9)
def tube(g,pts,rad,mi,c,n=5):
    vs=[];
    for i,p in enumerate(pts):
        d=nz(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]); a=nz(np.cross(d,V(.1,1,.2))); b=np.cross(d,a)
        for k in range(n):
            t=2*math.pi*k/n; vs.append(tuple(p+(a*math.cos(t)+b*math.sin(t))*rad[i]))
    fs=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(pts)-1) for k in range(n)]
    g.add(vs,fs,[(0,0)]*len(vs),mi,c)
def leaf(g,p,d,nrm,L,mi,c,curl=.18,fold=.12):
    # 3x3 curved leaf, base at p, along d
    d=nz(d); s=nz(np.cross(d,nrm)); n=np.cross(s,d); vs=[];uv=[]
    for j in range(4):
        t=j/3
        for i in(-1,0,1): vs.append(tuple(p+d*L*t+s*i*L*.5+n*(-curl*t*t*L+abs(i)*fold*L))); uv.append((.5+i*.5,t))
    g.add(vs,[(j*3+i,j*3+i+1,j*3+i+4,j*3+i+3) for j in range(3) for i in(0,1)],uv,mi,c)
def path(p,d,L,n,wig,grav=0):
    P=[np.array(p,float)]; d=nz(d)
    for i in range(n): d=nz(d+R.normal(0,wig,3)*V(1,.6,1)+V(0,0,grav)); P.append(P[-1]+d*L/n)
    return np.array(P)
def at(P,t):
    x=t*(len(P)-1); i=min(int(x),len(P)-2); return P[i]+(P[i+1]-P[i])*(x-i), nz(P[i+1]-P[i])
def spray(g,W,H,leaves,Lf,gap,nside,ang,droop,twigc,tilt=.8,petiole=.3,maxl=.5):
    """broadleaf twig spray, W x H metres, base bottom centre"""
    nm=len(leaves)
    main=path((0,0,0),(R.normal(0,.06),0,1),H*.86,8,.10); tw=[(main,.006)]
    for i in range(nside):
        t=.15+.79*(i+.5)/nside; p,d=at(main,t); s=1 if i%2 else -1; a=math.radians(ang+R.normal(0,8))
        prof=math.sin(math.pi*min(1,(t*.85+.22)))**.7
        l=min(W*maxl,W*maxl*prof)*R.uniform(.85,1.08); dd=d*math.cos(a)+V(s*math.sin(a),R.normal(0,.3),0)
        q=path(p,dd,l,5,.10,-droop); tw.append((q,.0035))
        if l>Lf*3:
            for t2 in (.35,.65):
                p2,d2=at(q,t2+R.normal(0,.04)); s2=R.choice([-1,1]); r=V(-d2[2],0,d2[0])*s2; tw.append((path(p2,d2*.7+r*.7+V(0,R.normal(0,.3),0),l*.42,4,.1,-droop),.0025))
    for P,r in tw:
        tube(g,P,np.linspace(r,r*.45,len(P)),nm,twigc,4)
        L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); n=max(2,int(L/gap))
        for k in range(n+1):
            t=min(1,(k+.6)/n) if k<n else 1; 
            if r>.005 and t<.12: continue
            p,d=at(P,t); s=1 if k%2 else -1; side=nz(V(d[2],0,-d[0]))*s
            dd=nz(d*R.uniform(.4,.9)+side*R.uniform(.7,1.1)*(0.15 if k==n else 1)+V(0,R.uniform(-.5,.35),-R.uniform(.1,.5)*(1+droop*3)))
            l=Lf*R.uniform(.68,1.12)*(.8 if t>.85 else 1); b=p+dd*l*petiole
            tube(g,np.array([p,b]),(.0012,.001),nm,(.75,.95,.4),3)
            nn=nz(V(R.normal(0,tilt*.6),-1,R.normal(.35,tilt*.6))); bright=R.uniform(.72,1.22); warm=R.normal(0,.05)
            leaf(g,b,dd,nn,l,int(R.integers(nm)),(bright*(1+warm*1.6),bright,bright*(1-warm)))
def twig(g,W,H,col,ang=42,gap=.055,levels=3,balls=0,rm=.006,mn=.0022,wig=.12,maxl=.52,up=.03):
    main=path((0,0,0),(R.normal(0,.05),0,1),H*.93,9,wig*.7); st=[(main,rm,0)]
    while st:
        P,r,lv=st.pop(); L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); tube(g,P,np.linspace(max(r,mn),max(r*.4,mn*.9),len(P)),0,tuple(V(*col)*R.uniform(.75,1.25)),4)
        for t in np.linspace(.15,.97,max(1,int(L/.09))): # buds
            p,d=at(P,t); s=R.choice([-1,1]); sd=V(d[2],0,-d[0])*s; tube(g,np.array([p,p+(d*.8+sd*.6)*.012]),(mn*1.5,mn*.6),0,(col[0]*1.1,col[1]*.7,col[2]*.6),3)
        if lv>=levels: continue
        n=max(1,int(L/(gap*(1.6-.25*lv)))); s=R.choice([-1,1])
        for k in range(n):
            t=.10+.86*(k+R.uniform(.2,.8))/n; p,d=at(P,t); s=-s; a=math.radians(ang+R.normal(0,10)); sd=V(d[2],0,-d[0])*s
            if lv==0: prof=math.sin(math.pi*min(1,t*.8+.24))**.8; l=W*maxl*prof*R.uniform(.7,1.05)
            else: l=L*(1-t*.65)*R.uniform(.28,.5)
            if l<.03: continue
            st.append((path(p,d*math.cos(a)+sd*math.sin(a)+V(0,R.normal(0,.25),0),l,max(3,int(l/.06)),wig,up),r*.62,lv+1))
        if balls and lv in(1,2) and R.random()<balls:
            p,d=at(P,.95); q=p+V(R.normal(0,.01),-.01,-R.uniform(.05,.09)); tube(g,np.array([p,q]),(mn*.8,)*2,0,(.6,.5,.35),3)
            for r2,z in((.0,.016),(.011,.011),(.0155,0),(.011,-.011),(0,-.016)): pass
            rr=[1e-4,.011,.0155,.011,1e-4]; tube(g,np.array([q+V(0,0,z) for z in(.016,.011,0,-.011,-.016)]),rr,0,(1.6,1.25,.8),8)
def sprig(g,p,d,nrm,L,mi,c,sag=.12):
    d=nz(d); s=nz(np.cross(d,nrm)); n=np.cross(s,d); vs=[];uv=[]
    for j in range(5):
        t=j/4
        for i in(-1,0,1): vs.append(tuple(p+d*L*t+s*i*L*.5+n*(abs(i)*.12*L)-V(0,0,1)*sag*t*t*L)); uv.append((.5+i*.5,t))
    g.add(vs,[(j*3+i,j*3+i+1,j*3+i+4,j*3+i+3) for j in range(4) for i in(0,1)],uv,mi,c)
def fir(g,W,H,mis,droop=.05,dens=1.):
    nm=len(mis); main=path((0,0,0),(0,0,1),H*.8,8,.05); tube(g,main,np.linspace(.011,.004,9),nm,(.30,.21,.14),6)
    n=int(12*dens)
    for i in range(n):
        t=.03+.93*i/n; p,d=at(main,t); s=1 if i%2 else -1; prof=math.sin(math.pi*min(1,t*.72+.3)); l=W*.52*prof*R.uniform(.85,1.05)
        a=math.radians(58-14*t+R.normal(0,5)); dd=V(s*math.sin(a),R.normal(0,.2),math.cos(a)); q=path(p,dd,l*.8,4,.06,.02); tube(g,q,np.linspace(.005,.002,5),nm,(.33,.24,.15),4)
        for k in range(max(2,int(l/.12))):
            t2=.12+.88*k/max(1,int(l/.12)); p2,d2=at(q,min(1,t2)); b=R.uniform(.95,1.55)
            for s2 in(-1,1):
                dn=d2*.75+V(-d2[2],0,d2[0])*s2*.62*(1-t2*.6)+V(0,R.normal(0,.2),0)
                sprig(g,p2,dn,V(R.normal(0,.3),-1,R.normal(0,.3)),R.uniform(.2,.29)*(1-.35*t2),int(R.choice(mis)),(b*1.03,b,b*.9))
    for k in range(4): p,d=at(main,.8+.06*k); sprig(g,p,d+V(R.normal(0,.3),0,0),V(0,-1,0),.28,int(R.choice(mis)),(1.15,1.15,1))
def frond(g,L,W,dry=0):
    """palm frond from below->tip along +X in image; petiole left"""
    n=9; P=np.array([(L*i/n,0,0) for i in range(n+1)]); tube(g,P,np.linspace(.022,.004,n+1),0,(1.5,1.55,.75) if not dry else (1.2,.85,.45),5)
    m=int(L/.027)
    for i in range(m):
        t=.10+.9*i/m
        for s in(-1,1):
            prof=min(1,(t-.06)*4.)*math.sqrt(max(.02,1-((t-.45)/.62)**2)) if t>.45 else min(1,(t-.06)*4.)
            l=W*.5*prof*R.uniform(.86,1.04)*1.25; a=math.radians(62-30*t+R.normal(0,5)); d=V(math.cos(a),R.normal(0,.12),s*math.sin(a)); p=V(L*(.02+.96*t),R.normal(0,.004),0)
            sd=nz(np.cross(d,V(0,1,0))); w=.0125; b=R.uniform(.7,1.25); c=(b*.95,b*1.12,b*.55) if not dry else (b*1.25,b*.95,b*.55)
            bend=-s*R.uniform(.0,.10)*l; q=[p,p+d*l*.35,p+d*l*.72+V(0,0,bend*.4),p+d*l+V(.0,0,bend)]
            ww=[w*.5,w,w*.8,w*.08]; vs=[];uv=[]
            for pt,x in zip(q,ww): vs+= [tuple(pt-sd*x),tuple(pt+V(0,-.004,0)),tuple(pt+sd*x)]
            g.add(vs,[(j*3+k,j*3+k+1,j*3+k+4,j*3+k+3) for j in range(3) for k in(0,1)],[(0,0)]*12,0,c)
def shoot(name,W,H,px,py,build,mats,ox=0,oz=0):
    s=reset(); g=Geo(); build(g); g.build(mats())
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(W,H*px/py) if px>=py else max(H,W*py/px); o=bpy.data.objects.new('c',c); s.collection.objects.link(o); o.location=(ox,-5,oz+H/2); o.rotation_euler=(math.pi/2,0,0); s.camera=o
    s.render.resolution_x=px; s.render.resolution_y=py; s.render.filepath=f'{B}/cells/{name}.png'; bpy.ops.render.render(write_still=True); print('cell',name,len(g.f),flush=True)
import os
B=os.path.dirname(os.path.abspath(__file__))
S=lambda pre,idx:[f'{B}/spr/{pre}{i}.png' for i in idx]
def lm(files,tw=(.16,.12,.07),ao=.10): return lambda:[mat(f,ao=ao) for f in files]+[mat(None,tw,ao=ao)]
CELLS={}
def cell(n): 
    def w(f): CELLS[n]=f; return f
    return w
BROWN=(.9,.8,.7)
@cell('linA')
def _(n): f=S('lin',(0,2,3,4,5,6)); shoot(n,.95,1.0,480,512,lambda g:spray(g,.79,1.0,f,.098,.038,14,52,.05,BROWN),lm(f))
@cell('linB')
def _(n): f=S('lin',(0,1,3,4,5,6)); shoot(n,.95,1.0,480,512,lambda g:spray(g,.79,1.0,f,.105,.042,12,62,.14,BROWN),lm(f))
@cell('horA')
def _(n): f=S('hor',(0,1,2)); shoot(n,.75,.8,480,512,lambda g:spray(g,.62,.8,f,.088,.028,16,44,.03,BROWN,petiole=.1),lm(f))
@cell('horB')
def _(n): f=S('hor',(0,1,2)); shoot(n,.75,.8,480,512,lambda g:spray(g,.62,.8,f,.09,.03,13,54,.09,BROWN,petiole=.1),lm(f))
@cell('plaA')
def _(n): f=S('pla',range(4)); shoot(n,1.23,1.3,480,512,lambda g:spray(g,1.0,1.3,f,.19,.058,13,54,.06,BROWN,petiole=.35),lm(f,ao=.16))
@cell('plaB')
def _(n): f=S('pla',range(4)); shoot(n,1.23,1.3,480,512,lambda g:spray(g,1.0,1.3,f,.18,.062,11,64,.14,BROWN,petiole=.35),lm(f,ao=.16))
@cell('shrA')
def _(n): f=S('shr',range(4)); shoot(n,.5,.533,480,512,lambda g:spray(g,.43,.533,f,.058,.021,14,46,.0,BROWN,petiole=.08),lm(f,ao=.06))
@cell('shrB')
def _(n): f=S('shr',range(4))+S('hor',(1,)); shoot(n,.5,.533,480,512,lambda g:spray(g,.43,.533,f,.05,.019,16,40,.0,BROWN,petiole=.08),lm(f,ao=.06))
@cell('firA')
def _(n): f=S('fir',(1,2,3,0)); shoot(n,1.5,1.6,480,512,lambda g:fir(g,1.5,1.6,range(4)),lm(f,(.3,.3,.3),ao=.12))
@cell('firB')
def _(n): f=S('fir',(1,2,3,0)); shoot(n,1.5,1.6,480,512,lambda g:fir(g,1.35,1.6,range(4),dens=.8),lm(f,(.3,.3,.3),ao=.12))
@cell('froA')
def _(n): shoot(n,3.75,1.,960,256,lambda g:frond(g,3.6,.9),lambda:[mat(None,(.17,.22,.10),ao=.03,aomin=.55)],ox=1.875,oz=-.5)
@cell('froD')
def _(n): shoot(n,3.75,1.,960,256,lambda g:frond(g,3.6,.8,1),lambda:[mat(None,(.36,.28,.17),ao=.03,aomin=.55)],ox=1.875,oz=-.5)
TW=lambda c:(lambda:[mat(None,c,ao=.03,aomin=.7)])
@cell('twA')
def _(n): shoot(n,1.14,1.3,448,512,lambda g:twig(g,1.14,1.3,(1,.95,.9),46,.040,3,wig=.12,maxl=.46),TW((.150,.125,.103)))
@cell('twB')
def _(n): shoot(n,1.32,1.5,448,512,lambda g:twig(g,1.32,1.5,(1,.96,.88),50,.052,3,balls=.10,wig=.15,rm=.008,mn=.0026,maxl=.45),TW((.195,.172,.138)))
@cell('twC')
def _(n): shoot(n,1.14,1.3,448,512,lambda g:twig(g,1.14,1.3,(1,.93,.86),36,.045,3,wig=.08,up=.06,maxl=.5),TW((.165,.147,.128)))
@cell('twD')
def _(n): shoot(n,1.14,1.3,448,512,lambda g:twig(g,1.14,1.3,(1,.93,.86),38,.045,3,wig=.09,up=.06,maxl=.45),TW((.155,.125,.10)))

# ---------- ground plants ----------
def sp1(n,box,name,scale=396,**k):
    import sprites_fn as F; F.sprite(n,box,name,scale=scale,**k)
def blade(g,p,h,lean,az,w,c,n=4,tipc=1.25):
    d=V(math.cos(az),math.sin(az)*.6,0); vs=[]; s=V(-math.sin(az+R.normal(0,.6)),.15,0); s=nz(V(math.copysign(max(.35,abs(s[0])),s[0]),s[1],0)); cs=[]
    for i in range(n+1):
        t=i/n; q=p+V(0,0,h*(t-.18*lean*t*t))+d*h*lean*t*t; ww=w*(1-t**2.2)*.5+.0002; vs+=[tuple(q-s*ww),tuple(q+s*ww)]
    b=len(g.v); g.v+=vs
    for i in range(n): f=[2*i,2*i+1,2*i+3,2*i+2]; g.f.append([b+k for k in f]); g.uv+=[(0,0)]*4; g.m.append(0); e=.45+.55*(i/n)**.7; e2=.45+.55*((i+1)/n)**.7; g.c+=[tuple(V(*c)*e)]*2+[tuple(V(*c)*e2*(1+(tipc-1)*(i+1)/n))]*2
def gcol(dry=.12):
    if R.random()<dry: return tuple(V(1.75,1.35,1.0)*R.uniform(.7,1.05))
    b=R.uniform(.7,1.25); y=R.uniform(0,1); return (b*(.80+.45*y),b*(1.0+.12*y),b*(.75-.1*y))
def tuft(g,W,H,n,dry=.12,w=.0042,lean=.75):
    for i in range(n):
        x=np.clip(R.normal(0,.25),-.42,.42)*W; e=1-(abs(x)/(W*.5))**2*.5; blade(g,V(x,R.uniform(-.04,.04),-.004),H*e*R.uniform(.30,.99),R.uniform(.05,lean),R.uniform(0,6.28),w*R.uniform(.65,1.25),gcol(dry))
GR=lambda c=(.115,.185,.048):(lambda:[mat(None,c,ao=.02,aomin=.5)])
@cell('grA')
def _(n): shoot(n,.30,.15,512,256,lambda g:tuft(g,.30,.145,260,w=.0034),GR())
@cell('grB')
def _(n): shoot(n,.30,.15,512,256,lambda g:tuft(g,.30,.14,210,.2,.0036,1.0),GR())
@cell('grD')
def _(n): shoot(n,.30,.15,512,256,lambda g:tuft(g,.30,.14,240,.5),GR())
def trefoil(g):
    for i in range(46):
        x,z=R.uniform(-.062,.062),R.uniform(.012,.128); 
        if math.hypot(x,z-.07)>.064: continue
        r=R.uniform(.009,.0135); a0=R.uniform(0,6.28); b=R.uniform(.75,1.2); y=-R.uniform(0,.03); tl=R.normal(0,.25,2)
        for k in range(3):
            a=a0+k*2.094; c=V(math.cos(a),0,math.sin(a)); s=V(-c[2],0,c[0]); pts=[(0,0),(.55,-.50),(.95,-.44),(1.02,-.2),(.92,0),(1.02,.2),(.95,.44),(.55,.50)]
            f=lambda u,v,y2=0:tuple(V(x,y,z)+c*r*u+s*r*v+V(0,-y2-r*(u*(c[0]*tl[0]+c[2]*tl[1])),0))
            g.add([f(*q) for q in pts],[tuple(range(8))],[(0,0)]*8,0,(b*.75,b,b*.62)); g.add([f(.45,-.33,.0006),f(.68,-.30,.0006),f(.60,0,.0006),f(.68,.30,.0006),f(.45,.33,.0006),f(.42,0,.0006)],[tuple(range(6))],[(0,0)]*6,0,(b*1.15,b*1.3,b*1.0))
@cell('clo')
def _(n): shoot(n,.14,.14,256,256,trefoil,GR((.10,.17,.055)))
def rosette(g,k=11,L=.10):
    for i in range(k): a=i*2.4+R.normal(0,.2); r=L*R.uniform(.7,1.05); d=V(math.cos(a),0,math.sin(a)); leaf(g,V(0,-.002*i,.11)+d*.006,d,V(0,-1,0)+d*.2,r,0,(R.uniform(.8,1.15),)*3,.1,.06)
@cell('dan')
def _(n): f=[f'{B}/spr/dan0.png',f'{B}/spr/danf.png']; shoot(n,.22,.22,192,192,lambda g:(rosette(g),leaf(g,V(.0,-.04,.085),V(0,0,1),V(0,-1,0),.05,1,(1.1,1.1,1.),0,0)),lambda:[mat(q,ao=.02,aomin=.5) for q in f])
def meadow(g,W,H,var):
    for i in range(75): x=np.clip(R.normal(0,.2),-.36,.36)*W; blade(g,V(x,R.uniform(-.05,.05),-.004),H*R.uniform(.3,.72),R.uniform(.05,.55),R.uniform(0,6.28),.0042*R.uniform(.7,1.2),gcol(.22),6)
    for i in range(13 if var==0 else 7): # seed heads
        x=np.clip(R.normal(0,.17),-.28,.28)*W; h=H*R.uniform(.68,.97); P=path((x,R.uniform(-.03,.03),0),(R.normal(0,.10),0,1),h,8,.035); st=(1.5,1.35,.95); tube(g,P,np.linspace(.0013,.0008,9),0,st,3)
        for k in range(26): t=.70+.30*k/26; p,d=at(P,t); s=1 if k%2 else -1; e=nz(d+V(s*R.uniform(.25,.7),0,0)); tube(g,np.array([p,p+e*.010*(1.6-t),p+e*.017*(1.6-t)]),[.0008,.0019,.0004],0,(1.75,1.45,1.0) if k%3 else (1.4,1.2,1.0),3)
    for i in range(3 if var==0 else 8): # wild flowers
        x=np.clip(R.normal(0,.2),-.36,.36)*W; h=H*R.uniform(.5,.85); P=path((x,-.05,0),(R.normal(0,.12),0,1),h,6,.05); tube(g,P,np.linspace(.0014,.001,7),0,(.8,1.1,.7),3); q=P[-1]; k=int(R.integers(3)); a=R.uniform(0,.5)
        m=1+(0 if k==0 else 1 if k==1 else 2); leaf(g,q-V(0,.01,.018),V(R.normal(0,.2),0,1),V(0,-1,.5),.036 if k!=2 else .030,m,(1.1,)*3,0,0)
@cell('mdA')
def _(n): f=['celf','daif','popf']; shoot(n,.275,.55,256,512,lambda g:meadow(g,.275,.54,0),lambda:GR((.12,.17,.052))()+[mat(f'{B}/spr/{q}.png',ao=.01,aomin=.8) for q in f])
@cell('mdB')
def _(n): f=['celf','daif','popf']; shoot(n,.275,.55,256,512,lambda g:meadow(g,.275,.52,1),lambda:GR((.105,.165,.048))()+[mat(f'{B}/spr/{q}.png',ao=.01,aomin=.8) for q in f])
def bedplant(g,W,H,fl,nf,nl):
    for i in range(nl): x=np.clip(R.normal(0,.22),-.38,.38)*W; z=R.uniform(.02,.66)*H; d=V(R.normal(0,.7)+x*3,-.2,R.uniform(.2,1)); leaf(g,V(x,R.uniform(-.05,.05),z),d,V(R.normal(0,.3),-1,.5),W*R.uniform(.16,.25),int(R.integers(2)),(R.uniform(.65,1.15),)*3)
    for i in range(nf): x=np.clip(R.normal(0,.24),-.38,.38)*W; z=H*R.uniform(.45,.9)*(1-(abs(x)/W)**2); leaf(g,V(x,-.09-R.uniform(0,.03),z-W*.05),V(R.normal(0,.25),0,1),V(R.normal(0,.35),-1,R.uniform(0,.9)),W*R.uniform(.15,.21),2+int(R.integers(len(fl))),(R.uniform(.85,1.1),)*3,0,0)
def bed(n,fl,nf,nl): f=['pwl0','pwl1']+fl; shoot(n,.32,.32,256,256,lambda g:bedplant(g,.32,.32,fl,nf,nl),lambda:[mat(f'{B}/spr/{q}.png',ao=.03,aomin=.4) for q in f])
@cell('flA')
def _(n): bed(n,['pwf','pwr'],9,66)
@cell('flB')
def _(n): bed(n,['tagf','tago'],9,66)
@cell('flW')
def _(n): bed(n,['pww'],10,66)
def carpet(g):
    for i in range(95): a=R.uniform(0,6.28); x,z=R.uniform(-.13,.13),R.uniform(.03,.29); leaf(g,V(x,-R.uniform(0,.05),z),V(math.cos(a),0,math.sin(a)),V(R.normal(0,.3),-1,R.normal(0,.3)),R.uniform(.05,.075),int(R.integers(2)),(R.uniform(.6,1.1),)*3)
    for i in range(7): x,z=R.uniform(-.1,.1),R.uniform(.05,.26); leaf(g,V(x,-.08,z),V(0,0,1),V(0,-1,0),.05,2+i%3,(1,)*3,0,0)
@cell('flC')
def _(n): f=['pwl0','pwl1','pwf','pww','pwr']; shoot(n,.32,.32,256,256,carpet,lambda:[mat(f'{B}/spr/{q}.png',ao=.03,aomin=.4) for q in f])
if __name__=='__main__':
    for i,n in enumerate(sys.argv[1:] or CELLS): R=np.random.default_rng(100+sum(map(ord,n))); CELLS[n](n)
