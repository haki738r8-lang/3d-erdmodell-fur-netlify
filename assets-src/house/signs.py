# Schilder-Atlas: frei erfundene Ladennamen. R = Schriftmaske, G = Zierlinien/Symbol, B = Höhe. 1024x1024, 2x16 Zeilen à 512x56, darunter Ziffern und Klingelbrett
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='/usr/share/fonts/truetype/'; I='/usr/share/fonts/opentype/inter/'
f=[F+'liberation/LiberationSerif-Bold.ttf',I+'InterDisplay-ExtraBold.otf',F+'crosextra/Caladea-BoldItalic.ttf',F+'crosextra/Carlito-Bold.ttf',F+'freefont/FreeSerifBoldItalic.ttf',I+'InterDisplay-Medium.otf',F+'dejavu/DejaVuSerif-Bold.ttf',I+'InterDisplay-Black.otf']
N=['BOULANGERIE VASSELIN','Café des Tilleuls Bleus','PHARMACIE DU QUAI VERT','Librairie Corvelle','Fleurs & Feuillages','COIFFURE MIREVAL','Fromagerie Aubelin','OPTIQUE LUMARET',
 'BÄCKEREI TANNHOLZ','Café Wolkenzimmer','BLUMEN ERLENBRINK','Buchhandlung Papierboot','Apotheke am Birkeneck','FRISEUR HAARGENAU','Fahrrad Speichenwerk','SPÄTKAUF NACHTFALTER',
 'MARLOW ST. DELI','Copper Kettle Coffee','Pennywhistle Books','BRIGHTWATER LAUNDRY','Fern & Thistle','TAILOR AND SONS','Hollowell Hardware','CORNER GROCERY',
 'TRATTORIA PERGOLINA','Gelateria Nuvolina','FARMACIA','Panificio Belgrano','TABACCHI','Bar Mezzaluna','Mercato Fresco','SARTORIA VELLINI']
im=Image.new('RGB',(1024,1024)); m=Image.new('L',(1024,1024)); g=Image.new('L',(1024,1024)); d=ImageDraw.Draw(m); e=ImageDraw.Draw(g)
for i,n in enumerate(N):
    x,y=i%2*512,i//2*56; s=38; ft=ImageFont.truetype(f[(i*5+i//8)%8],s)
    while d.textlength(n,font=ft)>440: s-=1; ft=ImageFont.truetype(f[(i*5+i//8)%8],s)
    d.text((x+256,y+28),n,font=ft,fill=255,anchor='mm')
    if i%3==0: e.rectangle([x+10,y+5,x+501,y+50],outline=255,width=2)
    if i%3==1: e.line([x+20,y+50,x+491,y+50],fill=255,width=3)
ft=ImageFont.truetype(I+'InterDisplay-Bold.otf',62)
for k in range(10): d.text((k*64+32,896+64),str(k),font=ft,fill=255,anchor='mm')
for r in range(6):
    for c in range(2):
        x,y=656+c*60,902+r*20; e.rectangle([x,y,x+38,y+13],fill=170); d.rectangle([x+4,y+5,x+20+(r*7+c*5)%14,y+8],fill=200); e.ellipse([x+42,y+1,x+53,y+12],fill=255)
im=Image.merge('RGB',(m,g,m.filter(ImageFilter.GaussianBlur(1.5)))); im.save('/home/user/erde/public/assets/hsSigns.webp',quality=88,method=6)
