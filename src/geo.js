// Geodäsie, Höhenmodell und Vektorkacheln – läuft im Hauptthread und im Worker.
import { VectorTile } from '@mapbox/vector-tile'
import { PbfReader } from 'pbf'

export const D = Math.PI / 180
const A = 6378137, E2 = 0.00669437999014

export function ecef(lon, lat, h) {
  const s = Math.sin(lat * D), c = Math.cos(lat * D), N = A / Math.sqrt(1 - E2 * s * s)
  return [(N + h) * c * Math.cos(lon * D), (N + h) * c * Math.sin(lon * D), (N * (1 - E2) + h) * s]
}
// Liefert eine Funktion lon/lat → lokale Ost/Nord/Hoch-Meter (inklusive Erdkrümmung)
export function enuFrame(lon0, lat0) {
  const o = ecef(lon0, lat0, 0), sl = Math.sin(lon0 * D), cl = Math.cos(lon0 * D), sp = Math.sin(lat0 * D), cp = Math.cos(lat0 * D)
  return (lon, lat, h = 0) => {
    const p = ecef(lon, lat, h), x = p[0] - o[0], y = p[1] - o[1], z = p[2] - o[2]
    return [-sl * x + cl * y, -sp * cl * x - sp * sl * y + cp * z, cp * cl * x + cp * sl * y + sp * z]
  }
}
export const lon2x = (lon, z) => (lon + 180) / 360 * 2 ** z
export const lat2y = (lat, z) => (1 - Math.asinh(Math.tan(lat * D)) / Math.PI) / 2 * 2 ** z
export const x2lon = (x, z) => x / 2 ** z * 360 - 180
export const y2lat = (y, z) => Math.atan(Math.sinh(Math.PI * (1 - 2 * y / 2 ** z))) / D
export const metersPerDeg = lat => [111320 * Math.cos(lat * D), 110574]
export function dist(lon1, lat1, lon2, lat2) {
  const [mx, my] = metersPerDeg((lat1 + lat2) / 2)
  return Math.hypot((lon2 - lon1) * mx, (lat2 - lat1) * my)
}
export function rng(seed) {
  let a = seed >>> 0
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

function lru(max) {
  const m = new Map()
  return {
    get(k) { const v = m.get(k); if (v) { m.delete(k); m.set(k, v) } return v },
    set(k, v) { m.set(k, v); if (m.size > max) m.delete(m.keys().next().value) },
    del(k) { m.delete(k) },
  }
}

// ---------- Höhen (AWS Terrain Tiles, Terrarium-Kodierung) ----------
const dems = lru(140)
// Gebiete, die wirklich unter dem Meeresspiegel liegen
const LOW = [[35, 30, 36, 33.2], [46, 36, 55.5, 48.5], [-117.4, 35.5, -116, 37], [88, 42, 90.5, 43.5], [40, 11, 42, 15], [26, 28.5, 29, 30.5], [-116.3, 32.4, -115, 34]]
const isLow = (lon, lat) => LOW.some(b => lon > b[0] && lat > b[1] && lon < b[2] && lat < b[3])

export function demTile(z, x, y) {
  const k = z + '/' + x + '/' + y
  let p = dems.get(k)
  if (!p) {
    p = (async () => {
      const r = await fetch(`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${k}.png`, { signal: AbortSignal.timeout(20000) })
      if (!r.ok) throw new Error('dem ' + r.status)
      const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })
      const c = new OffscreenCanvas(256, 256), g = c.getContext('2d', { willReadFrequently: true })
      g.drawImage(bmp, 0, 0)
      const d = g.getImageData(0, 0, 256, 256).data, o = new Float32Array(65536)
      const low = isLow(x2lon(x + .5, z), y2lat(y + .5, z)) && z > 3
      for (let i = 0; i < 65536; i++) {
        const h = d[i * 4] * 256 + d[i * 4 + 1] + d[i * 4 + 2] / 256 - 32768
        o[i] = low ? h : Math.max(h, -4)
      }
      return o
    })()
    p.catch(() => dems.del(k))
    dems.set(k, p)
  }
  return p
}
export function demAt(t, fx, fy) { // fx, fy in 0..1 innerhalb der Kachel
  const px = Math.min(254.999, Math.max(0, fx * 256 - .5)), py = Math.min(254.999, Math.max(0, fy * 256 - .5))
  const i = px | 0, j = py | 0, u = px - i, v = py - j, k = j * 256 + i
  return (t[k] * (1 - u) + t[k + 1] * u) * (1 - v) + (t[k + 256] * (1 - u) + t[k + 257] * u) * v
}
export async function heightAt(lon, lat, z = 14) {
  try {
    const x = lon2x(lon, z), y = lat2y(lat, z)
    return demAt(await demTile(z, Math.floor(x), Math.floor(y)), x % 1, y % 1)
  } catch { return 0 }
}

// ---------- Vektorkacheln (OpenFreeMap / OpenStreetMap) ----------
let tileUrl
const vts = lru(40)
export function vectorTile(x, y) {
  const k = x + '/' + y
  let p = vts.get(k)
  if (!p) {
    p = (async () => {
      tileUrl ??= fetch('https://tiles.openfreemap.org/planet').then(r => r.json()).then(j => j.tiles[0]).catch(e => { tileUrl = undefined; throw e })
      const u = (await tileUrl).replace('{z}', 14).replace('{x}', x).replace('{y}', y)
      const r = await fetch(u, { signal: AbortSignal.timeout(20000) })
      if (r.status === 204 || r.status === 404) return { layers: {} }
      if (!r.ok) throw new Error('vt ' + r.status)
      const b = new Uint8Array(await r.arrayBuffer())
      return b.length ? new VectorTile(new PbfReader(b)) : { layers: {} }
    })()
    p.catch(() => vts.del(k))
    vts.set(k, p)
  }
  return p
}
export const ROAD_W = { motorway: 11.5, trunk: 11, primary: 11, secondary: 9.5, tertiary: 8.5, minor: 6.2, busway: 6.5, service: 3.8, track: 2.6, path: 2.2, pedestrian: 5 }
export function roadWidth(p) {
  let w = p.subclass === 'pedestrian' ? 5 : ROAD_W[p.class]
  if (w && p.ramp) w = 5.5
  else if (w && p.oneway && !['motorway', 'trunk', 'path', 'service'].includes(p.class)) w *= .78
  return w
}
