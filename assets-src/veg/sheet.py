import sys
from PIL import Image,ImageDraw
n=int(sys.argv[2]);s=int(sys.argv[3]);fs=sys.argv[4:]
r=-(-len(fs)//n);o=Image.new('RGB',(n*s,r*s),(255,0,255));d=ImageDraw.Draw(o)
for i,f in enumerate(fs):
    im=Image.open(f);im.thumbnail((s-4,s-4))
    p=(i%n*s,i//n*s); im=im.convert('RGBA'); o.paste(im,p,im); d.text((p[0]+3,p[1]+3),f.split('/')[-1][:40],fill=(255,0,0))
o.save(sys.argv[1])
