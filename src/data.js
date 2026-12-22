// Offene Weltdaten: Overture (Häuser, Bäume, Laternen, Bänke …), Baumhöhen 1 m (Meta/WRI), Luftbild als Bodenklassifikation.
import { PMTiles } from 'pmtiles'
import { VectorTile } from '@mapbox/vector-tile'
import { PbfReader } from 'pbf'
import { fromUrl } from 'geotiff'

const lru = max => { const m = new Map(); return (k, f) => { let v = m.get(k); if (v) { m.delete(k); m.set(k, v); return v } v = f(); v.catch(() => m.delete(k)); m.set(k, v); if (m.size > max) m.delete(m.keys().next().value); return v } }
const quick = (p, ms, what) => Promise.race([p, new Promise((_, n) => setTimeout(() => n(new Error('Zeit: ' + what)), ms))])

// Overture veröffentlicht monatlich neu und löscht alte Stände, deshalb den neuesten nachschlagen
let rel
const release = () => rel ??= quick(fetch('https://stac.overturemaps.org/catalog.json').then(r => { if (!r.ok) throw new Error('Overture ' + r.status); return r.json() }), 8000, 'Overture').then(j => j.links.map(l => /(\d{4}-\d\d-\d\d\.\d+)\/catalog\.json/.exec(l.href || '')?.[1]).filter(Boolean).sort().pop()).catch(() => '2026-12-16.0')
const arch = {}, ovc = lru(10)
export const overture = (theme, z, x, y) => ovc(theme + z + '/' + x + '/' + y, async () => {
  const r = await release(); arch[theme] ??= new PMTiles(`https://tiles.overturemaps.org/${r}/${theme}.pmtiles`)
  const d = await quick(arch[theme].getZxy(z, x, y), 25000, theme)
  return d ? new VectorTile(new PbfReader(new Uint8Array(d.data))) : { layers: {} }
})

// Baumhöhen: Web-Mercator-GeoTIFF je z10-Kachel; eine z14-Kachel sind genau 2048 × 2048 Pixel
const tifs = lru(4)
export async function canopy(x, y, coarse) {
  const X = x >> 4, Y = y >> 4; let q = ''; for (let i = 9; i >= 0; i--) q += (X >> i & 1) + 2 * (Y >> i & 1)
  const t = await tifs(q, async () => {
    const u = new URL(`/api/chm/${q}.tif`, self.location.origin).href
    const p = await quick(fetch(u, { headers: { range: 'bytes=0-15' } }), 9000, 'Baumhöhen'); if (p.status !== 206) { p.body?.cancel(); throw new Error('Baumhöhen ' + p.status) }
    await p.arrayBuffer(); return quick(fromUrl(u, { allowFullFile: false }), 15000, 'Baumhöhen')
  })
  const n = coarse ? 1024 : 2048, g = await quick(t.getImage(coarse ? 2 : 0), 15000, 'Baumhöhen'), ox = (x - X * 16) * n, oy = (y - Y * 16) * n
  const [d] = await quick(g.readRasters({ window: [ox, oy, ox + n, oy + n], samples: [0] }), 25000, 'Baumhöhen')
  return { n, d }
}

// Luftbild nur zum Erkennen: Wo ist es grün? (0..255 je ~1,4 m). Das Foto selbst wird nicht gezeigt.
export async function greenness(x, y) {
  const c = new OffscreenCanvas(1024, 1024), g = c.getContext('2d', { willReadFrequently: true }); let ok = 0
  await Promise.all(Array.from({ length: 16 }, async (_, i) => { const a = i & 3, b = i >> 2; try { const r = await quick(fetch(`https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/16/${y * 4 + b}/${x * 4 + a}`), 12000, 'Luftbild'); g.drawImage(await createImageBitmap(await r.blob()), a * 256, b * 256); ok++ } catch { } }))
  if (!ok) return null
  const p = g.getImageData(0, 0, 1024, 1024).data, o = new Uint8ClampedArray(1 << 20)
  for (let i = 0; i < 1 << 20; i++) { const r = p[i * 4], G = p[i * 4 + 1], b = p[i * 4 + 2], s = r + G + b + 30; o[i] = 128 + ((2 * G - r - b) / s - .035) * 2600 }
  return o
}
export const tagsOf = p => { try { return JSON.parse(p.source_tags || '{}') } catch { return {} } }
