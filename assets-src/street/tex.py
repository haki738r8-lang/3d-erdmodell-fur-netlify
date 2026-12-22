# Builds the three shared atlases of the street set: st_trim (tiles in U), st_detail, st_alpha
import numpy as np, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R='tex/'; OUT='../../public/assets/'
rng=np.random.default_rng(4); random.seed(4)
def L(n,m='Diffuse'): return np.asarray(Image.open(f'{R}{n}_{m}.jpg').convert('RGB'),np.float32)/255
def shaded(n,k=.55,ao=.8):
    d=L(n)
    try: nr=L(n,'nor_gl')*2-1; d=d*np.clip(1+k*(nr[...,1:2]*.8-nr[...,0:1]*.4),.4,1.7)
    except FileNotFoundError: pass
    try: d=d*(1-ao+ao*L(n,'AO')[...,:1])
    except FileNotFoundError: pass
    return np.clip(d,0,1)
def rs(a,w,h): return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).resize((w,h),Image.LANCZOS),np.float32)/255
def tile_noise(w,h,px,seed=0,oct=3):
    r=np.random.default_rng(seed); o=np.zeros((h,w))
    for i in range(oct):
        n=max(2,int(w/px*2**i)); m=max(2,int(h/px*2**i)); g=r.random((m,n)); g=np.pad(g,((2,2),(2,2)),'wrap')
        im=Image.fromarray((g*255).astype('uint8')).resize((int((n+4)*w/n),int((m+4)*h/m)),Image.BICUBIC)
        a=np.asarray(im,np.float32)/255; x=int(2*w/n); y=int(2*h/m); o+=a[y:y+h,x:x+w]/2**i
    o-=o.mean(); return o/o.std()
def neutral(a,mean=.86,k=1.):
    g=a.mean(-1,keepdims=True) if a.ndim==3 else a[...,None]
    b=np.asarray(Image.fromarray(np.uint8(np.clip(np.tile(g,(3,3,1))[...,0],0,1)*255)).filter(ImageFilter.GaussianBlur(60)),np.float32)/255
    h,w=g.shape[:2]; b=b[h:2*h,w:2*w,None]
    return np.repeat(np.clip(mean*(1+k*(g/np.maximum(b,.02)-1)),0,1),3,-1)
def planks(a,minh=40):
    g=a.mean((1,2)); g=np.convolve(np.pad(g,2,'wrap'),np.ones(5)/5,'valid')
    loc=np.convolve(np.pad(g,30,'wrap'),np.ones(61)/61,'valid'); dip=g-loc
    s=[i for i in range(1,1023) if dip[i]<-.045 and dip[i]<=dip[i-1] and dip[i]<=dip[i+1]]
    k=[]
    for i in s:
        if not k or i-k[-1]>25: k.append(i)
    return [(p+6,q-6) for p,q in zip(k,k[1:]) if q-p>minh]
def tone(a,rgb,sat=1.):
    m=a.reshape(-1,3).mean(0); g=a/m; gm=g.mean(-1,keepdims=True); return np.clip((gm+(g-gm)*sat)*np.array(rgb),0,1)

T=np.zeros((1024,1024,3),np.float32)
hin=shaded('hinoki_planks'); wp=shaded('wood_planks'); grey=np.rot90(shaded('wood_planks_grey')).copy(); br=shaded('brown_planks_09'); pine=shaded('coated_pine')
ph,pw,pg,pb=planks(hin),planks(wp),planks(grey),planks(br); print(len(ph),len(pw),len(pg),len(pb))
def pl(a,l,i): p,q=l[i%len(l)]; return rs(a[p:q],1024,64)
S=[tone(pl(hin,ph,0),(.72,.55,.38)),tone(pl(hin,ph,3),(.68,.51,.345)),tone(pl(hin,ph,6),(.74,.575,.41)),tone(pl(hin,ph,9)[:,::-1],(.60,.43,.285)),
   tone(pl(grey,pg,1),(.56,.53,.48),.6),tone(pl(grey,pg,2),(.62,.585,.53),.6),tone(rs(pine[300:400],1024,64)*.35+rs(pine[300:400],1024,64).mean((0,1))*.65,(.64,.47,.325),.3),tone(pl(br,pb,2),(.70,.60,.47))]
