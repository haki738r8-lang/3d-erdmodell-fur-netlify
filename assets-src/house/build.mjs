// Private Testversion: main.js mit TEX-Uniforms, ohne src/main.js zu ändern
import { build } from 'esbuild'
import fs from 'fs'
const o = process.env.OUT || 'dist-house', c = 'node_modules/cesium/Build/Cesium'
fs.mkdirSync(o + '/cesium', { recursive: true })
const plug = { name: 'p', setup(b) {
  b.onLoad({ filter: /src\/main\.js$/ }, a => { let s = fs.readFileSync(a.path, 'utf8')
    if (!/\bTEX\b/.test(s)) { s = s.replace("import { VERT, FRAG } from './shader.js'", "import { VERT, FRAG, TEX } from './shader.js'")
      const A = 'uniforms: Object.fromEntries(Object.entries(U).map(([k, [type, value]]) => [k, { type, value }]))'
      if (!s.includes(A)) throw new Error('main.js: Uniform-Zeile nicht gefunden')
      s = s.replace(A, 'uniforms: { ...Object.fromEntries(Object.entries(U).map(([k, [type, value]]) => [k, { type, value }])), ...Object.fromEntries(Object.entries(TEX).map(([k, url]) => [k, { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ url, repeat: true, minificationFilter: C.TextureMinificationFilter.LINEAR_MIPMAP_LINEAR, magnificationFilter: C.TextureMagnificationFilter.LINEAR, maximumAnisotropy: 8 }) }])) }') }
    s += "\nimport * as SHD from './shader.js'; import { Mesh as TM, glb as tglb } from './mesh.js'; window.__t = { SHD, TM, tglb, model, frame, U, shader, scene, C }\n"
    return { contents: s, loader: 'js', resolveDir: process.cwd() + '/src' } })
  if (process.env.WPATCH) b.onLoad({ filter: /src\/worker\.js$/ }, a => ({ contents: fs.readFileSync(a.path, 'utf8').replace('houses.push({', 'const X=(' + fs.readFileSync(process.env.WPATCH, 'utf8') + ')({ring,h,area,small,R,roof,c}); houses.push({...X,').replace(/roof, area, lon: c\[0\], lat: c\[1\] \}\)/, 'roof, area, lon: c[0], lat: c[1], ...X })'), loader: 'js' }))
} }
await build({ entryPoints: { app: 'src/main.js', worker: 'src/worker.js' }, bundle: true, minify: false, format: 'iife', target: 'es2021', outdir: o, logLevel: 'warning', plugins: [plug] })
if (!fs.existsSync(o + '/cesium/Cesium.js')) { for (const d of ['Assets', 'ThirdParty', 'Widgets', 'Workers']) fs.cpSync(`${c}/${d}`, `${o}/cesium/${d}`, { recursive: true }); fs.copyFileSync(c + '/Cesium.js', o + '/cesium/Cesium.js') }
fs.cpSync('public', o, { recursive: true })
