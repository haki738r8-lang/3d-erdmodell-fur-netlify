import { KIND } from './mesh.js'
// Shader für alle eigenen Modelle. Beleuchtung komplett selbst gerechnet (UNLIT), damit Tag/Nacht exakt steuerbar ist.
// Texturen: Poly Haven CC0, RGB = auf Mittelwert normierte Albedo (wird eingefärbt), A = Höhe. Größe in Metern steht in TS.
export const TEX = { u_plaster: 'assets/hsPlaster.webp', u_brick: 'assets/hsBrick.webp', u_stone: 'assets/hsStone.webp', u_concrete: 'assets/hsConcrete.webp', u_wood: 'assets/hsWood.webp', u_tile: 'assets/hsTile.webp', u_barrel: 'assets/hsBarrel.webp', u_slate: 'assets/hsSlate.webp', u_signs: 'assets/hsSigns.webp' }

// ---------- Gemeinsame Tabellen für houses.js und GLSL ----------
// Fenstertyp: [Breitenanteil, Unterkante, Oberkante (Anteil der Etage), Kämpfer, Achsmaß m, Etagenhöhe m]
export const WINT = [
  [.44, .28, .82, 1, 2.7, 3.05], [.40, .27, .82, 1, 2.9, 3.0], [.46, .07, .86, 1, 2.35, 3.2], [.94, .03, .97, 0, 1.6, 3.7], [.76, .28, .84, 0, 3.2, 3.2], [.36, .32, .80, 1, 3.2, 2.8],
  [.30, .34, .76, 0, 3.4, 3.2], [.34, .22, .86, 0, 4.4, 99], [.78, .62, .88, 0, 5, 99], [.0, .3, .3, 0, 3, 3.1]]
export const FRM = [[232, 230, 224], [226, 222, 212], [240, 240, 238], [92, 62, 40], [48, 50, 54], [52, 40, 32], [196, 190, 176], [60, 78, 70]]
export const SHU = [[74, 96, 84], [98, 110, 118], [112, 72, 50], [150, 156, 156], [58, 74, 92], [186, 182, 170], [92, 44, 38], [66, 82, 58]]
export const DOORC = [[74, 48, 34], [38, 62, 54], [44, 56, 78], [92, 38, 34], [58, 58, 60], [112, 80, 52], [150, 140, 124], [46, 40, 36]]
// Zusätzliche Materialien (ergänzen KIND aus mesh.js): paint = lackiert/verputzt mit Schmutz, wood, metal, brick, sign (Atlas), solar, door, stone, cement, digit, bells
export const HK = { paint: 12, wood: 13, metal: 14, brick: 15, sign: 16, solar: 17, stone: 18, louvre: 19, digit: 20, bells: 21, fabric: 22, fascia: 23 }
export const USE = { shop: 1, door: 2, garage: 4, roller: 8, shutter: 16, quoin: 32, frame: 64 }
const f = v => { const s = String(+v.toFixed(4)); return /[.e]/.test(s) ? s : s + '.' }
const arr = (n, T, a) => `const ${T} ${n}[${a.length}]=${T}[${a.length}](${a.map(v => `${T}(${v.map(f)})`).join(',')});\n`
const lin3 = a => a.map(c => c.map(v => (v / 255) ** 2.2))

// ---------- Gemeinsame Beleuchtung ----------
const COMMON = `
float h1(float n){return fract(sin(n*12.9898)*43758.5453);}
float h2(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*1.7+p.y*.37);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 skyCol(float night){return mix(mix(vec3(.36,.54,.88),vec3(.62,.70,.80),u_cloud),vec3(.012,.018,.04),night);}
// Spiegelbild der Umgebung: Himmel, Horizontdunst, angedeutete Bebauung gegenüber
vec3 envRef(vec3 R, vec3 up, float s, float night){
  float e=dot(R,up); vec3 sk=skyCol(night); vec3 hz=mix(mix(vec3(.80,.86,.92),vec3(.74,.77,.80),u_cloud),vec3(.05,.04,.04),night);
  vec3 c=mix(hz,sk,smoothstep(.0,.55,e)); c=mix(c,vec3(.95)*(1.-night*.97),smoothstep(.35,1.,ns(R.xy*2.3+R.z*1.7+s)*.7+.3*ns(R.yx*6.1+s))*.38*smoothstep(.08,.45,e));
  float az=dot(R,normalize(vec3(.6,.1,.8)))*4.+s*7.; float sil=.10+.20*ns(vec2(az*1.6,s*3.))+.05*step(.5,fract(az*2.3)); 
  vec3 b=mix(vec3(.23,.21,.18),vec3(.34,.31,.26),ns(vec2(az*2.,e*9.+s)))*(1.-night*.93); b=mix(b,vec3(.10,.095,.09)*(1.-night*.9),smoothstep(.02,-.25,e));
  return mix(b,c,smoothstep(sil-.05,sil+.05,e)); }
vec3 ambient(vec3 N, vec3 up, float night){
  float hemi=.5+.5*dot(N,up); vec3 skA=mix(mix(vec3(.47,.55,.69),vec3(.60,.63,.67),u_cloud),skyCol(1.),night);
  return mix(vec3(.225,.205,.175)*mix(1.,.35,night),skA*.74,hemi)*mix(1.,1.45,u_cloud*.6)*mix(1.,.62,night); }
vec3 litColor(vec3 alb, vec3 N, vec3 up, float nl, float sunv, float occ, float night, float street){
  vec3 c=alb*(u_sun*nl*sunv*mix(1.,.35,u_cloud)+ambient(N,up,night)*occ);
  return c+alb*night*occ*(vec3(1.,.64,.33)*street+vec3(.03,.045,.09)); }
vec3 toneMap(vec3 c){c=max(c,0.)*.74;return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
`
export const VERT = `
vec4 FT(vec4 f){ return vec4(f.x,f.y/1024.-8.,f.z/48.-200.,f.w/48.-200.); }
void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput){
  if (abs((FT(vsInput.attributes.feat)).x-${KIND.cloth}.0)<.5 && (FT(vsInput.attributes.feat)).y!=0.0){
    float piv=(FT(vsInput.attributes.feat)).z, a=sin(u_time*6.5)*.5*(FT(vsInput.attributes.feat)).y;
    vec3 p=vsOutput.positionMC; float d=p.z-piv; float x=p.x*cos(a)+d*sin(a), z=-p.x*sin(a)+d*cos(a); vsOutput.positionMC=vec3(x,p.y,piv+z);
  }
  if (abs((FT(vsInput.attributes.feat)).x-${KIND.leaf}.0)<.5){ vec3 p=vsOutput.positionMC; float s=(FT(vsInput.attributes.feat)).y*6.28; p.xy+=.05*vec2(sin(u_time*1.7+s+p.z),cos(u_time*1.3+s))*(FT(vsInput.attributes.feat)).z; vsOutput.positionMC=p; }
}`

