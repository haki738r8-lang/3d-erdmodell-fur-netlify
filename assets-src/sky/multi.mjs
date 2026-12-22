// node multi.mjs name  -> views.json lesen: [{n,lon,lat,range,pitch,hd,h,mode,shift,set}]
import {createRequire} from 'module'; import fs from 'fs'; const {chromium}=createRequire('/')('playwright')
const views=JSON.parse(process.argv[2]); const px=process.env.HTTPS_PROXY, W=+(process.env.VW||800),H=+(process.env.VH||450)
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'],...(px?{proxy:{server:px,bypass:'localhost'}}:{})})
const p=await (await b.newContext({viewport:{width:W,height:H}})).newPage(); const errs={}
p.on('console',m=>{if(['error','warning'].includes(m.type())&&!/GPU stall|GL Driver/.test(m.text())){const t=m.text().slice(0,700);errs[t]=(errs[t]||0)+1}});p.on('pageerror',e=>errs['PAGE '+e.stack.slice(0,400)]=1)
await p.route('**/clouds-alpha.png',r=>r.fulfill({path:'assets-src/sky/'+(r.request().url().includes('1024x512')?'map_1024x512.png':'map.png'),headers:{'access-control-allow-origin':'*','content-type':'image/png'}})); await p.addInitScript(()=>localStorage.setItem('q','low')); await p.goto('http://localhost:8132/');await p.waitForFunction(()=>window.__sky,null,{timeout:40000})
await p.evaluate(()=>{const s=document.createElement('style');s.textContent='body>*:not(#globe){display:none!important}';document.head.append(s);__app.S.on.houses=0;__app.S.on.flights=0})
for(const v of views){ try{
 await p.evaluate(async v=>{const a=__app,T=__sky;a.S.mode=v.mode||'normal';a.S.on.houses=v.houses||0;a.S.shift=v.utc!=null?((v.utc-(Date.now()/36e5)%24-12)%24+24)%24-12:v.shift||0;T.cover=v.cover??.45;T.q=v.q||'mid';T.on=v.on??1;
  a.jump(v.lon,v.lat,500,-30,0,500);const c=a.viewer.camera,C=T.C,D=Math.PI/180; c.setView({destination:C.Cartesian3.fromDegrees(v.lon,v.lat,v.h),orientation:{heading:(v.hd||0)*D,pitch:v.pitch*D,roll:0}});a.measure();a.light();
  if(v.set) await eval(v.set); const t=Date.now();await new Promise(r=>setTimeout(r,(v.wait||4)*1000));while(!a.viewer.scene.globe.tilesLoaded&&Date.now()-t<(v.max||14)*1000)await new Promise(r=>setTimeout(r,300)); await new Promise(r=>{let n=2;const o=a.viewer.scene.postRender.addEventListener(()=>{if(!n--){o();r()}})})},v)
 if(v.post)console.log(v.n,JSON.stringify(await p.evaluate(v.post)))
 await p.screenshot({path:`assets-src/sky/out/${v.n}.png`,timeout:60000}) }catch(e){console.log(v.n,String(e).slice(0,300))} }
for(const k in errs)console.log('!',errs[k],k);await b.close()
