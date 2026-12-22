// Wolken: volumetrische Haufenwolken in der Nähe (PostProcessStage) und plastische Satellitenwolken vom All aus.
// Rauschen: 3D-Textur aus assets/skNoise.webp (vier 64er-Würfel). Alle Rauschkoordinaten sind erdfest (ECEF) und
// werden auf der CPU in doppelter Genauigkeit auf 0..1 gefaltet, darum zittert auch in Bodennähe nichts.
const TIER = { low: { n: 14, l: 2, s: .35, det: 0, far: 45e3 }, mid: { n: 52, l: 4, s: .5, det: 1, far: 9e4 }, high: { n: 80, l: 6, s: .67, det: 1, far: 13e4 } }
const PB = 7300, PD = 830, PW = 59000, PC = 31000 // Kachelgrößen in Metern: Form, Detail, Wetter, Schleierwolken
const sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x) }, fr = x => x - Math.floor(x)

let noiseP
export function loadNoise(C, scene, base = 'assets/') {
  return noiseP ??= (async () => {
    const r = await fetch(base + 'skNoise.webp'); if (!r.ok) throw new Error('skNoise ' + r.status)
    const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none' }), cv = document.createElement('canvas'); cv.width = cv.height = 1024
    const g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(bmp, 0, 0); const d = g.getImageData(0, 0, 1024, 1024).data, N = 64, o = new Uint8Array(N * N * N * 4)
    for (let z = 0, k = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const X = (z & 7) * N + x, Y = (z >> 3) * N + y
      for (let c = 0; c < 4; c++) o[k++] = d[((Y + (c >> 1) * 512) * 1024 + X + (c & 1) * 512) * 4]
    }
    return new C.Texture3D({ context: scene.context, source: { width: N, height: N, depth: N, arrayBufferView: o }, flipY: false, pixelFormat: C.PixelFormat.RGBA, pixelDatatype: C.PixelDatatype.UNSIGNED_BYTE, sampler: new C.Sampler({ wrapS: C.TextureWrap.REPEAT, wrapT: C.TextureWrap.REPEAT, wrapR: C.TextureWrap.REPEAT, minificationFilter: C.TextureMinificationFilter.LINEAR, magnificationFilter: C.TextureMagnificationFilter.LINEAR }) })
  })().catch(e => { noiseP = null; throw e })
}

