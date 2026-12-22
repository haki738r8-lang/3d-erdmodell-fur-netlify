import { D, demTile, demAt, heightAt, vectorTile, lon2x, lat2y, x2lon, y2lat, dist, rng, roadWidth, metersPerDeg } from './geo.js'
import { glb, KIND } from './mesh.js'
import * as SH from './shader.js'
import { load, build, PAINT, Props } from './assets.js'
import { plane, station, landmark, apartment } from './models.js'
import { LANDMARKS, CITIES } from './places.js'
import { waterShader as mkWater } from './water.js'
import { createClouds, createCloudShell } from './clouds.js'
import tzlookup from 'tz-lookup'

const C = window.Cesium, $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)]
const touch = matchMedia('(pointer:coarse)').matches, store = { get: k => { try { return localStorage.getItem(k) } catch { return null } }, set: (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v) } catch { } } }
const S = { mode: 'live', shape: '3d', move: 'orbit', shift: 0, q: store.get('q') || 'mid', on: { houses: 1, traffic: 1, flights: 1, cams: 1, clouds: 1, weather: 1, quakes: 1, labels: 1, shadows: 1 }, tz: null, tgt: { lon: 10, lat: 35 }, alt: 2e7, photo: null, wx: null, night: 0 }
const QUAL = { low: { r: 700, cars: 24, ppl: 8, sse: 2.4, res: 1.2, sh: 0, det: 90, gr: 0, gs: 1 }, mid: { r: touch ? 800 : 1300, cars: touch ? 40 : 80, ppl: touch ? 14 : 30, sse: 1.8, res: 1.7, sh: 2048, det: touch ? 120 : 180, gr: touch ? 13 : 20, gs: .9 }, high: { r: 2300, cars: 140, ppl: 60, sse: 1.2, res: 2.5, sh: 4096, det: 260, gr: 34, gs: .8 } }
const Q = () => QUAL[S.q]
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])
let toastT; const toast = (t, ms = 3500) => { const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove('on'), ms) }
const json = async (u, ms = 15000) => { const r = await fetch(u, { signal: AbortSignal.timeout(ms) }); if (!r.ok) throw new Error(r.status + ' ' + u); return r.json() }

// ================= Viewer =================
const merc = new C.WebMercatorTilingScheme()
const HM = 48
const terrain = new C.CustomHeightmapTerrainProvider({
  width: HM, height: HM, tilingScheme: merc, credit: 'Höhen: Mapzen, USGS, Copernicus',
  callback: async (x, y, L) => {
    const z = Math.min(14, Math.max(0, L - 2)), k = 2 ** (L - z), sx = Math.floor(x / k), sy = Math.floor(y / k), o = new Float32Array(HM * HM)
    try { const t = await demTile(z, sx, sy); for (let j = 0; j < HM; j++) for (let i = 0; i < HM; i++) o[j * HM + i] = demAt(t, (x + i / (HM - 1)) / k - sx, (y + j / (HM - 1)) / k - sy) } catch { }
    return o
  },
})
const viewer = new C.Viewer('globe', {
  baseLayer: false, terrainProvider: terrain, animation: false, timeline: false, baseLayerPicker: false, geocoder: false, homeButton: false, sceneModePicker: false, navigationHelpButton: false, fullscreenButton: false, infoBox: false, selectionIndicator: false,
  creditContainer: $('#credits'), msaaSamples: touch ? 2 : 4, shouldAnimate: true, contextOptions: { webgl: { powerPreference: 'high-performance' } },
})
const { scene, camera, clock } = viewer, globe = scene.globe, ctrl = scene.screenSpaceCameraController
globe.enableLighting = true; globe.dynamicAtmosphereLighting = true; globe.dynamicAtmosphereLightingFromSun = true; globe.depthTestAgainstTerrain = true; globe.showGroundAtmosphere = true
globe.lightingFadeOutDistance = 6378137 + 2.5e5; globe.lightingFadeInDistance = 6378137 + 1.6e6; globe.baseColor = C.Color.fromCssColorString('#0b1a2b'); globe.preloadSiblings = true; globe.tileCacheSize = 200
scene.fog.enabled = true; scene.moon.show = true; ctrl.minimumZoomDistance = 3; ctrl.enableCollisionDetection = true
camera.frustum.near = .3; scene.logarithmicDepthBuffer = true
viewer.cesiumWidget.screenSpaceEventHandler.removeInputAction(C.ScreenSpaceEventType.LEFT_DOUBLE_CLICK)
C.CreditDisplay.cesiumCredit = C.CreditDisplay.cesiumCredit || new C.Credit('CesiumJS')

