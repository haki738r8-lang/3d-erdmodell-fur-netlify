from PIL import Image
import numpy as np
S=Image.new('RGB',(1024,512))
for i,(n,k) in enumerate((('fire_hydrant',.6),('street_lamp_01',.5))):
    d=np.asarray(Image.open(f'ph/{n}/textures/{n}_diff_1k.jpg').convert('RGB'),np.float32)/255; ao=np.asarray(Image.open(f'ph/{n}/textures/{n}_arm_1k.jpg').convert('RGB'),np.float32)[...,:1]/255; nr=np.asarray(Image.open(f'ph/{n}/textures/{n}_nor_gl_1k.jpg').convert('RGB'),np.float32)/127.5-1
    flat=np.abs(nr[...,:2])  # cavity from curvature keeps cast details visible without a normal map
    cur=(np.gradient(nr[...,0],axis=1)-np.gradient(nr[...,1],axis=0))[...,None]; d=(d*1.12)*(1-k+k*ao) if i else d**.82*1.12*(1-k+k*ao)*np.clip(1-cur*1.0,.6,1.5)
    S.paste(Image.fromarray(np.uint8(np.clip(d,0,1)*255)).resize((512,512),Image.LANCZOS),(i*512,0))
S.save('../../public/assets/st_ph.webp',quality=90,method=6)