const COMMON = `
precision highp sampler3D;
uniform sampler2D colorTexture; uniform sampler2D depthTexture; uniform sampler3D u_noise;
uniform vec3 u_dir, u_rx, u_uy, u_up, u_oB, u_oD, u_oW, u_oC, u_sunL, u_sunC, u_ambT, u_ambB; uniform vec4 u_geo, u_par; // geo: Höhe, Erdradius, Bedeckung, Sichtweite; par: Deckkraft, Schatten, Nacht, Bildzahl
in vec2 v_textureCoordinates;
const float B0=1400., B1=3600.;
float sat(float x){return clamp(x,0.,1.);}
vec3 rayOf(vec2 uv){ return u_dir+(uv.x*2.-1.)*u_rx+(uv.y*2.-1.)*u_uy; }
float sceneT(vec2 uv, float len){ float d=texture(depthTexture,uv).r; if(d>=1.) return 1e9;
#ifdef LOG_DEPTH
  return (exp2(d*czm_log2FarDepthFromNearPlusOne)-1.+czm_currentFrustum.x)*len;
#else
  vec4 e=czm_windowToEyeCoordinates(vec4(uv*czm_viewport.zw+czm_viewport.xy,d,1.)); return -e.z/e.w*len;
#endif
}
float hAt(float t, float mu){ return u_geo.x+t*mu+t*t*(1.-mu*mu)/(2.*(u_geo.y+u_geo.x)); }
// Schnitt mit der Kugelschale in Höhe hs (numerisch stabil), beide Lösungen
vec2 shell(float mu, float hs){ float r=u_geo.y+u_geo.x, b=r*mu, c=(u_geo.x-hs)*(2.*u_geo.y+u_geo.x+hs), D=b*b-c; if(D<0.) return vec2(1e9,-1e9); D=sqrt(D); float q=b>0.?-b-D:-b+D; float a=q, e=c/q; return a<e?vec2(a,e):vec2(e,a); }
vec2 weather(vec3 p, float h){ vec3 q=p-u_up*(h-2000.); float a=texture(u_noise,u_oW+q/${PW}.).b, b=texture(u_noise,(u_oW+q/${PW}.)*4.+.37).b; return vec2(a*.62+b*.38, b); }
// Dichte ohne Feindetail: x Dichte, y relative Höhe in der Wolke
vec2 shape(vec3 p, float h){
  vec2 w=weather(p,h); float cv=u_geo.z, c=sat(cv*1.02+(w.x-.5)*(1.5-1.0*cv)*min(1.,cv*5.)-.02), top=mix(1100.,2200.,sat(w.y*1.3-.15))*mix(1.,.5,smoothstep(.8,1.,cv)), b=B0+120.*(w.y-.5), hf=(h-b)/top;
  if(hf<0.||hf>1.||c<.01) return vec2(0.,hf);
  float n=texture(u_noise,u_oB+p/${PB}.).r; float n2=texture(u_noise,(u_oB+p/${PB}.)*3.+.21).r; n=n*.76+n2*.24;
  float pr=smoothstep(0.,.07,hf)*(1.-smoothstep(.35,1.,hf)*.72*(1.-.5*smoothstep(.7,1.,cv)))*(1.-smoothstep(.86,1.,hf));
  return vec2(sat((n*pr-(1.-c)*.78-.06)/(.10+.30*c)),hf);
}
`
const MARCH = q => `${COMMON}
#define STEPS ${q.n}
#define LSTEPS ${q.l}
float dens(vec3 p, float h, float t){ vec2 s=shape(p,h); float d=s.x; if(d<=0.) return 0.;
  float e=texture(u_noise,u_oD+p/${PD}.).g; ${q.det ? `if(t<14000.) e=mix(e,e*.62+.38*texture(u_noise,(u_oD+p/${PD}.)*4.+.13).g,1.-t/14000.);` : ''}
  e=mix(e,.62,smoothstep(9e3,5e4,t)*.8); e=mix(e,1.-e,sat(1.-s.y*5.)*.7); d=sat((d-(1.-e)*.52*(1.-d*.55))/.62); return d*mix(.55,1.35,sat(s.y*1.6)); }
float hg(float c, float g){ float k=1.+g*g-2.*g*c; return (1.-g*g)/(k*sqrt(k))*.0796; }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
vec3 tone(vec3 c){ c*=.72; return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.); }
vec4 cirrus(vec3 rd, float mu, float tm, float cs){ if(u_geo.z<.02) return vec4(0.); vec2 s=shell(mu,9200.); float t=u_geo.x<9200.?s.y:s.x; if(t<=0.||t>tm||t>3.2e5||abs(u_geo.x-9200.)<1.) return vec4(0.);
  vec3 p=rd*t; vec3 ax=vec3(.31,.22,.925); vec3 q=p-ax*dot(p,ax)*.8; vec3 u=u_oC+q/${PC}.; vec3 wp=texture(u_noise,u*.9+.3).bab-.5; float a=texture(u_noise,u*vec3(1.)+wp*.16).b, f=texture(u_noise,u*4.+wp*.7).a, f2=texture(u_noise,u*13.+wp*1.6).a, w=texture(u_noise,(u_oW+p/${PW}.)*.5).b;
  float d=smoothstep(.50,1.05,a*.75+w*.35+(f-.5)*.28+(f2-.5)*.12)*(.35+.65*smoothstep(.3,.9,u_geo.z*1.4)); float fade=exp(-t/1.2e5)*smoothstep(0.,1500.,t)*min(1.,.35+abs(mu)*2.2);
  vec3 c=u_sunC*(.36+.9*hg(cs,.72))+u_ambT*.75; return vec4(c,1.)*d*fade*.62; }
void main(){
  vec3 rv=rayOf(v_textureCoordinates); float len=length(rv); vec3 rd=rv/len; float mu=dot(rd,u_up), tm=sceneT(v_textureCoordinates,len), H=u_geo.x;
  vec2 gs=shell(mu,-60.); if(gs.y>0.&&gs.x>0.) tm=min(tm,gs.x); // hinter der Erdkugel ist nichts
  float cs=dot(rd,u_sunL); vec2 a=shell(mu,B0), b=shell(mu,B1); float t0,t1;
  if(H<B0){ t0=a.y; t1=b.y; } else if(H<B1){ t0=0.; t1=(a.x>0.&&a.y>a.x)?a.x:b.y; } else { t0=b.x; t1=(a.x>0.&&a.y>a.x)?a.x:b.y; if(b.x<=0.||b.y<b.x) t1=-1.; }
  float far=u_geo.w; t1=min(min(t1,tm),far*1.7);
  vec4 ci=cirrus(rd,mu,tm,cs); vec3 col=vec3(0.); float T=1.;
  if(t1>t0&&t0>=0.&&u_geo.z>.005){
    float j=ign(gl_FragCoord.xy), k=1.35/float(STEPS), t=t0, ph=mix(hg(cs,.78),hg(cs,-.22),.42)+.05, ph2=mix(hg(cs,.42),hg(cs,-.12),.45), ph3=.075; int miss=9; bool fresh=true; float st=max(2300./float(STEPS)*.95,t*k); t+=st*1.8*j;
    for(int i=0;i<STEPS;i++){
      if(t>t1||T<.015) break; float s=max(2300./float(STEPS)*.95,t*k); vec3 p=rd*t; float h=hAt(t,mu);
      if(miss>3){ if(shape(p,h).x>0.){ t=max(t-s*1.8/(1.+1.8*k),t0); miss=0; } else t+=s*1.8; continue; }
      float d=dens(p,h,t); if(d<=.001){ miss++; t+=s; continue; }
      if(miss>0||fresh){ float lo=max(t-s,t0), hi=t; for(int b=0;b<${q.det ? 4 : 2};b++){ float m=(lo+hi)*.5; if(dens(rd*m,hAt(m,mu),m)>.001) hi=m; else lo=m; } t=hi+s*.22*(.7+.6*j); p=rd*t; h=hAt(t,mu); d=max(dens(p,h,t),.02); } // Oberfläche genau treffen, sonst sieht man Stufen
      miss=0; fresh=false;
      float tau=0., ls=55., lt=30.; float slope=dot(u_sunL,u_up); for(int l=0;l<LSTEPS;l++){ float x=lt+ls*.5; vec3 q=p+u_sunL*x; float hq=h+x*slope; tau+=(l<2?dens(q,hq,t):shape(q,hq).x*.8)*ls; lt+=ls; ls*=${q.l < 3 ? '3.4' : '1.95'}; }
      tau*=.042; float hf=sat((h-B0)/1500.), sg=d*.034;
      float pw=1.-.72*exp(-(tau+d*1.1)*1.7); // Pulvereffekt: dunkle Ränder und Furchen gegen die Sonne
      vec3 sun=u_sunC*(exp(-tau)*ph*mix(1.,pw,.55*sat(.75-cs*.5))+.50*exp(-tau*.30)*ph2*mix(1.,pw,.35)+.42*exp(-tau*.09)*ph3)*6.4;
      vec3 amb=mix(u_ambB,u_ambT,smoothstep(0.,.8,hf))*(.62+.38*exp(-d*1.6)); float ex=exp(-sg*s), fd=exp(-pow(t/far,1.6));
      col+=T*(1.-ex)*(sun+amb)*fd; float A=(1.-ex)*fd; T*=1.-A; t+=s;
    }
  }
  float A=1.-T; vec4 o=vec4(col,A); o= H<9200.? o+ci*(1.-o.a) : ci+o*(1.-ci.a);
  o.a=min(o.a,1.); vec3 c=o.a>.002?tone(o.rgb/o.a):vec3(0.); float al=o.a*u_par.x; al=al>.985?1.:al; c+=(ign(gl_FragCoord.yx+7.)-.5)/255.; out_FragColor=vec4(max(c,0.)*al,al);
}`
const COMPOSE = q => `${COMMON}
uniform sampler2D u_clouds; uniform vec2 u_cloudsDimensions;
void main(){
  vec2 uv=v_textureCoordinates; vec4 base=texture(colorTexture,uv); vec3 rv=rayOf(uv); float len=length(rv); vec3 rd=rv/len; float t=sceneT(uv,len), mu=dot(rd,u_up);
  float me=min(texture(depthTexture,uv).r,1.); vec2 R=u_cloudsDimensions, f=uv*R-.5, i=floor(f); f-=i; vec4 s=vec4(0.); float ws=0.;
  for(int y=-1;y<=2;y++) for(int x=-1;x<=2;x++){ vec2 o=vec2(x,y); vec2 q=(i+o+.5)/R; vec2 g=o-f; float w=exp(-dot(g,g)*.5)/(.002+abs(texture(depthTexture,q).r-me)); s+=texture(u_clouds,q)*w; ws+=w; }
  s/=ws; vec3 c=base.rgb;
  if(u_par.y>.01&&t<4.5e4){ float h=hAt(t,mu), sl=dot(u_sunL,u_up); if(h<B0){ vec3 p=rd*t+u_sunL*((1900.-h)/max(sl,.12)); float d=smoothstep(.02,.75,shape(p,1900.).x)*.75+.25*smoothstep(.0,.6,shape(p+u_sunL*260.,2150.).x); c*=mix(vec3(1.),vec3(.52,.56,.63),d*u_par.y*exp(-t/2.4e4)); } }
  out_FragColor=vec4(c*(1.-s.a)+s.rgb,1.);
}`