// ================= Bildebenen =================
const L = {}
const url = (u, o = {}) => new C.UrlTemplateImageryProvider({ url: u, tilingScheme: merc, ...o })
L.sat = viewer.imageryLayers.addImageryProvider(url('https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { maximumLevel: 19, credit: 'Satellit: Esri, Maxar, Earthstar Geographics' }))
L.night = viewer.imageryLayers.addImageryProvider(url('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_Black_Marble/default/2016-01-01/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png', { maximumLevel: 8, credit: 'Nachtlichter: NASA Black Marble' }))
L.sat.nightAlpha = .4; L.night.dayAlpha = 0; L.night.nightAlpha = 1; L.night.brightness = 4; L.night.contrast = 1.25

// Straßen mit Fahrbahnmarkierung, live aus Vektordaten in Bildkacheln gezeichnet
class RoadImagery {
  constructor(glow) { this.glow = glow; this.tilingScheme = merc; this.rectangle = merc.rectangle; this.tileWidth = this.tileHeight = glow ? 256 : 512; this.minimumLevel = 0; this.maximumLevel = glow ? 17 : 20; this.errorEvent = new C.Event(); this.hasAlphaChannel = true; this.credit = new C.Credit('Gebäude und Straßen: OpenStreetMap, OpenFreeMap'); this.ready = true }
  getTileCredits() { return [] } pickFeatures() { }
  requestImage(x, y, z) { // undefined = später noch einmal fragen, sobald die Umgebung geladen ist
    if (!this.glow && z > 15) { const k = 2 ** (z - 14); if (tiles.get(Math.floor(x / k) + '/' + Math.floor(y / k))?.state !== 'ok') return undefined }
    return this.draw(x, y, z)
  }
  async draw(x, y, z) {
    const n = this.tileWidth, cv = document.createElement('canvas')
    if (!this.glow) { cv.width = cv.height = 1; if (z < 16) return cv; const k = 2 ** (z - 14), tx = Math.floor(x / k), ty = Math.floor(y / k); try { return (await ask(owner(tx, ty), { type: 'ground', x, y, z, tx, ty, low: lowq() })).img } catch (e) { console.warn('Boden', e.message); throw e } }
    cv.width = cv.height = n; if (z < 15) return cv
    const k = 2 ** (z - 14), tx = Math.floor(x / k), ty = Math.floor(y / k), vt = await vectorTile(tx, ty).catch(() => null), T = vt?.layers.transportation; if (!T) return cv
    const g = cv.getContext('2d'), s = n * k / 4096, ox = (x - tx * k) * n, oy = (y - ty * k) * n, lat = y2lat(y + .5, z), mpp = 40075017 * Math.cos(lat * D) / 2 ** z / n
    const R = []; for (let i = 0; i < T.length; i++) {
      const f = T.feature(i), p = f.properties; if (f.type !== 2 || p.brunnel || ['path', 'track', 'service'].includes(p.class)) continue; const w = roadWidth(p); if (!w) continue
      const ls = f.loadGeometry().map(l => l.map(q => [q.x * s - ox, q.y * s - oy])).filter(l => { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const [u, v] of l) { a = Math.min(a, u); b = Math.max(b, u); c = Math.min(c, v); d = Math.max(d, v) } const e = 14 / mpp; return b > -e && a < n + e && d > -e && c < n + e })
      if (ls.length) R.push([w / mpp, ls])
    }
    g.lineJoin = g.lineCap = 'round'; g.globalCompositeOperation = 'lighter'
    for (const [w, ls] of R) for (const [k, c] of [[3.2, 'rgba(255,150,60,.10)'], [1.7, 'rgba(255,176,92,.18)'], [.9, 'rgba(255,205,140,.22)']]) { g.strokeStyle = c; g.lineWidth = w * k; for (const l of ls) { g.beginPath(); l.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke() } }
    return cv
  }
}
L.roads = viewer.imageryLayers.addImageryProvider(new RoadImagery(false)); L.roads.show = false
L.glow = viewer.imageryLayers.addImageryProvider(new RoadImagery(true)); L.glow.show = false
let cloudBase = 0
const clouds = createClouds(C, viewer), cloudShell = createCloudShell(C, viewer)
try { scene.frameState.creditDisplay.addStaticCredit(new C.Credit('Wolken: EUMETSAT, Matt Eason. Bäume: Meta, WRI. Kartendaten: Overture Maps, OpenStreetMap')) } catch (e) { console.warn(e) }

// Web-Mercator endet bei 85°, die Pole bekommen eigene Eiskappen
for (const [a, b, h, c] of [[84.9, 90, -200, '#8fa3b4'], [-90, -84.9, 2700, '#dfe7ee']]) scene.primitives.add(new C.Primitive({ geometryInstances: new C.GeometryInstance({ geometry: new C.RectangleGeometry({ rectangle: C.Rectangle.fromDegrees(-180, a, 180, b), height: h, vertexFormat: C.EllipsoidSurfaceAppearance.VERTEX_FORMAT, granularity: .02 }) }), appearance: new C.EllipsoidSurfaceAppearance({ aboveGround: false, translucent: false, material: C.Material.fromType('Color', { color: C.Color.fromCssColorString(c) }) }), asynchronous: false }))

// ================= Shader und Modelle =================
const TEXU = Object.fromEntries(Object.entries(SH.TEX || {}).map(([k, v]) => [k, { type: C.UniformType.SAMPLER_2D, value: new C.TextureUniform({ url: v, repeat: true, minificationFilter: C.TextureMinificationFilter.LINEAR_MIPMAP_LINEAR, magnificationFilter: C.TextureMagnificationFilter.LINEAR, maximumAnisotropy: 8 }) }]))
const U = { u_time: [C.UniformType.FLOAT, 0], u_night: [C.UniformType.FLOAT, 0], u_lit: [C.UniformType.FLOAT, .5], u_leaf: [C.UniformType.FLOAT, 1], u_cloud: [C.UniformType.FLOAT, 0], u_spark: [C.UniformType.FLOAT, 0], u_ground: [C.UniformType.FLOAT, 0], u_sun: [C.UniformType.VEC3, new C.Cartesian3(2, 1.9, 1.75)] }
const unis = () => Object.fromEntries(Object.entries(U).map(([k, [type, value]]) => [k, { type, value }]))
const shader = new C.CustomShader({ lightingModel: C.LightingModel.UNLIT, uniforms: { ...unis(), ...TEXU }, varyings: {}, vertexShaderText: SH.VERT, fragmentShaderText: SH.FRAG })
// Eigener Shader für fertige Modelle: gleiche Sonne, gleiche Nacht, weicher Übergang zwischen Detailstufen
const VA = SH.VERT_ASSET || 'void vertexMain(VertexInput vi, inout czm_modelVertexOutput vo) {}', FA = SH.FRAG_ASSET || 'void fragmentMain(FragmentInput fi, inout czm_modelMaterial m) { float d = length(fi.attributes.positionEC); if ((u_fade.x > 0. && d < u_fade.x) || (u_fade.y > 0. && d > u_fade.y)) discard; vec3 n = normalize(m.normalEC); if (m.emissive.b > .5 && !gl_FrontFacing) n = -n; float l = max(0., dot(n, czm_lightDirectionEC)); float up = .5 + .5 * dot(n, normalize(czm_normal * vec3(0., 0., 1.))); vec3 c = m.diffuse * (u_sun * l + mix(vec3(.30, .29, .27), vec3(.55, .62, .72), up) * (1. - u_night * .9)) + m.diffuse * m.emissive.r * 3. * u_night; m.diffuse = c / (c + .75) * 1.35; m.diffuse = pow(m.diffuse, vec3(.8)); }'
const shaders = [], shKey = new Map()
function shaderFor(a = 0, b = 0, wind = 0) {
  const k = a + '|' + b + '|' + wind; if (shKey.has(k)) return shKey.get(k)
  const s = new C.CustomShader({ lightingModel: C.LightingModel.UNLIT, uniforms: { ...unis(), u_fade: { type: C.UniformType.VEC2, value: new C.Cartesian2(a, b) }, u_wind: { type: C.UniformType.FLOAT, value: wind } }, vertexShaderText: VA, fragmentShaderText: FA })
  shKey.set(k, s); shaders.push(s); return s
}
const setU = (n, v) => { U[n][1] = v; for (const s of [shader, ...shaders, waterShader]) if (s && s.uniforms[n]) s['setUniform'](n, v) }
let waterShader = null
const binId = new WeakMap(); let binN = 0
async function model(bin, matrix, o = {}) {
  if (!binId.has(bin)) binId.set(bin, `mem/${++binN}/`)
  const m = await C.Model.fromGltfAsync({ gltf: bin, basePath: binId.get(bin), upAxis: C.Axis.Z, forwardAxis: C.Axis.X, modelMatrix: matrix, customShader: shader, shadows: C.ShadowMode.ENABLED, environmentMapOptions: { enabled: false }, ...o })
  m.environmentMapManager && (m.environmentMapManager.enabled = false); m.errorEvent?.addEventListener(e => console.error('Modell', e)); return m
}
const frame = (lon, lat, h, hd = 0) => C.Matrix4.multiplyByMatrix3(C.Transforms.eastNorthUpToFixedFrame(C.Cartesian3.fromDegrees(lon, lat, h)), C.Matrix3.fromRotationZ(hd), new C.Matrix4())
const houses = scene.primitives.add(new C.PrimitiveCollection()), marks = scene.primitives.add(new C.PrimitiveCollection()), moving = scene.primitives.add(new C.PrimitiveCollection()), sky = scene.primitives.add(new C.PrimitiveCollection())

// ================= Häuser laden =================
const jobs = new Map(); let jid = 0
const lowq = () => S.q === 'low' ? 1 : 0
const W = Array.from({ length: Math.min(touch ? 2 : 4, Math.max(2, (navigator.hardwareConcurrency || 4) - 1)) }, () => { const w = new Worker('worker.js'); w.n = 0; w.onmessage = ({ data }) => { w.n--; const j = jobs.get(data.id); jobs.delete(data.id); data.err ? j[1](new Error(data.err)) : j[0](data.r) }; return w })
const owner = (x, y) => W[((x * 3 + y * 5) % W.length + W.length) % W.length], ownerAt = (lon, lat) => owner(Math.floor(lon2x(lon, 14)), Math.floor(lat2y(lat, 14))) // jede Kachel gehört einem Arbeiter
const ask = (w, msg) => new Promise((a, b) => { const id = ++jid; jobs.set(id, [a, b]); w.n++; w.postMessage({ ...msg, id }) })
const tiles = new Map(); let nearSince = 0
const near = () => S.alt < 5000 && S.shape !== '2d' && !S.photo && S.on.houses
function updateTiles() {
  const r = Q().r * (S.alt < 60 ? .8 : 1), { lon, lat } = S.tgt, want = []
  if (near() && Math.abs(lat) < 84) {
    const cx = lon2x(lon, 14), cy = lat2y(lat, 14), m = metersPerDeg(lat)[0] * 360 / 2 ** 14, k = Math.ceil(r / m)
    for (let i = -k; i <= k; i++) for (let j = -k; j <= k; j++) {
      const x = Math.floor(cx) + i, y = Math.floor(cy) + j, dx = Math.max(x - cx, 0, cx - x - 1) * m, dy = Math.max(y - cy, 0, cy - y - 1) * m, d = Math.hypot(dx, dy); if (d < r) want.push([d, x, y])
    }
    want.sort((a, b) => a[0] - b[0])
  }
  // Erst den Boden, dann die Häuser
  if (!want.length) nearSince = 0; else { nearSince ||= performance.now(); if (!tiles.size && !globe.tilesLoaded && performance.now() - nearSince < 7000) return }
  const keys = new Set(want.map(w => w[1] + '/' + w[2]))
  for (const [k, t] of tiles) if (!keys.has(k) && (t.state !== 'load') && (tiles.size > want.length + 3 || !near())) { t.models?.forEach(m => houses.remove(m)); props.clear(k); tiles.delete(k); netDirty = true }
  for (const [, x, y] of want) { const k = x + '/' + y; if (tiles.has(k)) continue; const w = owner(x, y); if (w.t) continue; w.t = 1; loadTile(k, x, y, w).finally(() => { w.t = 0 }) }
}
async function loadTile(k, x, y, w) {
  const t = { state: 'load', models: [] }; tiles.set(k, t)
  try {
    const r = await ask(w, { type: 'tile', x, y, low: lowq() }); if (tiles.get(k) !== t) return
    Object.assign(t, r, { state: 'ok' }); netDirty = true
    const M = frame(r.lon, r.lat, 0)
    for (const [bin, kind] of r.glbs) { const m = await model(bin, M, kind === 3 ? { customShader: waterShader ||= makeWater(), shadows: C.ShadowMode.DISABLED } : {}); if (tiles.get(k) !== t) { m.destroy(); return } m.show = S.on.houses; houses.add(m); t.models.push(m) }
  } catch (e) { console.warn('Kachel', k, e); t.state = 'err'; setTimeout(() => tiles.get(k) === t && tiles.delete(k), 8000) }
  updateTiles()
}
const makeWater = () => { const w = mkWater(C); for (const k of ['u_night', 'u_cloud', 'u_sun']) w['setUniform'](k, U[k][1]); return w }
// Bäume, Möbel, Spielgeräte, parkende Autos in drei Detailstufen
const props = new Props({ C, model, frame, shaderFor, prims: scene.primitives.add(new C.PrimitiveCollection()) }), inv = new C.Matrix4()
let winter = false, propKey = ''
function updateProps() {
  const k = S.q + winter; if (k !== propKey) { propKey = k; props.clear() }
  if (!near()) { props.clear(); return } if (indoor) return
  props.update(tiles, t => { t.inv ||= C.Matrix4.inverseTransformation(frame(t.lon, t.lat, 0), new C.Matrix4()); const p = C.Matrix4.multiplyByPoint(t.inv, camera.positionWC, v3); return [p.x, p.y, p.z] }, S.alt, S.q, winter)
}
const gr = { lon: 0, lat: 0, busy: false, m: [] }
async function updateGrass() {
  const r = Q().gr, g = groundUnder(), ok = r && near() && S.alt < 30 && !indoor
  if (!ok) { if (gr.m.length) { gr.m.forEach(m => props.prims.remove(m)); gr.m = []; gr.lon = 0 } return } if (gr.busy || dist(g.lon, g.lat, gr.lon, gr.lat) < r * .3) return
  gr.busy = true
  try { const o = await ask(ownerAt(g.lon, g.lat), { type: 'grass', lon: g.lon, lat: g.lat, r: r * 1.35, step: Q().gs, low: lowq() }), ms = []; for (const n in o.put) { const a = await load(n); if (a && o.put[n].length) ms.push(props.prims.add(await model(build(a, { inst: o.put[n] }), frame(o.lon, o.lat, 0), { customShader: shaderFor(0, r, .35), shadows: C.ShadowMode.RECEIVE_ONLY }))) } await ready(ms); gr.m.forEach(m => props.prims.remove(m)); gr.m = ms; gr.lon = g.lon; gr.lat = g.lat; gr.n = Object.values(o.put).reduce((s, a) => s + a.length / 5, 0) } catch (e) { console.warn('Gras', e) }
  gr.busy = false
}
const ready = ms => Promise.all(ms.map(m => m.ready ? 0 : new Promise(r => { m.readyEvent.addEventListener(r); setTimeout(r, 4000) })))
let det = { lon: 0, lat: 0, busy: false, m: null }
async function updateDetail() {
  const g = groundUnder(), ok = near() && S.alt < 420
  if (!ok) { if (det.m) { houses.remove(det.m); det.m = null; det.lon = 0 } return }
  const at = S.move === 'orbit' ? S.tgt : g, d = dist(at.lon, at.lat, det.lon, det.lat); if (det.busy || d < Q().det * .4) return
  det.busy = true; det.lon = at.lon; det.lat = at.lat
  try { const r = await ask(ownerAt(at.lon, at.lat), { type: 'detail', lon: at.lon, lat: at.lat, r: Q().det, tris: S.q === 'low' ? 9e4 : touch ? 11e4 : S.q === 'mid' ? 3e5 : 6e5, low: lowq() }); const o = det.m; if (r.glbs[0]) { det.m = houses.add(await model(r.glbs[0][0], frame(r.lon, r.lat, 0))); await ready([det.m]) } else det.m = null; if (o) houses.remove(o) } catch (e) { console.warn('Detail', e) }
  det.busy = false
}
const lm = new Map()
async function updateMarks() {
  for (const l of LANDMARKS) {
    const d = dist(S.tgt.lon, S.tgt.lat, l.lon, l.lat), on = d < 9000 && S.alt < 9000 && !S.photo && S.shape !== '2d'
    if (on && !lm.has(l.id)) { lm.set(l.id, null); const h = l.h ?? await heightAt(l.lon, l.lat); lm.set(l.id, marks.add(await model(glb(landmark[l.id]()), frame(l.lon, l.lat, h, l.rot * D)))) } else if (lm.get(l.id)) lm.get(l.id).show = on
  }
}

// ================= Kamera-Kennzahlen =================
const carto = new C.Cartographic(), v3 = new C.Cartesian3()
const groundUnder = () => ({ lon: camera.positionCartographic.longitude / D, lat: camera.positionCartographic.latitude / D })
const gh = (lon, lat) => { carto.longitude = lon * D; carto.latitude = lat * D; carto.height = 0; return globe.getHeight(carto) }
function measure() {
  const p = camera.positionCartographic; if (!p) return; const g = groundUnder(), h = gh(g.lon, g.lat) || 0; S.alt = Math.max(0, p.height - h)
  if (S.alt < 9000 && S.shape !== '2d') { const f = S.move === 'orbit' ? Math.min(1500, S.alt / Math.tan(Math.max(.18, -camera.pitch))) : 120, [mx, my] = metersPerDeg(g.lat); S.tgt = { lon: g.lon + Math.sin(camera.heading) * f / mx, lat: g.lat + Math.cos(camera.heading) * f / my } } else S.tgt = g
}
function sunAt(lon, lat, date) { // Höhe der Sonne in Grad
  const d = (date - Date.UTC(2000, 0, 1, 12)) / 864e5, g = (357.529 + .98560028 * d) * D, q = 280.459 + .98564736 * d, l = (q + 1.915 * Math.sin(g) + .02 * Math.sin(2 * g)) * D, e = 23.439 * D
  const ra = Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l)), dec = Math.asin(Math.sin(e) * Math.sin(l)), H = (280.46061837 + 360.98564736629 * d + lon) * D - ra
  return Math.asin(Math.sin(lat * D) * Math.sin(dec) + Math.cos(lat * D) * Math.cos(dec) * Math.cos(H)) / D
}
const nowD = () => new Date(Date.now() + S.shift * 36e5), sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x) }
const dayLight = new C.DirectionalLight({ direction: new C.Cartesian3(1, 0, 0), intensity: 2 }), sunLight = new C.SunLight()
const occl = new C.EllipsoidalOccluder(C.Ellipsoid.WGS84), scr = new C.Cartesian2()
function marksVisible() { // Marker nie halb im Boden, nicht hinter der Erde, Namen ohne Überlappung
  const h = Math.sqrt(Math.max(1e8, (6378137 + S.alt) ** 2 - 6378137 ** 2)), flat = S.shape !== '3d', d = flat ? 0 : h, n = C.Cartesian3.normalize(camera.positionWC, new C.Cartesian3()), lim = flat ? -2 : 6378137 / (6378137 + S.alt) + .12, box = []
  for (let i = 0; i < qk.length; i++) { const q = qk.get(i); q.disableDepthTestDistance = d; q.show = flat || C.Cartesian3.dot(C.Cartesian3.normalize(q.position, v3), n) > lim - .1 }
  for (let i = 0; i < labs.length; i++) {
    const l = labs.get(i); let ok = S.alt > 6e4 && (flat || C.Cartesian3.dot(C.Cartesian3.normalize(l.position, v3), n) > lim)
    if (ok) { const p = scene.cartesianToCanvasCoordinates(l.position, scr); ok = !!p; if (p) { const w = l.text.length * 4.2 + 14; ok = !box.some(b => Math.abs(b[0] - p.x) < b[2] + w && Math.abs(b[1] - p.y) < 27); if (ok) box.push([p.x, p.y, w]) } } l.show = ok; l.disableDepthTestDistance = d
  }
}
function light() {
  clock.currentTime = C.JulianDate.fromDate(nowD(), clock.currentTime)
  const live = S.mode === 'live', el = live ? sunAt(S.tgt.lon, S.tgt.lat, nowD()) : 48; S.night = 1 - sm(-7, 4, el)
  if (live) scene.light = sunLight; else { // Tageslicht von schräg oben, überall
    const up = C.Cartesian3.normalize(C.Cartesian3.fromDegrees(S.tgt.lon, S.tgt.lat), v3), e = C.Transforms.eastNorthUpToFixedFrame(C.Cartesian3.fromDegrees(S.tgt.lon, S.tgt.lat)), loc = C.Matrix4.multiplyByPointAsVector(e, new C.Cartesian3(-.5, -.45, .74), new C.Cartesian3()); void up
    dayLight.direction = C.Cartesian3.negate(C.Cartesian3.normalize(loc, loc), new C.Cartesian3()); scene.light = dayLight
  }
  const dyn = live ? C.DynamicAtmosphereLightingType.SUNLIGHT : C.DynamicAtmosphereLightingType.NONE
  scene.atmosphere.dynamicLighting = dyn; globe.enableLighting = live
  const n = S.night, cl = (S.wx?.cloud || 0) / 100 * (live ? 1 : 0), warm = sm(16, 0, el), k = sm(-2, 14, el) * (1 - .55 * cl)
  setU('u_night', n); setU('u_cloud', cl); setU('u_sun', new C.Cartesian3(1.45 * k, (1.35 - .5 * warm) * k, (1.2 - .87 * warm) * k))
  const hr = localHour(), lit = hr > 17 && hr < 22.5 ? .62 : hr >= 22.5 || hr < .8 ? .3 : hr < 5.5 ? .08 : .4; setU('u_lit', lit)
  setU('u_spark', n > .5 && nowD().getUTCMinutes() < 5 ? 1 : 0)
  const mo = nowD().getMonth() + nowD().getDate() / 30, sh = S.tgt.lat < 0 ? (mo + 6) % 12 : mo, leaf = Math.abs(S.tgt.lat) < 30 ? 1 : .32 + .68 * sm(3, 4.6, sh) * (1 - sm(9.4, 11.2, sh)); if (S.alt < 6000) winter = live && Math.abs(S.tgt.lat) > 34 && (sh < 3.4 || sh > 10.7); setU('u_leaf', live ? leaf : 1)
  const low = 1 - sm(1.5e5, 9e5, S.alt), dim = 1 - n * .8 * low; L.sat.brightness = dim * (1 - .12 * cl); L.sat.saturation = 1.04 - .4 * n * low; L.sat.gamma = 1.03; L.roads.brightness = 1 - n * .78
  L.night.show = live; L.night.alpha = sm(3e3, 8e4, S.alt)
  const rd = S.shape !== '2d' && !S.photo; L.roads.show = rd && S.alt < 1500; L.roads.alpha = (1 - sm(450, 1400, S.alt)) * .97; L.glow.show = rd && n > .05 && S.alt < 7000; L.glow.alpha = n * .9 * (1 - sm(3500, 6900, S.alt))
  const cOn = !!S.on.clouds && S.mode !== 'heat' && S.shape === '3d' && !indoor
  { const b = S.alt < 2e4 ? Math.max(0, Math.min(4500, camera.positionCartographic.height - S.alt)) : 0; cloudBase += (b - cloudBase) * (Math.abs(b - cloudBase) > 1200 ? 1 : .05) }
  clouds.update({ base: cloudBase, enabled: cOn, cover: live ? (S.wx ? cl : .4) : .38, night: n, quality: S.q, live, alt: S.alt, windDir: S.wx?.dir ?? 250, windSpeed: Math.max(4, (S.wx?.wind || 20) / 3.6) })
  cloudShell.update({ visible: cOn, alpha: 1 })
  const sh2 = Q().sh && S.on.shadows && S.alt < 2500 && el > 3 && cl < .9 && S.shape === '3d'; if (viewer.shadows !== !!sh2) viewer.shadows = !!sh2
  if (sh2) { const m = viewer.shadowMap; if (m.size !== Q().sh) m.size = Q().sh; m.softShadows = true; m.darkness = .62 + .2 * cl; m.maximumDistance = Math.min(3200, 350 + S.alt * 2.4); m.normalOffset = true; m.fadingEnabled = true }
  bloom.enabled = S.q !== 'low' && n > .4 && S.alt < 6000
}
const bloom = scene.postProcessStages.bloom; bloom.uniforms.contrast = 119; bloom.uniforms.brightness = -.28; bloom.uniforms.delta = 1.1; bloom.uniforms.sigma = 2.6; bloom.uniforms.stepSize = 1.2; bloom.uniforms.glowOnly = false; bloom.enabled = false
function setQuality(q) { S.q = q; store.set('q', q); viewer.useBrowserRecommendedResolution = false; viewer.resolutionScale = Math.min(1, Q().res / (devicePixelRatio || 1)) * (S.scale = 1); globe.maximumScreenSpaceError = Q().sse; scene.postProcessStages.fxaa.enabled = q !== 'low'; tiles.forEach(t => t.models?.forEach(m => houses.remove(m))); tiles.clear(); props.clear(); spawnReset() }

