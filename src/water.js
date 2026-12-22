// Wasser für flache Flächen (Flüsse, Seen, Küste) als Cesium CustomShader (UNLIT). Lokales ENU, Z nach oben, Meter.
// texCoord_0 = Wellenkoordinate in Metern, alle 256 m periodisch (nahtlos über Kachelgrenzen); ist sie 0, gilt positionMC.xy.
export const VERT_WATER = `void vertexMain(VertexInput vsInput, inout czm_modelVertexOutput vsOutput){}`
export const FRAG_WATER = `
float wh(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*1.7+p.y*.37); }
vec3 wsky(vec3 r, vec3 L, float cl, float ni){ float z=clamp(r.z,0.,1.), day=smoothstep(-.12,.14,L.z), lo=smoothstep(.34,.0,L.z)*day, to=max(dot(normalize(r.xy+1e-4),normalize(L.xy+1e-4)),0.);
  vec3 h=mix(vec3(.60,.74,.92),mix(vec3(.62,.46,.42),vec3(1.25,.66,.30),to*to),lo), t=mix(vec3(.13,.30,.66),vec3(.16,.22,.40),lo); vec3 c=mix(h,t,pow(z,.48)); c=mix(c,vec3(.50,.54,.59)*(1.-.35*lo),cl*.85)*day; return mix(c+vec3(.012,.018,.035),vec3(.026,.032,.052)+vec3(.050,.036,.024)*(1.-z)*(1.-z),ni); }
void fragmentMain(FragmentInput fsInput, inout czm_modelMaterial material){
  vec3 pe=fsInput.attributes.positionEC; mat3 M=czm_normal; vec3 V=normalize(-pe)*M, L=normalize(normalize(czm_lightDirectionEC)*M); float dist=length(pe);
  vec2 a=fsInput.attributes.texCoord_0, m=fsInput.attributes.positionMC.xy, p=(abs(a.x)+abs(a.y)>0.)?a:m; vec2 q=p/256.; float T=u_time;
  // drei Wellengrößen, je gegenläufig; ganzzahlige Drehmatrizen halten das Muster über Kacheln nahtlos
  vec3 w1=texture(u_waves,mat2(3.,1.,-1.,3.)*q+vec2(.011,.006)*T).rgb, w2=texture(u_waves,mat2(9.,-6.,6.,9.)*q+vec2(-.021,.028)*T).rgb, w3=texture(u_waves,mat2(-13.,8.,-8.,-13.)*q+vec2(.034,.019)*T).rgb, w4=texture(u_waves,mat2(37.,21.,-21.,37.)*q+vec2(.055,-.071)*T).rgb, w5=texture(u_waves,mat2(1.,0.,0.,1.)*q+vec2(.0021,-.0013)*T).rgb;
  float gust=.55+.75*smoothstep(.25,.75,w5.b+.35*(w1.b-.5)); // Windfelder: glatte und raue Stellen
  vec3 w6=texture(u_waves,mat2(-91.,57.,-57.,-91.)*q+vec2(-.13,.10)*T).rgb; vec2 s1=w1.rg-.5, s2=w2.rg-.5, s3=w3.rg-.5, s4=w4.rg-.5; vec2 sl=(s1*.16+s2*.17+s3*.15+s4*.19+(w6.rg-.5)*.17)*gust;
  float px=max(length(dFdx(p)),length(dFdy(p))), far=smoothstep(.05,6.,px); float vz=max(V.z,.02); sl*=mix(1.,.55,smoothstep(.12,.0,V.z));
  vec3 N=normalize(vec3(-sl,1.)); float nv=max(dot(N,V),.0); if(dot(N,V)<.03){ N=normalize(N+V*(.03-dot(N,V))); nv=.03; }
  vec3 R=reflect(-V,N); R.z=abs(R.z)+.015; R=normalize(R); float F=.02+.98*pow(1.-nv,5.)*mix(1.,.62,far);
  float day=1.-u_night, cr=smoothstep(.45,.8,texture(u_waves,(m/2600.+R.xy/max(R.z,.12)*.05)).b)*(1.-u_cloud)*.35; // angedeutete Wolken im Spiegelbild
  vec3 sky=wsky(R,L,u_cloud,u_night); sky=mix(sky,vec3(.86,.87,.88)*max(u_sun.g,.05)*.75,cr*day);
  // Wasserkörper: Tiefe und Trübung schwanken, von oben gesehen dunkler, Wellenkämme lassen Licht durch
  float turb=smoothstep(.2,.8,w5.b*.6+w1.b*.4); vec3 deep=mix(vec3(.012,.030,.036),vec3(.030,.046,.034),turb); vec3 lit=u_sun*(.35+.65*max(L.z,0.))+vec3(.22,.27,.34)*day+vec3(.02,.025,.04); float crest=clamp((w1.b*.4+w2.b*.6-.5)*2.2,-.6,1.);
  vec3 col=deep*lit*(1.35+.5*crest)*(1.-F)+sky*F; col+=vec3(.04,.085,.065)*max(crest,0.)*pow(max(dot(-V.xy,L.xy),0.),2.)*day*.6*(1.-u_cloud);
  // Sonnenglitzern: raue Verteilung in der Ferne, einzelne Funken in der Nähe
  vec3 Hh=normalize(L+V); float al=mix(.075,.17,far)*(.7+.5*gust); float nh=max(dot(N,Hh),0.), t2=(1.-nh*nh)/max(nh*nh*al*al,1e-5); float D=exp(-t2)/(3.14*al*al*pow(max(nh,.05),4.)); float Fh=.02+.98*pow(1.-max(dot(V,Hh),0.),5.);
  float up=smoothstep(-.02,.06,L.z); vec3 sc=u_sun/max(max(u_sun.r,u_sun.g),.25); col+=sc*min(D*Fh*.26/max(vz,.10),7.)*up*(1.-.93*u_cloud)*day; float sp=smoothstep(.80,.97,w4.b*.5+w3.b*.5+(s4.x-s3.y)*.4)*(1.-far); col+=sc*sp*pow(nh,60.)*3.*up*(1.-u_cloud)*day;
  // Schaumstreifen, sparsam
  float st=texture(u_waves,vec2(dot(q,vec2(5.,2.)),dot(q,vec2(-8.,20.)))+vec2(.004,.009)*T).b, fo=smoothstep(.70,.92,st*.55+w2.b*.45)*smoothstep(.95,1.3,gust)*(.35+.65*w4.b)*(1.-.6*far); col=mix(col,vec3(.60,.64,.65)*(lit*.62),fo*.34);
  // Lichter der Stadt: senkrechte Streifen, die sich mit den Wellen kräuseln
  if(u_night>.02&&R.z<.6){ float az=atan(R.y,R.x)/6.2831853; for(int i=0;i<3;i++){ float g=float(i), K=46.+g*38., x=az*K+g*.37, id=mod(floor(x),K), f=fract(x)-.5; float r1=wh(vec2(id,g*17.+3.)), r2=wh(vec2(id+9.,g*31.+7.)), r3=wh(vec2(id*1.7+3.,g+11.));
      float el=.015+.13*r2*r2, wd=.045+.05*r3, dx=f-(r3-.5)*.55; float e=exp(-dx*dx/(wd*wd))*exp(-pow((R.z-el)/(.035+.05*r2),2.))*step(.38,r1); vec3 lc=r3<.72?vec3(1.,.60,.24):r3<.94?vec3(.95,.90,.78):r3<.98?vec3(1.,.16,.08):vec3(.30,.60,1.); col+=lc*e*u_night*(.5+1.6*r1*r2)*(.08+F*1.5)*mix(1.,.45,far); }
    col+=vec3(1.,.66,.38)*.03*u_night*smoothstep(.35,.0,R.z)*(.3+F); }
  col*=.72; col=clamp((col*(2.51*col+.03))/(col*(2.43*col+.59)+.14),0.,1.); material.diffuse=col; material.alpha=1.;
}`
// Fertiger Shader; die Werte danach mit setUniform nachführen (u_time, u_night, u_cloud, u_sun)
export const waterShader = (C, assets = 'assets/') => new C.CustomShader({
  lightingModel: C.LightingModel.UNLIT, vertexShaderText: VERT_WATER, fragmentShaderText: FRAG_WATER,
  uniforms: { u_time: { type: C.UniformType.FLOAT, value: 0 }, u_night: { type: C.UniformType.FLOAT, value: 0 }, u_cloud: { type: C.UniformType.FLOAT, value: 0 }, u_sun: { type: C.UniformType.VEC3, value: new C.Cartesian3(1.45, 1.35, 1.2) }, u_waves: { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ url: assets + 'skWaves.webp', repeat: true, minificationFilter: C.TextureMinificationFilter.LINEAR_MIPMAP_LINEAR, magnificationFilter: C.TextureMagnificationFilter.LINEAR, maximumAnisotropy: 8 }) } },
})
