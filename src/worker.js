// Arbeiter: baut Kacheln (Häuser, Brücken, Wasser, Ausstattung), Nahdetails, Bodenbilder und Gras.
import earcut from 'earcut'
import { classifyRings } from '@mapbox/vector-tile'
import { buildHouse, detailHouses } from './houses.js'
import { enuFrame, lon2x, lat2y, rng, metersPerDeg } from './geo.js'
import { Mesh, glb, KIND as K } from './mesh.js'
import { parse, Z } from './world.js'
import { scatter } from './scatter.js'
import { ground } from './ground.js'

const things = t => t.things ||= scatter(t, t.low)

async function tile({ x, y, low }) {
  const t = await parse(x, y, low), m = new Mesh(1 << 16), W = new Mesh(1 << 10), P = things(t), roads = []
  for (const h of t.houses) try { buildHouse(m, h) } catch (e) { try { buildHouse(m, { ...h, rshape: 'flat', roof: 'flat' }) } catch { console.warn('Haus', e) } }
  for (const { p, w, l, car, br, park } of t.roads) {
    let hs = l.map(q => t.z(q)); if (br) hs = bridge(t, m, p, w, l, hs, car)
    if (car || w > 4 || p.subclass === 'footway') {
      const pts = new Float64Array(l.length * 3); l.forEach((q, i) => { const c = t.ll(q); pts[i * 3] = c[0]; pts[i * 3 + 1] = c[1]; pts[i * 3 + 2] = hs[i] })
      roads.push({ c: p.class, w, one: p.oneway || 0, foot: !car, br, park, pts })
    }
  }
  water(t, W)
  const foot = t.houses.map(h => ({ r: Float32Array.from(h.ring.flat()), z0: h.z0, h: h.h, minh: h.minh, st: h.st, area: h.area })), put = {}
  for (const k in P) put[k] = Float32Array.from(P[k])
  let trees = 0; for (const k in P) if (/^veg[ABCDPT]$/.test(k)) trees += P[k].length / 5
  return { lon: t.lon0, lat: t.lat0, glbs: [[glb(m), 0], [glb(W, { raw: true }), 3]].filter(q => q[0]), roads, foot, put, houses: t.houses.length, trees }
}

function bridge(t, m, p, w, l, hs, car) { // Fahrbahn gerade zwischen den Ufern spannen
  const c = [0]; for (let i = 1; i < l.length; i++) c.push(c[i - 1] + Math.hypot(l[i].x - l[i - 1].x, l[i].y - l[i - 1].y))
  const T = c[c.length - 1] || 1, a0 = hs[0], b0 = hs[hs.length - 1], lift = T * t.mpu > 25 ? .5 : .15; hs = c.map((d, i) => Math.max(a0 + (b0 - a0) * d / T + lift, hs[i] + .3))
  const P = l.map((q, i) => t.enu(...t.ll(q), hs[i])), W = w / 2 + (car && p.class !== 'motorway' ? 1.6 : .3)
  for (let i = 0; i + 1 < P.length; i++) {
    const a = P[i], b = P[i + 1], n = Math.hypot(b[0] - a[0], b[1] - a[1]); if (n < .1) continue
    const nx = -(b[1] - a[1]) / n, ny = (b[0] - a[0]) / n, S = (q, s, dz) => [q[0] + nx * s, q[1] + ny * s, q[2] + dz]
    m.quad(S(a, -W, 0), S(b, -W, 0), S(b, W, 0), S(a, W, 0), [92, 92, 94], [K.deck, 0, w, W * 2], [0, 0, n, 0, n, W * 2, 0, W * 2])
    m.quad(S(a, W, -1.1), S(b, W, -1.1), S(b, -W, -1.1), S(a, -W, -1.1), [150, 146, 138], [0])
    for (const s of [-1, 1]) {
      const q = [[S(a, s * W, -1.1), S(b, s * W, -1.1), S(b, s * W, .15), S(a, s * W, .15)]]; if (s > 0) q.forEach(k => k.reverse())
      m.quad(...q[0], [176, 170, 158], [0]); m.beam(S(a, s * W, 1.05), S(b, s * W, 1.05), .12, [70, 74, 78]); m.beam(S(a, s * W, .2), S(b, s * W, .2), .06, [70, 74, 78])
      const st = n > 400 ? 2.4 : .6; for (let d = 0; d < n; d += st) { const f = d / n, c = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f]; m.beam(S(c, s * W, .15), S(c, s * W, 1.05), d % 2.4 < .5 ? .08 : .03, [70, 74, 78]) }
    }
    if (n > 20) for (let d = 12; d < n - 8; d += 24) { const f = d / n; m.box(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f - 13, 2, W * 1.8, 12, [164, 158, 146], [0], (b[0] - a[0]) / n, (b[1] - a[1]) / n) }
  }
  return hs
}

