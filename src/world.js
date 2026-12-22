// Liest alle offenen Daten einer z14-Kachel und macht daraus Häuser, Straßen, Bodenarten.
import { classifyRings } from '@mapbox/vector-tile'
import { REG, region, area2, clean } from './houses.js'
import { vectorTile, demTile, demAt, enuFrame, x2lon, y2lat, dist, rng, roadWidth, metersPerDeg } from './geo.js'
import { overture, canopy, greenness, tagsOf } from './data.js'
import { LANDMARKS } from './places.js'

export const Z = 14, N = 2048 // Raster der Bodenmasken
const css = new OffscreenCanvas(1, 1).getContext('2d')
const colour = s => { if (!s) return; css.fillStyle = '#010203'; css.fillStyle = String(s).trim().toLowerCase().replace(/_/g, ''); const c = css.fillStyle; return c === '#010203' || c[0] !== '#' ? undefined : [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16)) }
const soft = p => p.catch(e => { console.info('Daten fehlen:', e.message); return null })
const parsed = new Map()
export function parse(x, y, low) {
  const key = x + '/' + y; let t = parsed.get(key); if (t) { parsed.delete(key); parsed.set(key, t); return t }
  t = read(x, y, low); parsed.set(key, t); t.catch(() => parsed.delete(key)); if (parsed.size > (low ? 5 : 9)) parsed.delete(parsed.keys().next().value); return t
}
async function read(x, y, low) {
  const [vt, dem, ob, base, green] = await Promise.all([vectorTile(x, y), demTile(Z, x, y).catch(() => new Float32Array(65536)), soft(overture('buildings', Z, x, y)), soft(overture('base', 13, x >> 1, y >> 1)), soft(greenness(x, y))])
  const lon0 = x2lon(x + .5, Z), lat0 = y2lat(y + .5, Z), enu = enuFrame(lon0, lat0), reg = region(lon0, lat0), mpu = metersPerDeg(lat0)[0] * 360 / 2 ** Z / 4096
  const ll = p => [x2lon(x + p.x / 4096, Z), y2lat(y + p.y / 4096, Z)], z = p => demAt(dem, p.x / 4096, p.y / 4096)
  const at = (px, py, dz = 0) => { const q = { x: px, y: py }; return enu(...ll(q), z(q) + dz) }
  const t = { x, y, vt, dem, lon0, lat0, enu, reg, ll, z, at, mpu, green, low }
  // Alle Flächen, Linien und Punkte der Overture-Kachel z13 auf diese z14-Kachel umrechnen
  t.feat = []; const cx = (x & 1) * 4096, cy = (y & 1) * 4096
  if (base) for (const ln of ['infrastructure', 'land', 'land_use', 'water']) {
    const L = base.layers[ln]; if (!L) continue
    for (let i = 0; i < L.length; i++) {
      const f = L.feature(i), g = f.loadGeometry(); let a = 1e9, b = -1e9, c = 1e9, d = -1e9
      const G = g.map(r => r.map(q => { const X = q.x * 2 - cx, Y = q.y * 2 - cy; if (X < a) a = X; if (X > b) b = X; if (Y < c) c = Y; if (Y > d) d = Y; return { x: X, y: Y } }))
      if (b < -60 || d < -60 || a > 4156 || c > 4156) continue
      t.feat.push({ ln, type: f.type, k: f.properties.class, sub: f.properties.subtype, p: f.properties, g: G, bb: [a, c, b, d] })
    }
  }
  t.base = !!base
  houses(t, ob); masks(t)
  t.canopy = low === 2 ? null : await soft(canopy(x, y, !!low))
  return t
}