for i,s in enumerate(S): T[i*64:i*64+64]=s
def put(y,h,a): T[y:y+h]=a[:h]
# painted metal / plastic, neutral
gm=neutral(shaded('green_metal_rust',.3)[200:328],.88,.3)
sp=tile_noise(1024,128,26,5,3); fine=rng.normal(0,.012,(128,1024))
gm=gm*(1+.009*sp[...,None])+fine[...,None]
im=Image.fromarray(np.uint8(np.clip(gm,0,1)*255)); d=ImageDraw.Draw(im)
for _ in range(70):
    x,y=rng.integers(0,1024),rng.integers(0,128); l=rng.integers(4,40); a=rng.normal(0,.5); c=int(rng.choice([205,238,170])); d.line([x,y,x+l*math.cos(a),y+l*math.sin(a)],fill=(c,c,c))
for _ in range(7):
    x,y=rng.integers(4,1020),rng.integers(4,124); r=rng.uniform(.7,2.2); d.ellipse([x-r-1,y-r,x+r+1,y+r],fill=(176,146,120)); d.line([x,y,x,y+rng.integers(3,14)],fill=(208,196,182))
put(512,128,np.asarray(im,np.float32)/255)
# galvanised steel: spangle cells + fine drawing lines
pts=rng.random((900,2))*[1024,96]; val=rng.normal(0,1,900); yy,xx=np.mgrid[0:96,0:1024]; best=np.full((96,1024),1e9); lab=np.zeros((96,1024),int)
for i,(x,y) in enumerate(pts):
    dx=np.abs(xx-x); dx=np.minimum(dx,1024-dx); dy=np.abs(yy-y); dd=dx*dx+dy*dy; m=dd<best; best[m]=dd[m]; lab[m]=i
g=  .81+.016*val[lab]+.02*tile_noise(1024,96,60,7,3)+rng.normal(0,.012,(96,1))+rng.normal(0,.01,(96,1024))
put(640,96,np.stack([g*.985,g,g*1.012],-1))
# cast iron / rough: strong small bumps
tr=neutral(shaded('rubberized_track',.6),.82,.7)[0:48]; rust=np.clip(tile_noise(1024,48,50,9,4)-1.1,0,1)[...,None]*.5
put(736,48,tr*(1-rust)+rust*np.array([.78,.55,.40]))
rb=neutral(shaded('rubberized_track',.5),.80,.5)[200:248]; sc=np.clip(tile_noise(1024,48,18,11,2)-1.6,0,1)[...,None]*.07; put(784,48,np.clip(rb+sc,0,1))
# ropes: 3-strand twist, 2 variants
for k,(per,y0) in enumerate([(32,832),(21.333,864)]):
    y,x=np.mgrid[0:32,0:1024]; v=(y+.5)/32; ph_=(x/per+v*1.0)%1; s=np.sin(ph_*math.pi)**.6; fib=.06*np.sin((x/per*9+v*20)*2*math.pi)+rng.normal(0,.03,(32,1024)); g=.45+.45*s+fib*s
    put(y0,32,np.repeat(g[...,None],3,-1))
c=neutral(shaded('concrete_wall_008'),.8,1.)[100:228]*.5+neutral(shaded('gravel_concrete',.35),.8,.9)[0:128]*.5
c*=1+.03*tile_noise(1024,128,90,13,4)[...,None]; im=Image.fromarray(np.uint8(np.clip(c,0,1)*255)); d=ImageDraw.Draw(im)
for _ in range(60):
    x,y=rng.integers(3,1020),rng.integers(3,125); r=rng.uniform(.6,2.); d.ellipse([x-r,y-r,x+r,y+r],fill=(118,114,108)); d.arc([x-r,y-r,x+r,y+r],20,160,fill=(225,222,215))