function water(t, m) { // ebene Wasserflächen auf Höhe des unteren Ufers
  const L = t.vt.layers.water; if (!L) return
  for (let i = 0; i < L.length; i++) for (const rs of classifyRings(L.feature(i).loadGeometry())) {
    const xs = rs[0].map(q => q.x), ys = rs[0].map(q => q.y), hs = [], b = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]
    for (let j = 0; j < 24; j++) for (let k = 0; k < 24; k++) { const px = b[0] + (b[2] - b[0]) * (j + .5) / 24, py = b[1] + (b[3] - b[1]) * (k + .5) / 24; if (t.isWater(px, py) > 110) hs.push(t.z({ x: px, y: py })) }
    if (!hs.length) for (const q of rs[0]) hs.push(t.z(q)); hs.sort((a, b) => a - b); const h = hs[hs.length * .6 | 0] + .25
    const flat = [], holes = []; rs.forEach((r, i) => { if (i) holes.push(flat.length / 2); r.slice(0, -1).forEach(q => flat.push(Math.max(-8, Math.min(4104, q.x)), Math.max(-8, Math.min(4104, q.y)))) })
    const tri = earcut(flat, holes), s = m.n, per = 256 * Math.round(t.mpu * 4096 / 256); for (let i = 0; i < flat.length; i += 2) { const e = t.enu(...t.ll({ x: flat[i], y: flat[i + 1] }), h); m.v(e[0], e[1], e[2], 0, 0, 1, flat[i] / 4096 * per, (1 - flat[i + 1] / 4096) * per, [40, 60, 66], [0]) }
    for (let i = 0; i < tri.length; i += 3) m.t(s + tri[i], s + tri[i + 2], s + tri[i + 1])
  }
}

const around = (lon, lat, r) => { const s = new Set(), [mx, my] = metersPerDeg(lat); for (const dx of [-r, 0, r]) for (const dy of [-r, 0, r]) s.add(Math.floor(lon2x(lon + dx / mx, Z)) + '/' + Math.floor(lat2y(lat + dy / my, Z))); return [...s].map(k => k.split('/').map(Number)) }

// ---------- Nahbereich: Fensterrahmen, Balkone, Türen, Gesimse, Bordsteine ----------
async function detail({ lon, lat, r, low, tris = 3e5 }) {
  const m = new Mesh(1 << 15), E = enuFrame(lon, lat)
  for (const k of around(lon, lat, r)) {
    const t = await parse(...k, low), o = E(t.lon0, t.lat0)
    detailHouses(m, t.houses, o, lon, lat, r, tris); kerbs(t, m, E, Math.min(r, 130))
  }
  return { lon, lat, glbs: [[glb(m), 0]].filter(q => q[0]) }
}
function kerbs(t, m, E, r) {
  const c = t.enu, P = (px, py) => { const q = { x: px, y: py }; return E(...t.ll(q), t.z(q)) }; void c
  for (const q of t.roads) if (q.walk && !q.br) for (const s of [-1, 1]) for (let i = 0; i + 1 < q.l.length; i++) {
    const a = q.l[i], b = q.l[i + 1], n = Math.hypot(b.x - a.x, b.y - a.y) * t.mpu; if (n < .5) continue; const ux = (b.x - a.x) * t.mpu / n, uy = (b.y - a.y) * t.mpu / n, o = (q.w / 2 + .1) * s
    const at = d => [a.x + (ux * d - uy * o) / t.mpu, a.y + (uy * d + ux * o) / t.mpu]
    for (let d = 0; d < n; d += 1) {
      const p0 = at(d), g = P(...p0); if (Math.hypot(g[0], g[1]) > r) { d += 6; continue } const p1 = at(Math.min(n, d + .985)), mid = at(d + .5)
      const x = t.near(mid[0], mid[1], e => e !== q && e.car); if (x && x.d < x.r.w / 2 + .1) continue; if (t.isHouse(...mid) > 110) continue
      const low = (t.cross || []).some(e => Math.hypot(e.x - mid[0], e.y - mid[1]) * t.mpu < q.w / 2 + 1.8 && Math.abs((e.x - mid[0]) * ux + (e.y - mid[1]) * uy) * t.mpu < 2) ? .03 : .12
      const h = P(...p1), L = Math.hypot(h[0] - g[0], h[1] - g[1]) || 1, X = (h[0] - g[0]) / L, Y = (h[1] - g[1]) / L, v = 168 + ((d * 37 + i * 11) % 9) * 3
      m.box((g[0] + h[0]) / 2, (g[1] + h[1]) / 2, Math.min(g[2], h[2]) - .1, L, .15, low + .1 + Math.abs(h[2] - g[2]), [v, v - 3, v - 9], [0], X, Y)
    }
  }
}

