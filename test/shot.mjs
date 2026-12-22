import {createRequire} from 'module'; const {chromium}=createRequire('/')('playwright')
const [,,name,js='',wait='20',w='1280',h='720',mob='']=process.argv
const px=process.env.HTTPS_PROXY; const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'],...(px?{proxy:{server:px,bypass:'localhost'}}:{})})
const c=await b.newContext({viewport:{width:+w,height:+h},...(mob?{hasTouch:true,isMobile:true}:{})}); const p=await c.newPage(); const errs={}
const log=t=>{t=t.slice(0,300);errs[t]=(errs[t]||0)+1}
p.on('console',m=>{if(['error','warning'].includes(m.type())&&!/GPU stall|GL Driver/.test(m.text()))log(m.text())});p.on('pageerror',e=>log('PAGE '+e.stack))
await p.addInitScript(q=>localStorage.setItem('q',q),process.env.Q||'low')
await p.goto(`http://localhost:${process.env.PORT||8123}/`);await p.waitForFunction(()=>window.__app,null,{timeout:40000})
await p.evaluate("document.body.dataset.t=1");if(js)try{await p.evaluate(js)}catch(e){log('EVAL '+e)}
const end=Date.now()+wait*1000;await p.waitForTimeout(Math.max(0,end-Date.now()))
if(process.env.POST)try{console.log(name,'POST',JSON.stringify(await p.evaluate(process.env.POST)));await p.waitForTimeout(+(process.env.W2||6)*1000)}catch(e){log('POST '+e)}
console.log(name,await p.evaluate(()=>{const a=__app;return JSON.stringify({alt:a.S.alt|0,tgt:a.S.tgt,night:a.S.night.toFixed(2),tiles:[...a.tiles.values()].map(t=>t.state+':'+t.houses+'h'+t.trees+'t'+(t.models||[]).length),actors:a.actors.length,planes:a.planes.size,jobs:a.jobs.size,cams:a.cams?.length,wx:a.S.wx?.t,name:document.querySelector('#pName').textContent})}))
await p.screenshot({path:`test/${name}.png`,timeout:90000}).catch(e=>console.log(String(e).slice(0,200)));for(const k in errs)console.log('  !',errs[k],k);await b.close()
