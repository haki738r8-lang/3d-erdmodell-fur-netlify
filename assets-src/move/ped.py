# builds one pedestrian: python ped.py <id>
import bpy,bmesh,sys,math,json,os
import numpy as np
sys.path.append('/home/user/erde/assets-src/move/venv/lib/python3.13/site-packages')
from mathutils import Vector,Matrix
from PIL import Image,ImageDraw,ImageFilter
D=json.load(open('peds.json'));ID=sys.argv[1];C=D[ID];rng=np.random.default_rng(int(ID[-1]))
DON=None
if C.get('coat'):   # long-sleeved shirt of a donor body: surface from which the coat is grown
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='dec/'+C.get('donor','cop_m' if '_m' in C['src'] else 'cop_f')+'.glb')
    r_=bpy.data.objects['Human.rig'];o=next(o for o in bpy.data.objects if o.type=='MESH' and o.data.materials and o.data.materials[0].name.startswith('Suit'));me=o.data
    DON=dict(P=np.array([v.co for v in me.vertices]),T=np.array([p.vertices[:] for p in me.polygons]),M={b.name:np.array(b.matrix_local) for b in r_.data.bones},W=[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in me.vertices])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f"dec/{C['src']}.glb")
S=bpy.context.scene;S.render.fps=30;rig=bpy.data.objects['Human.rig']
obs={ (o.data.materials[0].name if o.data.materials else ''):o for o in bpy.data.objects if o.type=='MESH'}
key={}
for k,o in obs.items():
    for t in('Skin','Brows','Eyes','Top','Suit','Shoes','Hair'):
        if k.startswith(t):key['Top' if t=='Suit' else t]=o
imgs={}
for k,o in key.items():
    for x in o.data.materials[0].node_tree.nodes:
        if x.type=='TEX_IMAGE' and 'normal' not in x.image.name:
            i=x.image;a=np.array(i.pixels[:],np.float32).reshape(i.size[1],i.size[0],-1)[::-1];imgs[k]=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8),'RGBA')
def setact(n):
    a=bpy.data.actions[n]
    for t in list(rig.animation_data.nla_tracks):rig.animation_data.nla_tracks.remove(t)
    rig.animation_data.action=a
    try:rig.animation_data.action_slot=a.slots[0]
    except Exception:pass
    return a
# --- bake relaxed finger pose of the walk into the rest mesh and move finger weights to the hand
a=setact('walk');S.frame_set(int(a.frame_range[0])+1);bpy.context.view_layer.update()
FM={}
for s in 'lr':
    H=rig.pose.bones['hand_'+s];Hr=rig.data.bones['hand_'+s].matrix_local
    for f in('index','middle','pinky','ring','thumb'):
        for i in(1,2,3):
            n=f'{f}_0{i}_{s}';FM[n]=np.array(Hr@H.matrix.inverted()@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted())
rig.data.pose_position='REST';bpy.context.view_layer.update()
class M_:pass
def get(o):
    """numpy mesh: P, tri T, loop uv, weights matrix"""
    me=o.data;m=M_();n=len(me.vertices);P=np.empty(n*3);me.vertices.foreach_get('co',P);m.P=P.reshape(-1,3);me.calc_loop_triangles();L=me.loop_triangles;T=np.empty(len(L)*3,int);L.foreach_get('vertices',T);m.T=T.reshape(-1,3);l=np.empty(len(L)*3,int);L.foreach_get('loops',l)
    uv=np.empty(len(me.loops)*2);me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);m.U=np.zeros((n,2));m.U[T]=uv[l]
    N=np.empty(n*3);me.vertices.foreach_get('normal',N);m.N=N.reshape(-1,3);W=np.zeros((n,len(BN)));gn=[g.name for g in o.vertex_groups];add=np.zeros((n,3));tot=np.zeros(n)
    for v in me.vertices:
        for g in v.groups:
            b=gn[g.group];w=g.weight
            if b in FM:
                q=FM[b]@np.append(m.P[v.index],1);add[v.index]+=w*(q[:3]-m.P[v.index]);b='hand_'+b[-1]
            if b in BI:W[v.index,BI[b]]+=w
    m.P=m.P+add;m.W=W/np.maximum(W.sum(1,keepdims=True),1e-9);return m
BN=[b.name for b in rig.data.bones if b.name not in FM];BI={b:i for i,b in enumerate(BN)}
J={b:np.array(rig.data.bones[b].head_local) for b in BN}
A=1024;atlas=np.zeros((A,A,4),np.float32);R=dict(Skin=(0,0,512,512),Top=(512,0,512,512),Shoes=(0,512,256,256),Hair=(256,512,256,256),Brows=(0,768,128,128),Eyes=(128,768,128,128),cf=(512,512,512,256),cb=(512,768,512,256),knit=(0,896,256,128),knit2=(256,896,256,128),lin=(256,768,256,128))
def put(k,im):
    x,y,w,h=R[k];a=np.asarray(im.convert('RGBA').resize((w,h),Image.LANCZOS),np.float32)/255;atlas[y:y+h,x:x+w]=a