export const FRAG = COMMON + arr('WT', 'vec4', WINT.map(w => w.slice(0, 4))) + arr('FRMC', 'vec3', lin3(FRM)) + arr('SHUC', 'vec3', lin3(SHU)) + arr('DOORC', 'vec3', lin3(DOORC)) + `
float box2(vec2 p,vec2 a,vec2 b,vec2 w){vec2 s=smoothstep(a-w,a+w,p)*(1.-smoothstep(b-w,b+w,p));return s.x*s.y;}
float ln(float d,float w,float a){return 1.-smoothstep(w-a,w+a,abs(d));}
// Material mit Höhenkarte: färbt alb, liefert Höhe und addiert das Gefälle (Tangente, Bitangente) auf g
float surf(sampler2D s, vec2 p, vec2 dx, vec2 dy, vec2 size, float depth, float amt, inout vec3 alb, inout vec2 g){
  vec4 c=textureGrad(s,p/size,dx/size,dy/size); alb*=mix(vec3(1.),pow(c.rgb,vec3(2.2))*2.,amt);
  float px=max(length(dx),length(dy)), k=depth*amt*smoothstep(.09,.012,px); if(k>1e-5){ float e=max(size.x/1024.,px*.7); vec2 G=vec2(textureGrad(s,(p+vec2(e,0.))/size,dx/size,dy/size).a,textureGrad(s,(p+vec2(0.,e))/size,dx/size,dy/size).a)-c.a; g+=G/e*k; }
  return c.a; }
float sdPoint(vec2 p, vec2 a, vec2 b){ float w=(b.x-a.x)*.5, cx=(a.x+b.x)*.5, sp=b.y-w*1.5; if(p.y<sp) return max(abs(p.x-cx)-w,a.y-p.y); float x=abs(p.x-cx); return length(vec2(x+w*.62,p.y-sp))-w*1.62; }
// Zimmer hinter dem Fenster: Strahl gegen Raumquader, ruhige Farben, weiches Licht
vec3 room(vec2 p, vec3 rd, vec2 size, float s, bool shop, out float glow){
  float dep=shop?5.5:3.8+h1(s*3.1)*1.4; vec3 ro=vec3(p,0.), inv=1./max(abs(rd),vec3(1e-4));
  float tx=(rd.x>0.?size.x-ro.x:ro.x)*inv.x, ty=(rd.y>0.?size.y-ro.y:ro.y)*inv.y, tz=dep*inv.z, t=min(tx,min(ty,tz)); vec3 q=ro+rd*t;
  vec3 wal=mix(vec3(.60,.57,.51),vec3(.50,.52,.50),h1(s*7.7)); wal=mix(wal,mix(vec3(.38,.42,.40),vec3(.52,.43,.34),h1(s*2.9)),step(.72,h1(s*1.7))); vec3 c=wal; float ao=1.;
  if(t==ty){ if(rd.y>0.) c=vec3(.70,.69,.66); else { c=mix(vec3(.24,.16,.10),vec3(.34,.25,.17),h1(s*4.9))*(.86+.2*h1(floor(q.x*7.)+s)); vec2 rg=abs(q.xz-vec2(size.x*.5,dep*.5)); if(rg.x<1.&&rg.y<.75) c=mix(vec3(.34,.30,.26),vec3(.27,.20,.18),h1(s*5.3))*(rg.x>.92||rg.y>.68?.8:1.); } }
  else if(t==tz){ vec2 a=vec2(size.x*(.3+.25*h1(s*9.1)),1.6); vec2 d=abs(q.xy-a); if(!shop){ if(d.x<.42&&d.y<.3) c=d.x>.385||d.y>.265?vec3(.12,.10,.08):mix(vec3(.45,.42,.36),mix(vec3(.30,.34,.36),vec3(.42,.32,.24),h1(s*2.2)),smoothstep(.3,.7,ns(q.xy*5.+s*9.)));
      float dx=abs(q.x-size.x*.82); if(dx<.42&&q.y<2.05) c=dx>.37||q.y>2.?vec3(.55):vec3(.46,.44,.40)*(.92+.08*step(.03,abs(fract(q.y*.98)-.5))); }
    ao=smoothstep(0.,.5,q.y)*.25+.75; ao*=smoothstep(0.,.45,min(q.x,size.x-q.x))*.25+.75; }
  else { c=wal*.9; ao=smoothstep(0.,.5,size.y-q.y)*.2+.8; }
  if(shop&&t!=ty&&h1(floor(s*.13)+3.)>.45){ vec2 sh=t==tz?q.xy:q.zy; if(sh.y<2.2){ vec2 g=vec2(sh.x*4.6,sh.y*2.4); vec2 i=floor(g), r=fract(g); float hh=h2(i+s*7.); vec3 it=mix(vec3(.42,.36,.28),mix(vec3(.30,.36,.38),vec3(.46,.26,.20),h1(hh*9.)),h1(hh*5.)); c=r.y<.1?vec3(.40,.36,.30):(r.x<.88&&r.y<.35+.5*hh?it:vec3(.12,.11,.10)); } }
  float zf=dep*(.45+.2*h1(s*4.4)), tf=zf*inv.z; if(tf<t){ vec3 f3=ro+rd*tf; float cx=size.x*(.32+.3*h1(s*6.1));
    if(shop){ if(f3.y<.95&&abs(f3.x-cx)<1.1) c=vec3(.33,.27,.21)*(f3.y>.88?1.5:.9+.1*step(.5,fract(f3.x*2.))); }
    else { vec2 e=abs(f3.xy-vec2(cx,.4)); vec3 sc=mix(vec3(.26,.28,.30),vec3(.36,.30,.24),h1(s*8.3)); float w=.8+.15*h1(s*2.6);
      if(e.x<w&&f3.y<.62+.2*step(e.x,w-.14)) c=sc*(f3.y>.45?.95:.7)*(1.-.25*ln(e.x,.012,.01));
      vec2 g=f3.xy-vec2(cx+w+.35,1.42); if(abs(g.x)<.17-.22*g.y&&abs(g.y)<.13) c=vec3(1.25,1.02,.72); else if(abs(g.x)<.012&&f3.y<1.3) c=vec3(.1); } }
  vec3 lp=vec3(size.x*.5,size.y*.82,dep*.45); float d2=length(q-lp); glow=exp(-d2*.38)+.10; return c*ao; }

vec4 FT(vec4 f){ return vec4(f.x,f.y/1024.-8.,f.z/48.-200.,f.w/48.-200.); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material){
  vec4 ft=FT(fsInput.attributes.feat); ft.y=floor(ft.y*1024.+.5)/1024.; float code=floor(ft.x+.5), k=mod(code,32.), ex=floor(code/32.); vec2 uv=fsInput.attributes.texCoord_0/64., dim=fsInput.attributes.dim/48.; vec3 alb=lin(fsInput.attributes.color_0.rgb); float ca=floor(fsInput.attributes.color_0.a*255.+.5);
  vec3 N=normalize(fsInput.attributes.normalEC), P=fsInput.attributes.positionEC, V=normalize(-P), L=normalize(czm_lightDirectionEC), up=normalize(czm_normal*vec3(0.,0.,1.));
  float dist=length(P), spec=0., gloss=60., occ=1., night=u_night, refl=0., sunv=1., street=.06, sd=fract(ft.y), st=floor(ft.y); vec3 emi=vec3(0.);
  vec2 dx=dFdx(uv), dy=dFdy(uv), fw=max(abs(dx)+abs(dy),vec2(1e-4)); float px=max(fw.x,fw.y), hgt=fsInput.attributes.positionMC.z; vec2 g=vec2(0.);
  vec3 T=cross(up,N); float tl=length(T); T=tl>.02?T/tl:normalize(czm_normal*vec3(1.,0.,0.)); vec3 B=cross(N,T); vec3 N0=N;
  if(k<.5){ alb*=.90+.16*ns(uv*3.+hgt)*smoothstep(.4,.05,px)+.02; occ=.94; }
  else if(k<1.5){ // ---------- Fassade ----------
    float win=mod(ex,16.), use=floor(ex/16.); bool uShop=mod(use,2.)>.5,uDoor=mod(floor(use/2.),2.)>.5,uGar=mod(floor(use/4.),2.)>.5,uRol=mod(floor(use/8.),2.)>.5,uShu=mod(floor(use/16.),2.)>.5,uQuo=mod(floor(use/32.),2.)>.5,uFrm=mod(floor(use/64.),2.)>.5;
    float lang=mod(ca,4.); int fi=int(mod(floor(ca/4.),8.)), si=int(floor(ca/32.)); float bw=ft.z, fh=ft.w, H=dim.y; bool gable=dim.y<0.; if(gable) H=fh-dim.y;
    vec3 rd=vec3(dot(-V,T),dot(-V,up),max(dot(V,N),.02)), ls=vec3(dot(L,T),dot(L,up),dot(L,N)); float lod=smoothstep(.12,.03,px); vec2 off=vec2(sd*37.,sd*91.); vec3 base=alb;
    float n=max(1.,floor(H/fh+.02)), gf=gable?fh:H-(n-1.)*fh; // Erdgeschoss darf höher sein
    vec4 W=WT[int(win)]; vec2 cell,lc; cell.x=bw>.1?floor(uv.x/bw):0.; if(uv.y<gf){ cell.y=0.; lc.y=uv.y; } else { cell.y=1.+floor((uv.y-gf)/fh); lc.y=uv.y-gf-(cell.y-1.)*fh; } lc.x=uv.x-cell.x*bw; float fc=cell.y<.5?gf:fh;
    bool shop=uShop&&cell.y<.5, inH=bw>.1&&uv.y>0.&&uv.y<H&&!gable; vec2 a=vec2(bw*(1.-W.x)*.5,fc*W.y), b=vec2(bw*(1.+W.x)*.5,fc*W.z);
    // Putz, Ziegel, Stein ...
    float n1=ns(uv*.32+off), n2=ns(uv*vec2(4.,1.1)+off), mac=ns(uv*.09+off*1.7); vec2 p=uv+off;
    if(st==1.){ vec3 one=vec3(1.); float h=surf(u_brick,p,dx,dy,vec2(1.9),.012,1.,one,g); float mo=smoothstep(.42,.22,h); one=mix(vec3(1.),mix(one,vec3(dot(one,vec3(.333))),.4),.55); alb*=one*(.88+.12*ns(p*vec2(2.1,6.6))); alb=mix(alb,mix(base,vec3(.36,.34,.30),.6),mo*.62); alb*=mix(1.,.93,mo); if(px>.08) alb=mix(base*.82+vec3(.02),alb,smoothstep(.3,.08,px)); }
    else if(st==2.){ surf(u_stone,p*vec2(1.,1.),dx,dy,vec2(6.),.0,.55,alb,g); surf(u_plaster,p,dx,dy,vec2(1.3),.0025,.7,alb,g); float ch=uv.y<gf?.46:.38; float row=floor(uv.y/ch); vec2 j=vec2(fract(uv.x/1.15+.5*mod(row,2.))*1.15,fract(uv.y/ch)*ch); float jw=uv.y<gf?.016:.005; vec2 e=min(j,vec2(1.15,ch)-j); float dj=min(uv.y<gf?9.:e.x,e.y); float jn=(1.-smoothstep(jw*.4,jw+fw.y,dj))*min(1.,jw*2.2/fw.y+.05); alb*=1.-jn*.42; alb*=.93+.12*h2(vec2(row,floor(uv.x/1.15+.5*mod(row,2.)))+off); if(uv.y<gf&&lod>0.) g.y+=(j.y<.03?1.:0.)*-.8*lod+(ch-j.y<.03?.8:0.)*lod; }
    else if(st==3.){ alb*=.9+.1*n1; }
    else if(st==4.){ surf(u_concrete,p,dx,dy,vec2(2.71),.004,.9,alb,g); vec2 j=vec2(min(lc.x,bw-lc.x),min(lc.y,fc-lc.y)); if(bw>.1) alb*=1.-.35*(1.-smoothstep(.008,.012+px,min(j.x,j.y)))*min(1.,.02/px); }
    else if(st==5.){ float h=surf(u_wood,p,dx,dy,vec2(2.6,1.57),.022,.75,alb,g); alb*=mix(1.,.62+.42*smoothstep(.0,.4,h),lod); }
    else if(st==6.){ surf(u_plaster,p,dx,dy,vec2(1.1),.006,.9,alb,g); surf(u_stone,p,dx,dy,vec2(2.6),.010,.8,alb,g); alb*=.82+.3*ns(uv*1.7+off); }
    else if(st==7.){ float r=fract(uv.x/.25); float w=smoothstep(.0,.12,r)-smoothstep(.45,.57,r); alb*=mix(1.,.86+.18*w,smoothstep(.16,.04,fw.x)); g.x+=((r<.12?1.:0.)-(r>.45&&r<.57?1.:0.))*.9*smoothstep(.09,.02,fw.x); float sh=fract(uv.y/6.); alb*=1.-.3*(1.-smoothstep(.0,.004+fw.y/6.,sh)); refl=.05; spec=.12; }
    else if(st==8.){ surf(u_plaster,p,dx,dy,vec2(1.3),.004,.9,alb,g); float s2=max(bw,1.)*.5, x=uv.x-floor(uv.x/s2+.5)*s2; float yy=lc.y; float bm=ln(x,.085,fw.x); bm=max(bm,ln(min(yy,fc-yy),.10,fw.y)); vec2 pc=vec2(floor(uv.x/s2),cell.y); vec2 l2=vec2(uv.x-pc.x*s2,yy); float dg=h2(pc+off); if(dg>.62){ float t=l2.x/s2; if(dg>.81) t=1.-t; bm=max(bm,ln((l2.y/fc-t)*min(s2,fc)*.75,.075,px)); } bm=max(bm,ln(yy-fc*.27,.06,fw.y)); vec3 wd=vec3(.050,.032,.021)*(.7+.6*h1(sd*41.)); vec2 g2=vec2(0.); surf(u_wood,abs(x)<.12?p.yx:p,abs(x)<.12?dx.yx:dx,abs(x)<.12?dy.yx:dy,vec2(1.57),.01,.9,wd,g2); alb=mix(alb,wd,bm); g=mix(g,g2,bm); }
    else { surf(u_plaster,p,dx,dy,vec2(2.),.0045,.9,alb,g); surf(u_concrete,p*.7+3.1,dx*.7,dy*.7,vec2(5.4),.002,.45,alb,g); }
    // Verwitterung: Grundfeuchte, Spritzwasser, Rußfahnen, Schmutz unter Traufe und Sims
    float soft=st==3.||st==7.?.4:1.; { float ru=ns(vec2(uv.x*1.9,uv.y*.10)+off*1.3), rv=ns(uv*vec2(.55,.8)+off*2.1); alb*=1.13; alb*=1.-soft*.13*smoothstep(.60,.95,ru)*smoothstep(.2,.8,rv); alb=mix(alb,alb*vec3(.96,.94,.90),soft*.8*smoothstep(.35,.75,rv)); } alb*=mix(1.,.86+.24*n1,soft); alb*=mix(1.,.89+.20*mac,soft); alb*=mix(1.,.94+.09*n2,soft*smoothstep(.5,.1,fw.x));
    float dmp=smoothstep(1.3+1.1*ns(vec2(uv.x*.7,sd*50.)),.0,uv.y)*soft; alb=mix(alb,alb*vec3(.60,.59,.53),dmp*.75); if(uv.y<.42&&(st==0.||st==1.||st==8.)&&!gable){ alb=mix(alb,vec3(.22,.21,.195)*(.8+.4*n2),.75*step(uv.y,.42)); occ*=mix(1.,.75,smoothstep(.12,.0,uv.y)); }
    float top=gable?1e3:H-uv.y; alb*=1.-.26*soft*smoothstep(1.7,.0,top)*(.35+.65*ns(vec2(uv.x*2.6,uv.y*.2)+off)); occ*=mix(.66,1.,smoothstep(0.,.75,top));
    if(uQuo&&!gable&&dim.x>3.){ float ex2=min(uv.x,dim.x-uv.x), r=floor(uv.y/.34), w=mod(r,2.)<.5?.52:.34; float q=(1.-smoothstep(w-fw.x,w+fw.x,ex2)); vec3 qc=base*vec3(1.10,1.08,1.04)*.92; qc*=1.-.35*ln(fract(uv.y/.34)-.0,.03,fw.y*3.); alb=mix(alb,mix(qc,vec3(.45,.41,.34)*.9,st==1.?1.:.25),q*.9); }
    if(!gable&&n>1.5&&(st==0.||st==1.)&&!uShop){ float bd=ln(uv.y-gf,.075,fw.y); alb=mix(alb,base*1.05,bd*(uFrm?.8:0.)); }
    bool door=uDoor&&cell.y<.5&&cell.x==floor(mod(floor(sd*7919.),max(1.,floor(dim.x/max(bw,.1)+.5)))); vec3 frm=FRMC[fi]; bool pic=false; float far=smoothstep(.22,.75,max(fw.x/max(bw,.1),fw.y/max(fh,.1)));
    if(gable&&-dim.y>2.7&&win<6.5&&dim.x>4.&&uv.y>fh){ // Dachbodenfenster im Giebel
      float c=dim.x*.5; lc=vec2(uv.x-c+.5,uv.y-fh); a=vec2(.0,.45); b=vec2(1.,1.65); bw=1.; fc=2.6; inH=true; door=false; shop=false; cell=vec2(3.,9.); uShu=false; uRol=false; }
    if(uGar&&inH&&cell.y<.5){ inH=false; float gw=bw*.84; vec2 ga=vec2((bw-gw)*.5,.02), gb=vec2((bw+gw)*.5,min(2.35,fc*.86)); float gd=box2(lc,ga,gb,fw); vec3 dc=mix(vec3(.62,.61,.58),DOORC[int(mod(floor(sd*97.),8.))],step(.55,h1(sd*19.))); float rb=fract((lc.y-ga.y)/.47); dc*=1.-.30*ln(rb,.03,fw.y*2.2); dc*=.9+.12*n2; dc*=1.-.12*step(.5,fract(rb*4.))*lod; if(lc.y>gb.y-.05*1.||abs(lc.x-bw*.5)>gw*.5-.05) dc*=.5; alb=mix(alb,dc,gd); g*=1.-gd; g.y+=gd*lod*.35*(step(rb,.06)-step(.94,rb)); occ*=mix(1.,.8,gd*smoothstep(.5,0.,gb.y-lc.y)); }
    if(inH&&W.x>.01){
      if(shop){ // Ladenfront: Sockel, Pfeiler, Schaufenster, Schilderband
        float su=floor(uv.x/(bw*3.)), sr=fract(su*.61803+sd*37.3); a=vec2(bw*.07,.42); b=vec2(bw*.93,min(fc*.74,3.)); vec3 sc=mix(vec3(.045,.05,.05),SHUC[int(mod(floor(sr*61.),8.))]*.7,step(.3,sr)); sc=mix(sc,vec3(.42,.37,.29),step(.86,sr)); frm=sc;
        float pl=1.-smoothstep(fc*.93,fc*.93+fw.y,lc.y); vec3 pc=sc*(.92+.16*ns(uv*vec2(9.,1.5))); float pan=box2(vec2(abs(lc.x-bw*.5),lc.y),vec2(-1.,.1),vec2(bw*.36,.34),fw); pc*=1.-.25*pan*(1.-box2(vec2(abs(lc.x-bw*.5),lc.y),vec2(-1.,.13),vec2(bw*.345,.31),fw)); alb=mix(alb,pc,pl*.96); g*=1.-pl;
        float y0=fc*.77,y1=fc*.92; vec2 suv=vec2((uv.x-su*bw*3.)/(bw*3.),(lc.y-y0)/(y1-y0)); if(suv.y>0.&&suv.y<1.){ float id=lang*8.+floor(sr*7.99); float asp=(bw*3.)/(y1-y0)/(512./56.); vec2 s2=vec2((suv.x-.5)*asp+.5,suv.y); float tx=0.; if(s2.x>.0&&s2.x<1.){ vec2 q=vec2((mod(id,2.)+s2.x)*.5,1.-(floor(id*.5)+1.-s2.y)*(56./1024.)); vec2 sx=vec2(asp*.5/(bw*3.),56./1024./(y1-y0)); vec3 m=textureGrad(u_signs,q,dx*sx,dy*sx).rgb; tx=max(m.r,m.g*.6); } vec3 tc=mix(vec3(.80,.74,.60),vec3(.75),step(.5,h1(sr*7.))); alb=mix(sc,tc,tx); emi+=tc*tx*night*step(.35,sr)*1.1+sc*night*.12; } }
      float wa=win==7.?1.-smoothstep(-px,px,sdPoint(lc,a,b)):box2(lc,a,b,fw*.75); if(door&&!shop){ // Haustür
        float dw=min(1.5,bw*.62),dh=min(2.6,gf*.82); vec2 da=vec2(bw*.5-dw*.5,0.),db=vec2(bw*.5+dw*.5,dh); wa=0.; vec2 q=lc+rd.xy/rd.z*.2; float o=box2(lc,da,db,fw); vec3 dc=DOORC[int(mod(floor(sd*8191.),8.))]; vec2 r=(q-da)/(db-da); if(o>.01){ if(r.x<0.||r.x>1.||r.y>1.){ alb=mix(alb,base*.55,o); occ*=mix(1.,.6,o);} else { float pn=0.; for(int i=0;i<2;i++){ vec4 z=i==0?vec4(.12,.08,.88,.40):vec4(.12,.46,.88,.80); pn=max(pn,box2(r,z.xy,z.zw,fw/dw)-box2(r,z.xy+.035,z.zw-.035,fw/dw)); } dc*=1.-.45*pn; dc=dc*1.5+.012; dc*=.88+.2*ns(uv*vec2(22.,3.)); if(r.y>.85&&r.x>.1&&r.x<.9){ dc=vec3(.03); emi+=o*vec3(1.,.75,.45)*night*.8; } alb=mix(alb,dc,o); g*=1.-o; float sl=ls.z>0.?box2(q+ls.xy/ls.z*.2,da-vec2(0.,1.),db,vec2(.02)):0.; sunv=mix(sunv,sl,o); refl=.05*o; N0=N; } } }
      if(!shop&&win<6.5&&win!=3.&&!door){ // Faschen, Sohlbank und Ablaufspuren
        if(uFrm){ float o=box2(lc,a-vec2(.13,.0),b+vec2(.13,.16),fw)-box2(lc,a,b,fw); vec3 tc=st==1.?vec3(.50,.46,.38):min(base*1.22+.03,vec3(.85)); alb=mix(alb,tc*(.9+.14*n1),clamp(o,0.,1.)*.92); }
        float sl=box2(lc,vec2(a.x-.12,a.y-.09),vec2(b.x+.12,a.y),fw); alb=mix(alb,vec3(.42,.40,.37)*(.8+.3*n2),sl*.85*(st==5.?.3:1.)); float un=a.y-.09-lc.y; if(un>0.&&un<1.2&&lc.x>a.x-.15&&lc.x<b.x+.15){ float ed=min(abs(lc.x-a.x+.06),abs(lc.x-b.x-.06)); alb*=1.-soft*smoothstep(1.2,0.,un)*(.30*smoothstep(.12,.0,ed)+.16*ns(vec2(uv.x*14.,uv.y*.6)+off)); occ*=mix(.72,1.,smoothstep(0.,.13,un)); }
        if(uShu){ float w=b.x-a.x, sw=min(w*.5,(bw-w)*.5-.06); vec2 q=vec2(abs(lc.x-bw*.5)-w*.5-.02,lc.y); float s=box2(q,vec2(0.,a.y),vec2(sw,b.y),fw); if(s>.01){ vec3 sc=SHUC[si]*(.85+.2*ns(uv*3.)); float fr=box2(q,vec2(.05,a.y+.06),vec2(sw-.05,b.y-.06),fw); float lv=fract(lc.y/.055); sc*=mix(1.,mix(.72,.55+.6*lv,smoothstep(.04,.01,fw.y)),fr); alb=mix(alb,sc,s); g*=1.-s; occ=mix(occ,1.,s); } else occ*=1.-.2*box2(q-vec2(.03,-.03),vec2(0.,a.y),vec2(sw,b.y),vec2(.04)); } }
      if(wa>.001){ float rs=h2(cell+vec2(floor(sd*517.),floor(sd*131.)))*97.+sd*13.; rs=mix(rs,sd*13.+5.,step(.99,far)); float rec=win==3.?.03:st==5.?.09:shop?.12:.18; vec2 sl2=rd.xy/rd.z, q=lc+sl2*rec*lod; bool rev=win!=7.&&(q.x<a.x||q.x>b.x||q.y<a.y||q.y>b.y);
        float rf=0.; if(!shop&&uRol&&h1(rs*4.7)>.55) rf=h1(rs*2.3)<.35?1.:h1(rs*8.8)*.65; float shY=mix(b.y,a.y,rf);
        if(rev){ // Laibung mit eigener Normale
          vec3 rn; float zh; if(q.y>b.y&&(q.y-b.y)/abs(sl2.y+1e-5)>=max(q.x-b.x,a.x-q.x)/abs(sl2.x+1e-5)*1.){ rn=-up; zh=(b.y-lc.y)/sl2.y; } else if(q.y<a.y&&(a.y-q.y)/abs(sl2.y+1e-5)>=max(q.x-b.x,a.x-q.x)/abs(sl2.x+1e-5)){ rn=up; zh=(a.y-lc.y)/sl2.y; } else if(q.x<a.x){ rn=T; zh=(a.x-lc.x)/sl2.x; } else { rn=-T; zh=(b.x-lc.x)/sl2.x; }
          vec2 hq=lc+sl2*zh; float s3=ls.z>0.?(rn==up||rn==-up?box2(vec2(hq.x+ls.x/ls.z*zh,1.),vec2(a.x,0.),vec2(b.x,2.),vec2(.01)):box2(vec2(1.,hq.y+ls.y/ls.z*zh),vec2(0.,a.y),vec2(2.,b.y),vec2(.01))):0.; vec3 rc=rn==up?vec3(.40,.38,.35):(st==1.||shop?base*.8:min(base*1.05,vec3(.8))); alb=mix(alb,rc,wa); N0=normalize(mix(N0,rn,wa)); g*=1.-wa; sunv=mix(sunv,s3,wa); occ=mix(occ,mix(.9,.55,zh/rec),wa); }
        else { vec2 sz=b-a, u=(q-a)/sz; float s4=ls.z>0.?box2(q+ls.xy/ls.z*rec,a,b,vec2(.012)+fw*.5):0.; if(win==7.) s4*=.8;
          if(q.y>shY&&!shop){ float l=fract(q.y/.05); vec3 rc=mix(vec3(.52,.51,.48),vec3(.38,.36,.33),h1(sd*53.)); rc*=mix(.86,.6+.5*l,smoothstep(.04,.01,fw.y)); rc*=.9+.15*n2; if(q.y<shY+.06) rc*=.7; alb=mix(alb,rc,wa); g*=1.-wa; sunv=mix(sunv,s4,wa); occ=mix(occ,.8,wa); }
          else { // Rahmen, Sprossen, Glas
            float fwid=shop?.05:win==3.?.03:.058, fr, ds; vec2 ed=min(q-a,b-q); if(win==7.){ float d=-sdPoint(q,a,b); fr=1.-smoothstep(.07-px,.07+px,d); fr=max(fr,ln(q.x-bw*.5,.05,fw.x)); ds=d; } else { ds=min(ed.x,ed.y); fr=1.-smoothstep(fwid-px*.7,fwid+px*.7,ds); }
            float mx=9.,my=9.; if(shop){ mx=1e3; if(h1(floor(cell.x/1.)*3.1+sd*9.)>.72){ mx=abs(q.x-bw*.5)-.52; } my=q.y-(b.y-.55); } else if(win==1.){ my=q.y-mix(a.y,b.y,.5); } else if(win==8.){ float s=sz.x/6.; mx=mod(q.x-a.x+s*.5,s)-s*.5; my=q.y-mix(a.y,b.y,.5);} else if(win==4.){ mx=q.x-mix(a.x,b.x,h1(sd*61.)>.5?.34:.5);} else if(win==3.){ mx=1e3; my=q.y-fc*.27; } else if(win<7.){ mx=q.x-(a.x+b.x)*.5; if(W.w>.5) my=q.y-mix(a.y,b.y,.72); }
            float mw=win==1.?.028:.042; fr=max(fr,max(ln(mx,mw,fw.x*.7),ln(my,mw*.9,fw.y*.7)*(win==3.?.8:1.))*min(1.,.09/px)); if(win==7.&&fr<.5){ vec2 lg=fract(q*vec2(5.,5.)+vec2(0.,.5*floor(q.x*5.))); fr=max(fr,.8*(1.-smoothstep(.04,.05+px*5.,min(lg.x,lg.y)))); }
            if(win<7.&&!shop&&win!=3.&&h1(sd*17.)>.55&&lod>.3){ float s=mod(abs(mx),sz.x*.5); vec2 z=vec2(9.,mod(q.y-a.y,sz.y*.24)-sz.y*.12); if(win==1.) z.x=q.x-(a.x+b.x)*.5; fr=max(fr,max(ln(z.y,.012,fw.y),ln(z.x,.012,fw.x))*min(1.,.03/px)); }
            // Glas: Zimmer, Vorhang, Spiegelung (jede Scheibe minimal anders geneigt)
            vec3 gn=normalize(N+T*(h1(floor(mx*3.)+rs)-.5)*.03+up*(h1(rs*9.7+step(0.,my))-.5)*.03+T*(ns(uv*2.3+off)-.5)*.02*lod); vec3 R=reflect(-V,gn); float ndv=clamp(dot(V,gn),0.,1.), F=.045+.955*pow(1.-ndv,5.); F=min(1.,F*1.7+.02); if(win==3.) F=max(F,.42);
            float glow=.35; vec3 rm=vec3(.30,.27,.23); if(lod>.02&&win!=7.) rm=mix(rm,room(clamp(q,vec2(.01),vec2(bw,fc)-.01),rd,vec2(bw,fc),rs,shop,glow),lod);
            float on=shop?step(.15,h1(floor(uv.x/(bw*3.))*7.+sd*77.)):step(1.-u_lit,h1(rs*1.31+floor(u_time/90.+rs)*.01)); if(win==7.) on*=.8; vec3 lc2=mix(vec3(1.,.70,.40),vec3(1.,.86,.68),h1(rs*2.7)); lc2=mix(lc2,vec3(.72,.82,1.),step(.93,h1(rs*6.9)));
            float cu=0.,tr=0.; vec3 cc=vec3(.6); if(!shop&&win!=7.&&win!=8.){ float r1=h1(rs*3.3); 
              if(r1>.42&&win!=3.){ float cw=.13+.17*h1(rs*4.1); float e=min(u.x,1.-u.x)+.02*sin(u.y*4.+rs); cu=1.-smoothstep(cw-.01,cw+.01+px,e); float fo=sin(u.x*sz.x*38.+sin(u.y*3.+rs)*.6); cc=mix(vec3(.66,.63,.57),mix(vec3(.42,.40,.37),vec3(.40,.33,.27),h1(rs*5.1)),step(.7,h1(rs*7.1)))*(.80+.22*fo*lod); }
              if(r1>.30&&h1(rs*5.9)>.45&&win!=3.){ tr=.55+.10*sin(u.x*sz.x*55.)*lod; } // Gardine
              if(h1(rs*8.1)>.80){ float bh=h1(rs*6.3)*.75; if(u.y>1.-bh){ cu=1.; cc=vec3(.62,.60,.56)*(.72+.32*mix(.5,fract(q.y/.045),smoothstep(.03,.008,fw.y))); } }
              if(h1(rs*11.3)>.74&&q.y<a.y+.42&&cu<.5){ vec2 pp=q-vec2(mix(a.x+.25,b.x-.25,h1(rs*3.9)),a.y+.14); float lf=ns(vec2(atan(pp.x,pp.y)*5.,rs)); if(length(pp-vec2(0.,.07))<.07+.13*lf) { cu=1.; cc=vec3(.10,.15,.06)*(.6+.8*lf);} if(abs(pp.x)<.07&&pp.y<0.){ cu=1.; cc=vec3(.33,.19,.13);} } }
            float disp=0.; if(shop){ float kd=h1(floor(uv.x/(bw*3.))*5.1+sd*23.); vec2 z=vec2(q.x*(kd>.5?4.2:7.),q.y-a.y-.10); float s0=floor(z.x), hh=(kd>.5?.16:.07)+.26*h1(s0*1.7+rs)*step(.35,h1(s0*2.9+rs)); float x=abs(fract(z.x)-.5)-(.20+.20*h1(s0+rs)); float body=(1.-smoothstep(-.03,.03,x+max(0.,z.y-hh*.7)*1.6))*(1.-smoothstep(hh-.01,hh+.01,z.y)); if(z.y<0.){ cu=1.; cc=vec3(.50,.46,.40)*(.75+.25*smoothstep(-.10,0.,z.y)); disp=1.; } else if(body>.5){ cu=1.; float t=h1(s0*3.3+rs); cc=mix(vec3(.62,.57,.49),mix(vec3(.40,.24,.17),vec3(.28,.36,.38),h1(s0*7.+rs)),t)*(.62+.5*smoothstep(-.4,.35,fract(z.x)-.5)); disp=1.; } }
            vec3 inn=ambient(N,up,0.)*(1.-night*.95); vec3 day=mix(rm*inn*(.10+.22*glow),vec3(.62)*inn*.55,tr); if(shop) day=rm*inn*(.30+.55*glow)+rm*vec3(1.,.86,.66)*glow*.10*on*(1.-night); day=mix(day,cc*(inn*(.55+.35*disp)+u_sun*max(ls.z,0.)*s4*.30*(1.-u_cloud)),cu); vec3 nig=mix(mix(rm*(.12+1.75*glow),vec3(.55),tr*.75),cc*.85,cu)*lc2*on; if(win==7.){ day=vec3(.03,.035,.05)*(1.-night); nig=mix(vec3(.45,.25,.12),vec3(.16,.22,.38),h2(floor(q*3.)))*on*.6; }
            vec3 rfl=envRef(R,up,sd*30.+cell.y*.01,night); vec3 gl=day*(1.-F)+rfl*F; gl*=1.-.10*smoothstep(.12,.0,ds)*lod; if(win==3.) gl=mix(gl,base*rfl*1.5,.35); gl+=u_sun*pow(max(dot(R,L),0.),700.)*4.*(1.-night)*(1.-u_cloud);
            float k2=wa*(1.-fr); emi=mix(emi,gl+nig*night*1.0,k2); alb=mix(alb,frm*(.9+.1*n2),wa); alb*=1.-k2; g*=1.-wa; sunv=mix(sunv,s4,wa); occ=mix(occ,.82,wa); } } } }
    if(win==2.&&lang==0.&&bw>.1&&!gable&&uv.y>gf&&uv.y<H){ float fa=smoothstep(.05,.11,px); if(fa>0.){ bool lg=dim.x>5.&&(cell.y==2.&&n>3.||cell.y==n-1.&&n>4.); float rl=box2(lc,vec2(lg?-9.:a.x,lg?.0:a.y),vec2(lg?99.:b.x,lg?.95:a.y+.9),fw); float k3=fa*rl*(lg?.55:.35); alb=mix(alb,vec3(.03),k3); emi*=1.-k3; if(lg){ float un=box2(vec2(1.,lc.y),vec2(0.,-.02),vec2(2.,.08),fw); alb=mix(alb,base,un*fa*.8); } if(cell.y+1.==2.&&n>3.&&dim.x>5.) occ*=1.-.35*fa*smoothstep(fh-.9,fh,lc.y); } }
    N=N0; street=.30*exp(-max(uv.y,0.)*.16)+.025; }
  else if(k<2.5){ // ---------- Dachdeckung: ft.z 0 Ziegel, 1 Mönch/Nonne, 2 Schiefer, 3 Reet, 4 Schindel ----------
    float sdr=ft.y; vec2 p=uv+vec2(sdr*31.,0.); vec3 base=alb; float h;
    if(ft.z<.5) h=surf(u_tile,p,dx,dy,vec2(2.6),.045,.95,alb,g); else if(ft.z<1.5) h=surf(u_barrel,p,dx,dy,vec2(2.5),.075,.95,alb,g); else if(ft.z<2.5||ft.z>3.5) h=surf(u_slate,p,dx,dy,vec2(3.,2.17),.016,1.,alb,g); else { h=ns(p*vec2(40.,3.)); alb*=.7+.5*h*smoothstep(.1,.02,px); }
    alb*=mix(1.,.60+.45*smoothstep(.05,.5,h),smoothstep(.12,.03,px)); alb=mix(alb,vec3(dot(alb,vec3(.35,.5,.15))),.16); alb*=.74+.36*ns(uv*.45+sdr*40.); alb*=.90+.2*ns(vec2(uv.x*2.2,uv.y*.25)+sdr*9.); float ms=smoothstep(.60,.86,ns(uv*.55+sdr*60.)*.75+.25*ns(uv*4.)); alb=mix(alb,vec3(.085,.10,.045),ms*.38); alb*=1.-.22*smoothstep(.5,0.,uv.y); }
  else if(k<3.5){ // Zink / Blech mit Stehfalz
    float s=fract(uv.x/.62)-.5, fd=smoothstep(.3,.06,fw.x); surf(u_concrete,uv,dx,dy,vec2(3.7),.0,.7,alb,g); alb*=1.-.30*ln(s,.022,fw.x)*fd; g.x+=fd*(ln(s-.035,.02,fw.x)-ln(s+.035,.02,fw.x))*.9; alb=mix(alb,vec3(dot(alb,vec3(.3,.5,.2))),.45); alb*=.80+.34*ns(uv*.6+ft.y*50.); alb*=.90+.18*ns(uv*vec2(5.,.5)+ft.y*9.); float cj=fract(uv.y/2.1+h1(floor(uv.x/.62+.5))*.5); alb*=1.-.2*ln(cj,.006,fw.y)*fd; spec=.16; gloss=26.; refl=.07;
    if(ft.z>.1){ float cx=floor(uv.x/ft.z); vec2 l=vec2(uv.x-(cx+.5)*ft.z,uv.y); float o=box2(l,vec2(-.66,.30),vec2(.66,2.2),fw), i=box2(l,vec2(-.46,.42),vec2(.46,1.98),fw); alb=mix(alb,vec3(.46,.45,.42)*(.85+.2*ns(uv*4.)),o); g*=1.-o; if(i>0.){ float mb=1.-max(ln(l.x,.035,fw.x),ln(l.y-1.45,.03,fw.y)); float on=step(1.-u_lit,h1(cx*3.7+ft.y*91.)); vec3 R=reflect(-V,N); alb=mix(alb,vec3(.68,.67,.63),i*(1.-mb)); alb*=1.-i*mb; emi+=i*mb*(envRef(R,up,ft.y*9.,night)*.35+vec3(.02)*(1.-night)+vec3(1.,.70,.40)*on*night*.75); } } }
  else if(k<4.5){ // Kiesdach / Bitumen
    vec2 p=uv; float bt=step(.55,h1(ft.y*77.)); surf(u_plaster,p*mix(1.,.6,bt),dx,dy,vec2(.55),mix(.02,.004,bt),1.,alb,g); alb*=mix(1.,.45,bt); alb*=.72+.42*ns(uv*.45+ft.y*30.); alb*=.88+.24*ns(uv*7.)*smoothstep(.3,.05,px); alb*=1.-.4*bt*ln(fract(uv.x)-.02,.012,fw.x); alb=mix(alb,vec3(.09,.10,.05),.35*smoothstep(.66,.9,ns(uv*.8+ft.y*11.)));}
  else if(k<5.5){ vec2 p=uv*2.-1.; float r=length(p); float fd=smoothstep(.28,.06,fw.x); vec2 gg=uv*7.5; vec2 c=floor(gg), f=fract(gg)-.5; float a=h2(c+ft.y*99.)*6.28; f=mat2(cos(a),-sin(a),sin(a),cos(a))*(f+.18*vec2(h2(c+3.)-.5,h2(c+7.)-.5)); float leaf=1.-step(.42,length(f*vec2(1.,1.9)));
     float keep= ft.w>.5?1.:u_leaf; float al=mix(step(r+.35*ns(uv*6.+ft.y*50.),1.02), leaf*step(r,1.), fd)*step(h2(c+ft.y*31.),keep); if(al<.5) discard;
     vec3 aut=mix(vec3(.26,.15,.05),alb,smoothstep(.2,.9,u_leaf)); alb= ft.w>.5?alb:aut; alb*=.62+.62*h2(c+ft.y*9.); occ=mix(.5,1.,ft.z); float tr=pow(max(dot(-V,L),0.),3.); emi+=alb*vec3(1.1,1.2,.5)*tr*.55*(1.-night); }
  else if(k<6.5){ emi+= ft.y>1.5? alb*1.25 : alb*mix(ft.y>.5?.3:.08,ft.y>.5?4.:2.6,night); alb*=.6; }
  else if(k<7.5){ alb*= ft.y>.5?1.:.5; refl= ft.y>.5?.14:.45; spec=1.4; if(ft.z>.5){ vec2 q=uv/vec2(.9,1.8), c=abs(fract(q)-.5); float mb=max(smoothstep(.5-.045-fw.x,.5-.045,c.x),smoothstep(.5-.022-fw.y,.5-.022,c.y))*min(1.,.12/px); alb=mix(vec3(.10,.13,.13)*(.7+.6*h2(floor(q))),vec3(.40,.42,.42),mb); refl=mix(.40,.03,mb); emi+=vec3(1.,.78,.5)*(1.-mb)*night*.10*step(.4,h2(floor(q*.25))); } }
  else if(k<8.5){ float y=abs(uv.y-ft.w*.5), w=ft.z*.5; float rd2=1.-smoothstep(w-fw.y,w+fw.y,y); vec3 as=vec3(.075,.077,.082)*(.8+.4*ns(uv*3.))*(.92+.16*ns(uv*40.)*smoothstep(.1,.02,px)); float ce=(1.-smoothstep(.07,.07+fw.y,y))*step(.5,fract(uv.x/6.))*step(5.,ft.z); as=mix(as,vec3(.62),ce*.85); alb=mix(vec3(.36,.35,.33)*(.85+.25*ns(uv*2.)),as,rd2); }
  else if(k<9.5){ emi+=vec3(1.,.55,.16)*.55*night*(.65+.35*max(-N.z,0.)+.25*ns(vec2(P.x,P.y)*.05)); float sp=step(.996,h2(floor(gl_FragCoord.xy/2.)+floor(u_time*9.)))*u_spark*night; emi+=sp*3.; }
  else if(k<10.5){ float d=.52+.3*max(dot(N,up),0.)+.18*abs(dot(N,normalize(czm_normal*vec3(1.,0.,0.)))); emi=alb*d*mix(vec3(1.02,1.,.97),vec3(.95,.74,.5),night); alb=vec3(0.); }
  else if(k<11.5){ alb*=.92+.12*ns(uv*5.); }
  else if(k<12.5||k>22.5){ surf(u_plaster,uv+ft.y*9.,dx,dy,vec2(1.),.0022,.8,alb,g); alb*=.80+.28*ns(uv*vec2(1.3,2.)+ft.y*30.); alb*=.92+.14*ns(uv*vec2(17.,2.)+ft.y*7.)*smoothstep(.12,.02,px); if(dot(N,up)>.7) alb*=.80; if(dot(N,up)<-.7) occ=.7; street=.12; }
  else if(k<13.5){ surf(u_wood,ft.z>.5?uv.yx:uv,ft.z>.5?dx.yx:dx,ft.z>.5?dy.yx:dy,vec2(2.6,1.57),.006,.85,alb,g); spec=.05; street=.15; }
  else if(k<14.5){ alb*=.86+.2*ns(uv*3.+ft.y*20.); surf(u_concrete,uv,dx,dy,vec2(2.),.0,.6,alb,g); spec=.35; gloss=40.; refl=.10; }
  else if(k<15.5){ vec3 one=vec3(1.); float h=surf(u_brick,uv+ft.y*7.,dx,dy,vec2(1.9),.012,1.,one,g); alb*=one*(.85+.3*ns(uv*2.)); alb=mix(alb,vec3(.34,.31,.28),smoothstep(.42,.22,h)*.75*smoothstep(.2,.05,px)); alb*=mix(.6,1.,smoothstep(0.,1.2,ft.z-uv.y+.6)); }
  else if(k<16.5){ float id=ft.z; vec2 q=vec2((mod(id,2.)+uv.x)*.5,1.-(floor(id*.5)+1.-uv.y)*(56./1024.)), s=vec2(.5,56./1024.); vec3 m=textureGrad(u_signs,q,dx*s,dy*s).rgb; float t=max(m.r,m.g*.6); vec3 tc=mix(vec3(.80,.74,.60),vec3(.75),step(.5,sd)); alb=mix(alb*(.9+.12*ns(uv*20.)),tc,t); emi+=tc*t*night*1.1+alb*night*.25; g.x=0.; }
  else if(k<17.5){ vec2 c=fract(uv/.16); float ln2=max(ln(min(c.x,1.-c.x),.02,fw.x*6.),ln(min(c.y,1.-c.y),.02,fw.y*6.)); alb=mix(vec3(.010,.016,.040)*(.8+.5*h2(floor(uv/.16))),vec3(.16),ln2*.6); refl=.28; spec=.8; gloss=200.; }
  else if(k<18.5){ surf(u_stone,uv+ft.y*13.,dx,dy,vec2(3.),.006,.8,alb,g); surf(u_plaster,uv,dx,dy,vec2(1.),.002,.6,alb,g); alb*=.82+.28*ns(uv*2.+ft.y*30.); if(dot(N,up)<-.7) occ=.7; street=.12; }
  else if(k<19.5){ float l=fract(uv.y/.055); float d=smoothstep(.04,.01,fw.y); alb*=mix(.80,.50+.62*l,d); g.y+=.5*d; alb*=.86+.2*ns(uv*3.+ft.y*20.); street=.12; }
  else if(k<20.5){ vec2 q=vec2((ft.z+uv.x)*.0625,1.-(1.-uv.y)*.125-.875+.0); vec4 m=textureGrad(u_signs,vec2(q.x,uv.y*.125),dx*vec2(.0625,.125),dy*vec2(.0625,.125)); alb=mix(alb,vec3(.75),m.r); refl=.05; }
  else if(k<21.5){ vec2 s=vec2(.125,.125); vec3 m=textureGrad(u_signs,vec2(.637,.0)+uv*s,dx*s,dy*s).rgb; alb=mix(alb,vec3(.62,.60,.54),m.g); alb=mix(alb,vec3(.05),m.r*.8); emi+=vec3(1.,.8,.5)*m.g*night*.25; spec=.3; refl=.06; }
  else { float s=fract(uv.x/ft.z); alb=mix(alb,vec3(.70,.67,.60),step(.5,s)*ft.w); alb*=.88+.16*ns(uv*4.); float tr=max(-dot(N,L),0.); emi+=alb*tr*u_sun*.22*(1.-night)*(1.-u_cloud); }
  if(dot(g,g)>0.){ g=clamp(g,-1.6,1.6); N=normalize(N-T*g.x-B*g.y); }
  float nl=max(dot(N,L),0.); if(k>4.5&&k<5.5) nl=nl*.65+.3; if(dot(N0,L)<0.&&!(k>4.5&&k<5.5)) nl*=.0;
  vec3 col=litColor(alb,N,up,nl,sunv,occ,night,street)+emi;
  if(refl>0.){ vec3 R2=reflect(-V,N); col=mix(col,envRef(R2,up,ft.y*3.,night),refl*(.35+1.6*pow(1.-max(dot(V,N),0.),4.))); } if(spec>0.) col+=u_sun*spec*pow(max(dot(reflect(-V,N),L),0.),gloss)*sunv*.5*(1.-night)*(1.-u_cloud);
  material.diffuse=toneMap(col); material.alpha=1.;
}`

