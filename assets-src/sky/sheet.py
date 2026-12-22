import sys
from PIL import Image
n=sys.argv[1:]; I=[Image.open('/home/user/erde/assets-src/sky/out/%s.png'%x).convert('RGB') for x in n]; w,h=I[0].size
o=Image.new('RGB',(w*2,h*((len(I)+1)//2)))
for i,m in enumerate(I): o.paste(m,(i%2*w,i//2*h))
o.save('/home/user/erde/assets-src/sky/out/sheet.png')