export function createClouds(C, viewer, { assets = 'assets/' } = {}) {
  const scene = viewer.scene, cam = scene.camera, V = () => new C.Cartesian3(), u = { u_dir: V(), u_rx: V(), u_uy: V(), u_up: V(), u_oB: V(), u_oD: V(), u_oW: V(), u_oC: V(), u_sunL: V(), u_sunC: V(), u_ambT: V(), u_ambB: V(), u_geo: new C.Cartesian4(), u_par: new C.Cartesian4() }
  const wind = [0, 0, 0], cw = [0, 0, 0], st = { cover: 0, night: 0, windDir: 270, windSpeed: 9, quality: 'mid', enabled: false, alt: 0, live: true, sunColor: null, sunColour: null }
  let noise = null, comp = null, built = '', dead = false, cov = null, last = performance.now(), nTry = 0; const carto = new C.Cartographic(), e = V(), n = V()
  const wrap = (out, p, w, k) => { out.x = fr((p.x - w[0]) / k); out.y = fr((p.y - w[1]) / k); out.z = fr((p.z - w[2]) / k) }
  const active = () => !dead && st.enabled && noise && scene.mode === C.SceneMode.SCENE3D && (cam.positionCartographic?.height ?? 1e9) < 42e3 && (cov ?? st.cover) > .005
  function build() {
    if (comp) scene.postProcessStages.remove(comp); built = st.quality; const q = TIER[built] || TIER.mid, uni = { u_noise: () => noise }; for (const k in u) uni[k] = () => u[k]
    const a = new C.PostProcessStage({ name: 'skClouds' + ++nTry, fragmentShader: MARCH(q), textureScale: q.s, uniforms: { ...uni }, pixelFormat: C.PixelFormat.RGBA, clearColor: new C.Color(0, 0, 0, 0), sampleMode: C.PostProcessStageSampleMode.NEAREST })
    const b = new C.PostProcessStage({ name: 'skCloudMix' + nTry, fragmentShader: COMPOSE(q), uniforms: { ...uni, u_clouds: a.name }, sampleMode: C.PostProcessStageSampleMode.NEAREST })
    comp = scene.postProcessStages.add(new C.PostProcessStageComposite({ name: 'skCloudSet' + nTry, stages: [a, b], inputPreviousStageTexture: false }))
  }
  const pre = () => {
    const now = performance.now(), dt = Math.min(.5, (now - last) / 1000); last = now
    const on = active(); if (!on) { if (comp?.enabled) comp.enabled = false; return }
    if (!comp || built !== st.quality) build(); if (!comp.enabled) comp.enabled = true
    cov = cov == null ? st.cover : cov + (st.cover - cov) * (1 - Math.exp(-dt * .8))
    const p = cam.positionWC, H = cam.positionCartographic.height, fz = cam.frustum, ty = Math.tan(fz.fovy / 2), tx = ty * fz.aspectRatio, q = TIER[built] || TIER.mid
    C.Cartesian3.clone(cam.directionWC, u.u_dir); C.Cartesian3.multiplyByScalar(cam.rightWC, tx, u.u_rx); C.Cartesian3.multiplyByScalar(cam.upWC, ty, u.u_uy); C.Ellipsoid.WGS84.geodeticSurfaceNormal(p, u.u_up)
    // Wind treibt die Wolken: Richtung, aus der er weht, in Grad
    C.Cartesian3.normalize(C.Cartesian3.fromElements(-p.y, p.x, 0, e), e); C.Cartesian3.cross(u.u_up, e, n); const wd = (st.windDir + 180) * Math.PI / 180, ws = Math.max(3, st.windSpeed) * dt, we = Math.sin(wd) * ws, wn = Math.cos(wd) * ws
    for (const [i, k] of ['x', 'y', 'z'].entries()) { wind[i] += e[k] * we + n[k] * wn; cw[i] += (e[k] * we + n[k] * wn) * 2.2 }
    wrap(u.u_oB, p, wind, PB); wrap(u.u_oW, p, wind, PW * 2); C.Cartesian3.multiplyByScalar(u.u_oW, 2, u.u_oW)
    wrap(u.u_oD, p, wind.map((v, i) => v * .93 - u.u_up[['x', 'y', 'z'][i]] * now * .0011), PD)
    { const A = [.31, .22, .925], x = [p.x - cw[0], p.y - cw[1], p.z - cw[2]], d = (x[0] * A[0] + x[1] * A[1] + x[2] * A[2]) * .8; u.u_oC.x = fr((x[0] - A[0] * d) / PC / 10) * 10; u.u_oC.y = fr((x[1] - A[1] * d) / PC / 10) * 10; u.u_oC.z = fr((x[2] - A[2] * d) / PC / 10) * 10 }
    const L = scene.context.uniformState.lightDirectionWC; if (L) C.Cartesian3.clone(L, u.u_sunL)
    // Farben aus dem Sonnenstand; die Sonne erreicht Wolken noch, wenn sie am Boden schon untergegangen ist
    const el = Math.asin(Math.max(-1, Math.min(1, C.Cartesian3.dot(u.u_sunL, u.u_up)))) * 180 / Math.PI, k = sm(-5, 9, el), w = sm(17, 0, el), ww = sm(5, -3, el), day = sm(-10, 6, el), sc = st.live ? null : st.sunColor, m = sc ? Math.max(sc.x, .2) / 1.45 : 1
    C.Cartesian3.fromElements(1.62 * k * m, (1.55 - .62 * w - .30 * ww) * k * m, (1.46 - 1.02 * w - .12 * ww) * k * m, u.u_sunC)
    const du = w * day; C.Cartesian3.fromElements(.055 + .455 * day - .10 * du, .070 + .564 * day - .30 * du, .110 + .758 * day - .38 * du, u.u_ambT)
    const city = st.night * sm(9e3, 1500, H); C.Cartesian3.fromElements(.040 + .368 * day - .03 * du + .10 * city, .050 + .41 * day - .20 * du + .072 * city, .080 + .468 * day - .26 * du + .042 * city, u.u_ambB)
    const HB = H - (st.base || 0), R = C.Cartesian3.magnitude(p) - HB; C.Cartesian4.fromElements(HB, R, /* Wolkenhöhe zählt ab Gelände */ cov, q.far * (1 + sm(3e3, 2e4, H) * 1.2), u.u_geo)
    C.Cartesian4.fromElements(1 - sm(27e3, 41e3, H), sm(3, 16, el) * (1 - .8 * sm(.75, 1, cov)), st.night, 0, u.u_par)
  }
  const off = scene.preRender.addEventListener(pre)
  return {
    update(o) { Object.assign(st, o); st.cover = Math.min(1, Math.max(0, +st.cover || 0)); if (!TIER[st.quality]) st.quality = 'mid'; if (st.enabled && !noise && scene.context.webgl2 && !this.busy) { this.busy = true; loadNoise(C, scene, assets).then(t => { noise = t }).catch(e => { console.warn('Wolken', e); setTimeout(() => { this.busy = false }, 2e4) }) } },
    get active() { return !!comp?.enabled }, uniforms: u, state: st,
    destroy() { dead = true; off(); if (comp) scene.postProcessStages.remove(comp); comp = null },
  }
}

