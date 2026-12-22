// Arbeiter allein testen: node test/wk.mjs name lon lat [z]
import {createRequire} from 'module'; const {chromium}=createRequire('/')('playwright'); import fs from 'fs'
const [,,name,lon,lat,z='18',n='3']=process.argv,px=process.env.HTTPS_PROXY
const b=await chromium.launch({args:['--disable-gpu'],proxy:{server:px,bypass:'localhost'}}),p=await b.newPage();p.on('console',m=>console.log(m.type(),m.text().slice(0,300)))
await p.goto(`http://localhost:${process.env.PORT||8123}/cesium/Assets/approximateTerrainHeights.json`)
const r=await p.evaluate(async([lon,lat,z,n])=>{const w=new Worker('/worker.js');let id=0;const J={};w.onerror=e=>console.log('ERR',e.message);w.onmessage=e=>J[e.data.id](e.data);const ask=m=>new Promise(r=>{J[++id]=r;w.postMessage({...m,id})});const X=k=>(lon+180)/360*2**k,Y=k=>(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*2**k,o={};let t=performance.now();const tx=Math.floor(X(14)),ty=Math.floor(Y(14))
const T=await ask({type:'tile',x:tx,y:ty,low:0});o.tile=[performance.now()-t|0,T.err||{h:T.r.houses,tr:T.r.trees,glb:T.r.glbs.map(g=>g[0].length),put:Object.fromEntries(Object.entries(T.r.put).map(([k,v])=>[k,v.length/5]))}]
t=performance.now();const g=await ask({type:'grass',lon,lat,r:20,step:.9});o.grass=[performance.now()-t|0,g.err||Object.values(g.r.put).map(a=>a.length/5)]
t=performance.now();const d=await ask({type:'detail',lon,lat,r:150,tris:3e5});o.detail=[performance.now()-t|0,d.err||d.r.glbs.map(g=>g[0].length)]
const c=document.createElement('canvas');c.width=c.height=n*512;const q=c.getContext('2d');t=performance.now();const x0=Math.floor(X(z)-n/2+.5),y0=Math.floor(Y(z)-n/2+.5);for(let i=0;i<n*n;i++){const x=x0+i%n,y=y0+(i/n|0),k=2**(z-14);const a=await ask({type:'ground',x,y,z,tx:Math.floor(x/k),ty:Math.floor(y/k)});if(a.err){o.gerr=a.err;break}q.save();q.translate((i%n)*512,(i/n|0)*512+512);q.scale(1,-1);q.drawImage(a.r.img,0,0);q.restore()}o.ground=(performance.now()-t)/n/n|0;return[o,c.toDataURL('image/jpeg',.85)]},[+lon,+lat,+z,+n])
console.log(name,JSON.stringify(r[0]));fs.writeFileSync(`test/${name}.jpg`,Buffer.from(r[1].split(',')[1],'base64'));await b.close()
