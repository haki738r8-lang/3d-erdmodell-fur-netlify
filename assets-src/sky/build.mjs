// private Testausgabe: main.js unverändert plus Einbau aus entry.js
import { build } from 'esbuild'; import fs from 'fs'
const o='dist-sky',c='node_modules/cesium/Build/Cesium'
if(!fs.existsSync(o+'/cesium/Cesium.js')){fs.mkdirSync(o+'/cesium',{recursive:true});for(const d of['Assets','ThirdParty','Widgets','Workers'])fs.cpSync(`${c}/${d}`,`${o}/cesium/${d}`,{recursive:true});fs.copyFileSync(c+'/Cesium.js',o+'/cesium/Cesium.js')}
fs.cpSync('public',o,{recursive:true})
await build({entryPoints:{app:'assets-src/sky/entry.js',worker:'src/worker.js'},bundle:true,minify:true,format:'iife',target:'es2021',outdir:o,logLevel:'warning'})
