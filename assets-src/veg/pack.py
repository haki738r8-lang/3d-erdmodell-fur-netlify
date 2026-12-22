import numpy as np
from PIL import Image
from sprites_util import bleed,box
def cell(n): return np.asarray(Image.open(f'cells/{n}.png').convert('RGBA')).copy()
def strip(b,w,h=1024):
    im=Image.open(f'tex/{b}.png').convert('RGB').resize((256,512),Image.LANCZOS); a=np.asarray(im)[:, 20:20+w]; a=np.tile(a,(2,1,1))[:h]; return np.dstack([a,np.full(a.shape[:2],255,'u1')])
def margin(a,m,b):
    a[:m,:,3]=0; a[:,:m,3]=0; a[:,-m:,3]=0; a[a.shape[0]-b:,:,3]=0; return a
def bias(a,r,k,lo):
    al=a[...,3]/255.; d=box(box(al,r),r); b=k*np.clip((d-lo)/(lo*1.5+1e-6),0,1); a[...,3]=np.clip(np.maximum(al,b)*255,0,255); return a
def put(at,a,x,y): at[y:y+a.shape[0],x:x+a.shape[1]]=a
def atlas(name,strips,cells,k=.20,r=10,lo=.18,q=84,gain=1):
    A=np.zeros((1024,1024,4),'u1'); x=0; w={1:64,2:32,4:32}[len(strips)]
    for s in strips: put(A,strip(s,w),x,0); x+=w
    for n,cx,cy in cells:
        c=cell(n); c=bleed(c); c[...,:3]=np.clip(c[...,:3]*(gain if not isinstance(gain,dict) else gain.get(n,1)),0,255); put(A,margin(bias(c,r,k,lo),10 if c.shape[0]>300 else 5,10 if c.shape[0]>300 else 5),cx,cy)
    Image.fromarray(A,'RGBA').save(f'../../public/assets/{name}.webp',quality=q,method=6,exact=True,alpha_quality=80)
if __name__=='__main__':
    L=lambda a,b,c,d:[(a,64,0),(b,544,0),(c,64,512),(d,544,512)]
    atlas('vegLeafAC',['vegBarkA','vegBarkC'],L('linA','linB','horA','horB'),gain=1.28)
    atlas('vegLeafBS',['vegBarkB'],L('plaA','plaB','shrA','shrB'),gain={'shrA':1.38,'shrB':1.34,'plaA':1.15,'plaB':1.15})
    atlas('vegLeafPT',['vegBarkP','vegBarkT'],[('firA',64,0),('firB',544,0),('froA',64,512),('froD',64,768)],k=.22,r=6,lo=.12,gain={'firA':1.3,'firB':1.3,'froA':1.05})
    atlas('vegTwig',['vegBarkA','vegBarkB','vegBarkC','vegBarkA'],[('twA',128,0),('twB',576,0),('twC',128,512),('twD',576,512)],k=.27,r=8,lo=.07,gain=1.0)
    for b in 'ABCPT':
        s=1024 if b in 'AB' else 512
        Image.open(f'tex/vegBark{b}.png').resize((s,s),Image.LANCZOS).save(f'../../public/assets/vegBark{b}.webp',quality=74,method=6)

    A=np.zeros((1024,1024,4),'u1')
    for n,x,y,gk in [('grA',0,0,.10),('grB',512,0,.10),('clo',0,256,.2),('dan',320,256,.2),('grD',512,256,.10),('mdA',0,512,.34),('mdB',256,512,.34),('flA',512,512,.25),('flB',768,512,.25),('flW',512,768,.25),('flC',768,768,.2)]:
        c=bleed(cell(n)); c[...,:3]=np.clip(c[...,:3]*(1.3 if n[:2]=='gr' else 1.2 if n[:2] in('md','cl','da') else 1.1),0,255); put(A,margin(bias(c,5,gk,.10),7,4),x,y)
    for i in range(4): # solid blade strips, root at the bottom
        t=np.linspace(1,0,256)[:,None]; x=np.linspace(-1,1,16)[None]; col=np.array([(96,122,48),(74,106,38),(118,134,58),(168,150,100)][i],float); a=col*(.55+.6*t[...,None])*(1-.16*np.cos(x*9)[...,None]*.6)*(1.-.12*(abs(x)<.12))[...,None]
        A[256:512,256+16*i:272+16*i]=np.dstack([np.clip(a,0,255),np.full((256,16),255)])
    Image.fromarray(A,'RGBA').save('../../public/assets/vegGround.webp',quality=86,method=6,exact=True,alpha_quality=85)