put(896,128,np.asarray(im,np.float32)/255*np.array([1,.985,.95]))
Image.fromarray(np.uint8(np.clip(T,0,1)*255)).save(OUT+'st_trim.webp',quality=90,method=6)

# ---------------------------------------------------------------- detail atlas
D=Image.new('RGB',(1024,1024),(150,150,150)); F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
import glob
fb=[f for f in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if 'Bold' in f and 'Oblique' not in f and 'Italic' not in f]
F=next((f for f in fb if 'LiberationSans-Bold' in f),fb[0] if fb else None)
font=lambda s: ImageFont.truetype(F,s) if F else ImageFont.load_default(s)
A=lambda a: Image.fromarray(np.uint8(np.clip(a,0,1)*255))
def ss(w,h,bg,fn,k=4):
    im=Image.new('RGB',(w*k,h*k),bg); fn(ImageDraw.Draw(im),k,im); return im.resize((w,h),Image.LANCZOS)
REG={}
def reg(n,x,y,im): D.paste(im,(x,y)); REG[n]=(x,y,im.width,im.height)
# brick 1.0 x 1.5 m, 4 bricks x 19.5 courses, tiles in X
W,H=384,576; mort=neutral(shaded('granular_concrete',.4),.60,.7)*np.array([1,.96,.88]); base=mort[:H,:W].copy()
rb=shaded('red_brick',.5); cw=W/4; chh=H/20
detailb=neutral(shaded('stone_wall_03',.4),.98,.35)[:,:,:1]; fineb=neutral(shaded('gravel_concrete',.3),.98,.6)[:,:,:1]
for r in range(20):
    for c_ in range(4):
        x0=(c_+(.5 if r%2 else 0))*cw+2.2+rng.normal(0,.5); y0=r*chh+2.2+rng.normal(0,.4); w=cw-4.2; h=chh-4.2
        col=np.array([.56,.27,.185])*(1+rng.normal(0,.13))+rng.normal(0,.018,3)
        if rng.random()<.14: col=np.array([.36,.19,.15])
        if rng.random()<.1: col=np.array([.66,.40,.27])
        X,Y=int(x0),int(y0); wi,hi=int(w),int(h); u,v=rng.integers(0,900),rng.integers(0,980)
        pat=col*detailb[v:v+hi,u:u+wi]*fineb[v:v+hi,u:u+wi]
        yy,xx=np.mgrid[0:hi,0:wi]; e=np.minimum(np.minimum(xx,wi-1-xx)/2.5,np.minimum(yy,hi-1-yy)/2.5); pat=pat*(1+.18*(yy<2)[...,None]-.28*(yy>=hi-2)[...,None])
        al=np.clip(e+.35+rng.normal(0,.2,e.shape),0,1)[...,None]
        for i in range(wi):
            xi=(X+i)%W; base[Y:Y+hi,xi]=base[Y:Y+hi,xi]*(1-al[:,i])+pat[:,i]*al[:,i]
        for i in range(-1,wi+1):
            xi=(X+i)%W
            if Y+hi<H: base[Y+hi,xi]*=.55
bl=tile_noise(W,H,150,21,3)[...,None]; base*=1+.05*bl; ys=np.linspace(0,1,H)[:,None,None]; base*=1-.28*np.clip((ys-.85)/.15,0,1)-.12*np.clip((.05-ys)/.05,0,1)
reg('brick',0,0,A(base))
s=shaded('sand_01',.9)*.35+shaded('playground_sand',.9)*.65; s=tone(s,(.76,.665,.50),.7); reg('sand',384,0,A(rs(s[:700,:700],320,320)))
# manhole: iron ring, concrete infill, pattern - from a height field
n=640; y,x=np.mgrid[0:n,0:n]; X=(x-n/2+.5)/(n/2); Y=(y-n/2+.5)/(n/2); r=np.hypot(X,Y); a=np.arctan2(Y,X)
hh=np.zeros((n,n)); iron=np.ones((n,n),bool)
hh+=(r<.97)*1.; hh-=((r>.845)&(r<.865))*1.6
inner=r<.845; ck=((np.floor((X+Y)*9.5)+np.floor((X-Y)*9.5))%2==0); u=((X+Y)*9.5)%1; v=((X-Y)*9.5)%1
stud=(np.abs(u-.5)<.33)&(np.abs(v-.5)<.33); hh+=inner*stud*.8
bandr=(r>.865)&(r<.97); teeth=(np.floor(a/(2*math.pi)*60)%2==0)&(r>.89)&(r<.945); hh+=bandr*teeth*.7
cen=r<.3; hh=np.where(cen,1.0+(r<.285)*.4,hh)
for k in range(4):
    aa=k*math.pi/2+.785; cx,cy=.62*math.cos(aa),.62*math.sin(aa); m=np.hypot(X-cx,Y-cy)<.075; hh=np.where(m,-1.4,hh)
