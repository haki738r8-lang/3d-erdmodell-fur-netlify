import {fromUrl} from 'geotiff'
const n=+process.argv[4]||0
const u=process.argv[2];const t0=Date.now();const t=await fromUrl(u);const c=await t.getImageCount();for(let i=0;i<Math.min(c,8);i++){const g=await t.getImage(i);console.log(i,g.getWidth(),g.getHeight(),g.getTileWidth(),g.getBitsPerSample(),g.fileDirectory.Compression??(g.fileDirectory.getValue?.('Compression')))}
const g=await t.getImage(0);console.log(g.getBoundingBox(),g.getGeoKeys(),Date.now()-t0,'ms')
const [lon,lat]=process.argv[3].split(',').map(Number);const X=lon*111319.4908,Y=Math.log(Math.tan((90+lat)*Math.PI/360))*6378137;const b=g.getBoundingBox(),res=(b[2]-b[0])/g.getWidth();const px=Math.round((X-b[0])/res),py=Math.round((b[3]-Y)/res);const w=await g.readRasters({window:[px-40,py-20,px+40,py+20],samples:[0]});for(let j=0;j<40;j+=2)console.log([...w[0].slice(j*80,j*80+80)].map(v=>v<=1?' ':v<10?String(v|0):v<36?String.fromCharCode(87+v):'#').join(''));console.log(res,Date.now()-t0)
