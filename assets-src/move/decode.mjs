import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {MeshoptDecoder} from 'meshoptimizer';import {dequantize} from '@gltf-transform/functions';import sharp from 'sharp';import fs from 'fs';
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const src='/tmp/claude-0/s/334990732506/scratchpad/p2/police-command/public/models/';fs.mkdirSync('dec',{recursive:true});
for(const n of ['car-sedan2','car-hatch','car-police','car-van','car-sedan2-lo','car-hatch-lo','car-van-lo','civ_m1','civ_m2','civ_m3','civ_f1','civ_f2','cop_m','cop_f']){
const d=await io.read(src+n+'.glb');await d.transform(dequantize());
for(const e of d.getRoot().listExtensionsUsed())if(/meshopt|quantiz|webp/i.test(e.extensionName))e.dispose();
for(const t of d.getRoot().listTextures()){t.setImage(await sharp(Buffer.from(t.getImage())).png().toBuffer()).setMimeType('image/png')}
let s=n+': ';for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())s+=`[${m.getName()}/${p.getMaterial()?.getName()} ${(p.getIndices()?.getCount()||0)/3}] `;
s+='\n  nodes '+d.getRoot().listNodes().length+' anims '+d.getRoot().listAnimations().map(a=>a.getName())+' tex '+d.getRoot().listTextures().map(t=>t.getName()+t.getSize());console.log(s);
await io.write('dec/'+n+'.glb',d)}