HI=Image.fromarray(np.uint8(np.clip(hh*60+120,0,255))).filter(ImageFilter.GaussianBlur(1.5)); dt=ImageDraw.Draw(HI)
dt.text((n/2,n/2-26),'KANAL',font=font(46),fill=250,anchor='mm'); dt.text((n/2,n/2+26),'D 400',font=font(34),fill=250,anchor='mm')
h_=np.asarray(HI.filter(ImageFilter.GaussianBlur(1)),np.float32)/60; gy,gx=np.gradient(h_); sh=np.clip(1+1.5*(-gy*.8-gx*.5),.35,1.9)
ir=neutral(shaded('rubberized_track',.5),.33,.7)[:n,:n]*np.array([1.03,.98,.92]); rustm=np.clip(tile_noise(n,n,160,31,4)*.5,0,1)[...,None]; ir=ir*(1-.5*rustm)+.5*rustm*np.array([.40,.27,.18])
hi=np.clip((h_-2.6)/1.5,0,1)[...,None]; man=ir*sh[...,None]*(.72+.55*hi)
asph=neutral(shaded('granular_concrete',.5),.33,1.)[:n,:n]; man=np.where((r>.985)[...,None],asph,man); reg('manhole',704,0,A(rs(man,320,320)))
def sandst(): return rs(tone(shaded('sand_01',.5)[:512,:512]*.4+neutral(shaded('gravel_concrete',.5),.7,1.)[:512,:512]*.6,(.70,.66,.58),.6),256,256)
reg('stone',384,320,A(sandst()))
wc=shaded('stone_wall_03',.9); reg('washed',640,320,A(rs(tone(wc[:560,:560],(.60,.57,.52),.7),256,256)))
# end grain
n=192; y,x=np.mgrid[0:n,0:n]; r=np.hypot(x-88,y-100)+3*tile_noise(n,n,60,41,2); g=.80+.10*np.sin(r/n*2*math.pi*13)+.03*rng.normal(0,1,(n,n)); im=A(g[...,None]*np.array([.78,.62,.44])); d=ImageDraw.Draw(im)
for aa,l in [(.4,70),(2.7,60),(4.4,85),(5.6,45)]: d.line([88+8*math.cos(aa),100+8*math.sin(aa),88+l*math.cos(aa+.05),100+l*math.sin(aa+.05)],fill=(88,64,42),width=2)
reg('endgrain',896,320,im.resize((128,128),Image.LANCZOS))
def water():
    a=tile_noise(256,256,60,51,4); gy,gx=np.gradient(a); g=np.clip(.5-gy*2.2-gx,0,1)[...,None]; return A(rs(np.array([.20,.30,.31])*(1-g)+g*np.array([.55,.68,.72]),128,128))