// ================= Verkehr =================
let net = null, netDirty = false; const actors = []
function buildNet() {
  netDirty = false; const roads = [], ends = new Map(), key = (a, b) => a.toFixed(5) + ',' + b.toFixed(5)
  for (const t of tiles.values()) if (t.roads) for (const r of t.roads) {
    if (!r.len) { const n = r.pts.length / 3; r.cum = new Float32Array(n); for (let i = 1; i < n; i++) r.cum[i] = r.cum[i - 1] + dist(r.pts[i * 3 - 3], r.pts[i * 3 - 2], r.pts[i * 3], r.pts[i * 3 + 1]); r.len = r.cum[n - 1] }
    if (r.len < 6) continue; roads.push(r); const n = r.pts.length; for (const [k, d] of [[key(r.pts[0], r.pts[1]), 1], [key(r.pts[n - 3], r.pts[n - 2]), -1]]) { if (!ends.has(k)) ends.set(k, []); ends.get(k).push([r, d]) }
  }
  net = { ends, key, cars: roads.filter(r => !r.foot && r.c !== 'service'), foot: roads.filter(r => r.foot || ['minor', 'secondary', 'tertiary', 'primary'].includes(r.c)) }
}
const LEFT = [[-11, 49.8, 2, 61], [122, 24, 154, 46], [110, -50, 180, -9], [68, 5, 90, 36], [95, -11, 141, 20.5], [10, -35, 41, 5], [113.8, 22.1, 114.5, 22.6]], leftHand = (lon, lat) => LEFT.some(b => lon > b[0] && lat > b[1] && lon < b[2] && lat < b[3]) && !(lon > 102 && lon < 110 && lat > 8)
const SPEED = { motorway: 30, trunk: 20, primary: 13.5, secondary: 12.5, tertiary: 11.5, minor: 8, busway: 11, service: 4 }
// Fahrzeug- und Menschenmodelle, gleiche Dateien werden geteilt
const KIND_CAR = [['mvHatch', 4.2, .24], ['mvSedan', 4.7, .2], ['mvKombi', 4.8, .18], ['mvSUV', 4.7, .18], ['mvVan', 5.2, .09], ['mvTruck', 7.5, .06], ['mvBus', 12, .05]], bins = new Map()
async function body(name, paint, skinned) { const k = name + paint; let b = bins.get(k); if (!b) { const a = await load(name); if (!a) return null; bins.set(k, b = build(a, { paint: PAINT[paint], skinned })) } return b }
async function part(a, ext) {
  if (a[ext] !== undefined) return; a[ext] = null; const ped = a.foot && ext === '_near', b = await body(a.foot ? (ped ? a.name : 'mvPedFar') : a.name + ext, a.paint, ped); if (!b || a.dead) return
  const m = await model(b, a.mm, { customShader: shaderFor(), shadows: S.q === 'low' ? C.ShadowMode.DISABLED : C.ShadowMode.ENABLED, ...(ped ? { upAxis: C.Axis.Y, forwardAxis: C.Axis.Z } : {}) }); if (a.dead) { m.destroy(); return } m.show = false; m.act = a; moving.add(m)
  if (ped) m.readyEvent.addEventListener(() => { try { m.activeAnimations.add({ name: 'walk', loop: C.ModelAnimationLoop.REPEAT, multiplier: a.v }) } catch (e) { console.warn('Gang', e) } }); a[ext] = m
}
const kill = a => { a.dead = true; for (const e of ['_near', '_far']) if (a[e]) moving.remove(a[e]) }
function spawnReset() { actors.forEach(kill); actors.length = 0 }
const at = (r, s) => { let lo = 0, hi = r.cum.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; r.cum[m] <= s ? lo = m : hi = m } const f = (s - r.cum[lo]) / (r.cum[hi] - r.cum[lo] || 1), a = lo * 3, b = hi * 3, P = r.pts; return [P[a] + (P[b] - P[a]) * f, P[a + 1] + (P[b + 1] - P[a + 1]) * f, P[a + 2] + (P[b + 2] - P[a + 2]) * f, P[b] - P[a], P[b + 1] - P[a + 1]] }
function place(a, tries = 24) {
  const list = a.foot ? net.foot : net.cars, R = a.foot ? 170 : Math.min(Q().r, 260 + S.alt * 1.2), o = a.foot && S.move !== 'orbit' ? groundUnder() : S.tgt; if (!list.length) return false
  for (let i = 0; i < tries; i++) { const r = list[Math.random() * list.length | 0], s = Math.random() * r.len, p = at(r, s); if (dist(p[0], p[1], o.lon, o.lat) < R) { a.r = r; a.s = s; a.d = !r.one ? (Math.random() < .5 ? 1 : -1) : r.one; a.h = null; a.side = Math.random() < .5 ? -1 : 1; return true } } return false
}
let spawning = false
async function spawn() {
  const on = near() && S.on.traffic && S.alt < 1600 && net; if (!on) { if (actors.length) spawnReset(); return } if (spawning) return; spawning = true
  try { const hr = localHour(), busy = hr < 5 ? .3 : hr < 7 ? .6 : hr > 22 ? .5 : 1; for (const foot of [false, true]) { const max = Math.round((foot ? (S.alt < 260 ? Q().ppl : 0) : Q().cars) * busy); let n = actors.filter(a => a.foot === foot).length
      while (n < max) { const a = { foot, v: .8 + Math.random() * .4, mm: new C.Matrix4(), paint: Math.random() * PAINT.length | 0, len: 1, name: 'mvPed' + (1 + (Math.random() * 8 | 0)) }; if (!place(a, 60)) break; if (!foot) { let q = Math.random(), i = 0; while (q > KIND_CAR[i][2] && i < 6) q -= KIND_CAR[i++][2];[a.name, a.len] = KIND_CAR[i]; if (a.name === 'mvBus' && a.r.c === 'minor') [a.name, a.len] = KIND_CAR[0] } actors.push(a); n++ }
      while (n > max) { const i = actors.findIndex(a => a.foot === foot); kill(actors[i]); actors.splice(i, 1); n-- } }
  } finally { spawning = false }
}
let tick = 0
const m3 = new C.Matrix3(), rel = new C.Cartesian3()
function drive(dt) {
  if (!net || !actors.length) return; tick++; const sideL = leftHand(S.tgt.lon, S.tgt.lat) ? -1 : 1, [mx, my] = metersPerDeg(S.tgt.lat), far = Math.min(Q().r, 260 + S.alt * 1.2) * 1.35, lanes = new Map(), g = groundUnder()
  for (const a of actors) if (!a.foot) { const l = lanes.get(a.r); l ? l.push(a) : lanes.set(a.r, [a]) }
  actors.forEach((a, i) => {
    if (!a.r) return; let sp = a.foot ? (a.name === 'mvPed4' ? 1.19 : 1.36) * a.v : (SPEED[a.r.c] || 8) * a.v
    if (!a.foot) { for (const b of lanes.get(a.r)) if (b !== a && b.d === a.d) { const gap = (b.s - a.s) * a.d - (a.len + b.len) / 2; if (gap > -2 && gap < 16) sp = Math.min(sp, Math.max(0, gap - 2.2) * 1.1) } a.sp = (a.sp ?? sp) + ((sp - (a.sp ?? sp)) * Math.min(1, dt * 1.8)); sp = a.sp }
    a.s += a.d * sp * dt
    if (a.s < 0 || a.s > a.r.len) {
      const n = a.r.pts.length, e = a.s < 0 ? [a.r.pts[0], a.r.pts[1]] : [a.r.pts[n - 3], a.r.pts[n - 2]], opt = (net.ends.get(net.key(...e)) || []).filter(([r, d]) => r !== a.r && (a.foot || !r.foot) && (!r.one || a.foot || r.one === d))
      if (opt.length) { const [r, d] = opt[Math.random() * opt.length | 0]; a.r = r; a.d = d; a.s = d > 0 ? 0 : r.len } else if (a.foot) { a.d *= -1; a.s = Math.min(a.r.len, Math.max(0, a.s)) } else if (!place(a)) { a.d *= -1; a.s = Math.min(a.r.len, Math.max(0, a.s)) }
    }
    const p = at(a.r, a.s), dx = p[3] * mx * a.d, dy = p[4] * my * a.d, hd = Math.atan2(dy, dx); let q = hd - (a.hd ?? hd); q = Math.atan2(Math.sin(q), Math.cos(q)); a.hd = (a.hd ?? hd) + q * Math.min(1, dt * 5)
    const wide = a.r.w > 7.5, off = a.foot ? (a.r.foot ? .5 : a.r.w / 2 + 1.2) * a.side : a.r.park ? (a.r.one ? 0 : (a.r.w / 2 - 2.1) * .52 * sideL) : a.r.one ? (a.v > 1 ? 1 : -1) * a.r.w * .22 : a.r.w * (wide ? .25 : .23) * sideL, lon = p[0] + Math.sin(a.hd) * off / mx, lat = p[1] - Math.cos(a.hd) * off / my
    if ((tick + i) % 40 === 0 && dist(lon, lat, S.tgt.lon, S.tgt.lat) > far) { place(a); return }
    if (a.r.br) a.h = null; else if (a.h == null || (tick + i) % 6 === 0) { const h = gh(lon, lat); if (h != null) a.tH = h; a.h ??= a.tH ?? p[2] }
    if (!a.r.br && a.tH != null) a.h += (a.tH - a.h) * Math.min(1, dt * 6)
    const pos = C.Cartesian3.fromDegrees(lon, lat, (a.r.br ? p[2] : a.h) + .03, undefined, rel); C.Transforms.eastNorthUpToFixedFrame(pos, undefined, a.mm); C.Matrix4.multiplyByMatrix3(a.mm, C.Matrix3.fromRotationZ(a.hd, m3), a.mm)
    const cd = C.Cartesian3.distance(pos, camera.positionWC), nr = a.foot ? 55 : S.q === 'low' ? 22 : 45, wantN = cd < nr, e = wantN && a._near ? '_near' : '_far'; part(a, wantN ? '_near' : '_far'); if (wantN && !a._near && !a._far) part(a, '_far')
    for (const q of ['_near', '_far']) if (a[q]) { a[q].show = q === e && cd < (a.foot ? 260 : 1400); if (a[q].show) C.Matrix4.clone(a.mm, a[q].modelMatrix) }
  })
}

