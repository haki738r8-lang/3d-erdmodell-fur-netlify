# rast.py out.png W H tint item... ; item = path@az,el,zoom[,y]  (y: file is Y-up)
import sys,json,struct,numpy as np,os
from numba import njit
from PIL import Image
def load(path):
    b=open(path,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bn=b[28+n:]
    def acc(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        return np.frombuffer(bn,t,a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],c)
    out=[]
    for p in j['meshes'][0]['primitives']:
        m=j['materials'][p['material']];pb=m['pbrMetallicRoughness'];im=None
        if 'baseColorTexture' in pb:
            t=j['textures'][pb['baseColorTexture']['index']];s=t.get('source',t.get('extensions',{}).get('EXT_texture_webp',{}).get('source'));im=np.asarray(Image.open(os.path.join(os.path.dirname(path),j['images'][s]['uri'])).convert('RGB')).astype(np.float32)/255;im=im**2.2
        at=p['attributes'];out.append((m['name'],acc(at['POSITION']).astype(np.float64),acc(at['NORMAL']).astype(np.float64),acc(at['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in at else None,acc(p['indices']).reshape(-1,3).astype(np.int64),im,np.array(pb.get('baseColorFactor',[1,1,1,1])[:3])))
    return out
@njit(cache=True)
def raster(S,Z,T,N,U,WP,im,tint,gl,W,H,zb,col,eye,sun):
    th,tw=im.shape[:2]
    for t in range(len(T)):
        a,b,c=T[t]
        if Z[a]<.05 or Z[b]<.05 or Z[c]<.05:continue
        x0,y0=S[a];x1,y1=S[b];x2,y2=S[c];ar=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if ar>=-1e-9:continue   # backface
        for py in range(max(0,int(min(y0,y1,y2))),min(H-1,int(max(y0,y1,y2))+1)+1):
            for px in range(max(0,int(min(x0,x1,x2))),min(W-1,int(max(x0,x1,x2))+1)+1):
                X=px+.5;Y=py+.5;w0=((x1-X)*(y2-Y)-(x2-X)*(y1-Y))/ar;w1=((x2-X)*(y0-Y)-(x0-X)*(y2-Y))/ar;w2=1-w0-w1
                if w0<0 or w1<0 or w2<0:continue
                q0=w0/Z[a];q1=w1/Z[b];q2=w2/Z[c];z=1/(q0+q1+q2)
                if z>=zb[py,px]:continue
                zb[py,px]=z;q0*=z;q1*=z;q2*=z
                u=(U[a,0]*q0+U[b,0]*q1+U[c,0]*q2)*tw-.5;v=(U[a,1]*q0+U[b,1]*q1+U[c,1]*q2)*th-.5
                iu=int(np.floor(u));iv=int(np.floor(v));fu=u-iu;fv=v-iv;C=np.zeros(3)
                for dy in range(2):
                    for dx in range(2):
                        ww=(fu if dx else 1-fu)*(fv if dy else 1-fv);C+=ww*im[min(max(iv+dy,0),th-1),min(max(iu+dx,0),tw-1)]
                C=C*tint;n=N[a]*q0+N[b]*q1+N[c]*q2;n=n/np.sqrt((n*n).sum()+1e-12);P=WP[a]*q0+WP[b]*q1+WP[c]*q2;V=eye-P;V=V/np.sqrt((V*V).sum())
                d=max(0.,(n*sun).sum());amb=.38+.28*n[2];L=C*(amb*np.array([.85,.95,1.1])+d*np.array([1.75,1.6,1.4]))
                if gl>0:
                    nv=max(0.,(n*V).sum());R=2*nv*n-V;F=.04+.96*(1-nv)**5;s=R[2]
                    sky=np.array([.45,.60,.85])*(.6+.6*(1-max(s,0.))**2) if s>0 else np.array([.13,.13,.13]);
                    if s>-.08 and s<=0:sky=sky*(-s/.08)+(1+s/.08)*np.array([.5,.55,.6])
                    L=L+F*gl*sky;h=max(0.,(R*sun).sum());L=L+gl*6*(F+.03)*h**600+gl*.10*h**20
                col[py,px]=L
def render(path,az,el,zoom,W,H,tint,yup=False,ss=2,mesh=None):
    M=mesh or load(path);W*=ss;H*=ss;A=np.concatenate([m[1] for m in M]);rt=(lambda p:np.stack([p[:,0],-p[:,2],p[:,1]],1)) if yup else (lambda p:p)
    A=rt(A);lo,hi=A.min(0),A.max(0);c=(lo+hi)/2;r=np.linalg.norm(hi-lo)/2;a,e=np.radians(az),np.radians(el);d=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]);f=1.45*H*1.5
    eye=c+d*r*3.6/zoom*(1.45*1.5/2.2);fw=-d;rg=np.cross(fw,[0,0,1]);rg/=np.linalg.norm(rg);up=np.cross(rg,fw)
    sun=np.array([np.cos(a-1.0)*.62,np.sin(a-1.0)*.62,.75]);sun/=np.linalg.norm(sun)
    zb=np.full((H,W),1e9);yy,xx=np.mgrid[0:H,0:W];D=fw+((xx-W/2)/f)[...,None]*rg-((yy-H/2)/f)[...,None]*up;col=np.zeros((H,W,3))
    s=np.clip(D[...,2]/np.linalg.norm(D,axis=-1),-1,1);col[:]=np.where((s>0)[...,None],np.array([.62,.72,.85])*(1-.5*np.clip(s*3,0,1))[...,None],np.array([.3,.3,.3]))
    # ground with blob shadow
    t=np.where(D[...,2]<-1e-6,(lo[2]-eye[2])/np.minimum(D[...,2],-1e-6),1e9);G=eye+D*t[...,None];gx=G[...,0]-c[0]-0;gy=G[...,1]-c[1];hs=(hi-lo)/2
    dd=np.maximum(np.abs(gx)-hs[0]*.93,np.abs(gy)-hs[1]*.85);sh=1-.72*np.clip(1-dd/.18,0,1);ok=D[...,2]<-1e-6;col=np.where(ok[...,None],np.array([.27,.27,.275])*sh[...,None],col)
    for nm,P,N,U,T,im,fac in M:
        P=rt(P);N=rt(N);q=P-eye;z=q@fw;S=np.stack([W/2+f*(q@rg)/z,H/2-f*(q@up)/z],1);S=S.copy()
        if U is None:U=np.zeros((len(P),2))
        if im is None:im=np.ones((2,2,3),np.float32)
        tn=np.array(tint) if 'paint' in nm else np.ones(3)
        raster(S,z,T,N,U,P,im.astype(np.float64),tn*fac,{'paint':1.,'glass':1.3,'lampF':1.,'lampR':1.}.get(nm,.12),W,H,zb,col,eye,sun)
    c=col*1.0;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=np.clip(c,0,1)**(1/2.2);c=c.reshape(H//ss,ss,W//ss,ss,3).mean((1,3));return Image.fromarray((c*255).astype(np.uint8))
if __name__=='__main__':
    out,W,H,tint=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),[float(x) for x in sys.argv[4].split(',')];I=[]
    for it in sys.argv[5:]:
        p,o=it.split('@');o=o.split(',');
        if '/' not in p:p='/home/user/erde/public/assets/'+p+'.glb'
        I.append(render(p,float(o[0]),float(o[1]),float(o[2]),W,H,tint,len(o)>3))
    n=2 if len(I)>1 else 1;o=Image.new('RGB',(W*n,H*((len(I)+n-1)//n)))
    for i,im in enumerate(I):o.paste(im,(i%n*W,i//n*H))
    o.save('/tmp/claude-0/s/334990732506/scratchpad/'+out)