// ---------- Gras: einzelne Büschel rund um den Betrachter ----------
async function grass({ lon, lat, r, step, low }) {
  const E = enuFrame(lon, lat), o = { vegGrass: [], vegGrassTall: [] }
  for (const [x, y] of around(lon, lat, r)) {
    const t = await parse(x, y, low), s = step / t.mpu, cx = (lon2x(lon, Z) - x) * 4096, cy = (lat2y(lat, Z) - y) * 4096, n = r / t.mpu
    for (let j = Math.max(0, Math.floor((cy - n) / s)); j * s < Math.min(4096, cy + n); j++) for (let i = Math.max(0, Math.floor((cx - n) / s)); i * s < Math.min(4096, cx + n); i++) {
      const R = rng(i * 7349 + j * 91813 + x), px = (i + .5 + (R() - .5) * .5) * s, py = (j + .5 + (R() - .5) * .5) * s; if (Math.hypot(px - cx, py - cy) > n || px > 4095 || py > 4095 || !t.free(px, py)) continue
      const g = t.isGrass(px, py), wood = t.isWood(px, py) > 90; if (g < 110 + R() * 70 || (wood && R() < .55)) continue
      if (t.isHouse(px + .7 / t.mpu, py) > 90 || t.isHouse(px - .7 / t.mpu, py) > 90 || t.isRoad(px + .6 / t.mpu, py) > 60 || t.isRoad(px, py + .6 / t.mpu) > 60 || t.isRoad(px - .6 / t.mpu, py) > 60 || t.isRoad(px, py - .6 / t.mpu) > 60) continue
      const q = { x: px, y: py }, e = E(...t.ll(q), t.z(q)); (wood || (!t.urban && R() < .5) ? o.vegGrassTall : o.vegGrass).push(e[0], e[1], e[2] - .01, R() * 6.28, step * (.95 + R() * .35))
    }
  }
  return { lon, lat, put: { vegGrass: Float32Array.from(o.vegGrass), vegGrassTall: Float32Array.from(o.vegGrassTall) } }
}

const F = { tile, detail, grass, ground: async d => { const t = await parse(d.tx, d.ty, d.low); things(t); return { img: await ground(t, d.x, d.y, d.z) } } }
// Bodenbilder zuerst, dann Nahbereich, dann neue Kacheln; höchstens zwei Aufträge gleichzeitig
const queue = [], prio = { ground: 0, grass: 1, detail: 2, tile: 1 }; let run = 0
async function pump() {
  if (run >= 2 || !queue.length) return; run++; queue.sort((a, b) => prio[a.type] - prio[b.type] || a.id - b.id); const d = queue.shift()
  try { const r = await F[d.type](d), tf = []; for (const [b] of r.glbs || []) tf.push(b.buffer); if (r.img) tf.push(r.img); for (const k in r.put || {}) tf.push(r.put[k].buffer); postMessage({ id: d.id, r }, tf) } catch (e) { postMessage({ id: d.id, err: String(e && e.stack || e) }) }
  run--; setTimeout(pump, 0)
}
onmessage = ({ data }) => { if (data.type === 'drop') { const i = queue.findIndex(q => q.id === data.id); if (i >= 0) { queue.splice(i, 1); postMessage({ id: data.id, err: 'drop' }) } return } queue.push(data); pump(); pump() }
