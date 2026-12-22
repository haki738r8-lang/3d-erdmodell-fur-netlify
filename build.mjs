import { build } from 'esbuild'
import fs from 'fs'
const o = process.env.OUT || 'dist', c = 'node_modules/cesium/Build/Cesium'
fs.rmSync(o, { recursive: true, force: true }); fs.mkdirSync(o + '/cesium', { recursive: true })
await build({ entryPoints: { app: 'src/main.js', worker: 'src/worker.js' }, bundle: true, minify: true, format: 'iife', target: 'es2021', outdir: o, logLevel: 'warning' })
for (const d of ['Assets', 'ThirdParty', 'Widgets', 'Workers']) fs.cpSync(`${c}/${d}`, `${o}/cesium/${d}`, { recursive: true })
fs.copyFileSync(c + '/Cesium.js', o + '/cesium/Cesium.js')
fs.cpSync('public', o, { recursive: true })
for (const s of ['latin', 'latin-ext']) fs.copyFileSync(`node_modules/@fontsource-variable/urbanist/files/urbanist-${s}-wght-normal.woff2`, `${o}/urbanist-${s}.woff2`)