def tint(im,rgb,gain=1.,sat=0.,con=1.,mask=None):
    a=np.asarray(im,np.float32)/255;g=a[...,:3].mean(-1,keepdims=True);m=np.median(g[(a[...,3]>.5)&(g[...,0]>.04) if mask is None else mask>.5]);g2=np.clip((g/m-1)*con+1,0,3);c=(1-sat)*g2*np.array(rgb)*gain+sat*a[...,:3];return Image.fromarray((np.clip(np.concatenate([c,a[...,3:]],-1),0,1)*255).astype(np.uint8),'RGBA')
def uvmap(k,U,vflip=True):
    x,y,w,h=R[k];u=np.clip(U[:,0]%1.0000001,.004,.996);v=np.clip(U[:,1]%1.0000001,.004,.996);return np.stack([(x+u*w)/A,1-(y+(1-v)*h)/A],1)
parts=[]
def addpart(P,T,U,W,name,target=None):
    used=np.unique(T);mp=np.full(len(P),-1);mp[used]=np.arange(len(used));parts.append(dict(P=P[used],T=mp[T],U=U[used],W=W[used],name=name,target=target))
skin=get(key['Skin']);top=get(key['Top']);shoes=get(key['Shoes']);hair=get(key['Hair']);brow=get(key['Brows']);eyes=get(key['Eyes'])
zs=lambda n:J[n][2]
hem=C.get('hem');coat=C.get('coat')
shell_=M_()
if DON:
    MM={b:np.array(rig.data.bones[b].matrix_local)@np.linalg.inv(DON['M'][b]) for b in DON['M'] if b in rig.data.bones};n=len(DON['P']);shell_.P=np.zeros((n,3));shell_.W=np.zeros((n,len(BN)));shell_.T=DON['T'];shell_.S=np.zeros(n)
    for i,(p,g) in enumerate(zip(DON['P'],DON['W'])):
        t=sum(w for b,w in g);q=np.append(p,1)
        for b,w in g:
            shell_.P[i]+=w/t*(MM[b]@q)[:3];b2='hand_'+b[-1] if b in FM else b;
            if b2 in BI:shell_.W[i,BI[b2]]+=w/t
