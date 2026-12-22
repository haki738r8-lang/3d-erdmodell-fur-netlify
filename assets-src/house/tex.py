# Poly Haven (CC0) -> hs<Name>.webp: RGB = Albedo auf Mittelwert 0.5 (sRGB 188) normiert, A = Höhe
import json,os,subprocess,sys
import numpy as np
from PIL import Image, ImageFilter
D='/home/user/erde/assets-src/house/tex/'; O='/home/user/erde/public/assets/'
S={'Plaster':('white_stucco',2.0),'Brick':('brick_wall_10',1.9),'Stone':('sandstone_blocks_08',3.0),'Concrete':('concrete_wall_008',2.71),'Wood':('weathered_plank_siding',1.57),'Tile':('clay_roof_tiles_03',2.6),'Barrel':('clay_roof_tiles_02',2.5),'Slate':('roof_slates_03',3.0)}
SAT={'Brick':.25,'Barrel':.3,'Tile':.35,'Wood':.5}; RAD={'Barrel':60,'Tile':70,'Brick':60}
def blur(x,r): # periodisch, damit die Kachel nahtlos bleibt
    f=np.fft.fftfreq(1024)[:,None]; return np.real(np.fft.ifft2(np.fft.fft2(x)*np.exp(-2*(np.pi*r)**2*(f**2+f.T**2)))).astype(np.float32)
def get(u,f):
    if not os.path.exists(f): subprocess.run(['curl','-sf','-A','asset-fetch/1.0','-o',f,u],check=True)
for n,(a,m) in S.items():
    j=D+a+'.json'; get('https://api.polyhaven.com/files/'+a,j); F=json.load(open(j))
    k=next(x for x in F if x.lower() in('diffuse','diff','color','albedo')); h=next(x for x in F if x.lower().startswith('disp'))
    get(F[k]['1k']['jpg']['url'],D+a+'_d.jpg'); get(F[h]['1k']['jpg']['url'] if 'jpg' in F[h]['1k'] else F[h]['1k']['png']['url'],D+a+'_h.img')
    CR=(0,209,1024,951) if n=='Slate' else (0,0,1024,1024) # Schiefer: Firstreihe wegschneiden, 21 Reihen = 2.17 m hoch
    im=np.asarray(Image.open(D+a+'_d.jpg').convert('RGB').crop(CR).resize((1024,1024),Image.LANCZOS)).astype(np.float32)/255; lin=im**2.2; mean=lin.reshape(-1,3).mean(0)
    # Farbton entfernen (linear auf Mittel .5), etwas Restfarbe bleibt als Variation; tiefe Frequenzen dämpfen gegen sichtbare Wiederholung
    t=lin/mean; lum=t.mean(2,keepdims=True); L=Image.fromarray(np.uint8(np.clip(lum[...,0]*100,0,255))); big=np.tile(np.asarray(L),(3,3)); b=np.asarray(Image.fromarray(big).filter(ImageFilter.GaussianBlur(120))).astype(np.float32)[L.height:2*L.height,L.width:2*L.width]/100
    t=t/np.clip(b,.3,3)[...,None]**.75; t=t/t.reshape(-1,3).mean(0)
    g=t.mean(2,keepdims=True); t=g+(t-g)*SAT.get(n,.4); t=np.clip(t,.12,1.95)
    rgb=np.clip((t*.5)**(1/2.2),0,1)
    hh=np.asarray(Image.open(D+a+'_h.img').convert('F').crop(CR).resize((1024,1024),Image.BICUBIC)); hh=(hh-hh.min())/(np.ptp(hh)+1e-6); Bl=blur(hh,RAD.get(n,40)); hh=hh-Bl
    if n=='Stone': hh=hh*.5+(lum[...,0]-lum.mean())*.35
    lo,hi=np.percentile(hh,[.5,99.5]); hh=np.clip((hh-lo)/(hi-lo),0,1)*.97+.03
    A=np.dstack([rgb,hh]); out=Image.fromarray(np.uint8(A*255+.5),'RGBA')
    if out.size!=(1024,1024): out=out.resize((1024,1024),Image.LANCZOS)
    f=O+'hs'+n+'.webp'; out.save(f,quality=84,alpha_quality=80,method=6,exact=True); print(n,a,m,mean.round(3),os.path.getsize(f)//1024,'KB')
