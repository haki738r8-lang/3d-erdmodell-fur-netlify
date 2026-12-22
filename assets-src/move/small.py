from cars import *
def tb(M,mat,pts,r,c,pu,seg=6,cap=True):M.add(mat,*tube(pts,r,pu.sw(c),seg,cap))
def bike():
    im=np.zeros((256,512,3));im[:240,:424]=partsheet(' ',0,0)
    class P(PUV):
        def px(s,x,y):return(x/512,y/256)
    pu=P(0,0);sw=pu.sw;M=Mesh();R=.345;xr,xf=-.53,.54;ax=lambda x:(x,0,R)
    def ring(R_,r,x,c,seg,n,mat='trim'):
        a=np.linspace(0,2*np.pi,seg+1);b=np.linspace(0,2*np.pi,n+1);Q=[];N=[]
        for u in a:
            for v in b:
                e=np.array([np.cos(u),0,np.sin(u)]);nn=e*np.cos(v)+np.array([0,1,0])*np.sin(v);Q.append(e*R_+nn*r+[x,0,R]);N.append(nn)
        i=np.arange(seg*(n+1)).reshape(seg,n+1)[:,:-1].ravel();T=np.concatenate([np.stack([i,i+1,i+n+2],1),np.stack([i,i+n+2,i+n+1],1)]);M.add(mat,*fixw(np.array(Q),np.array(N),np.tile([sw(c)],(len(Q),1)),T))
    for x in(xr,xf):
        ring(R-.019,.019,x,'rubber',26,5);ring(R-.045,.010,x,'rim',26,3)
        for k in range(18):
            a=2*np.pi*k/18+(.09 if k%2 else -.09);b=2*np.pi*k/18;s=.03*(1 if k%2 else -1);p0=np.array([x+.022*np.cos(a),s,R+.022*np.sin(a)]);p1=np.array([x+(R-.05)*np.cos(b),0,R+(R-.05)*np.sin(b)]);tb(M,'trim',[p0,p1],.0016,'chrome',pu,3,False)
        tb(M,'trim',[(x,-.055,R),(x,.055,R)],.018,'grey',pu,8)
        a=np.linspace(np.radians(20 if x>0 else 5),np.radians(160 if x>0 else 170),9);Q=np.concatenate([np.stack([x+(R+.022)*np.cos(a),np.full(9,y),R+(R+.022)*np.sin(a)],1) for y in(-.026,.026)]);k=np.arange(8);T=np.concatenate([np.stack([k,k+1,k+10],1),np.stack([k,k+10,k+9],1)]);N=np.concatenate([np.stack([np.cos(a),0*a,np.sin(a)],1)]*2);U=np.tile([sw('black')],(18,1));M.add('trim',*fixw(Q,N,U,T));M.add('trim',*fixw(Q,-N,U,T))
    bb=(-.09,0,.29);seat=(-.245,0,.80);hb=(.36,0,.86);ht=(.385,0,.77);p=lambda a,b,r=.0165:tb(M,'paint',[a,b],r,'body',pu,8)
    p(bb,(-.225,0,.74),.017);p(bb,(.405,0,.70),.020);p((-.215,0,.70),ht,.016);p((.35,0,.90),(.41,0,.67),.021)
    for g in(-1,1):p((-.09,g*.03,.29),(xr,g*.058,R),.010);p((-.215,g*.015,.70),(xr,g*.058,R),.0085);tb(M,'paint',[(.412,g*.02,.665),(.43,g*.05,.63),(.475,g*.056,.50),(xf,g*.056,R)],[.014,.014,.013,.010],'body',pu,7)
    tb(M,'trim',[(-.225,0,.74),(-.262,0,.90)],.0135,'chrome',pu,8);tb(M,'trim',[(.35,0,.88),(.335,0,1.0),(.39,0,1.03)],.013,'black',pu,7)
    h=[(.26,s*y,z) for s,y,z in ((-1,.30,1.045),)];tb(M,'trim',[(.20,-.30,1.05),(.30,-.27,1.055),(.385,-.12,1.035),(.39,0,1.03),(.385,.12,1.035),(.30,.27,1.055),(.20,.30,1.05)],.011,'gunmetal',pu,7)
    for g in(-1,1):
        tb(M,'trim',[(.17,g*.306,1.048),(.295,g*.272,1.056)],.0165,'black',pu,8);tb(M,'trim',[(.31,g*.25,1.045),(.375,g*.27,1.02),(.35,g*.33,1.01)],.0055,'chrome',pu,5);tb(M,'trim',[(.36,g*.20,1.04),(.44,g*.08,.96),(.42,g*.03,.80)],.003,'black',pu,4,False)
    # saddle
    P_,N_,U_,T_=ellipsoid((-.255,0,.925),(.145,.082,.032),lambda q:sw('black'),14,7,2.4);w=np.clip((.145-(P_[:,0]+.255))/.29,0,1);P_=P_.copy();P_[:,1]*=.22+.85*w**1.3;P_[:,2]+=.018*np.abs((P_[:,0]+.255)/.145)**2;M.add('trim',P_,N_,U_,T_)
    # crank, chain, pedals
    ch=lambda x,R_,r_,y,z,c:[M.add('trim',*moved(paint(rl([(R_,.003),(r_,.003)],20,lambda *a:(0,0)),sw(c)),R=np.diag([1,g,1]),t=(x,y,z))) for g in(-1,1)]
    ch(-.09,.092,.055,-.052,.29,'grey');ch(xr,.045,.012,-.052,R,'grey');tb(M,'trim',[(-.09,-.052,.383),(xr,-.052,R+.046)],.0045,'gunmetal',pu,4);tb(M,'trim',[(-.09,-.052,.198),(xr,-.052,R-.046)],.0045,'gunmetal',pu,4);tb(M,'trim',[(-.09,-.075,.29),(-.09,.075,.29)],.018,'grey',pu,7)
    for g,a in((-1,.5),(1,.5+np.pi)):e=(-.09+.17*np.cos(a),g*.085,.29+.17*np.sin(a));tb(M,'trim',[(-.09,g*.075,.29),e],.0095,'gunmetal',pu,5);M.add('trim',*boxm((e[0],g*.135,e[2]),(.085,.085,.018),(*sw('black'),)*2))
    # rack, lights, stand, bell
    for g in(-1,1):tb(M,'trim',[(-.26,g*.05,.745),(-.42,g*.06,.755),(-.76,g*.06,.755)],.006,'black',pu,5);tb(M,'trim',[(-.62,g*.06,.755),(xr,g*.066,R)],.005,'black',pu,5)
    for x in(-.45,-.60,-.76):tb(M,'trim',[(x,-.06,.755),(x,.06,.755)],.005,'black',pu,5)
    M.add('lampR',*boxm((-.775,0,.735),(.02,.07,.03),(*sw('red'),)*2));M.add('trim',*moved(paint(rl([(.032,-.03),(.036,.02),(.030,.024)],12,lambda *a:(0,0)),sw('black')),R=rot('z',-np.pi/2),t=(.46,0,.79)));M.add('lampF',*moved(paint(rl([(.031,.021),(.001,.023)],12,lambda *a:(0,0)),sw('drl')),R=rot('z',-np.pi/2),t=(.46,0,.79)));tb(M,'trim',[(.41,0,.78),(.45,0,.79)],.007,'black',pu,5)
    tb(M,'trim',[(-.17,.03,.27),(-.20,.13,.03)],.009,'gunmetal',pu,6)
    # lean onto the kickstand (left)
    R_=rot('x',-np.radians(5));O=Mesh()
    for k,l in M.d.items():
        for m in l:O.add(k,*moved(m,R=R_))
    Image.fromarray((lin2s(im)*255+.5).astype(np.uint8)).save(OUT+'mvBike.webp',quality=88,method=6)
    F=Mesh();b=lambda pts,r,c='body',mat='paint',seg=3:F.add(mat,*tube(pts,r,sw(c),seg,False))
    for x in(xr,xf):
        a=np.linspace(0,2*np.pi,11)[:-1];k=np.arange(10);k2=(k+1)%10
        for y,n in((.014,1),(-.014,-1)):
            Q=np.concatenate([np.stack([x+r*np.cos(a),np.full(10,y),R+r*np.sin(a)],1) for r in(R,R-.05)]);F.add('trim',*fixw(Q,np.tile([[0,n,0.]],(20,1)),np.tile([sw('rubber')],(20,1)),np.concatenate([np.stack([k,k2,k2+10],1),np.stack([k,k2+10,k+10],1)])))
    b([bb,(-.255,0,.9)],.02);b([bb,(.40,0,.70)],.02);b([(-.215,0,.70),ht],.018);b([bb,(xr,0,R)],.018);b([(-.215,0,.70),(xr,0,R)],.014);b([(.345,0,1.0),(.41,0,.67),(xf,0,R)],.018);b([(.22,-.30,1.05),(.38,0,1.03),(.22,.30,1.05)],.014,'black','trim');F.add('trim',*boxm((-.255,0,.92),(.27,.13,.05),(*sw('black'),)*2));b([(-.26,0,.75),(-.76,0,.755)],.03,'black','trim')
    O2=Mesh()
    for k,l in F.d.items():
        for m in l:O2.add(k,*moved(m,R=R_))
    i=dict(near=write_glb(OUT+'mvBike_near.glb',O,'mvBike.webp','mvBike_near'),far=write_glb(OUT+'mvBike_far.glb',O2,'mvBike.webp','mvBike_far'));print({k:(v['triangles'],v['dimensions']) for k,v in i.items()});json.dump(i,open('info_bike.json','w'))
