import {NodeIO,PropertyType} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTTextureWebP} from '@gltf-transform/extensions';import {prune,dedup,resample,weld} from '@gltf-transform/functions';import sharp from 'sharp';import fs from 'fs';
const CAL=JSON.parse(fs.readFileSync('ped/cal.json'));const OUT='/home/user/erde/public/assets/',io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
for(const id of process.argv.slice(2)){
 const j=JSON.parse(fs.readFileSync(`ped/${id}.json`)),d=await io.read(`ped/${id}_raw.glb`),r=d.getRoot(),buf=r.listBuffers()[0];const cyc=Math.max(j.dur*j.speed/1.35,.86),k=cyc/j.dur;j.walkSpeed=+(j.speed/k).toFixed(3);
 for(const a of r.listAnimations()){const w=a.getName().startsWith('walk');a.setName(w?'walk':'idle');const seen=new Set();
  for(const c of a.listChannels()){const s=c.getSampler(),n=c.getTargetNode()?.getName(),p=c.getTargetPath();const o=s.getOutput().getArray(),e=s.getOutput().getElementSize();let v=0;for(let i=e;i<o.length;i++)v=Math.max(v,Math.abs(o[i]-o[i%e]));
   if(p==='scale'||(p==='translation'&&v<2e-3&&n!=='pelvis')){ if(p==='translation'){c.getTargetNode().setTranslation([o[0],o[1],o[2]])} c.dispose();continue}
   const t=s.getInput();if(!seen.has(t)){seen.add(t);const x=t.getArray().slice(),x0=x[0];for(let i=0;i<x.length;i++)x[i]=(x[i]-x0)*(w?k:30/24);t.setArray(x)}}}
 // posture: the donor clips lean ~25 deg forward and idle crouches; straighten the spine, keep the gaze level, relax the idle legs
 const mul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
 const rx=g=>[Math.sin(g*Math.PI/360),0,0,Math.cos(g*Math.PI/360)],nl=(a,b,t)=>{const s=a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3]<0?-1:1,q=a.map((x,i)=>x*(1-t)+s*b[i]*t),n=Math.hypot(...q);return q.map(x=>x/n)};
 const skn=r.listSkins()[0],ibm=skn.getInverseBindMatrices(),RW={},RP={};skn.listJoints().forEach((n,i)=>{const m=ibm.getElement(i,[]);
  const R=[[m[0],m[1],m[2]],[m[4],m[5],m[6]],[m[8],m[9],m[10]]].map(v=>{const l=Math.hypot(...v);return v.map(x=>x/l)}); // rows of the world rotation
  const M=(a,b)=>R[a][b],t=M(0,0)+M(1,1)+M(2,2);let q;if(t>0){const S=Math.sqrt(t+1)*2;q=[(M(2,1)-M(1,2))/S,(M(0,2)-M(2,0))/S,(M(1,0)-M(0,1))/S,S/4]}else if(M(0,0)>M(1,1)&&M(0,0)>M(2,2)){const S=Math.sqrt(1+M(0,0)-M(1,1)-M(2,2))*2;q=[S/4,(M(0,1)+M(1,0))/S,(M(0,2)+M(2,0))/S,(M(2,1)-M(1,2))/S]}else if(M(1,1)>M(2,2)){const S=Math.sqrt(1+M(1,1)-M(0,0)-M(2,2))*2;q=[(M(0,1)+M(1,0))/S,S/4,(M(1,2)+M(2,1))/S,(M(0,2)-M(2,0))/S]}else{const S=Math.sqrt(1+M(2,2)-M(0,0)-M(1,1))*2;q=[(M(0,2)+M(2,0))/S,(M(1,2)+M(2,1))/S,S/4,(M(1,0)-M(0,1))/S]}
  RW[n.getName()]=q});
 for(const n of skn.listJoints()){const p=n.getParentNode()?.getName();const q=RW[n.getName()],w=RW[p];RP[n.getName()]=w?mul([-w[0],-w[1],-w[2],w[3]],q):null}
 const cj=q=>[-q[0],-q[1],-q[2],q[3]],sam=(s,t)=>{const T=s.getInput().getArray(),V=s.getOutput().getArray();let k=0;while(k<T.length-2&&T[k+1]<t)k++;const g=i=>[...V.slice(i*4,i*4+4)];if(T.length<2)return g(0);const f=Math.min(1,Math.max(0,(t-T[k])/(T[k+1]-T[k])));return nl(g(k),g(k+1),f)};
 const set=(s,f)=>{const T=s.getInput().getArray(),v=s.getOutput().getArray().slice();for(let i=0;i<T.length;i++){const q=f([...v.slice(i*4,i*4+4)],T[i]);for(let c=0;c<4;c++)v[i*4+c]=q[c]}return ()=>s.setOutput(d.createAccessor().setType('VEC4').setArray(v).setBuffer(buf))};
 for(const a of r.listAnimations()){const w=a.getName()==='walk',ch=n=>a.listChannels().find(c=>c.getTargetPath()==='rotation'&&c.getTargetNode().getName()===n)?.getSampler();
  const ps=ch('pelvis'),RO=mul(RW.pelvis,cj(RP.pelvis));const T=ps.getInput().getArray();let m=0;const tilt=q=>{const e=mul(mul(RO,q),cj(RW.pelvis));return 2*Math.atan2(e[0],e[3])*180/Math.PI};
  for(const t of T){let x=tilt(sam(ps,t));if(x>180)x-=360;if(x<-180)x+=360;m+=x/T.length}
  const D=rx(-m),Dl=mul(mul(cj(RO),D),RO),done=[];j['tilt_'+a.getName()]=+m.toFixed(1);
  for(const l of['thigh_l','thigh_r'])done.push(set(ch(l),(q,t)=>{const p=sam(ps,t);return mul(mul(cj(mul(Dl,p)),p),q)}));
  done.push(set(ps,q=>mul(Dl,q)));done.forEach(f=>f());
  const tw=(n,f)=>{const s=ch(n);if(s)set(s,f)()};const L=(w?CAL.walk:CAL.idle)[id]||0;tw('spine_01',q=>mul(q,rx(-L*.55)));tw('spine_02',q=>mul(q,rx(-L*.45)));const NK=(w?CAL.nw:CAL.ni)[id]||0;tw('neck_01',q=>mul(q,rx(NK*.5)));tw('head',q=>mul(q,rx(NK*.5)));
  if(!w)for(const n of['thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r'])tw(n,q=>nl(q,RP[n],.75));
  
  {const u=(w?CAL.fw:CAL.fi)?.[id]||0,q=mul(mul(cj(RO),[0,u,0,0]),RO);for(const c of a.listChannels())if(c.getTargetPath()==='translation'&&c.getTargetNode().getName()==='pelvis'){const o=c.getSampler().getOutput(),v=o.getArray().slice();for(let i=0;i<v.length;i++)v[i]+=q[i%3];c.getSampler().setOutput(d.createAccessor().setType('VEC3').setArray(v).setBuffer(buf))}}}
 await d.transform(resample({tolerance:2e-4}),dedup(),prune());
 for(const m of r.listMaterials())m.setName('person').setAlphaMode('MASK').setAlphaCutoff(.4).setDoubleSided(true).setMetallicFactor(0).setRoughnessFactor(.85).setMetallicRoughnessTexture(null);
 for(const p of r.listMeshes()[0].listPrimitives()){for(const s of p.listSemantics())if(!['POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0'].includes(s))p.setAttribute(s,null);
  const J=p.getAttribute('JOINTS_0'),W=p.getAttribute('WEIGHTS_0');J.setArray(new Uint8Array(J.getArray()));const a=W.getArray(),o=new Uint8Array(a.length);for(let i=0;i<a.length;i+=4){let q=[0,1,2,3].map(c=>Math.round(a[i+c]*255)),s=q.reduce((x,y)=>x+y);q[q.indexOf(Math.max(...q))]+=255-s;for(let c=0;c<4;c++)o[i+c]=q[c]}W.setArray(o).setNormalized(true)}
 await d.transform(prune());
 await sharp(`ped/${id}.png`).webp({quality:84,alphaQuality:80,effort:6}).toFile(OUT+id+'.webp');
 // external image
 const {json,resources}=await io.writeJSON(d,{format:'gltf',basename:id});
 let bin=Object.entries(resources).filter(([n])=>n.endsWith('.bin'))[0][1];json.images=[{uri:id+'.webp',mimeType:'image/webp'}];json.textures=[{source:0,sampler:0}];json.samplers=[{magFilter:9729,minFilter:9987}];json.asset.generator='erde move builder';delete json.extensionsUsed;delete json.extensionsRequired;
 json.buffers=[{byteLength:bin.byteLength}];let s=Buffer.from(JSON.stringify(json));s=Buffer.concat([s,Buffer.alloc((4-s.length%4)%4,32)]);const b=Buffer.concat([Buffer.from(bin),Buffer.alloc((4-bin.byteLength%4)%4)]);const h=Buffer.alloc(20);h.writeUInt32LE(0x46546C67,0);h.writeUInt32LE(2,4);h.writeUInt32LE(28+s.length+b.length,8);h.writeUInt32LE(s.length,12);h.writeUInt32LE(0x4E4F534A,16);const h2=Buffer.alloc(8);h2.writeUInt32LE(b.length,0);h2.writeUInt32LE(0x004E4942,4);fs.writeFileSync(OUT+id+'.glb',Buffer.concat([h,s,h2,b]));
 const A={};for(const a of json.animations)A[a.name]=+Math.max(...a.samplers.map(q=>json.accessors[q.input].max[0])).toFixed(4);j.anim=A;j.joints=json.skins[0].joints.length;j.bytes=fs.statSync(OUT+id+'.glb').size;j.tex=fs.statSync(OUT+id+'.webp').size;fs.writeFileSync(`ped/${id}.json`,JSON.stringify(j));console.log(id,JSON.stringify(j))}