// ================= Satellitenwolken als plastische Schale =================
const SHELL_VS = `in vec3 position; out vec3 v_p; void main(){ v_p=position; gl_Position=czm_modelViewProjection*vec4(position,1.); }`
const SHELL_FS = `
precision highp sampler3D;
uniform sampler2D u_map; uniform sampler3D u_n3; uniform vec3 u_eye, u_inv, u_sun; uniform vec4 u_q; // Deckkraft, |o|²-1, Pixelwinkel, Meter je Bildpunkt der Karte
in vec3 v_p;
const float PI=3.14159265;
float sat(float x){return clamp(x,0.,1.);}
float g_m;
vec2 uvOf(vec3 n){ return vec2(atan(n.y,n.x)/(2.*PI)+.5, asin(clamp(n.z,-1.,1.))/PI+.5); }
// Das Infrarotbild ist über kaltem Boden fast überall hell: am Umgebungsmittel ausrichten, damit Wolkenstruktur statt Schleier bleibt
float raw(vec3 n, float lod){ float a=textureLod(u_map,uvOf(n),lod).a, c=smoothstep(.45,.95,g_m); return sat(mix(a*smoothstep(.10,.75,a), (a-g_m)*2.5+.60-.08*c, smoothstep(.30,.80,g_m))); }
float g_f;
float oc(vec3 q, float per, int c){ vec4 v=texture(u_n3,q/per); return mix(.5, c==0?v.r:c==1?v.g:v.b, smoothstep(per*34.,per*9.,g_f)); } // Oktave ausblenden, bevor sie flimmert
float cl(vec3 n, float lod, float fine){ float a=raw(n,lod); if(fine>.01&&a>.004){ vec3 q=n*6378.; float d=oc(q,310.,2)*.40+oc(q+31.,97.,0)*.30+oc(q+17.,29.,1)*.19+oc(q,9.5,1)*.11; a=mix(a,max((a-(1.-d)*.70*(1.-a*.55))*1.55,0.),fine); } return a; }
void main(){
  vec3 rd=normalize(v_p-u_eye); vec3 o=u_eye*u_inv, d=rd*u_inv; float A=dot(d,d), B=dot(o,d);
  float hT=9000./6371000.; float c1=u_q.y-2.*hT, D=B*B-A*c1; if(D<0.) discard; float t=c1/(-B+sqrt(D)); if(t<0.) discard; // Oberkante der Wolken
  vec3 n0=normalize(o+d*t); float mu=max(dot(-rd,normalize(n0*u_inv)),.0); float foot=t*u_q.z/max(mu,.16), lod=max(0.,log2(foot/u_q.w)), fine=smoothstep(9000.,1500.,foot);
  g_f=foot; g_m=textureLod(u_map,uvOf(n0),log2(720000./u_q.w)).a;
  // Relief: dem Strahl von oben nach unten folgen, bis er in die Wolke eintritt
  float a=0., h=1.; vec3 n=n0; float ds=hT*6371000./max(mu,.22)/5.; float pv=-1.; for(int i=0;i<5;i++){ n=normalize(o+d*(t+ds*float(i))); h=1.-float(i)/5.; a=cl(n,lod,fine); float g=a-h*.9; if(g>0.){ if(i>0){ n=normalize(o+d*(t+ds*(float(i)-g/(g-pv)))); a=cl(n,lod,fine); } break; } pv=g; }
  vec3 L=normalize(u_sun); vec3 N=normalize(n*u_inv); float nl=dot(N,L); vec3 T=L-N*nl; float tl=length(T); T/=max(tl,1e-3);
  float e=max(foot*1.4,5200.)/6371000.; float a1=cl(normalize(n+T*e),lod,fine), a2=cl(normalize(n+T*e*3.),lod+.5,fine*.5), a0=cl(normalize(n-T*e),lod,fine);
  float slope=(a0-a1)*1.1, block=sat(a1-a)*.6+sat(a2-a)*.5; float graz=smoothstep(.0,.35,nl);
  float day=smoothstep(-.10,.16,nl), lum=(.66+.28*sqrt(max(nl,0.)))*(1.+mix(.75,.38,graz)*slope)*(1.-mix(.62,.34,graz)*block); lum*=.80+.24*min(a,1.25); lum*=mix(1.,.80+.24*smoothstep(.9,1.5,a),fine*smoothstep(.6,1.,a));
  vec3 warm=mix(vec3(1.,.50,.26),vec3(1.),smoothstep(-.02,.26,nl)); vec3 col=warm*lum*day+vec3(.018,.026,.05);
  float rim=pow(1.-mu,3.); col=mix(col,vec3(.42,.60,.95)*day,rim*.55);
  float ca=sat(a*1.08)*mix(.16,.96,day)*smoothstep(.0,.10,mu);
  // Schatten auf dem Boden, Richtung Sonne versetzt
  float sh=0.; float c0=u_q.y, D0=B*B-A*c0; if(D0>0.&&nl>.03){ vec3 g=normalize(o+d*(c0/(-B+sqrt(D0)))); vec3 gN=normalize(g*u_inv); vec3 off=(L-gN*dot(gN,L))*(7500./6371000.)/max(nl,.16); sh=sat(cl(normalize(g+off),lod+.6,fine*.6))*.46*smoothstep(.03,.25,nl)*smoothstep(.05,.3,mu); }
  float al=ca+(1.-ca)*sh; if(al<.002) discard; out_FragColor=vec4(col*ca/al,al*u_q.x);
}`
export function createCloudShell(C, viewer, imageUrl = 'https://clouds.matteason.co.uk/images/4096x2048/clouds-alpha.png', { assets = 'assets/', maxWidth } = {}) {
  const scene = viewer.scene, st = { alpha: 1, visible: true }; let map = null, texel = 9783, noise = null, cmd = null, dead = false, want = false; const q = new C.Cartesian4(), eye = new C.Cartesian3(), inv = C.Ellipsoid.WGS84.oneOverRadii, one = { noise: null }
  const R = C.Ellipsoid.WGS84.radii, K = 1.0034
  // erst das kleine Bild zeigen, dann das scharfe nachladen (die Quelle ist manchmal langsam)
  async function load() { const small = imageUrl.replace(/\/\d+x\d+\//, '/1024x512/'); if (!map && small !== imageUrl) await loadOne(small).catch(() => { }); await loadOne(imageUrl) }
  async function loadOne(url) {
    const r = await fetch(url); if (!r.ok) throw new Error('Wolkenkarte ' + r.status); const blob = await r.blob(), W = Math.min(maxWidth || 4096, C.ContextLimits.maximumTextureSize)
    const bmp = await createImageBitmap(blob, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...(W < 4096 && url === imageUrl ? { resizeWidth: W, resizeHeight: W / 2, resizeQuality: 'medium' } : {}) }); if (dead) return
    const tx = new C.Texture({ context: scene.context, source: bmp, flipY: false, preMultiplyAlpha: false, pixelFormat: C.PixelFormat.RGBA, sampler: new C.Sampler({ wrapS: C.TextureWrap.REPEAT, wrapT: C.TextureWrap.CLAMP_TO_EDGE, minificationFilter: C.TextureMinificationFilter.LINEAR_MIPMAP_LINEAR, magnificationFilter: C.TextureMagnificationFilter.LINEAR }) })
    tx.generateMipmap(); map?.destroy(); map = tx; texel = 40075e3 / bmp.width; bmp.close()
  }
  function make(ctx) {
    const geo = C.EllipsoidGeometry.createGeometry(new C.EllipsoidGeometry({ radii: new C.Cartesian3(R.x * K, R.y * K, R.z * K), stackPartitions: 90, slicePartitions: 180, vertexFormat: C.VertexFormat.POSITION_ONLY })), loc = { position: 0 }
    const va = C.VertexArray.fromGeometry({ context: ctx, geometry: geo, attributeLocations: loc, bufferUsage: C.BufferUsage.STATIC_DRAW })
    const sp = C.ShaderProgram.fromCache({ context: ctx, vertexShaderSource: SHELL_VS, fragmentShaderSource: SHELL_FS, attributeLocations: loc })
    cmd = new C.DrawCommand({ owner: prim, vertexArray: va, shaderProgram: sp, primitiveType: C.PrimitiveType.TRIANGLES, pass: C.Pass.TRANSLUCENT, boundingVolume: new C.BoundingSphere(C.Cartesian3.ZERO, R.x * K), modelMatrix: C.Matrix4.IDENTITY,
      renderState: C.RenderState.fromCache({ cull: { enabled: true, face: C.CullFace.BACK }, depthTest: { enabled: true }, depthMask: false, blending: C.BlendingState.ALPHA_BLEND }),
      uniformMap: { u_map: () => map, u_n3: () => noise, u_eye: () => eye, u_inv: () => inv, u_sun: () => scene.context.uniformState.lightDirectionWC, u_q: () => q } })
  }
  const prim = {
    show: true,
    update(fs) {
      if (!st.visible || st.alpha <= .005 || fs.mode !== C.SceneMode.SCENE3D || !fs.passes.render) return
      if (!want) { want = true; load().catch(e => { console.warn('Wolkenkarte', e); setTimeout(() => { want = false }, 6e4) }); loadNoise(C, scene, assets).then(t => { noise = t }).catch(() => { }) }
      if (!map || !noise || !fs.context.webgl2) return; const h = fs.camera.positionCartographic.height; if (h < 24e3) return
      if (!cmd) make(fs.context); C.Cartesian3.clone(fs.camera.positionWC, eye); const x = eye.x * inv.x, y = eye.y * inv.y, z = eye.z * inv.z, f = fs.camera.frustum
      C.Cartesian4.fromElements(st.alpha * sm(24e3, 5e4, h), x * x + y * y + z * z - 1, 2 * Math.tan((f.fovy || 1) / 2) / scene.drawingBufferHeight, texel, q); fs.commandList.push(cmd)
    },
    isDestroyed: () => dead,
    destroy() { dead = true; cmd && (cmd.vertexArray.destroy(), cmd.shaderProgram.destroy()); cmd = null; map?.destroy(); map = null },
  }
  scene.primitives.add(prim)
  return { update(o) { Object.assign(st, o) }, get ready() { return !!map }, reload: () => load(), destroy() { if (!dead) scene.primitives.remove(prim) } }
}