def pedfar():
    cols=dict(coat=(.80,.80,.80),pants=(.045,.05,.065),skin=(.52,.33,.24),hair=(.05,.035,.025),shoe=(.03,.028,.025));im=np.zeros((32,160,3));uv={}
    for i,(k,c) in enumerate(cols.items()):im[:,i*32:i*32+32]=c;uv[k]=((i*32+16)/160,.5)
    im=np.repeat(im,1,0);I=Image.fromarray((lin2s(im)*255+.5).astype(np.uint8)).resize((256,64),Image.NEAREST);I.save(OUT+'mvPedFar.webp',quality=95);M=Mesh();a=lambda m,pts,r,c,s=5,cap=False:M.add(m,*tube(pts,r,uv[c],s,cap))
    for g,ph in((-1,1),(1,-1)):
        hip=(0,g*.085,.88);kn=(.16 if ph>0 else -.02,g*.09,.50);an=(.30 if ph>0 else -.34,g*.09,.09 if ph>0 else .17);a('trim',[hip,kn,an],[.085,.062,.045],'pants',5);M.add('trim',*boxm((an[0]+.06,an[1],an[2]-.045),(.26,.09,.08),(*uv['shoe'],)*2,R=rot('y',-.15 if ph>0 else .6)));q=.20*-ph;a('paint',[(0,g*.215,1.40),(q*.6-.02,g*.27,1.13),(q*1.5+.05,g*.26,.92)],[.065,.055,.045],'coat',4);M.add('trim',*boxm((q*1.65+.06,g*.26,.88),(.08,.05,.10),(*uv['skin'],)*2)) if ph>0 else None
    P=[];N=[];n=6
    for z,rx,ry in((.72,.15,.20),(1.02,.135,.185),(1.36,.13,.215),(1.50,.05,.07)):
        for t in np.linspace(0,2*np.pi,n,endpoint=False):P.append((rx*np.cos(t),ry*np.sin(t),z));N.append((np.cos(t)/rx,np.sin(t)/ry,1. if z>1.3 else 0));N[-1]=np.array(N[-1])/np.linalg.norm(N[-1])
    T=[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n] for i in range(3) for k in range(n)]+[[i*n+k,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(3) for k in range(n)];M.add('paint',*fixw(np.array(P),np.array(N),np.tile([uv['coat']],(len(P),1)),np.array(T)))
    e=ellipsoid((.02,0,1.64),(.10,.078,.125),lambda q:uv['skin'],6,3,2.);P,N,U,T=e;c=P[T].mean(1);h=(c[:,2]>1.66)|(c[:,0]<0.0);M.add('trim',P,N,U,T[~h]);M.add('trim',P,N,np.tile([uv['hair']],(len(P),1)),T[h])
    i=dict(far=write_glb(OUT+'mvPedFar.glb',M,'mvPedFar.webp','mvPedFar'));print(i);json.dump(i,open('info_pedfar.json','w'))
bike();pedfar()