# ------------------------------------------------ coat from the body surface
def mkcoat():
    t=C.get('thick',.03);bm=bmesh.new();lay=bm.verts.layers.int.new('i');vs=[bm.verts.new(p) for p in shell_.P];bm.verts.ensure_lookup_table()
    for i,v in enumerate(vs):v[lay]=i
    ok=['pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','neck_01','thigh_l','thigh_r','hand_l','hand_r'];k=shell_.W[:,[BI[b] for b in ok]].sum(1)>.55
    hd=shell_.W[:,[BI['hand_l'],BI['hand_r']]].sum(1)>.9
    for T in shell_.T:
        if k[T].all() and not hd[T].all():
            try:bm.faces.new([vs[i] for i in T])
            except ValueError:pass
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4)
    zc=J['pelvis'][2]+.075
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,zc),plane_no=(0,0,1),clear_inner=True)
    nk=J['neck_01'];bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,nk[1]-.02,nk[2]+.012),plane_no=(0,.28,1),clear_outer=True)
    for s,sg in(('l',1),('r',-1)):
        h,e=J['hand_'+s],J['lowerarm_'+s];d=(h-e)/np.linalg.norm(h-e);co=h-d*.012
        F=[f for f in bm.faces if f.calc_center_median().x*sg>.25];g=list({v for f in F for v in f.verts})+list({x for f in F for x in f.edges})+F
        bmesh.ops.bisect_plane(bm,geom=g,plane_co=co,plane_no=d,clear_outer=True)
    # keep the biggest island
    seen=set();best=[]
    for v in bm.verts:
        if v in seen:continue
        st=[v];isl=[];seen.add(v)
        while st:
            q=st.pop();isl.append(q)
            for e in q.link_edges:
                o=e.other_vert(q)
                if o not in seen:seen.add(o);st.append(o)
        if len(isl)>len(best):best=isl
    bs=set(best);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in bs],context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.normal_update()
    for v in bm.verts:v.co+=v.normal*(t+.012)
    bnd=lambda v:v.is_boundary
    for _ in range(C.get('smooth',12)):
        new={v:sum((e.other_vert(v).co for e in v.link_edges),Vector())/len(v.link_edges) for v in bm.verts if not bnd(v)}
        nb={v:sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary),Vector())/2 for v in bm.verts if bnd(v)}
        for v,c in list(new.items())+list(nb.items()):v.co=v.co.lerp(c,.55)
    # flat hem ring, then skirt rings
    low=[v for v in bm.verts if bnd(v) and v.co.z<zc+.12 and abs(v.co.x)<.25]
    for v in low:v.co.z=zc
    wl={}
    E=[e for e in bm.edges if e.is_boundary and e.verts[0] in set(low) and e.verts[1] in set(low)]
    n=max(1,int(round((zc-hem)/.085)));ring=E;dz=(zc-hem)/n;fl=C.get('flare',.05);c0=Vector((0,sum(v.co.y for v in low)/max(len(low),1),0))
    marks=[];q=top.P[np.abs(top.P[:,0])<.26];qa=np.arctan2(q[:,1]-c0.y,q[:,0]);qr=np.hypot(q[:,0],q[:,1]-c0.y)
    def need(co):
        a=math.atan2(co.y-c0.y,co.x);da=np.abs((qa-a+np.pi)%(2*np.pi)-np.pi);z_=max(co.z,J['pelvis'][2]-.10);k=(np.abs(q[:,2]-z_)<.05)&(da<.30);return (qr[k].max() if k.any() else 0)+t+.004
    for i in range(1,n+1):
        r=bmesh.ops.extrude_edge_only(bm,edges=ring);nv=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)];ring=[g for g in r['geom'] if isinstance(g,bmesh.types.BMEdge)]
        for v in nv:
            d=Vector((v.co.x-c0.x,v.co.y-c0.y,0));v.co+=d*0+Vector((0,0,-dz));v[lay]=-1;marks.append((v,i/n))
        for v in nv:
            d=Vector((v.co.x,v.co.y-c0.y,0));r_=d.length;g=max(r_,need(v.co)+fl*i/n*(1+.5*abs(d.y)/max(r_,.01)));v.co+=d*((g-r_)/max(r_,1e-3))
        for _ in range(3):
            nn={v:sum((e.other_vert(v).co for e in v.link_edges if e in set(ring)),Vector())/2 for v in nv}
            for v,c in nn.items():v.co=v.co.lerp(Vector((c.x,c.y,v.co.z)),.5)
    # inner lining so that one never looks into the shell
    r=bmesh.ops.extrude_edge_only(bm,edges=ring);nv=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)]
    lin=set(nv)
    for v in nv:v.co=Vector((v.co.x*.10,c0.y+(v.co.y-c0.y)*.10,v.co.z+.06));v[lay]=-1;marks.append((v,1.))
    # stand-up collar
    up=[e for e in bm.edges if e.is_boundary and min(q.co.z for q in e.verts)>nk[2]-.10 and max(abs(q.co.x) for q in e.verts)<.16];ch=C.get('collar',.055);r=bmesh.ops.extrude_edge_only(bm,edges=up);nv=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)];ne=[g for g in r['geom'] if isinstance(g,bmesh.types.BMEdge)]
    for v in nv:v.co+=Vector(((v.co.x)*.06,(v.co.y-nk[1])*.10,ch))
    r=bmesh.ops.extrude_edge_only(bm,edges=ne);nv2=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)]
    for v in nv2:v.co=Vector((v.co.x*.40,nk[1]+(v.co.y-nk[1])*.40,v.co.z-ch*1.1));lin.add(v)
    # cuffs
    cu=[e for e in bm.edges if e.is_boundary and abs(e.verts[0].co.x)>.3];r=bmesh.ops.extrude_edge_only(bm,edges=cu);
    for v in [g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)]:
        s='l' if v.co.x>0 else 'r';h=J['hand_'+s];e=J['lowerarm_'+s];d=(h-e)/np.linalg.norm(h-e);p=np.array(v.co);q=h+d*np.dot(p-h,d);v.co=Vector(q+(p-q)*.12-d*.016);lin.add(v)
    bmesh.ops.triangulate(bm,faces=bm.faces[:]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.verts.index_update()
    P=np.array([v.co for v in bm.verts]);T=np.array([[v.index for v in f.verts] for f in bm.faces]);
    # weights: nearest body vertices, skirt blends pelvis/thighs
    from scipy.spatial import cKDTree
    sel=np.where(k)[0];tr=cKDTree(shell_.P[sel]);d,i=tr.query(P,6);w=1/(d+.004);w/=w.sum(1,keepdims=True);W=(shell_.W[sel[i]]*w[...,None]).sum(1)
    for b in('thigh_l','thigh_r','calf_l','calf_r'):pass
    mk={v.index:f for v,f in marks};ix=np.array(list(mk),int);f=np.array([mk[q] for q in ix]);z=P[ix,2];leg=np.clip((zs('thigh_l')-z)/(zs('thigh_l')-zs('calf_l')),0,1.25)
    s=np.clip(P[ix,0]/.075,-1,1)*.5+.5;s=s*s*(3-2*s);th=np.clip(.15+.95*leg,0,.90 if hem>.65 else .80);W[ix]=0;W[ix,BI['pelvis']]=1-th;W[ix,BI['thigh_l']]=th*s;W[ix,BI['thigh_r']]=th*(1-s)
    for b in('hand_l','hand_r'):
        o='lowerarm_'+b[-1];W[:,BI[o]]+=W[:,BI[b]];W[:,BI[b]]=0
    # planar front/back uv
    x0,x1,z0,z1=-.60,.60,hem-.02,nk[2]+.10;fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);fr=fn[:,1]<0;l=np.array(sorted(v.index for v in lin),int);isl=np.isin(T,l).any(1)
    U=np.stack([(P[:,0]-x0)/(x1-x0),(P[:,2]-z0)/(z1-z0)],1)
    out=[]
    for sel_,rk in((fr&~isl,'cf'),(~fr&~isl,'cb'),(isl,'lin')):out.append((T[sel_],uvmap(rk,U)))
    n=len(P);T=np.concatenate([out[0][0],out[1][0]+n,out[2][0]+2*n]);bm.free()
    return np.concatenate([P]*3),T,np.concatenate([o[1] for o in out]),np.concatenate([W]*3),(x0,x1,z0,z1)