function houses(t, ob) {
  const { vt, reg, lon0, lat0, ll, z, enu } = t, marks = LANDMARKS.filter(l => l.r && dist(l.lon, l.lat, lon0, lat0) < 4000), src = []
  const O = ob?.layers.building, P = ob?.layers.building_part, F = vt.layers.building
  if (O && O.length >= (F?.length || 0) * .4) {
    const parts = new Set(); if (P) for (let i = 0; i < P.length; i++) parts.add(P.feature(i).properties.building_id)
    for (const L of [O, P]) if (L) for (let i = 0; i < L.length; i++) {
      const f = L.feature(i), p = f.properties; if (p.is_underground) continue
      const fl = p.num_floors, h = p.height ?? (fl ? fl * (fl > 3 ? 3.25 : 3) + (p.roof_shape && p.roof_shape !== 'flat' ? 2.5 : .6) : undefined)
      src.push({ rs: f.loadGeometry(), solid: L === P || !(p.has_parts && parts.has(p.id)), h, minh: p.min_height ?? (p.min_floor ? p.min_floor * 3.2 : 0), floors: fl, fcol: colour(p.facade_color), fmat: p.facade_material, rshape: p.roof_shape, rcol: colour(p.roof_color), rmat: p.roof_material, rh: p.roof_height, cls: p.class, sub: p.subtype })
    }
  } else if (F) for (let i = 0; i < F.length; i++) { const f = F.feature(i), p = f.properties; if (p.hide_3d) continue; src.push({ rs: f.loadGeometry(), solid: true, h: p.render_height > 5 ? p.render_height : undefined, minh: p.render_min_height || 0, fcol: colour(p.colour) }) }
  const polys = []; t.foot = []
  for (const s of src) for (const rs of classifyRings(s.rs)) {
    if (s.solid && s.minh < 2.5 && s.cls !== 'roof') t.foot.push(rs)
    if (!s.solid) continue
    let cx = 0, cy = 0; for (const q of rs[0]) { cx += q.x; cy += q.y } cx /= rs[0].length; cy /= rs[0].length
    if (cx < 0 || cy < 0 || cx >= 4096 || cy >= 4096) continue
    const c = ll({ x: cx, y: cy }); if (marks.some(l => dist(l.lon, l.lat, ...c) < l.r)) continue
    polys.push([s, rs, c])
  }
  const known = polys.map(q => q[0].h).filter(h => h > 7).sort((a, b) => a - b), dense = polys.length > 1500 ? 1 : polys.length > 500 ? .8 : .6
  const typ = known.length > 12 ? Math.min(28, Math.max(6, (known[known.length >> 1] + reg.h) / 2)) : reg.h * dense, out = []
  for (const [p, rs, c] of polys) {
    const conv = r => clean(r.slice(0, -1).map(q => { const e = enu(...ll(q)); return [e[0], e[1]] })), ring = conv(rs[0]); if (ring.length < 3) continue
    if (area2(ring) < 0) ring.reverse()
    const holes = rs.slice(1).map(conv).filter(r => r.length > 2 && Math.abs(area2(r)) > 4).map(r => area2(r) > 0 ? r.reverse() : r)
    const area = area2(ring), seed = Math.floor(rng((c[0] * 1e6 | 0) ^ (c[1] * 1e6 | 0) * 31)() * 1000) / 1024, R = rng(seed * 4e9); if (area < 4) continue
    let gz = 1e9; for (const q of rs[0]) gz = Math.min(gz, z(q)); gz += enu(...c)[2]
    const guess = p.h == null; let h = p.h
    if (guess) h = /garage|shed|carport|kiosk/.test(p.cls) ? 2.7 : p.cls === 'roof' ? 4 : area < 35 ? 2.9 : /^(house|detached|semidetached_house|bungalow|terrace)$/.test(p.cls) ? 6 + R() * 2.4 : area < 90 ? Math.min(typ, 5.5 + R() * 2.5) : area < 230 && typ < 13 ? 6.5 + R() * 3 : /industrial|warehouse/.test(p.cls) ? 8 + R() * 3 : typ * (.82 + R() * .36)
    const minh = Math.min(p.minh, h - .5)
    let st = reg.st[R() * reg.st.length | 0]; const small = area < 260 && h < 11
    if (small && st === 4) st = 0
    if (small && reg.house && R() < .7) st = reg.house
    if (h > 55) st = R() < .6 ? 3 : 4; else if (h > 34 && R() < .5) st = 4
    if (p.fmat === 'glass') st = 3; else if (p.fmat === 'brick') st = 1; else if (p.fmat === 'plaster' && st === 1) st = 0; else if (/concrete|cement/.test(p.fmat) && h > 12) st = 4; else if (p.fmat === 'wood') st = 5
    let wc = reg.wc[R() * reg.wc.length | 0]; const j = .93 + R() * .12; wc = wc.map(v => Math.min(255, v * j))
    if (st === 1 && reg.st[0] !== 1) wc = [[158, 98, 76], [172, 122, 90], [146, 84, 66]][R() * 3 | 0]
    if (st === 3) wc = [[120, 146, 160], [96, 118, 128], [140, 150, 156], [110, 130, 124]][R() * 4 | 0]
    if (st === 4 && h > 34) wc = [[196, 194, 188], [170, 168, 162], [204, 196, 182]][R() * 3 | 0]
    if (st === 5) wc = [[226, 226, 220], [174, 190, 196], [208, 196, 168], [150, 162, 146]][R() * 4 | 0]
    if (p.fcol) wc = p.fcol
    const rc = p.rcol || reg.rc[R() * reg.rc.length | 0]; let roof = 'flat'
    if (p.rshape) roof = p.rshape === 'gabled' && ring.length === 4 ? 'gable' : p.rshape === 'mansard' ? 'mansard' : p.rshape === 'flat' ? 'flat' : 'hip'
    else if (minh < .1 && h < 34 && area < 2500 && !(guess && area < 35)) {
      if (small && ring.length === 4 && reg !== REG.arid) roof = 'gable'
      else if (R() < Math.max(reg.pitched, small && reg !== REG.arid ? .8 : 0)) roof = small && reg.roof === 'mansard' ? 'hip' : reg.roof
    }
    out.push({ ring, holes, z0: gz, h, minh, st, seed, wc, rc, roof, area, lon: c[0], lat: c[1], guess, floors: p.floors, fcol: p.fcol, fmat: p.fmat, rshape: p.rshape, rcol: p.rcol, rmat: p.rmat, rh: p.rh, cls: p.cls, sub: p.sub })
  }
  t.houses = out; t.urban = out.length > 250
}