// ---------- Externe GLB-Modelle (Bäume, Autos, Bänke, Laternen) ----------
// CustomShader mit mode MODIFY_MATERIAL, lightingModel UNLIT. material.diffuse = Farbe x Textur x Faktor.
// emissiveFactor des Materials trägt Parameter: r = Nachtleuchten, g = Himmelsspiegelung/Klarlack, b = Laub (0/1).
// Uniforms wie oben plus u_wind (float) und u_fade (vec2: sichtbar von x bis y Meter, 0 = Seite aus).
export const VERT_ASSET = `
void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput){
  if(u_wind>0.){ vec3 p=vsOutput.positionMC; float h=max(a_positionMC.z,0.), a=u_wind*(.0022*h*h/(1.+.08*h)); float s=dot(p.xy,vec2(.7,1.3));
    p.xy+=a*vec2(.7+sin(u_time*1.1+h*.12),.4+cos(u_time*.9+h*.1)); p+=u_wind*.012*min(h,3.)*vec3(sin(u_time*3.1+s*2.),cos(u_time*2.7+s*2.3),.5*sin(u_time*3.7+s)); vsOutput.positionMC=p; }
}`
export const FRAG_ASSET = COMMON + `
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material){
  vec3 par=material.emissive, P=fsInput.attributes.positionEC; float dist=length(P);
  if(u_fade.x>0.||u_fade.y>0.){ vec2 s=floor(gl_FragCoord.xy); float dz=fract(52.9829189*fract(dot(s,vec2(.06711056,.00583715)))); // Interleaved Gradient Noise
    if(u_fade.x>0.&&clamp((dist-u_fade.x)/(u_fade.x*.05)+.5,0.,1.)<=dz) discard; // blendet um x herum ein, dieselbe Schwelle wie die Gegenseite
    if(u_fade.y>0.&&clamp((dist-u_fade.y)/(u_fade.y*.05)+.5,0.,1.)>dz) discard; }
  vec3 alb=max(material.diffuse,vec3(0.)), V=normalize(-P), N=normalize(material.normalEC), L=normalize(czm_lightDirectionEC), up=normalize(czm_normal*vec3(0.,0.,1.)); float night=u_night;
  float leaf=step(.5,par.b); if(leaf>.5) N=normalize(fsInput.attributes.normalEC); // Laub: Normale der Krone, nicht von Cesium auf Rückseiten gedreht
  if(leaf>.5) alb=mix(alb,dot(alb,vec3(.4,.5,.1))*vec3(1.75,1.0,.32),(1.-u_leaf)*.45);
  if(leaf>.5) alb=mix(vec3(dot(alb,vec3(.3,.6,.1))),alb,.80)*vec3(.86,.80,.86);
  float ndl=dot(N,L), nl=mix(max(ndl,0.),clamp(ndl*.5+.5,0.,1.)*.88,leaf);
  float hG=max(fsInput.attributes.positionMC.z-u_ground,0.); vec3 col=litColor(alb,N,up,nl,1.,mix(1.,.74+.26*clamp(dot(N,up)*.5+.5,0.,1.),leaf),night,.22*exp(-hG*.12)+.03);
  if(leaf>.5) col+=alb*vec3(.85,.82,.40)*u_sun*(.06+.42*pow(max(dot(-V,L),0.),3.))*(1.-night)*(1.-.7*u_cloud);
  if(par.g>0.){ vec3 R=reflect(-V,N); float F=.10+.90*pow(1.-clamp(dot(V,N),0.,1.),5.); col=mix(col,envRef(R,up,2.,night),clamp(par.g*F*1.6,0.,1.)); col+=u_sun*par.g*(pow(max(dot(R,L),0.),350.)*3.+pow(max(dot(R,L),0.),30.)*.10)*(1.-night)*(1.-u_cloud); }
  col+=material.diffuse*par.r*3.*night;
  material.diffuse=toneMap(col); material.emissive=vec3(0.);
}`