// ================= Flugzeuge, ISS =================
const planes = new Map(); let planeBin, follow = null, issM
const adsb = async (lon, lat, nm) => { const p = `lat/${lat.toFixed(2)}/lon/${lon.toFixed(2)}/dist/${nm}`; try { return (await json('/api/adsb/' + p)).ac } catch { return (await json('/api/adsb2/' + p)).aircraft } }
async function updatePlanes() {
  if (!S.on.flights || S.alt > 3e6) { $('#aSub').textContent = S.on.flights ? 'Zoom in eine Region, dann erscheinen echte Flüge.' : 'Flugzeuge sind ausgeschaltet.'; if (!S.on.flights) clearPlanes(); return }
  try {
    const list = (await adsb(S.tgt.lon, S.tgt.lat, S.alt < 2e4 ? 60 : S.alt < 3e5 ? 150 : 250) || []).filter(a => a.lat != null && a.alt_baro !== 'ground' && a.gs > 40).slice(0, touch ? 60 : 160), seen = new Set(); planeBin ??= glb(plane())
    for (const a of list) {
      seen.add(a.hex); let p = planes.get(a.hex); if (!p) { p = {}; planes.set(a.hex, p); model(planeBin, new C.Matrix4(), { minimumPixelSize: 22, maximumScale: 9000, shadows: C.ShadowMode.DISABLED, id: { plane: a.hex } }).then(m => { if (planes.get(a.hex) === p) p.m = sky.add(m) }) }
      Object.assign(p, { a, lon: a.lon, lat: a.lat, h: (a.alt_geom ?? a.alt_baro ?? 0) * .3048, v: a.gs * .5144, t: performance.now() - (a.seen_pos || 0) * 1000, tr: (a.track ?? a.true_heading ?? 0) * D, vz: (a.baro_rate || 0) * .00508 })
    }
    for (const [k, p] of planes) if (!seen.has(k) && k !== follow) { p.m && sky.remove(p.m); planes.delete(k) }
    list.sort((a, b) => dist(a.lon, a.lat, S.tgt.lon, S.tgt.lat) - dist(b.lon, b.lat, S.tgt.lon, S.tgt.lat)); $('#aSub').textContent = list.length ? `${list.length} echte Flüge in der Umgebung` : 'Gerade kein Flug in der Nähe.'
    $('#flights').innerHTML = list.slice(0, 9).map(a => `<tr tabindex="0" data-hex="${esc(a.hex)}"><td>${esc((a.flight || a.r || a.hex).trim())}</td><td>${esc(a.t || '–')}</td><td>${((a.alt_geom ?? a.alt_baro) * .3048 / 1000).toFixed(1).replace('.', ',')} km</td><td>${Math.round(a.gs * 1.852)}</td></tr>`).join('')
    const b = Array(13).fill(0); list.forEach(a => b[Math.min(12, Math.max(0, (a.alt_geom ?? a.alt_baro) * .3048 / 1000 | 0))]++); const mx = Math.max(1, ...b); $('#hist').innerHTML = b.map((n, i) => `<i style="height:${n / mx * 100}%" title="${i} bis ${i + 1} km Höhe: ${n}"></i>`).join('')
  } catch (e) { $('#aSub').textContent = ['localhost', '127.0.0.1', ''].includes(location.hostname) ? 'Flugdaten laufen erst nach dem Hochladen auf Netlify.' : 'Flugdaten sind gerade nicht erreichbar. Neuer Versuch gleich.' }
}
const clearPlanes = () => { for (const p of planes.values()) p.m && sky.remove(p.m); planes.clear(); $('#flights').innerHTML = $('#hist').innerHTML = ''; follow = null }
function flyPlanes() { const n = performance.now(); for (const p of planes.values()) { if (!p.m) continue; const d = p.v * (n - p.t) / 1000, [mx, my] = metersPerDeg(p.lat); p.cl = p.lon + Math.sin(p.tr) * d / mx; p.ct = p.lat + Math.cos(p.tr) * d / my; p.ch = p.h + p.vz * (n - p.t) / 1000; p.m.modelMatrix = frame(p.cl, p.ct, p.ch, Math.PI / 2 - p.tr) }
  if (follow) { const p = planes.get(follow); if (p?.m) camera.lookAt(C.Cartesian3.fromDegrees(p.cl, p.ct, p.ch), p.off ?? new C.HeadingPitchRange(p.tr + .5, -.22, 120)); if (p && camera.transform) p.off = new C.HeadingPitchRange(camera.heading, camera.pitch, C.Cartesian3.magnitude(camera.position)) } }
