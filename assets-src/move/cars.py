import sys;from eng import *
def lin2s(c):c=np.clip(c,0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
SW={k:i for i,k in enumerate(['black','rubber','rim','rimd','disc','chrome','floor','red','amber','white','body','grey','mirror','seal','gunmetal','drl'])}
SWC=dict(black=(.030,.030,.032),rubber=(.022,.022,.023),rim=(.50,.51,.53),rimd=(.09,.09,.095),disc=(.26,.255,.25),chrome=(.72,.73,.75),floor=(.012,.012,.012),red=(.30,.008,.008),amber=(.55,.16,.01),white=(.8,.8,.8),body=(.86,.86,.86),grey=(.16,.16,.165),mirror=(.32,.38,.44),seal=(.010,.010,.010),gunmetal=(.17,.175,.185),drl=(.95,.96,1.))
S=1024
class Sheet:
    def __init__(s,charts):s.ch=charts;s.im=np.zeros((S,S,3));s.im[:]=.02;s.parts=None
    def uv(s,name,P):
        c=s.ch[name];a=c['ax'];u=P[:,a[0]]*c.get('sx',1);v=P[:,a[1]];w=c['w'];r=c['r']
        if a[0]==1:u=np.abs(u)
        if a[1]==1:v=np.abs(v)
        return np.stack([(r[0]+(u-w[0])/(w[1]-w[0])*r[2])/S,(r[1]+(1-(v-w[2])/(w[3]-w[2]))*r[3])/S],1)
def partsheet(plate_txt,x0,y0,rear=True):
    """424x240 px block with tyre, plates and swatches; returns image (linear) + uv helpers"""
    W,H=424,240;im=np.zeros((H,W,3));im[:]=.02
    for k,i in SW.items():
        x,y=(i%16)*26,0;im[y:y+24,x:x+26]=SWC[k]
    # tread strip 0..256 x 28..60 (u around 4 pitches), v across
    yy,xx=np.mgrid[0:32,0:256];t=np.full((32,256),.026)
    for g in(8,15,16,23):t[g]=.006
    pit=(xx+np.abs(yy-16)*.9)%21;t[(pit<3)&((yy<7)|(yy>24))]=.005;t[((xx*1.-(yy-16)*1.4)%13<1.5)&(yy>8)&(yy<23)]=.009;im[28:60,:256]=t[...,None]
    # sidewall 0..424 x 62..94  (v0=rim edge ... 1=shoulder)
    y=np.linspace(0,1,32)[:,None];sw=.017+.004*np.sin(y*3.1)+.0*y;sw=np.repeat(sw,W,1);sw[3:5]=.010;sw[26:28]=.012;sw[28:,::7]=.008
    pi=Image.new('L',(W,32),0);d=ImageDraw.Draw(pi)
    for x in(20,232):d.text((x,8),'205/55 R16  91V   RADIAL TUBELESS',font=font(11),fill=255)
    sw=sw+np.asarray(pi)/255.*.035;im[62:94]=sw[...,None]
    # plates 208x44
    for j in range(2):
        p=Image.new('RGB',(208*2,44*2),(236,236,232));d=ImageDraw.Draw(p);d.rectangle((0,0,415,87),outline=(20,20,20),width=5);d.rectangle((5,5,38,82),fill=(16,50,150))
        for k in range(12):
            a=k*np.pi/6;d.ellipse((21+11*np.cos(a)-1.6,24+11*np.sin(a)-1.6,21+11*np.cos(a)+1.6,24+11*np.sin(a)+1.6),fill=(250,210,30))
        d.text((13,50),'D',font=font(24),fill=(250,250,250));fs=60
        while d.textlength(plate_txt,font=font(fs))>345:fs-=2
        d.text((52,44),plate_txt,font=font(fs),fill=(12,12,14),anchor='lm')
        a=(np.asarray(p.resize((208,44),Image.LANCZOS))/255.);a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);im[98:142,j*210:j*210+208]=a*(.85 if j==0 else .8)
    # brake disc / rim back gradient 0..64
    return im