// ---------- Straßen mit echter Breite und Bodenmasken ----------
const PARKS = new Set(['minor', 'tertiary', 'secondary'])
function masks(t) {
  const { vt, mpu } = t, k = N / 4096, cv = () => { const c = new OffscreenCanvas(N, N), g = c.getContext('2d', { willReadFrequently: true }); g.globalCompositeOperation = 'lighter'; g.lineJoin = 'round'; return g }
  const A = cv(), B = cv(), fill = (g, rs, c) => { g.fillStyle = c; g.beginPath(); for (const r of rs) { r.forEach((p, i) => i ? g.lineTo(p.x * k, p.y * k) : g.moveTo(p.x * k, p.y * k)); g.closePath() } g.fill('evenodd') }
  for (const rs of t.foot) fill(A, rs, '#f00')
  let d = A.getImageData(0, 0, N, N).data; const solid = (px, py) => { const i = px * k | 0, j = py * k | 0; return i >= 0 && j >= 0 && i < N && j < N && d[(j * N + i) * 4] > 110 }
  t.roads = []; const L = vt.layers.transportation
  if (L) for (let i = 0; i < L.length; i++) {
    const f = L.feature(i), p = f.properties; if (f.type !== 2 || p.brunnel === 'tunnel') continue
    let w0 = roadWidth(p); if (!w0) continue
    const car = !['path', 'track'].includes(p.class), walk = car && !['motorway', 'trunk', 'service', 'busway'].includes(p.class)
    for (const l of f.loadGeometry()) {
      if (l.length < 2) continue; let w = w0; const side = [[], []]
      if (walk) { // Abstand zur Hausflucht links und rechts messen
        for (let i = 0; i + 1 < l.length; i++) { const a = l[i], b = l[i + 1], n = Math.hypot(b.x - a.x, b.y - a.y) * mpu; if (n < 4) continue; const ux = (b.x - a.x) * mpu / n, uy = (b.y - a.y) * mpu / n; for (let s = 2; s < n; s += 6) for (const q of [0, 1]) { let o = 1; const e = q ? 1 : -1; while (o < 14 && !solid(a.x + (ux * s - uy * e * o) / mpu, a.y + (uy * s + ux * e * o) / mpu)) o += .8; side[q].push(o) } }
        for (const s of side) s.sort((a, b) => a - b)
      }
      const cl = side.map(s => s.length ? s[s.length * .25 | 0] : 9), c = Math.min(...cl)
      if (walk && t.urban && PARKS.has(p.class) && c > 6.2) w = p.oneway ? 7.4 : p.class === 'minor' ? 9 : w0 + 3.6
      if (walk) w = Math.max(2.6, Math.min(w, 2 * (c - 1)))
      const pw = walk ? Math.max(.6, Math.min(4.2, c - w / 2 + .3)) : 0
      let a = 1e9, b = -1e9, y0 = 1e9, y1 = -1e9; for (const q of l) { a = Math.min(a, q.x); b = Math.max(b, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y) }
      t.roads.push({ p, w, l, car, walk, pw, br: p.brunnel === 'bridge', park: walk && t.urban && PARKS.has(p.class) && c > 6.2 && w > 6.8, bb: [a, y0, b, y1] })
    }
  }
  for (const r of t.roads) if (!r.br) { A.strokeStyle = r.car ? '#0f0' : '#090'; A.lineWidth = Math.max(1, r.w / mpu * k); A.lineCap = 'round'; A.beginPath(); r.l.forEach((p, i) => i ? A.lineTo(p.x * k, p.y * k) : A.moveTo(p.x * k, p.y * k)); A.stroke() }
  const W = vt.layers.water; if (W) for (let i = 0; i < W.length; i++) fill(A, W.feature(i).loadGeometry(), '#00f')
  t.maskA = A.getImageData(0, 0, N, N).data
  const LC = vt.layers.landcover; if (LC) for (let i = 0; i < LC.length; i++) { const f = LC.feature(i), c = f.properties.class, g = f.loadGeometry(); if (c === 'grass') fill(B, g, '#c00'); else if (c === 'wood') fill(B, g, '#0c0'); else if (c === 'sand') fill(B, g, '#00f') }
  for (const f of t.feat) if (f.type === 3) {
    if (/^(grass|grassland|garden|meadow|village_green|recreation_ground|golf|fairway|dog_park)$/.test(f.k)) fill(B, f.g, '#c00'); else if (/^(wood|forest)$/.test(f.k)) fill(B, f.g, '#0c0')
    else if (/^(playground|pitch|plaza|pedestrian|parking|sand|beach|track|railway|flowerbed)$/.test(f.k)) fill(B, f.g, '#00f')
  }
  t.maskB = B.getImageData(0, 0, N, N).data
  // Rasenmaske 0..255: kartierte Flächen, sonst das, was im Luftbild grün ist
  const M = 1024, gm = new Uint8ClampedArray(M * M), G = t.green
  for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) { const q = (j * 2 * N + i * 2) * 4, g = G ? G[j * M + i] : 110, b = t.maskB; gm[j * M + i] = b[q + 2] > 120 ? 0 : b[q] > 90 ? 175 + g * .4 : b[q + 1] > 90 ? 150 : t.urban ? (g - 128) * 2.2 : G ? 40 + g : 200 }
  t.grass = gm
  const cell = (m, ch) => (px, py) => { const i = px * k | 0, j = py * k | 0; return i < 0 || j < 0 || i >= N || j >= N ? 0 : m[(j * N + i) * 4 + ch] }
  t.isHouse = cell(t.maskA, 0); t.isRoad = cell(t.maskA, 1); t.isWater = cell(t.maskA, 2); t.isWood = cell(t.maskB, 1); t.isPaved = cell(t.maskB, 2)
  t.isGrass = (px, py) => { const i = px >> 2, j = py >> 2; return i < 0 || j < 0 || i >= M || j >= M ? 0 : gm[j * M + i] }
  t.free = (px, py) => px >= 0 && py >= 0 && px < 4096 && py < 4096 && t.isHouse(px, py) < 110 && t.isRoad(px, py) < 60 && t.isWater(px, py) < 110
  // Schnelle Suche nach der nächsten Straße
  const grid = new Map(), S = 64
  t.roads.forEach(r => { for (let i = 0; i + 1 < r.l.length; i++) { const a = r.l[i], b = r.l[i + 1], n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / 40)), seen = new Set(); for (let s = 0; s <= n; s++) { const q = Math.floor((a.x + (b.x - a.x) * s / n) / S) + ',' + Math.floor((a.y + (b.y - a.y) * s / n) / S); if (seen.has(q)) continue; seen.add(q); let e = grid.get(q); if (!e) grid.set(q, e = []); e.push([r, a, b]) } } })
  t.near = (px, py, ok = () => true) => {
    let best = null; const X = Math.floor(px / S), Y = Math.floor(py / S)
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [r, a, b] of grid.get((X + i) + ',' + (Y + j)) || []) { if (!ok(r)) continue; const dx = b.x - a.x, dy = b.y - a.y, f = Math.max(0, Math.min(1, ((px - a.x) * dx + (py - a.y) * dy) / (dx * dx + dy * dy || 1))), qx = a.x + dx * f, qy = a.y + dy * f, e = Math.hypot(px - qx, py - qy) * mpu; if (!best || e < best.d) best = { d: e, r, x: qx, y: qy, ang: Math.atan2(-dy, dx) } }
    return best
  }
}
export { tagsOf }