function stopFollow() { if (follow) { const p = planes.get(follow); if (p) p.off = null; follow = null; camera.lookAtTransform(C.Matrix4.IDENTITY) } }
function followPlane(hex) { const p = planes.get(hex); if (!p?.m) return; setMove('orbit'); if (S.shape !== '3d') return toast('Mitfliegen geht in der Kugel-Ansicht.'); stopFollow(); follow = hex; const a = p.a; card(`<h2>${esc((a.flight || a.r || hex).trim())}</h2><p class="dim">${esc(a.desc || a.t || 'Flugzeug')} ${a.r ? '(' + esc(a.r) + ')' : ''}</p><dl class="nums"><div><dt>Höhe</dt><dd>${Math.round(p.h).toLocaleString('de')} m</dd></div><div><dt>Tempo</dt><dd>${Math.round(p.v * 3.6)} km/h</dd></div></dl><button class="pill" data-act="unfollow">Nicht mehr mitfliegen</button>`) }
async function iss() { if (S.alt < 2e5 && !issM) return; try { const j = await json('https://api.wheretheiss.at/v1/satellites/25544'); issM ??= sky.add(await model(glb(station()), frame(j.longitude, j.latitude, j.altitude * 1000), { minimumPixelSize: 34, maximumScale: 30000, shadows: C.ShadowMode.DISABLED, id: { iss: 1 } })); issM.modelMatrix = frame(j.longitude, j.latitude, j.altitude * 1000) } catch { } }

// ================= Kameras, Beben, Städtenamen =================
const icon = (c, d) => 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="56" height="56"><circle cx="28" cy="28" r="25" fill="#121719" stroke="${c}" stroke-width="3"/><path d="${d}" fill="${c}"/></svg>`)
const camB = scene.primitives.add(new C.BillboardCollection({ scene })), qk = scene.primitives.add(new C.PointPrimitiveCollection()), labs = scene.primitives.add(new C.LabelCollection({ scene }))
let cams = null, camLoad
async function loadCams() {
  return camLoad ??= (async () => {
    const o = []; await Promise.allSettled([
      json('https://api.tfl.gov.uk/Place/Type/JamCam', 30000).then(j => { for (const c of j) { const g = k => c.additionalProperties.find(p => p.key === k)?.value; if (g('available') !== 'false') o.push({ n: c.commonName, lon: c.lon, lat: c.lat, img: g('imageUrl'), src: 'Transport for London' }) } }),
      json('https://tie.digitraffic.fi/api/weathercam/v1/stations', 30000).then(j => { for (const f of j.features) { const p = f.properties.presets?.find(p => p.inCollection); if (p) o.push({ n: f.properties.name.replace(/_/g, ' '), lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], img: `https://weathercam.digitraffic.fi/${p.id}.jpg`, src: 'Fintraffic Digitraffic' }) } }),
      json('/api/nyc/cameras', 30000).then(j => { for (const c of j) if (c.isOnline === 'true') o.push({ n: c.name, lon: c.longitude, lat: c.latitude, img: c.imageUrl, src: 'NYC DOT' }) })]); cams = o; camKey = ''
  })()
}
let camKey = ''
async function updateCams() {
  const on = S.on.cams && S.alt < 6e4; if (!on) { camB.show = false; return } camB.show = true; if (!cams) { loadCams(); return }
  const k = (S.tgt.lon * 60 | 0) + ',' + (S.tgt.lat * 60 | 0) + (S.alt < 4000); if (k === camKey) return; camKey = k; camB.removeAll()
  const l = cams.map(c => [dist(c.lon, c.lat, S.tgt.lon, S.tgt.lat), c]).filter(c => c[0] < 3e4).sort((a, b) => a[0] - b[0]).slice(0, 70)
  for (const [, c] of l) camB.add({ position: C.Cartesian3.fromDegrees(c.lon, c.lat, (gh(c.lon, c.lat) ?? await heightAt(c.lon, c.lat)) + 14), image: icon('#55e0cf', 'M15 20h18v16H15zM35 26l8-5v14l-8-5z'), width: 28, height: 28, id: { cam: c }, scaleByDistance: new C.NearFarScalar(300, 1.15, 4e4, .5), disableDepthTestDistance: 3000 })
}
async function quakes() { try { const j = await json('https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson'); qk.removeAll(); const l = j.features.sort((a, b) => b.properties.mag - a.properties.mag); for (const f of l) { const [x, y] = f.geometry.coordinates, m = f.properties.mag; qk.add({ position: C.Cartesian3.fromDegrees(x, y, 2000), pixelSize: 3 + m * 1.7, color: C.Color.fromCssColorString('#ff8d4a').withAlpha(.75), outlineColor: C.Color.fromCssColorString('#ff8d4a').withAlpha(.25), outlineWidth: m * 2, id: { quake: f } }) } $('#quakes').innerHTML = l.slice(0, 5).map(f => `<tr tabindex="0" data-lon="${+f.geometry.coordinates[0]}" data-lat="${+f.geometry.coordinates[1]}"><td><b>${(+f.properties.mag).toFixed(1).replace('.', ',')}</b></td><td>${esc(f.properties.place)}</td></tr>`).join('') } catch { $('#quakes').innerHTML = '<tr><td>Erdbebendaten sind gerade nicht erreichbar.</td></tr>' } }
for (const [n, x, y] of CITIES) labs.add({ position: C.Cartesian3.fromDegrees(x, y, 6000), text: n, font: '600 26px Urbanist, sans-serif', scale: .5, fillColor: C.Color.WHITE, showBackground: true, backgroundColor: C.Color.fromCssColorString('#121719').withAlpha(.78), backgroundPadding: new C.Cartesian2(16, 10), pixelOffset: new C.Cartesian2(0, -14), id: { city: [n, x, y] }, distanceDisplayCondition: new C.DistanceDisplayCondition(1.2e5, 6e7) })