reg('water',896,448,water())
def tt(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(46,96,72)); b=int(w*.0105)
    for bx in ([0,0,w,b],[0,h-b,w,h],[0,0,b,h],[w-b,0,w,h],[0,h//2-b//4,w,h//2+b//4]): d.rectangle(bx,fill=(226,226,218))
t=np.asarray(ss(288,160,(0,0,0),tt),np.float32)/255*neutral(shaded('gravel_concrete',.2),.98,.4)[:160,:288]*(1+.05*tile_noise(288,160,70,61,3)[...,None]); reg('ttop',384,576,A(t))
def bb(d,k,im):
    w,h=im.size; b=int(w*.028); d.rectangle([0,0,w-1,h-1],outline=(200,52,34),width=b); x0,x1=w*.336,w*.664; y1=h*.857; y0=y1-h*.43; d.rectangle([x0,y0,x1,y1],outline=(200,52,34),width=b)
t=np.asarray(ss(256,152,(236,236,230),bb),np.float32)/255*neutral(shaded('green_metal_rust',.3),.98,.6)[:152,:256]; reg('board',672,576,A(t))
def P(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(238,240,240)); d.rounded_rectangle([5*k,5*k,w-5*k,h-5*k],8*k,fill=(16,78,150)); d.text((w/2,h/2),'P',font=font(100*k),fill=(245,246,246),anchor='mm')
reg('signP',0,576,ss(128,128,'white',P))
def Hs(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(20,110,62)); d.ellipse([2*k,2*k,w-2*k,h-2*k],fill=(18,112,60)); d.ellipse([8*k,8*k,w-8*k,h-8*k],fill=(250,204,30)); d.text((w/2,h/2),'H',font=font(76*k),fill=(18,112,60),anchor='mm')
reg('signH',128,576,ss(128,128,'white',Hs))
def tab(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,24*k],fill=(24,82,140)); d.text((8*k,12*k),'Abfahrt',font=font(15*k),fill='white',anchor='lm'); d.ellipse([w-22*k,4*k,w-6*k,20*k],fill=(250,204,30)); d.text((w-14*k,12*k),'H',font=font(11*k),fill=(18,112,60),anchor='mm')
    for c in range(3):
        x=(6+c*62)*k; d.rectangle([x,30*k,x+58*k,42*k],fill=(214,224,234)); d.text((x+3*k,36*k),['Mo - Fr','Samstag','Sonntag'][c],font=font(8*k),fill=(20,40,70),anchor='lm')
        for r in range(19):
            y=(48+r*10.6)*k
            if r%2: d.rectangle([x,y-4*k,x+58*k,y+6*k],fill=(236,240,244))
            d.text((x+2*k,y+k),f'{r+5:02d}',font=font(8*k),fill=(20,40,70),anchor='lm')
            for m in range([4,3,2][c]): d.text((x+(17+m*10.5)*k,y+k),f'{(7+m*[15,20,30][c]+r%3)%60:02d}',font=font(int(6.8*k)),fill=(50,50,55),anchor='lm')
    d.text((6*k,h-14*k),'Linie 14  Bahnhof - Rathaus - Stadtpark',font=font(7*k),fill=(60,60,60),anchor='lm')
reg('timetable',0,704,ss(192,272,(250,250,247),tab))
def cmap(d,k,im):
    w,h=im.size; r=random.Random(8); d.rectangle([0,0,w,h],fill=(238,234,224))
    for _ in range(9): x,y=r.random()*w,r.random()*h; s=r.uniform(20,60)*k; d.polygon([(x+s*r.uniform(.6,1)*math.cos(t),y+s*r.uniform(.6,1)*math.sin(t)) for t in [0,1,2,3,4,5]],fill=(196,220,172))
    for _ in range(420):
        x,y=r.random()*w,r.random()*h; a,b=r.uniform(3,9)*k,r.uniform(3,7)*k; d.rectangle([x,y,x+a,y+b],fill=(212,203,192))
    d.line([(-9,h*.7),(w*.3,h*.62),(w*.55,h*.7),(w+9,h*.5)],fill=(150,196,222),width=13*k,joint='curve')
    for _ in range(7):
        a=r.random()*w; b=r.random()*w; d.line([a,0,b,h],fill=(255,255,255),width=3*k); a=r.random()*h; b=a+r.uniform(-60,60)*k; d.line([0,a,w,b],fill=(255,255,255),width=3*k)
    d.line([0,h*.3,w,h*.45],fill=(248,206,110),width=6*k); d.line([w*.35,0,w*.5,h],fill=(248,206,110),width=6*k)
    d.line([0,h*.31,w*.42,h*.375,w*.5,h],fill=(200,50,45),width=2*k); d.ellipse([w*.4,h*.35,w*.44,h*.35+w*.04],fill=(200,30,30))
    d.rectangle([0,0,w,22*k],fill=(24,82,140)); d.text((8*k,11*k),'Stadtplan',font=font(14*k),fill='white',anchor='lm')
reg('citymap',192,704,ss(192,272,'white',cmap))
def post(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(246,196,18)); d.rounded_rectangle([8*k,6*k,w-8*k,h-6*k],3*k,fill=(248,248,244)); d.text((14*k,14*k),'Leerungszeiten',font=font(9*k),fill=(30,30,30),anchor='lm')
    for i,t in enumerate(['Mo-Fr   10:00  17:15','Sa        12:30','So        10:00']): d.text((14*k,(30+i*13)*k),t,font=font(8*k),fill=(60,60,60),anchor='lm')
    d.rectangle([14*k,68*k,w-14*k,69*k],fill=(120,120,120)); d.text((14*k,79*k),'Nächster Briefkasten: Markt 3',font=font(6*k),fill=(80,80,80),anchor='lm')
reg('postlabel',384,736,ss(128,96,'white',post))
def env(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(247,190,10)); d.rounded_rectangle([14*k,12*k,w-14*k,h-12*k],4*k,outline=(30,30,30),width=4*k); d.line([16*k,15*k,w/2,h*.58,w-16*k,15*k],fill=(30,30,30),width=4*k,joint='curve')
reg('envelope',384,832,ss(96,64,'white',env))
def gl(col,t):
    def f(d,k,im):
        w,h=im.size; d.rounded_rectangle([0,0,w-1,h-1],6*k,fill=(244,244,238)); d.rectangle([0,h*.6,w,h],fill=col); d.text((w/2,h*.8),t,font=font(17*k),fill='white' if sum(col)<520 else (40,40,40),anchor='mm')
        for i in range(3):
            x=w/2+(i-1)*24*k; d.rounded_rectangle([x-6*k,17*k,x+6*k,42*k],3*k,fill=col,outline=(60,60,60),width=k); d.rectangle([x-2.5*k,7*k,x+2.5*k,18*k],fill=col,outline=(60,60,60),width=k)
    return f
reg('weiss',512,736,ss(160,80,'white',gl((206,214,214),'Weißglas'))); reg('bunt',672,736,ss(160,80,'white',gl((34,104,58),'Buntglas')))
def disp(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(14,22,30)); d.text((w/2,14*k),'Bereit',font=font(13*k),fill=(120,230,150),anchor='mm'); d.polygon([(w*.55,h*.32),(w*.32,h*.62),(w*.48,h*.62),(w*.43,h*.88),(w*.68,h*.54),(w*.52,h*.54)],fill=(120,230,150))
reg('display',832,736,ss(96,96,'black',disp))
def chg(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(240,242,242)); d.rounded_rectangle([18*k,10*k,58*k,84*k],5*k,fill=(26,128,84)); d.rectangle([24*k,17*k,52*k,38*k],fill=(240,242,242)); d.line([58*k,46*k,70*k,50*k,70*k,74*k,80*k,74*k,80*k,32*k,70*k,22*k],fill=(26,128,84),width=5*k,joint='curve'); d.polygon([(41*k,42*k),(29*k,62*k),(37*k,62*k),(34*k,78*k),(48*k,56*k),(40*k,56*k)],fill=(240,242,242))
reg('evicon',928,736,ss(96,96,'white',chg))
def lou(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(150,152,150))
    for i in range(6): y=(6+i*10)*k; d.rounded_rectangle([5*k,y,w-5*k,y+6*k],2*k,fill=(40,42,42)); d.line([6*k,y+6*k,w-6*k,y+6*k],fill=(196,198,196),width=k)
reg('louvre',480,832,ss(64,64,'white',lou))
def bolt(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(150,152,150)); d.polygon([(w/2,4*k),(w-4*k,h-6*k),(4*k,h-6*k)],fill=(20,20,20)); d.polygon([(w/2,11*k),(w-10*k,h-10*k),(10*k,h-10*k)],fill=(250,206,20)); d.polygon([(34*k,20*k),(25*k,38*k),(31*k,38*k),(28*k,51*k),(39*k,33*k),(33*k,33*k)],fill=(20,20,20))
reg('warn',544,832,ss(64,64,'white',bolt))
def binl(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(236,236,230)); d.text((w/2,14*k),'Restmüll',font=font(12*k),fill=(40,40,40),anchor='mm'); d.text((w/2,h-16*k),'14 a',font=font(20*k),fill=(40,40,40),anchor='mm')
reg('binlabel',608,832,ss(80,64,'white',binl))
def reglow(d,k,im): 
    w,h=im.size; d.rectangle([0,0,w,h],fill=(238,240,240)); d.rectangle([3*k,3*k,w-3*k,h-3*k],outline=(40,40,40),width=k); d.text((w/2,h/2-9*k),'mit Parkschein',font=font(11*k),fill=(20,20,20),anchor='mm'); d.text((w/2,h/2+9*k),'8 - 18 h',font=font(13*k),fill=(20,20,20),anchor='mm')
reg('subsign',688,832,ss(112,56,'white',reglow))
def ped(d,k,im):
    w,h=im.size; d.rectangle([0,0,w,h],fill=(26,26,28))
    for y in range(4):
        for x in range(8): d.rectangle([(4+x*11)*k,(4+y*14)*k,(12+x*11)*k,(15+y*14)*k],fill=(36,36,40))
    d.text((6*k,18*k),'14 Rathaus',font=font(11*k),fill=(255,170,40),anchor='lm'); d.text((6*k,42*k),'in 4 min',font=font(11*k),fill=(255,170,40),anchor='lm')
reg('led',800,832,ss(96,60,'black',ped))
rw=shaded('rock_wall_17',.5); reg('rubble',448,904,A(rs(rw[:480,:1024],256,120)))
D.save(OUT+'st_detail.webp',quality=90,method=6)

# ---------------------------------------------------------------- alpha atlas 1024 x 512, supersampled 4x
K=4; al=Image.new('L',(1024*K,512*K),0); co=Image.new('RGB',(1024*K,512*K),(128,130,130)); da=ImageDraw.Draw(al); dc=ImageDraw.Draw(co)
AREG={}
# chain: 24 links per 1024 px (= 1 m), 32 px high
p=1024/24
for row in (0,32):
    dc.rectangle([0,row*K,1024*K,(row+32)*K],fill=(120,122,124))
    for i in range(-1,25):
        front=(i%2==0); x0=i*p-5; x1=x0+p+10; cy=row+16
        if not front:
            b=[x0*K,(cy-4)*K,x1*K,(cy+4)*K]; da.rounded_rectangle(b,3*K,fill=255); dc.rounded_rectangle(b,3*K,fill=(140,143,146)); dc.line([(x0+4)*K,(cy-1.5)*K,(x1-4)*K,(cy-1.5)*K],fill=(205,208,210),width=2*K)
    for i in range(-1,25):
        front=(i%2==0); x0=i*p-5; x1=x0+p+10; cy=row+16
        if front:
            b=[x0*K,(cy-13)*K,x1*K,(cy+13)*K]; da.rounded_rectangle(b,13*K,outline=255,width=int(7.5*K)); dc.rounded_rectangle(b,13*K,outline=(122,125,128),width=int(7.5*K)); b2=[b[0]+2*K,b[1]+2*K,b[2]-2*K,b[3]-2*K]; dc.rounded_rectangle(b2,11*K,outline=(196,199,202),width=int(2.2*K))
AREG['chain']=(0,0,1024,32)
def net(x,y,w,h,nx,ny,lw,c):
    dc.rectangle([x*K,y*K,(x+w)*K,(y+h)*K],fill=c)
    for i in range(nx+1): X=(x+i*w/nx)*K; da.line([X,y*K,X,(y+h)*K],fill=255,width=int(lw*K))
    for i in range(ny+1): Y=(y+i*h/ny)*K; da.line([x*K,Y,(x+w)*K,Y],fill=255,width=int(lw*K))
    for i in range(nx+1):
        for j in range(ny+1): X,Y=(x+i*w/nx)*K,(y+j*h/ny)*K; q=lw*.95*K; da.ellipse([X-q,Y-q,X+q,Y+q],fill=255); dc.ellipse([X-q,Y-q,X+q,Y+q],fill=tuple(int(v*.82) for v in c))
net(8,72,432,432,8,8,5,(232,232,226)); AREG['net']=(8,72,432,432)
bk=(al,da); al=Image.new('L',bk[0].size,0); da=ImageDraw.Draw(al)
# basketball net: unrolled cone, diamond mesh
x,y,w,h=456,72,256,200; dc.rectangle([x*K,y*K,(x+w)*K,(y+h)*K],fill=(236,236,232))
for i in range(8):
    for j in range(4):
        cx=x+(i+.5+(j%2)*.5)*w/8; q=w/16; y0=y+j*h/4.; y1=y0+h/4.
        for dx in (-w,0):
            da.line([(cx+dx-0)*K,y0*K,(cx+dx-q)*K,y1*K],fill=255,width=5*K); da.line([(cx+dx)*K,y0*K,(cx+dx+q)*K,y1*K],fill=255,width=5*K)
        da.rectangle([(x+w)*K,y*K,(x+w+60)*K,(y+h)*K],fill=0); 
        da.rectangle([(x-15)*K,y*K,x*K-1,(y+h)*K],fill=0)
AREG['bnet']=(x,y,w,h); q=al.crop((x*K,y*K,(x+w)*K,(y+h)*K)); al,da=bk; al.paste(q,(x*K,y*K))
# nest swing net: rope web in a disc
x,y,w=728,72,288; cx,cy=x+w/2,y+w/2; dc.rectangle([x*K,y*K,(x+w)*K,(y+w)*K],fill=(60,64,70)); m=Image.new('L',al.size,0); dm=ImageDraw.Draw(m)
for i in range(-8,9):
    o=i*w/14
    dm.line([(cx+o)*K,y*K,(cx+o)*K,(y+w)*K],fill=255,width=int(6.5*K)); dm.line([x*K,(cy+o)*K,(x+w)*K,(cy+o)*K],fill=255,width=int(6.5*K))
for i in range(-8,9):
    for j in range(-8,9):
      if math.hypot(i,j)<6.6: X,Y=(cx+i*w/14)*K,(cy+j*w/14)*K; q=6.5*K; dm.ellipse([X-q,Y-q,X+q,Y+q],fill=255); dc.ellipse([X-q,Y-q,X+q,Y+q],fill=(96,100,106))
msk=Image.new('L',al.size,0); ImageDraw.Draw(msk).ellipse([x*K,y*K,(x+w)*K,(y+w)*K],fill=255); al.paste(m,(0,0),msk); AREG['web']=(x,y,w,w)
# fence bars for the far lod: 1 m wide, 9 bars
x,y,w,h=456,288,256,216; dc.rectangle([x*K,y*K,(x+w)*K,(y+h)*K],fill=(200,202,204))
for i in range(9): X=(x+(i+.5)*w/9)*K; da.line([X,y*K,X,(y+h)*K],fill=255,width=7*K)
AREG['bars']=(x,y,w,h)
al=al.resize((1024,512),Image.LANCZOS); co=co.resize((1024,512),Image.LANCZOS)
im=co.convert('RGBA'); im.putalpha(al); im.save(OUT+'st_alpha.webp',quality=90,method=6,exact=True)
import json; json.dump({'detail':REG,'alpha':AREG},open('regions.json','w'))
