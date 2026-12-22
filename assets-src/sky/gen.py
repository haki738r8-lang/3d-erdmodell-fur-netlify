# Erzeugt skNoise.webp (vier 64er Würfel, je 8x8 Scheiben, grau) und skWaves.webp (kachelbares Wellenfeld)
import numpy as np
from PIL import Image
N=64; rs=np.random.default_rng(7)
g=(np.arange(N)+.5)/N; X,Y,Z=np.meshgrid(g,g,g,indexing='ij'); P=np.stack([X,Y,Z],-1).astype(np.float32)
def perlin(f,seed):
    r=np.random.default_rng(seed); G=r.normal(size=(f,f,f,3)); G/=np.linalg.norm(G,axis=-1,keepdims=True)
    q=P*f; i=np.floor(q).astype(int); d=q-i; u=d**3*(d*(d*6-15)+10); o=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                gg=G[(i[...,0]+a)%f,(i[...,1]+b)%f,(i[...,2]+c)%f]; v=(gg*(d-np.array([a,b,c]))).sum(-1)
                o=o+v*(u[...,0] if a else 1-u[...,0])*(u[...,1] if b else 1-u[...,1])*(u[...,2] if c else 1-u[...,2])
    return o
def fbm(f,n,seed,gain=.5): 
    s=0;a=1
    for k in range(n): s=s+a*perlin(f*2**k,seed+k); a*=gain
    return s
def worley(f,seed):
    r=np.random.default_rng(seed); C=r.random((f,f,f,3)); q=P*f; i=np.floor(q).astype(int); d=q-i; m=np.full(X.shape,9.)
    for a in (-1,0,1):
        for b in (-1,0,1):
            for c in (-1,0,1):
                p=C[(i[...,0]+a)%f,(i[...,1]+b)%f,(i[...,2]+c)%f]+np.array([a,b,c]); m=np.minimum(m,((p-d)**2).sum(-1))
    return 1-np.clip(np.sqrt(m),0,1)
def n01(a,lo=.5,hi=99.5): l,h=np.percentile(a,[lo,hi]); return np.clip((a-l)/(h-l),0,1)
pf=n01(fbm(4,4,10)); wf=n01(.6*worley(4,30)+.28*worley(8,31)+.12*worley(16,32))
base=n01(pf*.45+wf*.55+.25*pf*wf)
det=n01(.56*worley(5,41)+.3*worley(10,42)+.14*worley(20,43))
low=n01(fbm(3,5,60)); rid=n01(1-np.abs(fbm(3,4,80))*2.2)
def sheet(v): return np.block([[ (v[:,:,j*8+i].T) for i in range(8)] for j in range(8)])
A=np.block([[sheet(base),sheet(det)],[sheet(low),sheet(rid)]])
im=Image.fromarray((A*255+.5).astype(np.uint8)).convert('RGB'); im.save('../../public/assets/skNoise.webp',quality=88,method=6)
# Wellen: Phillips-artiges Spektrum, Neigung in R/G, Höhe in B
M=512; k=np.fft.fftfreq(M,1/M); kx,ky=np.meshgrid(k,k); K=np.hypot(kx,ky); K[0,0]=1
al=np.arctan2(ky,kx); D=.25+.75*np.cos(al-.5)**2
A=K**-1.75*np.exp(-(4./K)**2)*np.exp(-(K/150.)**2)*np.sqrt(D); A[0,0]=0
F=A*np.exp(2j*np.pi*rs.random((M,M))); h=np.fft.ifft2(F).real; F=np.fft.fft2(h)
sx=np.fft.ifft2(1j*kx*F).real; sy=np.fft.ifft2(1j*ky*F).real; s=np.sqrt((sx**2+sy**2).mean()/2); 
en=lambda a:np.clip(.5+a*.5/3.2,0,1)
W=np.stack([en(sx/s),en(sy/s),en(h/h.std())],-1); Image.fromarray((W*255+.5).astype(np.uint8)).save('../../public/assets/skWaves.webp',quality=93,method=6)
Image.fromarray(np.hstack([(np.block([[base[:,:,8]],[det[:,:,8]]]).repeat(4,0).repeat(4,1)*255).astype(np.uint8),(W[...,0]*255).astype(np.uint8)])).save('prev.png')