// ================= Wetter und Ort =================
const localHour = () => { const p = new Intl.DateTimeFormat('en-GB', { timeZone: S.tz || undefined, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(nowD()).split(':'); return +p[0] + p[1] / 60 }
const WMO = c => c == null ? '' : c < 1 ? 'klar' : c < 3 ? 'leicht bewölkt' : c < 4 ? 'bedeckt' : c < 50 ? 'Nebel' : c < 68 ? 'Regen' : c < 78 ? 'Schnee' : c < 83 ? 'Regenschauer' : c < 87 ? 'Schneeschauer' : 'Gewitter'
let wxAt = { lon: 999, lat: 0 }, wxBusy = false, named = null
let still = [0, 0, 0]
async function weather(force) {
  { const q = [S.tgt.lon, S.tgt.lat, S.alt], d = dist(q[0], q[1], still[0], still[1]); still = q; if (d > 50 + S.alt * .1) return }
  const { lon, lat } = S.tgt; if (S.alt > 8e5 && !force || wxBusy || dist(lon, lat, wxAt.lon, wxAt.lat) < Math.max(6000, S.alt * .5) && Date.now() - wxAt.t < 6e5) return
  wxBusy = true; wxAt = { lon, lat, t: Date.now() }; try { S.tz = tzlookup(lat, lon) } catch { S.tz = null }
  const a = lat.toFixed(2), o = lon.toFixed(2); let w = null
  try { const j = await json(`https://api.open-meteo.com/v1/forecast?latitude=${a}&longitude=${o}&current=temperature_2m,weather_code,cloud_cover,wind_speed_10m,precipitation&hourly=temperature_2m&forecast_hours=24&timezone=UTC`); w = { t: j.current.temperature_2m, code: j.current.weather_code, cloud: j.current.cloud_cover, wind: j.current.wind_speed_10m, h: j.hourly.temperature_2m } }
  catch { try { const j = await json(`https://api.met.no/weatherapi/locationforecast/2.0/compact?lat=${a}&lon=${o}`), s = j.properties.timeseries, d = s[0].data, y = d.next_1_hours?.summary.symbol_code || ''; w = { t: d.instant.details.air_temperature, cloud: d.instant.details.cloud_area_fraction, wind: d.instant.details.wind_speed * 3.6, h: s.slice(0, 24).map(q => q.data.instant.details.air_temperature), code: /snow/.test(y) ? 73 : /thunder/.test(y) ? 95 : /rain|sleet/.test(y) ? 63 : /fog/.test(y) ? 45 : /^cloudy/.test(y) ? 3 : /partly|fair/.test(y) ? 2 : 0 } } catch { } }
  S.wx = w; $('#pTemp').textContent = w ? Math.round(w.t) + ' °C' : '–'; $('#pWind').textContent = w ? Math.round(w.wind) + ' km/h' : '–'
  json(`https://air-quality-api.open-meteo.com/v1/air-quality?latitude=${a}&longitude=${o}&current=pm2_5`).then(j => $('#pAir').textContent = Math.round(j.current.pm2_5) + ' µg/m³').catch(() => $('#pAir').textContent = '–')
  curve(w?.h); sunBar(lon, lat); wxBusy = false; if (!named || dist(named.lon, named.lat, lon, lat) > 6000) nameHere(lon, lat); else sub()
}
const sub = () => { if (named) $('#pSub').textContent = [named.sub, S.wx && WMO(S.wx.code)].filter(Boolean).join(', ') }
let nameT = 0
async function nameHere(lon, lat) { if (Date.now() - nameT < 15000) return; nameT = Date.now(); try { const p = (await json(`https://photon.komoot.io/reverse?lat=${lat.toFixed(4)}&lon=${lon.toFixed(4)}&lang=de`)).features[0]?.properties; if (p) setName({ n: p.city || p.town || p.district || p.county || p.name || p.country, sub: [p.state, p.country].filter(Boolean).join(', '), lon, lat }) } catch { } }
async function setName(o) { named = o; $('#pName').textContent = $('#where').textContent = o.n; sub(); $('#pWiki').textContent = ''; try { const j = await json('https://de.wikipedia.org/api/rest_v1/page/summary/' + encodeURIComponent(o.wiki || o.n)); if (named === o && j.type === 'standard' && j.coordinates && dist(j.coordinates.lon, j.coordinates.lat, o.lon, o.lat) < 1.5e5) { $('#pWiki').innerHTML = `${esc(j.extract.slice(0, 260))}${j.extract.length > 260 ? ' …' : ''} <a target="_blank" rel="noopener" href="${esc(j.content_urls.desktop.page)}">Wikipedia</a>` } } catch { } }
function curve(h) { if (!h?.length) { $('#curve').innerHTML = '<p class="dim">Wetterdaten sind gerade nicht erreichbar.</p>'; return } const a = Math.min(...h), b = Math.max(...h), X = i => i / (h.length - 1) * 250, Y = v => 58 - (v - a) / (b - a || 1) * 46, p = h.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(' L'), ih = h.indexOf(b), il = h.indexOf(a), an = i => i < 3 ? 'start' : i > h.length - 4 ? 'end' : 'middle'; $('#curve').innerHTML = `<svg viewBox="0 0 250 84" role="img" aria-label="Temperatur von ${Math.round(a)} bis ${Math.round(b)} Grad"><path d="M0,66 L${p} L250,66Z" fill="#ff8d4a" opacity=".14"/><path d="M${p}" fill="none" stroke="#ff8d4a" stroke-width="2.2" stroke-linejoin="round"/><g fill="#f2f5f4" font-size="12"><text x="${X(ih)}" y="${Y(b) - 6}" text-anchor="${an(ih)}">${Math.round(b)}°</text>${b - a > 1.5 ? `<text x="${X(il)}" y="${Y(a) - 6}" text-anchor="${an(il)}">${Math.round(a)}°</text>` : ''}</g><g fill="#a3adad" font-size="12"><text x="0" y="81">jetzt</text><text x="250" y="81" text-anchor="end">+${h.length} h</text></g></svg>` }
function sunBar(lon, lat) { const d = new Date(nowD()), hr = localHour(), t0 = d.getTime() - hr * 36e5, up = []; for (let i = 0; i <= 144; i++) up.push(sunAt(lon, lat, new Date(t0 + i * 6e5)) > -.8); const r = up.findIndex((v, i) => i && v && !up[i - 1]), s = up.findIndex((v, i) => i && !v && up[i - 1]), f = i => String(i / 6 | 0).padStart(2, '0') + ':' + String(i % 6 * 10).padStart(2, '0'), P = Array.from({ length: 49 }, (_, i) => `${(i / 48 * 250).toFixed(1)},${(34 - sunAt(lon, lat, new Date(t0 + i * 18e5)) * .36).toFixed(1)}`).join(' L'), y = 34 - sunAt(lon, lat, d) * .36
  $('#sun').innerHTML = `<svg viewBox="0 0 250 84" role="img" aria-label="Sonnenverlauf heute"><path d="M0 34H250" stroke="#fff" opacity=".2"/><path d="M${P}" fill="none" stroke="#55e0cf" stroke-width="2"/><circle cx="${hr / 24 * 250}" cy="${y}" r="6" fill="${y < 34 ? '#ffd166' : '#7f8c99'}"/><g fill="#a3adad" font-size="12"><text y="81">${r > 0 ? 'Aufgang ' + f(r) : up[0] ? 'Sonne geht nicht unter' : 'Sonne geht nicht auf'}</text>${s > 0 ? `<text x="250" y="81" text-anchor="end">Untergang ${f(s)}</text>` : ''}</g></svg>` }
// Wärmekarte aus aktuellen Messwerten/Modelldaten
const RAMP = [[-30, 91, 42, 134], [-18, 52, 88, 201], [-7, 55, 169, 224], [5, 88, 208, 168], [16, 230, 222, 90], [26, 245, 147, 56], [36, 213, 53, 44], [45, 122, 16, 35]]
const ramp = t => { for (let i = 1; i < RAMP.length; i++) if (t <= RAMP[i][0] || i === RAMP.length - 1) { const a = RAMP[i - 1], b = RAMP[i], f = Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); return [1, 2, 3].map(k => a[k] + (b[k] - a[k]) * f) } }
async function heat() {
  if (L.heat) { L.heat.show = true; return } toast('Aktuelle Temperaturen der ganzen Welt laden …', 9000); const NX = 24, NY = 13
  try {
    let g = JSON.parse(store.get('heat') || 'null'); if (!g || Date.now() - g.t > 36e5) { const la = [], lo = []; for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { la.push(84 - j * 14); lo.push(-180 + i * 15) } const v = []; for (let k = 0; k < la.length; k += 104) { const r = await json(`https://api.open-meteo.com/v1/forecast?latitude=${la.slice(k, k + 104)}&longitude=${lo.slice(k, k + 104)}&current=temperature_2m`, 30000); v.push(...r.map(q => q.current.temperature_2m)) } g = { t: Date.now(), v }; store.set('heat', JSON.stringify(g)) }
    const cv = document.createElement('canvas'); cv.width = 720; cv.height = 360; const x = cv.getContext('2d'), im = x.createImageData(720, 360), s = t => t * t * (3 - 2 * t)
    for (let j = 0; j < 360; j++) for (let i = 0; i < 720; i++) { const la = 90 - j / 2, fy = Math.min(NY - 1.001, Math.max(0, (84 - la) / 14)), fx = i / 30, a = fx | 0, b = fy | 0, u = s(fx - a), w = s(fy - b), G = (p, q) => g.v[q * NX + p % NX], t = (G(a, b) * (1 - u) + G(a + 1, b) * u) * (1 - w) + (G(a, b + 1) * (1 - u) + G(a + 1, b + 1) * u) * w, c = ramp(t), k = (j * 720 + i) * 4; im.data[k] = c[0]; im.data[k + 1] = c[1]; im.data[k + 2] = c[2]; im.data[k + 3] = 255 } x.putImageData(im, 0, 0)
    L.heat = viewer.imageryLayers.addImageryProvider(await C.SingleTileImageryProvider.fromUrl(cv.toDataURL(), { rectangle: C.Rectangle.MAX_VALUE, credit: 'Temperatur: Open-Meteo' })); L.heat.alpha = .62; toast('Lufttemperatur jetzt. Klick irgendwohin für Details.')
  } catch (e) { L.heat = viewer.imageryLayers.addImageryProvider(url('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MERRA2_2m_Air_Temperature_Monthly/default/default/GoogleMapsCompatible_Level6/{z}/{y}/{x}.png', { maximumLevel: 6, credit: 'NASA GIBS MERRA-2' })); L.heat.alpha = .6; toast('Live-Temperaturen sind gerade nicht erreichbar. Du siehst Monatsmittel der NASA (andere Farbskala).', 7000); $('#legend').hidden = true }
  if (S.mode !== 'heat') L.heat.show = false
}
// Regen und Schnee vor der Kamera
const sc = $('#sky'), sx = sc.getContext('2d'), drops = Array.from({ length: 420 }, () => [Math.random(), Math.random(), .4 + Math.random() * .6]); let skyOn = false
function rain(dt) { const c = S.wx?.code, snow = c >= 71 && c < 78 || c === 85 || c === 86, wet = c >= 51 && c < 68 || c >= 80 && c < 83 || c >= 95, on = S.on.weather && S.alt < 2500 && S.mode === 'live' && !S.shift && (snow || wet); if (!on) { if (skyOn) { sx.clearRect(0, 0, sc.width, sc.height); skyOn = false } return } skyOn = true; if (sc.width !== innerWidth) { sc.width = innerWidth; sc.height = innerHeight } sx.clearRect(0, 0, sc.width, sc.height); sx.strokeStyle = 'rgba(200,215,230,.34)'; sx.fillStyle = 'rgba(255,255,255,.8)'; sx.beginPath(); for (const d of drops) { d[1] += dt * (snow ? .16 : 1.9) * d[2]; d[0] += dt * (snow ? Math.sin(d[1] * 9 + d[2] * 9) * .03 : .04); if (d[1] > 1) { d[1] = -.05; d[0] = Math.random() } const x = d[0] * sc.width, y = d[1] * sc.height; if (snow) { sx.moveTo(x, y); sx.arc(x, y, d[2] * 2.3, 0, 7) } else { sx.moveTo(x, y); sx.lineTo(x + 1.5, y + 20 * d[2]) } } snow ? sx.fill() : sx.stroke() }

// ================= Navigation =================
async function go(lon, lat, range, pitch = -28, hd = 20) { stopFollow(); leaveHome(); setMove('orbit'); $('#card').hidden = true; const h = await heightAt(lon, lat, 12); camera.cancelFlight(); const c = C.Cartesian3.fromDegrees(lon, lat, h + Math.min(60, range * .05)); if (S.shape === '2d') camera.flyTo({ destination: C.Cartesian3.fromDegrees(lon, lat, range * 1.6), duration: 2.5 }); else camera.flyToBoundingSphere(new C.BoundingSphere(c, 0), { offset: new C.HeadingPitchRange(hd * D, pitch * D, range), duration: S.alt > 1e5 ? 4.2 : 2.6 }) }
function goto(f) {
  const p = f.properties, [lon, lat] = f.geometry.coordinates, e = p.extent, km = e ? dist(e[0], e[1], e[2], e[3]) / 1000 : 0; let r = 420, pi = -28
  if (p.type === 'country' && !e) { r = 1.6e6; pi = -70 } else if (p.type === 'country' || p.type === 'state' || p.type === 'county' && km > 60) { r = Math.max(6e4, km * 950); pi = -62 } else if (['city', 'town', 'district', 'locality', 'county'].includes(p.type) || p.osm_key === 'place') r = 1250; else if (p.osm_key === 'natural' || km > 6) r = Math.min(4e4, Math.max(5000, km * 900)); else if (km > .3) r = Math.max(420, km * 1300)
  const l = LANDMARKS.find(l => dist(l.lon, l.lat, lon, lat) < 90); setName({ n: p.name || p.street, wiki: p.name, sub: [p.city !== p.name && p.city, p.state !== p.name && p.state, p.country !== p.name && p.country].filter(Boolean).join(', '), lon, lat }); l ? go(l.lon, l.lat, l.range, -14, 35) : go(lon, lat, r, pi); wxAt.t = 0
}
let hits = [], sel = 0, sT, sN = 0; const ul = $('#hits'), qi = $('#q')
const draw = () => { ul.hidden = !hits.length; qi.setAttribute('aria-expanded', !ul.hidden); ul.innerHTML = hits.map((f, i) => { const p = f.properties; return `<li role="option" data-i="${i}" aria-selected="${i === sel}">${esc(p.name || [p.street, p.housenumber].filter(Boolean).join(' '))}<small>${esc([p.name && p.street, p.city, p.state, p.country].filter((v, k, a) => v && a.indexOf(v) === k && v !== p.name).join(', '))}</small></li>` }).join('') }
const norm = t => t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
const feat = (name, lon, lat, type, extra = {}) => ({ properties: { name, type, ...extra }, geometry: { coordinates: [lon, lat] } })
const known = t => { const q = norm(t.trim()); return [...LANDMARKS.map(l => feat(l.name, l.lon, l.lat, 'house')), ...CITIES.map(([n, x, y]) => feat(n, x, y, 'city'))].filter(f => norm(f.properties.name).includes(q)) }
async function geocode(t) { // Photon, sonst Open-Meteo, sonst eingebaute Liste
  try { const f = (await json(`https://photon.komoot.io/api/?q=${encodeURIComponent(t)}&limit=6&lang=de`, 6000)).features; if (f.length) return f } catch { }
  try { const f = (await json(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(t)}&count=6&language=de&format=json`, 8000)).results; if (f?.length) return f.map(r => feat(r.name, r.longitude, r.latitude, /^PCL/.test(r.feature_code) ? 'country' : /^PPL/.test(r.feature_code) ? 'city' : 'other', { state: r.admin1, country: r.country })) } catch { }
  return known(t)
}
async function find(t) { const n = ++sN; if (t.trim().length < 2) { hits = []; draw(); return } const f = await geocode(t); if (n === sN) { hits = f; sel = 0; draw() } }
qi.oninput = () => { clearTimeout(sT); sT = setTimeout(() => find(qi.value), 350) }
qi.onkeydown = e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : hits.length - 1)) % (hits.length || 1); draw() } else if (e.key === 'Escape') { hits = []; draw() } }
$('#search').onsubmit = async e => { e.preventDefault(); clearTimeout(sT); toast('Suche „' + qi.value.trim() + '“ …', 9000); if (!hits.length || !hits.some(f => (f.properties.name || '').toLowerCase().startsWith(qi.value.trim().toLowerCase().slice(0, 3)))) await find(qi.value); const f = hits[sel]; if (f) { toast('Flug nach ' + (f.properties.name || qi.value), 1800); goto(f); hits = []; draw(); qi.blur() } else toast('Nichts gefunden. Prüf die Schreibweise.') }
ul.onpointerdown = e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); const f = hits[+li.dataset.i]; qi.value = f.properties.name || qi.value; goto(f); hits = []; draw(); qi.blur() } }
qi.onblur = () => setTimeout(() => { hits = []; draw() }, 150)
const start = () => { const d = new Date(), sub = 180 - (d.getUTCHours() + d.getUTCMinutes() / 60) * 15, q = ((sub - 12 + 540) % 360) - 180; return [12 + Math.max(-52, Math.min(52, q)), 26] }
let spin = true; const leaveHome = () => { spin = false }
function home() { stopFollow(); setMove('orbit'); camera.flyTo({ destination: C.Cartesian3.fromDegrees(...start(), innerWidth < 760 ? 3.6e7 : 2.3e7), duration: 3 }); named = null; $('#pName').textContent = $('#where').textContent = 'Ganze Welt'; $('#pSub').textContent = 'Such einen Ort oder zoom hinein.'; $('#pWiki').textContent = '' }

// Zu Fuß und Drohne
const keys = {}, stick = { x: 0, y: 0 }; let walkH = null, look = { h: 0, p: 0 }, indoor = null
function setMove(m) {
  if (m === S.move) return; if (m !== 'orbit' && S.shape !== '3d') { toast('Zu Fuß und Drohne gehen in der Kugel-Ansicht.'); return }
  if (m !== 'orbit' && S.alt > 4e4) { toast('Such zuerst einen Ort, dann kannst du loslaufen.'); return }
  stopFollow(); leaveIndoor(); camera.cancelFlight(); const old = S.move; S.move = m; seg('#move', m); document.body.classList.toggle('moving', m !== 'orbit'); ctrl.enableInputs = m === 'orbit'; $('#stick').hidden = !(touch && m !== 'orbit'); $('#hint').hidden = m === 'orbit'
  $('#hint').textContent = touch ? 'Links laufen, rechts umsehen' : m === 'walk' ? 'WASD laufen, Umschalt rennen, Maus ziehen zum Umsehen' : 'WASD fliegen, Q und E runter und hoch, Umschalt schneller'
  if (m === 'orbit') { if (old !== 'orbit') { const g = groundUnder(); if (S.alt < 40) go(g.lon, g.lat, 260, -30, camera.heading / D) } return }
  look = { h: camera.heading, p: m === 'walk' ? .04 : Math.max(-.6, camera.pitch) }; if (m === 'walk') { const p = street(S.tgt); walkH = null; camera.setView({ destination: C.Cartesian3.fromDegrees(p.lon, p.lat, (gh(p.lon, p.lat) || 0) + 1.7), orientation: { heading: look.h = p.h ?? look.h, pitch: look.p, roll: 0 } }) }
}
function street(t) { let b = null, bd = 400; for (const r of net?.cars || []) for (let s = 0; s < r.len; s += 8) { const p = at(r, s), d = dist(p[0], p[1], t.lon, t.lat); if (d < bd && !r.br) { bd = d; const [mx, my] = metersPerDeg(p[1]), h = Math.atan2(p[3] * mx, p[4] * my), o = r.w / 2 + 1.1; b = { lon: p[0] + Math.cos(h) * o / mx, lat: p[1] - Math.sin(h) * o / my, h } } } return b || t }
function houseAt(lon, lat) { const k = Math.floor(lon2x(lon, 14)) + '/' + Math.floor(lat2y(lat, 14)); for (const t of [tiles.get(k), ...tiles.values()]) { if (!t?.foot) continue; const o = C.Matrix4.inverseTransformation(frame(t.lon, t.lat, 0), new C.Matrix4()), p = C.Matrix4.multiplyByPoint(o, C.Cartesian3.fromDegrees(lon, lat, 0), new C.Cartesian3()); if (Math.abs(p.x) > 2600 || Math.abs(p.y) > 2600) continue; for (const f of t.foot) { if (f.minh > 2) continue; const r = f.r; let c = false; for (let i = 0, j = r.length - 2; i < r.length; j = i, i += 2) if ((r[i + 1] > p.y) !== (r[j + 1] > p.y) && p.x < (r[j] - r[i]) * (p.y - r[i + 1]) / (r[j + 1] - r[i + 1]) + r[i]) c = !c; if (c) return { f, t } } if (k === Math.floor(lon2x(t.lon, 14)) + '/' + Math.floor(lat2y(t.lat, 14))) return null } return null }
addEventListener('keydown', e => { if (e.target.matches('input,select')) return; keys[e.code] = 1; if (e.code === 'Escape' && indoor) leaveIndoor(true) }); addEventListener('keyup', e => { keys[e.code] = 0 }); addEventListener('blur', () => { for (const k in keys) keys[k] = 0 })
let drag = null; const cvs = scene.canvas
cvs.addEventListener('pointerdown', e => { leaveHome(); if (S.move !== 'orbit') { drag = [e.pointerId, e.clientX, e.clientY]; cvs.setPointerCapture(e.pointerId) } }); cvs.addEventListener('wheel', leaveHome, { passive: true })
cvs.addEventListener('pointermove', e => { if (drag?.[0] === e.pointerId) { look.h -= (e.clientX - drag[1]) * .0042; look.p = Math.max(-1.5, Math.min(1.45, look.p + (e.clientY - drag[2]) * .0042)); drag[1] = e.clientX; drag[2] = e.clientY } }); for (const n of ['pointerup', 'pointercancel']) cvs.addEventListener(n, () => drag = null)
const st = $('#stick'); st.onpointerdown = e => { st.setPointerCapture(e.pointerId); st.onpointermove(e) }; st.onpointermove = e => { if (!st.hasPointerCapture(e.pointerId)) return; const b = st.getBoundingClientRect(); let x = (e.clientX - b.x) / b.width * 2 - 1, y = (e.clientY - b.y) / b.height * 2 - 1; const l = Math.max(1, Math.hypot(x, y)); stick.x = x / l; stick.y = y / l; st.firstChild.style.transform = `translate(${stick.x * 38}px,${stick.y * 38}px)` }; st.onpointerup = st.onpointercancel = () => { stick.x = stick.y = 0; st.firstChild.style.transform = '' }
function moveCam(dt) {
  if (S.move === 'orbit') return; const f = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) - stick.y, r = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0) + stick.x, fast = keys.ShiftLeft || keys.ShiftRight
  const p = camera.positionCartographic; let lon = p.longitude / D, lat = p.latitude / D, h = p.height; const [mx, my] = metersPerDeg(lat), sh = Math.sin(look.h), ch = Math.cos(look.h)
  if (indoor) { const v = 2.2 * dt, dx = (sh * f + ch * r) * v, dy = (ch * f - sh * r) * v, c = Math.cos(indoor.a), s = Math.sin(indoor.a), x = indoor.x + dx * c + dy * s, y = indoor.y - dx * s + dy * c, ok = (x, y) => x > .35 && x < 9.65 && y > .35 && y < 7.65 && !(Math.abs(x - 5.86) < .3 && !(y > 2.95 && y < 3.6 || y > 4.75 && y < 5.4)) && !(Math.abs(y - 4.26) < .3 && x > 5.6 && !(x > 8.75 && x < 9.45)); if (ok(x, indoor.y)) indoor.x = x; if (ok(indoor.x, y)) indoor.y = y; const q = C.Matrix4.multiplyByPoint(indoor.M, new C.Cartesian3(indoor.x, indoor.y, 1.62), new C.Cartesian3()); camera.setView({ destination: q, orientation: { heading: look.h, pitch: look.p, roll: 0 } }); return }
  if (S.move === 'walk') { const v = (fast ? 9 : 3.2) * dt, a = lon + (sh * f + ch * r) * v / mx, b = lat + (ch * f - sh * r) * v / my, inside = houseAt(lon, lat); if (f || r) { if (inside || !houseAt(a, b)) { lon = a; lat = b } else if (!houseAt(a, lat)) lon = a; else if (!houseAt(lon, b)) lat = b } const g = gh(lon, lat); if (g != null) walkH = walkH == null ? g : walkH + (g - walkH) * Math.min(1, dt * 9); h = (walkH ?? h - 1.7) + 1.7 + (f || r ? Math.sin(performance.now() * .011) * .025 : 0) }
  else { const v = (fast ? 90 : 22) * (1 + S.alt / 120) * dt, cp = Math.cos(look.p); lon += (sh * f * cp + ch * r) * v / mx; lat += (ch * f * cp - sh * r) * v / my; h += (Math.sin(look.p) * f + (keys.KeyE || keys.Space ? 1 : 0) - (keys.KeyQ ? 1 : 0)) * v; h = Math.max(h, (gh(lon, lat) || 0) + 2) }
  camera.setView({ destination: C.Cartesian3.fromDegrees(lon, lat, h), orientation: { heading: look.h, pitch: look.p, roll: 0 } })
}
async function enter(hit) {
  const { f, t } = hit, n = f.r.length / 2; let cx = 0, cy = 0; for (let i = 0; i < n; i++) { cx += f.r[i * 2] / n; cy += f.r[i * 2 + 1] / n } let e = 0, bl = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n, l = Math.hypot(f.r[j * 2] - f.r[i * 2], f.r[j * 2 + 1] - f.r[i * 2 + 1]); if (l > bl) { bl = l; e = i } }
  const j = (e + 1) % n, a = Math.atan2(f.r[j * 2 + 1] - f.r[e * 2 + 1], f.r[j * 2] - f.r[e * 2]), dx = Math.cos(a), dy = Math.sin(a), ex = (f.r[e * 2] + f.r[j * 2]) / 2, ey = (f.r[e * 2 + 1] + f.r[j * 2 + 1]) / 2, z = f.z0 + (f.h > 9 ? 3.35 * Math.min(3, f.h / 3.35 - 1 | 0) : .25)
  // Wohnung mit der Längsseite an die Straßenfassade setzen
  const M = C.Matrix4.multiply(frame(t.lon, t.lat, 0), C.Matrix4.fromRotationTranslation(C.Matrix3.fromRotationZ(a), new C.Cartesian3(ex - dx * 5 - dy * .3, ey - dy * 5 + dx * .3, z)), new C.Matrix4())
  setMove('walk'); if (S.move !== 'walk') return; indoor = { M, a, x: 5.1, y: 5.6, m: marks.add(await model(glb(apartment(cx * 100 | 0)), M, { shadows: C.ShadowMode.DISABLED })) }; look = { h: Math.PI / 2 - a + 2.35, p: -.14 }; ctrl.enableCollisionDetection = false; if (det.m) det.m.show = false
  $('#card').hidden = true; $('#hint').innerHTML = (touch ? 'Links laufen, rechts umsehen.' : 'WASD laufen, Maus ziehen zum Umsehen.') + ' Esc oder „Umkreisen“ zum Rausgehen'
}
function leaveIndoor() { if (!indoor) return; marks.remove(indoor.m); indoor = null; ctrl.enableCollisionDetection = true; if (det.m) det.m.show = true; if (S.move === 'walk') { S.move = 'x'; setMove('orbit') } }

// ================= Klicks =================
let camT; const card = h => { clearInterval(camT); $('#cardBody').innerHTML = h; $('#card').hidden = false }
let picked = null
new C.ScreenSpaceEventHandler(cvs).setInputAction(({ position }) => {
  if (indoor) return; const o = scene.pick(position), id = o?.id
  if (id?.cam) { const c = id.cam, src = () => c.img + (c.img.includes('?') ? '&' : '?') + 't=' + Date.now(); card(`<h2>${esc(c.n)}</h2><p class="dim">Echte Verkehrskamera, ${esc(c.src)}</p><img alt="Aktuelles Kamerabild" src="${esc(src())}">`); camT = setInterval(() => { const i = $('#cardBody img'); if (i) { const n = new Image(); n.onload = () => i.src = n.src; n.src = src() } }, 10000); return }
  if (id?.plane) return followPlane(id.plane); if (id?.city) return pickCity(id.city); if (id?.iss) return card('<h2>Internationale Raumstation</h2><p class="dim">Echte Position, rund 420 km über der Erde und etwa 27.600 km/h schnell.</p>')
  if (id?.quake) { const q = id.quake.properties; return card(`<h2>Erdbeben, Stärke ${(+q.mag).toFixed(1).replace('.', ',')}</h2><p class="dim">${esc(q.place)}, ${new Date(q.time).toLocaleString('de')}</p>`) }
  const w = scene.pickPositionSupported && S.alt < 5000 ? scene.pickPosition(position) : camera.pickEllipsoid(position); if (!w) return; const c = C.Cartographic.fromCartesian(w), lon = c.longitude / D, lat = c.latitude / D
  if (S.alt < 5000) { const d = C.Cartesian3.normalize(C.Cartesian3.subtract(w, camera.positionWC, new C.Cartesian3()), v3), i = C.Cartographic.fromCartesian(C.Cartesian3.add(w, C.Cartesian3.multiplyByScalar(d, .6, new C.Cartesian3()), new C.Cartesian3())), hit = houseAt(i.longitude / D, i.latitude / D) || houseAt(lon, lat); if (hit) { picked = hit; const fl = Math.max(1, Math.round(hit.f.h / 3.1)); card(`<h2 id="addr">Haus</h2><p class="dim">${Math.round(hit.f.h)} m hoch, etwa ${fl} ${fl > 1 ? 'Stockwerke' : 'Stockwerk'}, ${Math.round(hit.f.area).toLocaleString('de')} m² Grundfläche</p><button class="pill on" data-act="enter">Reingehen</button>`); json(`https://photon.komoot.io/reverse?lat=${lat.toFixed(6)}&lon=${lon.toFixed(6)}&lang=de`).then(j => { const p = j.features[0]?.properties, e = $('#addr'); if (p && e && picked === hit) e.textContent = p.name || [p.street, p.housenumber].filter(Boolean).join(' ') || 'Haus' }).catch(() => { }) } }
  else if (S.mode === 'heat') { json(`https://api.open-meteo.com/v1/forecast?latitude=${lat.toFixed(2)}&longitude=${lon.toFixed(2)}&current=temperature_2m`).then(j => toast(`${Math.round(j.current.temperature_2m)} °C an diesem Punkt`)).catch(() => toast('Für diesen Punkt kommt gerade kein Wert.')) }
}, C.ScreenSpaceEventType.LEFT_CLICK)
const pickCity = ([n, x, y]) => { setName({ n, sub: '', lon: x, lat: y }); wxAt.t = 0; go(x, y, 1250) }
$('#card').onclick = e => { const a = e.target.dataset; if ('close' in a) { $('#card').hidden = true; clearInterval(camT) } if (a.act === 'enter') enter(picked); if (a.act === 'unfollow') { stopFollow(); $('#card').hidden = true } }

// ================= Bedienung =================
const seg = (s, v) => $$(s + ' button').forEach(b => { b.classList.toggle('on', b.dataset.v === v); b.setAttribute('aria-pressed', b.dataset.v === v) })
const onSeg = (s, f) => { $(s).onclick = e => { const v = e.target.dataset.v; if (v) f(v) } }
onSeg('#mode', v => { S.mode = v; seg('#mode', v); $('#legend').hidden = v !== 'heat'; if (v === 'heat') { heat(); if (S.alt < 3e5) toast('Für die Wärmekarte am besten weit herauszoomen.') } else if (L.heat) L.heat.show = false; light() })
onSeg('#shape', v => { if (v === S.shape) return; setMove('orbit'); stopFollow(); const g = S.tgt, a = S.alt; S.shape = v; seg('#shape', v); updateTiles(); spawnReset(); v === '3d' ? scene.morphTo3D(1.6) : v === 'cv' ? scene.morphToColumbusView(1.6) : scene.morphTo2D(1.6); const off = scene.morphComplete.addEventListener(() => { off(); setTimeout(() => { if (a < 2e6) go(g.lon, g.lat, Math.max(600, a * 1.6), -35); else if (v !== '3d') camera.flyTo({ destination: C.Cartesian3.fromDegrees(10, v === 'cv' ? -38 : 12, v === 'cv' ? 1.9e7 : 2.8e7), orientation: v === 'cv' ? { heading: 0, pitch: -62 * D, roll: 0 } : undefined, duration: 1.2 }); else home() }, 60) }) })
onSeg('#move', setMove)
$('#shift').oninput = e => { S.shift = +e.target.value; $('#now').classList.toggle('on', !S.shift); shiftText(); light() }
$('#now').onclick = () => { S.shift = 0; $('#shift').value = 0; $('#now').classList.add('on'); shiftText(); light() }
const hm = d => new Intl.DateTimeFormat('de', { timeZone: S.tz || undefined, hour: '2-digit', minute: '2-digit' }).format(d), shiftText = () => $('#shiftOut').textContent = S.shift ? hm(nowD()) + ' dort' : 'Echtzeit'
$('#home').onclick = home; $('#layersBtn').onclick = () => { const l = $('#layers'); l.hidden = !l.hidden; $('#layersBtn').setAttribute('aria-expanded', !l.hidden); $$('.panel.open').forEach(p => p.classList.remove('open')) }
$$('[data-panel]').forEach(b => b.onclick = () => { const p = $('#' + b.dataset.panel), o = p.classList.contains('open'); $$('.panel.open').forEach(q => q.classList.remove('open')); $('#layers').hidden = true; if (!o) p.classList.add('open') })
cvs.addEventListener('pointerdown', () => { $$('.panel.open').forEach(p => p.classList.remove('open')); $('#layers').hidden = true; $('#layersBtn').setAttribute('aria-expanded', false) })
$$('[data-l]').forEach(c => c.onchange = () => { const k = c.dataset.l; S.on[k] = +c.checked; if (k === 'houses') { tiles.forEach(t => t.models?.forEach(m => m.show = c.checked)); updateTiles() } if (k === 'flights') updatePlanes(); if (k === 'quakes') qk.show = c.checked; if (k === 'labels') labs.show = c.checked; if (k === 'cams') { camKey = ''; updateCams() } light() })
$('#quality').value = S.q; $('#quality').onchange = e => { setQuality(e.target.value); light(); updateTiles() }
for (const id of ['#flights', '#quakes']) { const f = e => { const r = e.target.closest('tr'); if (!r || e.type === 'keydown' && e.key !== 'Enter') return; r.dataset.hex ? followPlane(r.dataset.hex) : r.dataset.lon && go(+r.dataset.lon, +r.dataset.lat, 2e5, -50) }; $(id).onclick = f; $(id).onkeydown = f }
$('#marks').innerHTML = LANDMARKS.map(l => `<button data-id="${l.id}">${l.name}</button>`).join(''); $('#marks').onclick = e => { const l = LANDMARKS.find(q => q.id === e.target.dataset.id); if (l) { setName({ n: l.name, sub: '', lon: l.lon, lat: l.lat }); wxAt.t = 0; go(l.lon, l.lat, l.range, -14, 35); $$('.panel.open').forEach(p => p.classList.remove('open')) } }
async function photo(type, key, quiet) { try { if (type === 'ion') C.Ion.defaultAccessToken = key; else C.GoogleMaps.defaultApiKey = key; const t = type === 'ion' ? await C.Cesium3DTileset.fromIonAssetId(2275207, { showCreditsOnScreen: true }) : await C.createGooglePhotorealistic3DTileset(); S.photo && scene.primitives.remove(S.photo); S.photo = scene.primitives.add(t); globe.show = false; store.set('pk', JSON.stringify([type, key])); updateTiles(); spawnReset(); toast('Fotorealistische Städte sind an.') } catch (e) { console.warn(e); if (!quiet) toast('Der Schlüssel wurde abgelehnt. Prüf ihn und ob 3D-Kacheln dafür freigeschaltet sind.', 6000) } }
$('#photo').onsubmit = e => { e.preventDefault(); const k = $('#key').value.trim(); k ? photo($('#keyType').value, k) : toast('Füg zuerst einen Schlüssel ein.') }
$('#keyOff').onclick = () => { store.set('pk', null); $('#key').value = ''; if (S.photo) { scene.primitives.remove(S.photo); S.photo = null } globe.show = true; updateTiles() }

// Auflösung folgt der Leistung des Geräts, damit es flüssig bleibt
let ema = 30, adT = 0; scene.postRender.addEventListener(() => { const n = performance.now(); ema += (Math.min(300, n - (adapt.l || n)) - ema) * .05; adapt.l = n })
function adapt(n) { if (document.body.dataset.t || document.hidden || n - adT < 4000) return; adT = n; const f = ema > 48 ? .88 : ema < 20 ? 1.08 : 1, k = Math.max(.55, Math.min(1, S.scale * f)); if (Math.abs(k - S.scale) < .01) return; S.scale = k; viewer.resolutionScale = Math.min(1, Q().res / (devicePixelRatio || 1)) * k }

// ================= Hauptschleife =================
let last = performance.now(), lastS = 0, lastP = -1e9, lastT = 0
scene.preUpdate.addEventListener(() => {
  const n = performance.now(), dt = Math.min(.1, (n - last) / 1000); last = n; setU('u_time', n / 1000 % 3600)
  if (scene.mode === C.SceneMode.MORPHING) return; if (spin && S.shape === '3d') camera.rotate(C.Cartesian3.UNIT_Z, -dt * .018)
  moveCam(dt); drive(dt); flyPlanes(); rain(dt)
  if (n - lastS > 400) { lastS = n; measure(); light(); marksVisible(); updateTiles(); updateProps(); updateGrass(); updateDetail(); adapt(n); updateMarks(); if (netDirty) buildNet(); spawn(); updateCams(); weather() }
  if (n - lastP > 12000 && !spin) { lastP = n; updatePlanes(); iss() } if (n - lastT > 1000) { lastT = n; const d = nowD(); $('#time').textContent = hm(d); $('#date').textContent = new Intl.DateTimeFormat('de', { timeZone: S.tz || undefined, weekday: 'short', day: 'numeric', month: 'long' }).format(d); $('#pTime').textContent = hm(d); if (S.shift) shiftText() }
})
scene.renderError.addEventListener((_, e) => { console.error(e); toast('Die 3D-Anzeige ist abgestürzt. Lad die Seite neu und wähl unter Ebenen „Schnell“.', 20000) })
setQuality(S.q); $$('.seg button').forEach(b => b.setAttribute('aria-pressed', b.classList.contains('on')))
camera.setView({ destination: C.Cartesian3.fromDegrees(...start(), innerWidth < 760 ? 3.6e7 : 2.3e7) }); measure(); light(); quakes(); setInterval(quakes, 3e5)
const pk = JSON.parse(store.get('pk') || 'null'); if (pk) photo(...pk, true)
const jump = (lon, lat, range, pitch, hd, h = 0) => { leaveHome(); camera.lookAt(C.Cartesian3.fromDegrees(lon, lat, h), new C.HeadingPitchRange(hd * D, pitch * D, range)); camera.lookAtTransform(C.Matrix4.IDENTITY); measure(); wxAt.t = 0 }
window.__app = { QUAL, gr, props, jump, S, viewer, go, goto, tiles, actors, planes, setMove, enter, houseAt, light, measure, jobs, get cams() { return cams }, get det() { return det } }