def fabric(ext):
    x0,x1,z0,z1=ext;w,h=1024,512;xx=x0+(np.arange(w)+.5)/w*(x1-x0);zz=z1-(np.arange(h)+.5)/h*(z1-z0);X,Z=np.meshgrid(xx,zz)
    from scipy.ndimage import gaussian_filter as gf
    n=lambda s,a:(lambda q:(q-q.mean())/q.std()*a)(gf(rng.standard_normal((h,w)),s))
    out=[];st=C['coat'];col=np.array(C['col'])
    J_=J;sh=zs('spine_03')
    for back in(0,1):
        g=1+n((10,26),.05)+n((30,8),.045)
        ax=np.abs(X);torso=ax<.235
        # sleeve direction coordinate
        a,b=J['upperarm_l'],J['hand_l'];dx,dz=b[0]-a[0],b[2]-a[2];L=np.hypot(dx,dz);s=((ax-a[0])*dx+(Z-a[2])*dz)/L;arm=(ax>.215+.10*np.clip((1.30-Z)*1.,0,1)*0)&(Z>1.0)
        def ln(d,wd,dark):return 1-dark*np.exp(-(d/wd)**2)
        if st in('puffer','puffer_long'):
            p=.085;q=np.where(arm,s,Z+.006*np.sin(X*40))/p;fr=q%1;sh_=np.sin(np.pi*fr)**.55;g*=.60+.46*sh_*(1+.12*(fr-.5)*2);g*=1+n((2.5,6),.045)
            g*=1-.10*np.exp(-((fr-.02)/.05)**2)
        else:
            g*=1+n(.8,.045 if st=='wool' else .02);g*=np.where(arm,1+.06*np.sin(s*60+X*20),1)
            g*=np.where(torso,ln(Z-(zs('pelvis')+.06),.006,.30 if st in('parka',) else .0),1)
        if st=='wool' and C.get('herr'):g*=1+.05*np.sign(np.sin((X+np.abs((Z*40)%2-1)*.01)*700))
        c=g[...,None]*col
        if not back:
            c*=(ln(X-.0,.004,.62)*np.where(Z<9,1,1))[...,None]
            if st=='wool':
                for zb in np.arange(zs('spine_02')+.10,hem+.22,-.13):
                    for xb in(.055,-.055) if C.get('double') else(.022,):
                        r=np.hypot(X-xb,Z-zb);c=np.where((r<.0125)[...,None],np.array(C.get('btn',[.03,.03,.03]))*(1+.8*(r<.008))[...,None],c*(1-.35*np.exp(-((r-.013)/.004)**2))[...,None])
                # lapels
                zt=zs('neck_01')+.02
                for sg in(1,-1):
                    d=np.abs(X*sg-(.012+(Z-(zt-.30))*.30));m=(Z>zt-.30)&(X*sg>0);c*=np.where(m,1-.55*np.exp(-(d/.0045)**2),1)[...,None]
                    c*=np.where(m&(X*sg<(.012+(Z-(zt-.30))*.30)),1.07,1)[...,None]
            else:
                zp=np.abs(X)<.0035;c=np.where((zp&((Z*400).astype(int)%2==0))[...,None],np.array([.55,.55,.56]),c)
            zpk=zs('pelvis')+.03 if st!='wool' else zs('pelvis')-.03
            for sg in(1,-1):
                d=np.abs((X*sg-.135)+(Z-zpk)*.35);m=np.abs(Z-zpk)<.075;c*=np.where(m,1-.6*np.exp(-(d/.004)**2),1)[...,None]
                if st=='parka':
                    bx=np.maximum(np.abs(X*sg-.125)-.07,np.abs(Z-zpk+.02)-.085);c*=(1-.5*np.exp(-(bx/.0035)**2))[...,None];fl=np.maximum(np.abs(X*sg-.125)-.073,np.abs(Z-zpk-.05)-.022);c*=(1-.5*np.exp(-(fl/.0035)**2))[...,None]
        else:c*=ln(X,.003,.25 if st=='wool' else .0)[...,None]
        if C.get('stripe'):
            c=np.where((torso&(np.abs(Z-(zs('spine_02')+.16))<.035))[...,None],np.array(C['stripe'])*g[...,None],c)
        c*=(1-.45*np.exp(-np.clip(Z-hem,0,1)/.012)*.6)[...,None]*(1-.22*np.exp(-((ax-.225)/.03)**2)*(Z<1.32)*(Z>1.0))[...,None]
        im=np.concatenate([np.clip(c,0,1),np.ones((h,w,1))],-1);put('cb' if back else 'cf',Image.fromarray((im*255).astype(np.uint8),'RGBA'))
    a=np.ones((8,8,4));a[...,:3]=np.array(C.get('lining',[.05,.05,.055]));put('lin',Image.fromarray((a*255).astype(np.uint8),'RGBA'))
