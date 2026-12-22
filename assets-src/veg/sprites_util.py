import numpy as np
def bleed(a,it=24):
    a=a.copy(); f=a.astype(float); w=(a[...,3]>128).astype(float); col=f[...,:3]*w[...,None]
    r,g=col,w; res=f[...,:3].copy(); done=w>0; mean=(col.sum((0,1))/max(w.sum(),1))
    R=[1,2,4,8,16,40]
    for rad in R:
        ims=[np.asarray(Image.fromarray(c.astype('f4')).filter(ImageFilter.BoxBlur(rad))) if False else box(c,rad) for c in (col[...,0],col[...,1],col[...,2],w)]
        ok=(ims[3]>1e-3)&~done
        for i in range(3): res[...,i][ok]=(ims[i]/np.maximum(ims[3],1e-6))[ok]
        done|=ok
    res[~done]=mean; a[...,:3]=np.clip(res,0,255).astype('u1'); return a
def box(c,r):
    for ax in (0,1):
        p=np.pad(c,[(r+1,r) if i==ax else (0,0) for i in (0,1)]); s=np.cumsum(p,ax); n=c.shape[ax]
        c=(np.take(s,np.arange(2*r+1,2*r+1+n),ax)-np.take(s,np.arange(0,n),ax))/(2*r+1)
    return c
