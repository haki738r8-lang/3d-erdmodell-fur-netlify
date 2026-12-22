# bake impostors (unlit albedo x crown AO) from the near models
import sys,os
from preview import *
from glb import Prim,write
from PIL import Image
from sprites_util import bleed
import json
W=os.path.dirname(os.path.abspath(__file__)); MAN={}
def shot(name,view,px,py):
    s=scene(20,px,py,True); load(name,emit=True); s.cycles.transparent_max_bounces=64
    v=np.concatenate([p['v'] for p in read(name)]); hw=float(max(abs(v[:,0]).max(),abs(v[:,1]).max()))*1.01; H=float(v[:,2].max())*1.01
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.clip_end=500; o=bpy.data.objects.new('c',c); s.collection.objects.link(o); s.camera=o
    w,h=(2*hw,H) if view!='t' else (2*hw,2*hw)
    # non uniform cell: pixel aspect
    s.render.pixel_aspect_x=1; s.render.pixel_aspect_y=1; r=(w/px)/(h/py)
    if r>=1: s.render.pixel_aspect_x=min(r,200)
    else: s.render.pixel_aspect_y=1/r
    c.sensor_fit='HORIZONTAL'; c.ortho_scale=w
    if view=='x': o.location=(0,-100,H/2); o.rotation_euler=(math.pi/2,0,0)
    if view=='y': o.location=(100,0,H/2); o.rotation_euler=(math.pi/2,0,math.pi/2)
    if view=='t': o.location=(0,0,100); o.rotation_euler=(0,0,0)
    f=f'{W}/cells/far_{name}_{view}.png'; s.render.filepath=f; ('pack' in sys.argv) or bpy.ops.render.render(write_still=True); a=np.asarray(Image.open(f).convert('RGBA')).copy(); return a,hw,H
def go(atlas,names,cw,ch,cols,ts,ty,gain):
    A=np.zeros((1024,1024,4),'u1'); A0=A.copy(); P={}
    for i,n in enumerate(names):
        cells={}
        for k,vw in enumerate('xy'):
            j=i*2+k; x,y=j%cols*cw,j//cols*ch; a,hw,H=shot(n+'_near',vw,cw-4,ch-4); cells[vw]=(x+2,y+2,cw-4,ch-4); put(A,a,x+2,y+2,gain); A0[y+2:y+2+a.shape[0],x+2:x+2+a.shape[1]]=a
        a,hw,_=shot(n+'_near','t',ts-4,ts-4); cells['t']=(i*ts+2,ty+2,ts-4,ts-4); put(A,a,i*ts+2,ty+2,gain); A0[ty+2:ty+2+a.shape[0],i*ts+2:i*ts+2+a.shape[1]]=a; P[n]=(cells,hw,H)
    if gain<0: # winter: 512 px, stochastic coverage so crowns stay see-through (sampled without mips)
        im=Image.fromarray(A,'RGBA').resize((512,512),Image.BOX); A=np.asarray(im).copy(); al=np.asarray(Image.fromarray(A0[...,3]).resize((512,512),Image.BOX))/255.; rn=np.random.default_rng(1).random(al.shape); A[...,3]=np.where((al>.96)|(al*.62>rn),255,0)
    Image.fromarray(A,'RGBA').save(OUT+atlas+'.webp',quality=86,method=6,exact=True,alpha_quality=85)
    for n,(cells,hw,H) in P.items():
        p=Prim(atlas)
        for vw,ax,fn in(('x',(1,0,0),(0,-1,0)),('y',(0,1,0),(1,0,0))):
            ax=np.array(ax,float);fn=np.array(fn,float); x,y,w,h=[q/1024 for q in cells[vw]]
            for sd in(1,-1):
                vs=[];N=[];T=[]
                for z in(0,1):
                    for k in(-1,0,1): vs.append(ax*k*hw+np.array([0,0,z*H])); N.append(ax*k*.30+fn*sd*.12+np.array([0,0,.9])); T.append((x+w*(.5+.5*k),y+h*(1-z)))
                F=[(0,1,4),(0,4,3),(1,2,5),(1,5,4)]; F=F if sd>0 else [(a,c,b) for a,b,c in F]; p.add(vs,N,T,(1,1,1),F)
        x,y,w,h=[q/1024 for q in cells['t']]; zt=H*{'vegP':.30,'vegT':.76}.get(n[:4],.56)
        for sd in(1,-1): p.add([(-hw,-hw,zt),(hw,-hw,zt),(hw,hw,zt),(-hw,hw,zt)],[(-.2,-.2,1),(.2,-.2,1),(.2,.2,1),(-.2,.2,1)],[(x,y+h),(x+w,y+h),(x+w,y),(x,y)],(1,1,1),[(0,1,2),(0,2,3)] if sd>0 else [(0,2,1),(0,3,2)])
        MAN[n+'_far']=write(n+'_far',[p],double=False)
def put(A,a,x,y,g):
    a=bleed(a); al=a[...,3]/255.; a[...,3]=(np.clip(al*g,0,1) if g>0 else np.clip((al-np.random.default_rng(1).random(al.shape)*.38*(al<.97)+g)*2.,0,1))*255; A[y:y+a.shape[0],x:x+a.shape[1]]=a
go('vegFar',['vegA','vegB','vegC','vegD','vegP','vegT'],256,256,4,170,768,1.1)
go('vegFarW',['vegAw','vegBw','vegCw','vegDw'],256,384,4,256,768,-.36)
json.dump(MAN,open(W+'/man_far.json','w'),indent=1)