def knit(k,col,rib=.010,cols=None):
    w,h=512,256;Y,X=np.mgrid[0:h,0:w];a=X/16.;g=.78+.30*np.abs(np.sin(a*np.pi))**.7;v=((Y/9.+np.abs((a%1)-.5)*1.2)%1);g*=.86+.2*v;c=g[...,None]*np.array(col)
    if cols:
        for i,q in enumerate(cols):c=np.where((((X//32)%(2*len(cols)))==2*i+1)[...,None],g[...,None]*np.array(q),c)
    put(k,Image.fromarray((np.concatenate([np.clip(c,0,1),np.ones((h,w,1))],-1)*255).astype(np.uint8),'RGBA'))
# ------------------------------------------------ textures
put('Skin',tint(imgs['Skin'],C['skin'],1,.0,1.05) if C.get('skin') else imgs['Skin']);put('Shoes',tint(imgs['Shoes'],C['shoe']) if C.get('shoe') else imgs['Shoes'])
h=imgs['Hair'];put('Hair',tint(h,C['hair'],1,0,.9) if C.get('hair') else h);b=imgs['Brows'];put('Brows',tint(b,np.array(C['hair'])*.7) if C.get('hair') else b);put('Eyes',imgs['Eyes'])
T_=imgs['Top']
# clothes: recolour trousers / shirt separately using a mask rasterised from uv
def rast(m,sel,n=512):
    im=Image.new('L',(n,n),0);d=ImageDraw.Draw(im)
    for t in m.T[sel]:d.polygon([(float(m.U[i,0]%1*n),float((1-m.U[i,1]%1)*n)) for i in t],fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(5)),np.float32)/255
zw=zs('pelvis')+.03;cz=top.P[top.T].mean(1);armv=(np.abs(cz[:,0])>.23)&(cz[:,2]>.78);pan=(cz[:,2]<zw)&~armv
if C.get('pants') or C.get('shirt'):
    a=np.asarray(T_.resize((512,512)),np.float32)/255;m=rast(top,pan)[...,None]
    if C.get('pants'):
        b=np.asarray(tint(T_.resize((512,512)),C['pants'],1,0,C.get('pcon',1.),m[...,0]),np.float32)/255;a=np.concatenate([a[...,:3]*(1-m)+b[...,:3]*m,a[...,3:]],-1)
    if C.get('shirt'):
        s=rast(top,~pan)[...,None]*(1-m);b=np.asarray(tint(T_.resize((512,512)),C['shirt'],1,0,.6,s[...,0]),np.float32)/255;c=b[...,:3]
        if C.get('knit'):
            Y,X=np.mgrid[0:512,0:512];c=c*(.93+.10*np.abs(np.sin(X/4.*np.pi))**.6)[...,None]
        a=np.concatenate([a[...,:3]*(1-s)+c*s,a[...,3:]],-1)
    T_=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8),'RGBA')
put('Top',T_);atlas[0:512,512:1024,3]=1;atlas[0:512,0:512,3]=1;atlas[512:768,0:256,3]=1;atlas[768:896,128:256,3]=1
# ------------------------------------------------ visible skin : remove everything covered by clothes
from mathutils.bvhtree import BVHTree
cov=[]
Tt=top.T
if coat:
    P,T,U,W,ext=mkcoat();fabric(ext);addpart(P,T,U,W,'coat',C.get('tcoat',1550));cov.append(BVHTree.FromPolygons(P.tolist(),T.tolist()))
    keep=(top.P[top.T][:,:,2].max(1)<hem+.125)&(np.abs(cz[:,0])<.30);Tt=top.T[keep]
addpart(top.P,Tt,uvmap('Top',top.U),top.W,'top',C.get('ttop',900 if coat else 2500));cov.append(BVHTree.FromPolygons(top.P.tolist(),top.T.tolist()));cov.append(BVHTree.FromPolygons(shoes.P.tolist(),shoes.T.tolist()))
hid=np.zeros(len(skin.P),bool)
for i,(p,n) in enumerate(zip(skin.P,skin.N)):
    if skin.W[i,BI['head']]>.6:continue
    for b in cov:
        q=b.ray_cast(Vector(p)-Vector(n)*.012,Vector(n),.085)
        if q[0] is not None:hid[i]=True;break
z=skin.P[:,2]
if coat:hid|=(z>hem+.12)&(z<zs('neck_01')-.02)&(skin.W[:,[BI['hand_l'],BI['hand_r']]].sum(1)<.3)
sT=skin.T[~hid[skin.T].all(1)];cc=skin.P[sT].mean(1);hw=skin.W[sT].mean(1);ishand=(hw[:,BI['hand_l']]+hw[:,BI['hand_r']])>.3;ishead=(hw[:,BI['head']]+hw[:,BI['neck_01']])>.4
U=uvmap('Skin',skin.U)
hat=C.get('hat');hz=None
sc_=np.clip((skin.P[:,2]-(zs('head')+.085))/.03,0,1)*np.clip((skin.P[:,1]-(J['head'][1]-.075))/.03,0,1);addpart(skin.P-skin.N*(.007*sc_)[:,None],sT[ishead],U,skin.W,'head',C.get('thead',1450));
if ishand.any():
    if C.get('glove'):
        g=np.tile([(R['lin'][0]+20)/A,1-(R['lin'][1]+20)/A],(len(skin.P),1));addpart(skin.P+skin.N*.002,sT[ishand],g,skin.W,'hands',460)
    else:addpart(skin.P,sT[ishand],U,skin.W,'hands',520)
rest=~ishand&~ishead
if rest.any():
    if True:
        g=np.tile([(R['lin'][0]+20)/A,1-(R['lin'][1]+20)/A],(len(skin.P),1));addpart(skin.P-skin.N*(.0 if C.get('tights') else .006),sT[rest],g,skin.W,'legs',400)
    else:addpart(skin.P,sT[rest],U,skin.W,'legs',400)
hd=skin.P[skin.W[:,BI['head']]>.8];top_z=hd[:,2].max();cy=(hd[hd[:,2]>top_z-.10][:,1].min()+hd[hd[:,2]>top_z-.10][:,1].max())/2
hT=hair.T
if hat:
    knit('knit',C['hatcol']);rim=top_z-.098;P=[];U=[];nr,ns=9,28;hh=hd[hd[:,2]>rim-.01]
    a=np.linspace(0,2*np.pi,ns+1);bv=BVHTree.FromPolygons(skin.P.tolist(),skin.T.tolist());rad=[]
    prof=[(rim-.012,.010,0),(rim-.008,.021,.0),(rim+.030,.023,.16),(rim+.036,.016,.18)]+[(None,.016,t) for t in(.35,.55,.75,.9,1.)]
    slo=lambda y:(y-cy)*-.16
    for zz,off,t in prof:
        for u in a:
            d=Vector((math.cos(u),math.sin(u),0))
            if zz is None:
                q=(t-.18)/.82*math.pi/2;b0=rim+.036;dirv=Vector((d.x*math.cos(q),d.y*math.cos(q),math.sin(q)));o=Vector((0,cy,b0))
            else:dirv=d;o=Vector((0,cy,zz))
            h_=bv.ray_cast(o+dirv*.4,-dirv,.6)[0];p=(h_ if h_ else o+dirv*.09)+dirv*off
            if zz is None:p+=Vector((0,.010,.012))*t
            p.z+=slo(p.y);P.append(p);U.append((u/(2*np.pi),.02+t*.9))
    P=np.array(P);k=np.arange(ns);T=np.concatenate([np.concatenate([np.stack([i*(ns+1)+k,i*(ns+1)+k+1,(i+1)*(ns+1)+k+1],1),np.stack([i*(ns+1)+k,(i+1)*(ns+1)+k+1,(i+1)*(ns+1)+k],1)]) for i in range(len(prof)-1)]);W=np.zeros((len(P),len(BN)));W[:,BI['head']]=1;addpart(P,T,uvmap('knit',np.array(U)),W,'hat')
    c=hair.P[hair.T];hT=hair.T[(c[:,:,2]-slo(c[:,:,1])).max(1)<rim+.018]
if C.get('scarf'):
    knit('knit2',C['scarf'],cols=C.get('scarf2'));nk=J['neck_01'];P=[];U=[];ns,nt=24,7
    c0=np.array([0,nk[1]+.005,nk[2]+.045])
    for i in range(ns+1):
        u=2*np.pi*i/ns;r0=np.array([.088*np.cos(u),.098*np.sin(u),.012*np.sin(u)+.004*np.sin(5*u)])
        for j in range(nt+1):
            v=2*np.pi*j/nt;rr=np.array([np.cos(u),np.sin(u),0]);P.append(c0+r0+rr*(.026+.004*np.sin(3*u))*np.cos(v)+np.array([0,0,1])*.046*np.sin(v));U.append((i/ns*3%1 if i<ns else .999,j/nt))
    P=np.array(P);T=[];[T.extend([[i*(nt+1)+j,(i+1)*(nt+1)+j,(i+1)*(nt+1)+j+1],[i*(nt+1)+j,(i+1)*(nt+1)+j+1,i*(nt+1)+j+1]]) for i in range(ns) for j in range(nt)]
    U=np.array([(((i//(nt+1))/ns*2.999)%1,(i%(nt+1))/nt) for i in range(len(P))]);W=np.zeros((len(P),len(BN)));W[:,BI['neck_01']]=.35;W[:,BI['spine_03']]=.65;addpart(P,np.array(T),uvmap('knit2',U),W,'scarf')
if C.get('bag'):   # small backpack
    y0=skin.P[(np.abs(skin.P[:,2]-1.22)<.04)&(np.abs(skin.P[:,0])<.1)][:,1].max()+C.get('thick',.03)+.0;zc=zs('spine_03')+.06;sc=np.array([.145,.075,.21]);a=np.linspace(0,2*np.pi,17);b=np.linspace(-np.pi/2,np.pi/2,10);A_,B_=np.meshgrid(a,b);sp=lambda v:np.sign(v)*np.abs(v)**.55
    u=np.stack([sp(np.cos(B_))*sp(np.cos(A_)),sp(np.cos(B_))*sp(np.sin(A_)),sp(np.sin(B_))],-1).reshape(-1,3);P=u*sc+[0,y0+.06,zc];i=np.arange(9*17).reshape(9,17)[:,:-1].ravel();T=np.concatenate([np.stack([i,i+1,i+18],1),np.stack([i,i+18,i+17],1)]);W=np.zeros((len(P),len(BN)));W[:,BI['spine_03']]=1
    im=Image.new('RGBA',(512,256),tuple(int(255*q) for q in C['bag'])+(255,));d=ImageDraw.Draw(im);dk=tuple(int(110*q) for q in C['bag'])+(255,)
    d.rectangle((90,120,166,215),outline=dk,width=4);d.line((90,150,166,150),fill=(150,150,150,255),width=3);d.arc((60,20,196,140),180,360,fill=dk,width=4);d.line((60,80,60,230),fill=dk,width=4);d.line((196,80,196,230),fill=dk,width=4);put('knit',im)
    U=np.stack([np.clip(.25+u[:,0]*.23,0,1),np.clip(.5+u[:,2]*.48,0,1)],1);addpart(P,T,uvmap('knit',U),W,'bag')
addpart(hair.P,hT,uvmap('Hair',hair.U),hair.W,'hair',C.get('thair',1000));addpart(brow.P,brow.T,uvmap('Brows',brow.U),brow.W,'brow',110);addpart(eyes.P,eyes.T,uvmap('Eyes',eyes.U),eyes.W,'eyes',120);addpart(shoes.P,shoes.T,uvmap('Shoes',shoes.U),shoes.W,'shoes',500)
# ------------------------------------------------ to blender, decimate, join, export
for o in [o for o in bpy.data.objects if o.type=='MESH']:bpy.data.objects.remove(o)
im=Image.fromarray((np.clip(atlas,0,1)*255).astype(np.uint8),'RGBA');im.save(f'ped/{ID}.png')
mat=bpy.data.materials.new('person');mat.use_nodes=True;nt=mat.node_tree;tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(os.path.abspath(f'ped/{ID}.png'));bs=nt.nodes['Principled BSDF'];nt.links.new(tx.outputs[0],bs.inputs['Base Color']);nt.links.new(tx.outputs[1],bs.inputs['Alpha']);bs.inputs['Roughness'].default_value=.8;bs.inputs['Metallic'].default_value=0
obj=[]
for p in parts:
    me=bpy.data.meshes.new(p['name']);me.from_pydata(p['P'].tolist(),[],p['T'].tolist());uv=me.uv_layers.new(name='UVMap');li=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',li);uv.data.foreach_set('uv',p['U'][li].ravel());o=bpy.data.objects.new(p['name'],me);S.collection.objects.link(o)
    for j,b in enumerate(BN):
        ii=np.where(p['W'][:,j]>.004)[0]
        if len(ii):
            g=o.vertex_groups.new(name=b)
            for i in ii:g.add([int(i)],float(p['W'][i,j]),'REPLACE')
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5);
    if p['name'] in('hat','scarf','bag','coat'):bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(me);bm.free();me.shade_smooth()
    if p['target'] and len(me.polygons)>p['target']:
        m=o.modifiers.new('d','DECIMATE');m.ratio=p['target']/len(me.polygons);m.use_collapse_triangulate=True
        if p['name']=='head':  # keep the face dense
            g=o.vertex_groups.new(name='_face');co=np.array([v.co for v in me.vertices]);f=np.clip(((J['head'][1]-.02)-co[:,1])/.06,0,1)*(co[:,2]>zs('head')-.02)
            for i in range(len(co)):g.add([i],float(1-f[i]*.85),'REPLACE')
            m.vertex_group='_face';m.vertex_group_factor=1.
        bpy.ops.object.modifier_apply(modifier='d')
        g=o.vertex_groups.get('_face')
        if g:o.vertex_groups.remove(g)
    me.materials.append(mat);obj.append(o);o.select_set(False)
print(ID,{o.name:len(o.data.polygons) for o in obj},'total',sum(len(o.data.polygons) for o in obj))
for o in obj:o.select_set(True)
bpy.context.view_layer.objects.active=obj[0];bpy.ops.object.join();o=bpy.context.object;o.name=ID;o.data.name=ID
sc=C.get('scale',1.)
rig.data.pose_position='POSE'
# strip finger bones and other actions
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for b in list(rig.data.edit_bones):
    if b.name in FM:rig.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
for a in list(bpy.data.actions):
    if a.name not in('walk','idle'):bpy.data.actions.remove(a)
# stance speed
a=setact('walk');f0,f1=a.frame_range;Q=[]
for i in range(41):
    f=f0+(f1-f0)*i/40;S.frame_set(int(f),subframe=f%1);Q.append([list(rig.pose.bones[b].head) for b in('ball_l','ball_r')])
Q=np.array(Q);dt=(f1-f0)/40/S.render.fps;v=np.diff(Q[:,:,1],axis=0)/dt;zm=(Q[1:,:,2]+Q[:-1,:,2])/2;st=zm<zm.min(0)+.013;mid=[]
for q in(0,1):
    k=np.where(v[:,q]>.4)[0];w=v[k,q];mid.append(np.median(w))
print('v',mid,np.median(v[st]));sp=float(np.mean(mid))
o.parent=rig;m=o.modifiers.new('a','ARMATURE');m.object=rig
json.dump(dict(speed=sp*sc,dur=(f1-f0)/S.render.fps,scale=sc,tris=len(o.data.polygons)),open(f'ped/{ID}.json','w'));print('stance speed',sp*sc,'dur',(f1-f0)/S.render.fps)
rig.animation_data.action=None
for n in('walk','idle'):
    t=rig.animation_data.nla_tracks.new();t.name=n;s=t.strips.new(n,int(round(bpy.data.actions[n].frame_range[0])),bpy.data.actions[n]);s.name=n
    try:s.action_slot=bpy.data.actions[n].slots[0]
    except Exception:pass
rig.name='Rig';bpy.ops.object.select_all(action='DESELECT');o.select_set(True);rig.select_set(True)
bpy.ops.export_scene.gltf(filepath=f'ped/{ID}_raw.glb',use_selection=True,export_format='GLB',export_animation_mode='NLA_TRACKS',export_yup=True,export_skins=True,export_normals=True,export_tangents=False,export_force_sampling=True,export_optimize_animation_size=True,export_image_format='AUTO',export_def_bones=False)