class PUV:
    def __init__(s,x0,y0):s.x,s.y=x0,y0
    def px(s,x,y):return((s.x+x)/S,(s.y+y)/S)
    def sw(s,k):i=SW[k];return s.px((i%16)*26+13,12)
    def rect(s,x,y,w,h):a=s.px(x+.5,y+.5);b=s.px(x+w-.5,y+h-.5);return(a[0],a[1],b[0],b[1])
def rl(prof,*a,**k):return lathe(prof[::-1],*a,**k)
def paint(m,uv):return m[0],m[1],np.tile([uv],(len(m[0]),1)),m[3]
def wheel(pu,R,w,spokes=5,seg=36,style='alloy',Ri=None):
    """wheel centred at 0, axis y, outside = +y. returns list of (P,N,UV,T)"""
    out=[];Ri=Ri or R*.64;h=w/2
    a0=2*np.pi/seg
    # sidewall outer, shoulder, tread, inner
    def uvs(r,y,t,k):
        return pu.px(2+t/(2*np.pi)*420,62+1+30*np.clip((r-Ri)/(R-Ri),0,1))
    out.append(lathe([(Ri,h-.012),(Ri+.012,h-.002),(Ri+(R-Ri)*.45,h+.004),(R-.025,h-.010),(R-.006,h-.028)],seg,uvs))
    tr=lathe([(R-.006,h-.028),(R,h-.06),(R,-h+.06),(R-.006,-h+.028)],seg,lambda r,y,t,k:(0,0))
    P,N,U,T=tr;P=P[T.ravel()];N=N[T.ravel()];T=np.arange(len(P)).reshape(-1,3);an=np.arctan2(P[:,2],P[:,0]);c=an.reshape(-1,3);c=np.where(c-c[:,:1]>3,c-2*np.pi,np.where(c-c[:,:1]<-3,c+2*np.pi,c));base=np.floor((c.min(1)+1e-4)/(4*a0))*4*a0
    U=np.stack([*pu.px(1+(c-base[:,None]).ravel()/(4*a0)*170,28+1.5+29*(.5-P[:,1]/w))],1);out.append((P,N,U,T))
    out.append(paint(lathe([(R-.006,-h+.028),(R-.03,-h+.005),(Ri,-h+.01)],seg//2,lambda *a:(0,0)),pu.sw('rubber')))
    # rim lip + barrel
    out.append(paint(rl([(Ri-.004,h-.016),(Ri+.004,h-.004),(Ri-.010,h-.006),(Ri-.020,h-.022)],seg,lambda *a:(0,0)),pu.sw('rim')))
    out.append(paint(rl([(Ri-.020,h-.022),(Ri-.035,h-.10)],seg//2,lambda *a:(0,0)),pu.sw('rimd')))
    disc=R*.44
    out.append(paint(rl([(disc,h-.095),(disc*.45,h-.09)],seg//2,lambda *a:(0,0)),pu.sw('disc')))
    out.append(paint(rl([(Ri-.03,h-.105),(0.001,h-.105)],seg//2,lambda *a:(0,0)),pu.sw('floor')))
    # caliper
    out.append(boxm((disc*.86,h-.075,.02),(.07,.05,.15),(*pu.sw('grey'),*pu.sw('grey'))))
    if style=='alloy':
        prof=[(Ri*.20,h-.026),(Ri*.45,h-.034),(Ri*.75,h-.030),(Ri-.014,h-.018)]
        for k in range(spokes):
            for off in(-1,1):
                th=2*np.pi*k/spokes+off*.17;P=[];N=[];T=[]
                for i,(r,y) in enumerate(prof):
                    sh=(1-i/3)*.45*(-off)*.17*2.2;a=th+sh;hw=[.017,.013,.013,.018][i];c,s=np.cos(a),np.sin(a);rad=np.array([c,0,s]);tan=np.array([-s,0,c])
                    p=rad*r+np.array([0,y,0])
                    for q,dy,n in((-1.25,-.03,-tan),(-1,-.003,-tan*.8+[0,.6,0]),(-.45,.004,-tan*.1+[0,1,0]),(.45,.004,tan*.1+[0,1,0]),(1,-.003,tan*.8+[0,.6,0]),(1.25,-.03,tan)):
                        P.append(p+tan*q*hw+np.array([0,dy,0]));N.append(n/np.linalg.norm(n))
                for i in range(3):
                    for j in range(5):
                        a=i*6+j;T+=[[a,a+1,a+7],[a,a+7,a+6]]
                P=np.array(P);U=np.tile([pu.sw('rim')],(len(P),1)).astype(float)
                for i in range(4):U[i*6]=U[i*6+5]=pu.sw('rimd')
                out.append(fixw(P,np.array(N),U,np.array(T)))
        out.append(paint(rl([(Ri*.27,h-.05),(Ri*.26,h-.026),(Ri*.20,h-.020),(Ri*.115,h-.022)],20,lambda *a:(0,0)),pu.sw('rim')))
        out.append(paint(rl([(Ri*.115,h-.022),(Ri*.10,h-.014),(.001,h-.012)],12,lambda *a:(0,0)),pu.sw('grey')))
        for k in range(5):
            a=2*np.pi*(k+.5)/5;out.append(paint(rl([(.009,h-.03),(.008,h-.019),(.0005,h-.018)],6,lambda *a:(0,0)),pu.sw('rimd')));out[-1]=moved(out[-1],t=(Ri*.185*np.cos(a),.001,Ri*.185*np.sin(a)))
    else: # steel truck/bus wheel: dished disc with holes hub nuts
        out.append(paint(rl([(Ri-.02,h-.03),(Ri*.80,h-.05),(Ri*.62,h-.085 if style!='front' else h-.03),(Ri*.42,h-.085 if style!='front' else h-.012)],seg,lambda *a:(0,0)),pu.sw('gunmetal')))
        hub=h-.085 if style!='front' else h-.012
        out.append(paint(rl([(Ri*.42,hub),(Ri*.34,hub+.02),(Ri*.30,hub+.055),(.001,hub+.065)],18,lambda *a:(0,0)),pu.sw('grey')))
        for k in range(10):
            a=2*np.pi*k/10;out.append(moved(paint(rl([(.017,-.005),(.016,.022),(.001,.028)],6,lambda *a:(0,0)),pu.sw('chrome')),t=(Ri*.53*np.cos(a),hub-.001,Ri*.53*np.sin(a))))
        for k in range(8):
            a=2*np.pi*(k+.5)/8;out.append(moved(paint(rl([(.03,0),(.001,.001)],8,lambda *a:(0,0)),pu.sw('floor')),t=(Ri*.80*np.cos(a),h-.046,Ri*.80*np.sin(a))))
    return out
def farwheel(pu,R,w,seg=12):
    h=w/2;Ri=R*.64;a=np.linspace(0,2*np.pi,seg,endpoint=False);c,q=np.cos(a),np.sin(a);o=np.ones(seg)
    P=np.concatenate([np.stack([R*c,h*o,R*q],1),np.stack([R*c,(h-.12)*o,R*q],1)]);N=np.stack([c,0*c,q],1);k=np.arange(seg);k2=(k+1)%seg
    out=[paint(fixw(P,np.concatenate([N,N]),P[:,:2],np.concatenate([np.stack([k,k2,k2+seg],1),np.stack([k,k2+seg,k+seg],1)])),pu.sw('rubber'))]
    Y=lambda r,y:np.stack([r*c,y*o,r*q],1);up=lambda n:np.tile([[0,1.,0]],(n,1))
    out.append(paint(fixw(np.concatenate([Y(R,h),Y(Ri,h)]),up(2*seg),np.zeros((2*seg,2)),np.concatenate([np.stack([k,k2,k2+seg],1),np.stack([k,k2+seg,k+seg],1)])),pu.sw('rubber')))
    out.append(paint(fixw(Y(Ri,h),up(seg),np.zeros((seg,2)),np.array([[0,i,i+1] for i in range(1,seg-1)])),pu.sw('gunmetal')));return out
