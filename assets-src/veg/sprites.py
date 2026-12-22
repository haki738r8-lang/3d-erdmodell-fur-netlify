# scanned leaves -> clean sprites (tip up, stem bottom-centre), bark tiles
import numpy as np, math
from PIL import Image, ImageFilter, ImageDraw
D='dl/'
def comp(mask, seed):
    # connected component by iterated dilation
    m=Image.fromarray((mask*255).astype('u1')); cur=np.zeros(mask.shape,bool); cur[seed]=True
    while True:
        g=np.asarray(Image.fromarray((cur*255).astype('u1')).filter(ImageFilter.MaxFilter(9)))>0
        g&=mask
        if (g==cur).all(): return cur
        cur=g
def load(n,a='Alpha',diff=None):
    import glob
    d=Image.open(diff or glob.glob(D+n+'/*%s*diff*'%('leaves_' if a.startswith('leaves') else 'twig_' if a.startswith('twig') else ''))[0]).convert('RGB')
    al=Image.open(D+n+'/'+a+'.png'); A=np.asarray(al).astype(float)
    if A.ndim==3:A=A[...,0]
    return np.asarray(d).astype(float),A/A.max()
def sprite(n,box,name,a='Alpha',rot=0,open_=9,tint=None,size=256,scale=376,keep=False,sat=None,diff=None):
    rgb,al=load(n,a,diff); k=1024/scale; x0,y0,x1,y1=[int(v*k) for v in box]
    r=rgb[y0:y1,x0:x1];m=al[y0:y1,x0:x1]>.5
    if open_:
        im=Image.fromarray((m*255).astype('u1')).filter(ImageFilter.MinFilter(open_)).filter(ImageFilter.MaxFilter(open_+4 if open_>3 else open_)); o=(np.asarray(im)>0)&m
    else:o=m
    if not keep:
        ys,xs=np.nonzero(o); c=np.argmin((xs-(x1-x0)/2)**2+(ys-(y1-y0)/2)**2); o=comp(o,(ys[c],xs[c]))
    if sat is not None:
        g=r.mean(-1,keepdims=True); r=g+(r-g)*sat
    if tint is not None:
        mean=r[o].mean(0); r=np.clip(r*(np.array(tint)/mean),0,255)
    # bleed colour outwards
    out=np.dstack([r,o*255.]).astype('u1'); im=Image.fromarray(bleed(out),'RGBA')
    if rot: im=im.rotate(rot,expand=True,resample=Image.BICUBIC)
    al=np.asarray(im)[...,3]>100; ys,xs=np.nonzero(al); im=im.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
    s=(size-4)/max(im.size); im=im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))),Image.LANCZOS)
    c=Image.new('RGBA',(size,size)); c.paste(im,((size-im.width)//2,size-2-im.height)); c=Image.fromarray(bleed(np.asarray(c).copy()),'RGBA')
    c.save(f'spr/{name}.png'); return c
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
def main():
    L=(82,110,46) # linden
    for i,b in enumerate([(160,8,262,140),(278,45,336,118),(72,150,182,292),(264,146,354,272)]): sprite('shrub_01',b,f'lin{i}',tint=[(84,112,46),(92,120,50),(74,104,42),(82,108,48)][i],sat=.8)
    for i,b in enumerate([(8,112,120,238),(116,42,195,134),(176,222,286,344)]): sprite('shrub_03',b,f'lin{4+i}',tint=[(80,106,40),(98,122,52),(70,98,40)][i],sat=.7)
    # hornbeam: narrow, pleated
    for i,b in enumerate([(160,8,262,140),(72,150,182,292),(264,146,354,272)]):
        c=sprite('shrub_01',b,f'hor{i}',tint=[(76,104,44),(68,96,40),(86,112,48)][i],sat=.8)
        w=c.resize((150,256),Image.LANCZOS); o=Image.new('RGBA',(256,256)); o.paste(w,(53,0)); a=np.asarray(o).astype(float)
        yy,xx=np.mgrid[0:256,0:256]; ph=(yy+abs(xx-128)*.9)/13.; a[...,:3]*=(1+.13*np.cos(ph*2*np.pi)*(abs(xx-128)>3))[...,None]
        a[:,126:130,:3]*=1.25; Image.fromarray(bleed(np.clip(a,0,255).astype('u1')),'RGBA').save(f'spr/hor{i}.png')
    # hedge / shrub leaves
    for i,b in enumerate([(66,162,118,242),(60,40,150,72),(250,28,300,60)][:0]): pass
    for i,b in enumerate([(20,265,60,360),(88,238,125,348),(135,260,184,352),(203,252,243,335)]):
        try: sprite('shrub_04',b,f'shr{i}',tint=[(78,102,46),(66,92,42),(84,108,50),(72,96,44)][i],sat=.7,open_=5)
        except Exception as e: print('shr',i,e)
    # plane tree leaves: palmate shape + scanned tissue
    rng=np.random.default_rng(3)
    for i in range(4):
        S=1024; im=Image.new('L',(S,S)); d=ImageDraw.Draw(im); base=(S*.5,S*.93); cen=(S*.5,S*.68)
        lobes=[(90,.62),(38,.52),(142,.52),(-8,.34),(188,.34)]
        lobes=[(a+rng.normal(0,4),l*rng.uniform(.92,1.06)) for a,l in lobes]
        order=sorted(lobes); P=[]
        P.append((base[0]+20,base[1]-70)); 
        for j,(a,l) in enumerate(order):
            r=math.radians(a); u=np.array([math.cos(r),-math.sin(r)]); v=np.array([-u[1],u[0]])*-1; c=np.array(cen)
            wd=l*.30*S; L_=l*S
            side=[]
            # toothed lobe outline: right side out, left side back
            for t,w in ((.42,.95),(.55,1.0),(.60,.78),(.74,.86),(.78,.5),(.9,.42),(1.,.0)): side.append((t,w))
            R_=[c+u*L_*t+v*(-wd)*w for t,w in side]; Lf=[c+u*L_*t+v*wd*w for t,w in side[::-1][1:]]
            # orientation: angles increasing => start at the lower-angle side
            P+= [tuple(q) for q in (Lf[::-1]+[c+u*L_]+R_[::-1][1:] if False else [])]
            lo=[c+u*L_*t+np.array([math.sin(r),math.cos(r)])*wd*w for t,w in side]; hi=[c+u*L_*t-np.array([math.sin(r),math.cos(r)])*wd*w for t,w in side[::-1][1:]]
            P+=[tuple(q) for q in lo+hi]
        P.append((base[0]-20,base[1]-70))
        d.polygon(P,fill=255); d.ellipse((cen[0]-.2*S,cen[1]-.2*S,cen[0]+.2*S,cen[1]+.21*S),fill=255)
        im=im.filter(ImageFilter.GaussianBlur(7)).point(lambda v:255 if v>127 else 0)
        t=Image.open('spr/lin%d.png'%[2,0,3,6][i]).crop((60,90,196,226)).resize((S,S),Image.BICUBIC); T=np.asarray(t.convert('RGB')).astype(float)
        T=T.mean((0,1))+(T-T.mean((0,1)))*.5
        v=Image.new('L',(S,S)); d=ImageDraw.Draw(v)
        bp=(S*.5,S*.86)
        for a,l in lobes:
            r=math.radians(a); tip=(cen[0]+math.cos(r)*l*S*.97,cen[1]-math.sin(r)*l*S*.97); d.line([bp,tip],fill=255,width=11)
            for q in np.linspace(.3,.88,7):
                p=(bp[0]+(tip[0]-bp[0])*q,bp[1]+(tip[1]-bp[1])*q)
                for s in (-1,1):
                    an=math.atan2(-(tip[1]-bp[1]),tip[0]-bp[0])+s*.75; ln=S*.2*(1.05-q)+18
                    d.line([p,(p[0]+math.cos(an)*ln,p[1]-math.sin(an)*ln)],fill=130,width=5)
        V=np.asarray(v.filter(ImageFilter.GaussianBlur(3))).astype(float)/255
        sh=np.asarray(v.filter(ImageFilter.GaussianBlur(22))).astype(float)/255
        T=T*(np.array([(88,114,50),(76,104,44),(98,122,56),(84,106,48)][i])/T.mean((0,1)))
        T=T*(1.12-.5*sh)[...,None]; T=T*(1-V[...,None]*.6)+np.array([150,165,95])*V[...,None]*.6
        o=np.dstack([np.clip(T,0,255),np.asarray(im)]).astype('u1'); Image.fromarray(bleed(np.asarray(Image.fromarray(o,'RGBA').resize((256,256),Image.LANCZOS)).copy()),'RGBA').save(f'spr/pla{i}.png')
    # fir sprays (sheet coords)
    for i,b in enumerate([(75,14,165,120),(245,12,355,142),(112,148,242,296),(238,166,362,312),(202,36,222,86)]):
        sprite('fir_tree_01',b,f'fir{i}',a='twig_alpha',open_=0,size=512 if i in(1,2,3) else 256,tint=(62,82,44),sat=.9)
    sprite('pine_tree_01',(10,10,90,168),'pin0',a='twig_alpha',open_=0,size=256,tint=(80,92,52))
main()
def bark(n,name,tint,sat=1,contrast=1,ao=.8,size=(1024,1024),rot=False,gamma=1,fn=None):
    c=Image.open(D+f'bark/{n}_Diffuse.jpg').convert('RGB'); 
    def g(k):
        try: return np.asarray(Image.open(D+f'bark/{n}_{k}.jpg').convert('L').resize(c.size)).astype(float)/255
        except Exception: return np.ones(c.size[::-1])
    a=np.asarray(c).astype(float); A=g('AO'); H=g('Displacement')
    if rot:a,A,H=[np.rot90(x) for x in (a,A,H)]
    # flatten very low frequencies (tiling), add cavity + tiny relief light
    lum=a.mean(-1); low=np.asarray(Image.fromarray(np.tile(lum,(3,3)).astype('u1')).filter(ImageFilter.GaussianBlur(120))).astype(float)[lum.shape[0]:2*lum.shape[0],lum.shape[1]:2*lum.shape[1]]
    a*= (lum.mean()/np.maximum(low,1))[...,None]**.85
    m=a.mean(-1,keepdims=True); a=m+(a-m)*sat; mean=a.mean((0,1)); a=mean*(a/mean)**contrast
    dz=np.roll(H,2,0)-np.roll(H,-2,0)+np.roll(H,2,1)-np.roll(H,-2,1); dz/=dz.std()+1e-6
    a*=((1-ao)+ao*A/A.mean())[...,None]*(1+.07*np.clip(dz,-2.5,2.5))[...,None]
    a*=np.array(tint)/a.mean((0,1))
    if fn is not None:a=fn(a)
    im=Image.fromarray(np.clip(a,0,255).astype('u1')).resize(size,Image.LANCZOS); im.save(f'tex/{name}.png'); return im
def tnoise(n,f,seed):
    r=np.random.default_rng(seed).random((f,f)); t=np.tile(r,(3,3)); im=Image.fromarray((t*255).astype('u1')).resize((n*3,n*3),Image.BICUBIC); return np.asarray(im)[n:2*n,n:2*n]/255.
def plane(a):
    n=a.shape[0]; ns=tnoise(n,9,1)*.5+tnoise(n,18,2)*.33+tnoise(n,44,3)*.17+tnoise(n,110,5)*.05
    m=a/a.mean((0,1)); d=m.mean(-1,keepdims=True)
    out=a.copy(); L=[(.42,(196,186,148)),(.47,(150,146,104)),(.56,(118,110,82)),(9,(134,122,100))]; prev=-1
    q=np.zeros_like(a)
    for t,c in L:
        k=(ns>prev)&(ns<=t); q[k]=c; prev=t
    q=np.asarray(Image.fromarray(q.astype('u1')).filter(ImageFilter.GaussianBlur(1.2))).astype(float)
    e=np.zeros(ns.shape)
    for t in(.42,.47,.56): e+=np.exp(-((ns-t-.004)/.006)**2)
    return q*(.35+.65*d**.9)*(1-.28*np.clip(e,0,1))[...,None]
bark('bark_brown_02','vegBarkA',(112,102,88),sat=.55,size=(1024,1024))
bark('japanese_zelkova_bark','vegBarkB',(140,130,108),fn=plane)
bark('japanese_hackberry_bark','vegBarkC',(122,119,108),sat=.35)
bark('pine_bark','vegBarkP',(116,92,74),sat=.8)
bark('palm_bark','vegBarkT',(122,106,86),sat=.8,contrast=1.6)
