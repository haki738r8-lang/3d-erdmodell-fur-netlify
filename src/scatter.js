// Verteilt echte Bäume, Laternen, Bänke, Spielgeräte, parkende Autos … Ergebnis je Modellname: [x, y, z, Drehung, Größe] in Metern.
import { rng } from './geo.js'
import { inRing } from './houses.js'
import { tagsOf } from './data.js'

export const TREE_H = { vegA: 12.7, vegB: 17.2, vegC: 14.8, vegD: 5.6, vegP: 14.6, vegT: 10.8 }
const num = v => { const n = parseFloat(String(v ?? '').replace(',', '.')); return n > 0 ? n : 0 }
const NEEDLE = /Pinus|Picea|Abies|Larix|Taxus|Cedrus|Pseudotsuga|Thuja|Sequoia|Metasequoia|Cupressocyparis|Juniperus/, PALM = /Phoenix|Washingtonia|Arec|Cocos|Roystonea|Trachycarpus|Sabal|Syagrus|Chamaerops/, SLIM = /Populus|Carpinus|Cupressus|Betula|Ginkgo|Pyrus|Liquidambar/

export function scatter(t, low) {
  const P = {}, { mpu } = t, R = rng(t.x * 7919 + t.y), lat = Math.abs(t.lat0), inside = (x, y) => x >= 0 && y >= 0 && x < 4096 && y < 4096
  const put = (n, px, py, rot = R() * 6.283, s = 1, dz = 0) => { if (!inside(px, py)) return; const e = t.at(px, py, dz); (P[n] ??= []).push(e[0], e[1], e[2], rot, s) }
  const count = n => (P[n]?.length || 0) / 5
  // ----- Bäume -----
  const C = t.canopy, cs = C ? C.n / 4096 : 0, chm = (px, py) => { if (!C) return 0; let m = 0; const X = px * cs | 0, Y = py * cs | 0; for (let i = -2; i < 3; i++) for (let j = -2; j < 3; j++) { const a = X + i, b = Y + j; if (a >= 0 && b >= 0 && a < C.n && b < C.n) { const v = C.d[b * C.n + a]; if (v < 70 && v > m) m = v } } return m }
  const G = 12, occ = new Map(), mark = (px, py, r) => { const k = (px / G | 0) + ',' + (py / G | 0); (occ.get(k) || occ.set(k, []).get(k)).push([px, py, r]) }
  const taken = (px, py, r) => { const n = Math.ceil((r + 5) / mpu / G), X = px / G | 0, Y = py / G | 0; for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) for (const q of occ.get((X + i) + ',' + (Y + j)) || []) if (Math.hypot(q[0] - px, q[1] - py) * mpu < Math.max(r, q[2])) return true; return false }
  const tree = (px, py, h, sp, wood) => {
    let k; const q = R()
    if (PALM.test(sp) || /palm/.test(sp)) k = 'vegT'; else if (NEEDLE.test(sp) || /needle/.test(sp)) k = 'vegP'; else if (/Platanus/.test(sp)) k = 'vegB'; else if (SLIM.test(sp)) k = 'vegC'
    else if (!sp && lat < 25 && q < .35) k = 'vegT'; else if (!sp && q < (lat > 57 ? .65 : lat > 45 ? (wood ? .35 : .08) : wood ? .15 : .04)) k = 'vegP'; else k = h > 14 ? (q < .5 ? 'vegB' : 'vegA') : q < .16 ? 'vegC' : 'vegA'
    if (h < 6.2 && k !== 'vegP' && k !== 'vegT') k = 'vegD'
    put(k, px, py, undefined, Math.min(2.4, Math.max(.3, h / TREE_H[k])) * (.94 + R() * .12), -.05); mark(px, py, Math.min(5, 1.5 + h * .16))
  }
  let mapped = 0
  for (const f of t.feat) if (f.ln === 'land' && f.sub === 'tree') {
    const g = tagsOf(f.p), sp = [g.genus, g.species, g.leaf_type].filter(Boolean).join(' ').replace('broadleaved', 'broad')
    const one = (px, py) => { if (!inside(px, py)) return; const h = num(g.height) || (c => c > 2.5 ? c : 0)(chm(px, py)) || (num(g.circumference) && num(g.circumference) < 4 ? 4 + num(g.circumference) * 7 : 0) || 7 + R() * 5; tree(px, py, Math.min(38, h), sp); mapped++ }
    if (f.type === 1) f.g.forEach(r => r.forEach(q => one(q.x, q.y)))
    else for (const l of f.g) along(l, 8 / mpu, one)
  }
  if (C) { // Baumkronen aus der 1-m-Höhenkarte: lokale Maxima, höchste zuerst
    const max = low ? 1800 : 5200, step = C.n / 4096, c = [], st = low ? 2 : 1
    for (let j = 2; j < C.n - 2; j += st) for (let i = 2; i < C.n - 2; i += st) { const o = j * C.n + i, v = C.d[o]; if (v < 3 || v > 60) continue; if (C.d[o - 1] > v || C.d[o + 1] > v || C.d[o - C.n] > v || C.d[o + C.n] > v || C.d[o - C.n - 1] > v || C.d[o + C.n + 1] > v || C.d[o - C.n + 1] > v || C.d[o + C.n - 1] > v) continue; c.push(v * 1e8 + o) }
    c.sort((a, b) => b - a); const wide = c.length > 60000 ? 1.5 : c.length > 25000 ? 1.2 : 1; let n = 0
    // gleichmäßig über die Kachel kürzen, nicht nur die höchsten behalten
    const keep = []; for (const v of c) { const o = v % 1e8, h = Math.floor(v / 1e8), px = (o % C.n + .5) / step, py = ((o / C.n | 0) + .5) / step; if (!t.free(px, py) || (t.isPaved(px, py) > 150 && h < 4)) continue; const r = (1.6 + h * .17) * wide; if (taken(px, py, r)) continue; mark(px, py, r); keep.push([px, py, h]); if (++n > 26000) break }
    const f = Math.min(1, max / keep.length); for (const [px, py, h] of keep) if (f === 1 || R() < f) tree(px, py, h, '', t.isWood(px, py) > 90)
  } else for (const f of t.feat) if (f.type === 3 && /^(wood|forest)$/.test(f.k)) { // ohne Höhenkarte: nur kartierter Wald wird gefüllt
    const n = Math.min(low ? 900 : 2600, poly(f.g) * mpu * mpu / 60); for (let k = 0; k < n; k++) { const px = f.bb[0] + R() * (f.bb[2] - f.bb[0]), py = f.bb[1] + R() * (f.bb[3] - f.bb[1]); if (within(f.g, px, py) && t.free(px, py) && !taken(px, py, 3)) tree(px, py, 11 + R() * 9, '', true) }
  }
  // ----- Straßenmöbel aus der Karte -----
  const walk = r => r.walk || r.p.class === 'service', toRoad = (px, py, ok = walk) => { const n = t.near(px, py, ok); return n ? Math.atan2(-(n.y - py), n.x - px) : R() * 6.28 }
  const deg = g => /^\d+(\.\d+)?$/.test(g.direction || '') ? (90 - g.direction) * Math.PI / 180 : null
  const edge = (px, py, off, side = 1) => { const n = t.near(px, py, r => r.car); if (!n || n.d > 14) return null; const o = (n.r.w / 2 + off) * side / mpu; return { x: n.x + Math.sin(n.ang) * o, y: n.y + Math.cos(n.ang) * o, ang: n.ang, n } } // rechts der Fahrtrichtung
  // kartierte Punkte liegen oft auf unserer etwas anders breiten Fahrbahn: an den Bordstein rücken
  const off = (x, y, m = .45) => { const n = t.near(x, y, r => r.car && !r.br); if (!n) return [x, y]; const need = n.r.w / 2 + m, d = Math.hypot(x - n.x, y - n.y) * mpu; if (d >= need || d < .05) return [x, y]; const k = need / d; return [n.x + (x - n.x) * k, n.y + (y - n.y) * k] }
  t.cross = []; let lamps = 0
  for (const f of t.feat) {
    const g = f.ln === 'infrastructure' ? tagsOf(f.p) : null
    if (f.type === 1 && g) for (const r of f.g) for (const q of r) {
      const { x, y } = q; if (!inside(x, y)) continue
      switch (f.k) {
        case 'street_lamp': { lamps++; if (/wall|suspended/.test((g.lamp_mount || '') + (g.support || '')) || t.isHouse(x, y) > 110) break; const h = num(g.height), old = /gas/.test(g.lamp_type || '') || h && h < 4.6 || g.lamp_mount === 'lamppost' || (!h && t.near(x, y, r => r.car)?.d > 7); put(old ? 'stLampOld' : 'stLampModern', x, y, deg(g) ?? toRoad(x, y), h ? Math.min(1.8, h / (old ? 4 : 6)) : 1); break }
        case 'bench': put(g.backrest === 'no' ? 'stBench' : 'stBenchBack', x, y, deg(g) ?? toRoad(x, y, r => !r.car || r.walk)); break
        case 'waste_basket': put('stBin', x, y, toRoad(x, y)); break
        case 'bollard': put('stBollard', ...off(x, y)); break
        case 'fire_hydrant': if (g['fire_hydrant:type'] !== 'underground' && !/underground|wall/.test(g.fire_hydrant_type || '')) put('stHydrant', x, y); break
        case 'post_box': put('stPostBox', x, y, toRoad(x, y)); break
        case 'charging_station': put('stCharger', x, y, toRoad(x, y)); break
        case 'recycling': if (g.recycling_type !== 'centre') put('stRecycling', x, y, toRoad(x, y)); break
        case 'waste_disposal': put('stTrash', x, y, toRoad(x, y)); break
        case 'street_cabinet': put('stCabinet', x, y, toRoad(x, y)); break
        case 'information': put('stSign', x, y, toRoad(x, y)); break
        case 'fountain': put('stFountain', x, y); break
        case 'picnic_table': put('stTableSet', x, y); break
        case 'manhole': case 'sewer': case 'drain': put('stManhole', x, y, undefined, 1, .02); break
        case 'bicycle_parking': { const a = (t.near(x, y)?.ang ?? 0), n = Math.min(6, Math.max(2, (num(g.capacity) || 6) / 2)); for (let i = 0; i < n; i++) { const o = (i - n / 2) * .9 / mpu, X = x + Math.cos(a) * o, Y = y - Math.sin(a) * o; put('stBikeRack', ...off(X, Y, .9), a + Math.PI / 2); if (R() < .65) put('mvBike#' + (R() * 3 | 0), X + .3 * Math.cos(a) / mpu, Y - .3 * Math.sin(a) / mpu, a + Math.PI / 2 + (R() - .5) * .2) } break }
        case 'bus_stop': { const L = [1, -1].map(s => edge(x, y, 1.9, s)).filter(Boolean).sort((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y))[0]; if (L && g.shelter !== 'no' && t.isHouse(L.x, L.y) < 110) put('stBusStop', L.x, L.y, toRoad(L.x, L.y)); else put('stSign', x, y, toRoad(x, y)); break }
        case 'traffic_signals': { for (const s of [1, -1]) { const e = edge(x, y, .7, s); if (e && t.isHouse(e.x, e.y) < 110) put('stTraffic', e.x, e.y, e.ang + (s > 0 ? Math.PI : 0)) } break }
        case 'crossing': { const n = t.near(x, y, r => r.car); if (n && n.d < 3) { const m = (g['crossing:markings'] || '') + ' ' + (g.crossing_ref || '') + ' ' + (g.crossing || ''); t.cross.push({ x: n.x, y: n.y, ang: n.ang, w: n.r.w, zebra: /zebra|ladder/.test(m), sig: /signals/.test(m), none: g['crossing:markings'] === 'no' || /unmarked/.test(m) && !/signals/.test(m) }) } break }
      }
    }
    if (f.type >= 2 && g && f.sub === 'barrier' && !['kerb', 'bollard', 'gate'].includes(f.k)) {
      const n = f.k === 'hedge' ? 'vegHedge' : f.k === 'wall' || f.k === 'retaining_wall' || f.k === 'city_wall' ? 'stWall' : f.k === 'fence' ? (/wood|paling|slat/.test((g.fence_type || '') + (g.material || '')) ? 'stFenceWood' : 'stFence') : null; if (!n) continue
      const base = { vegHedge: 1.2, stWall: 1.6, stFence: 1, stFenceWood: 1.1 }[n], s = Math.min(2.2, Math.max(.6, (num(g.height) || base) / base))
      for (const l of f.g) along(l, s / mpu, (px, py, a) => count(n) < (low ? 1500 : 5000) && put(n, px, py, a, s, -.03))
    }
    if (f.type === 3 && f.k === 'flowerbed') grid(f, 1 / mpu, (px, py) => count('vegFlowers') < 1200 && put('vegFlowers', px, py))
    if (f.type === 3 && /^(scrub|shrubbery)$/.test(f.k)) grid(f, 1.7 / mpu, (px, py) => count('vegShrub') < (low ? 700 : 2200) && t.free(px, py) && put('vegShrub', px + (R() - .5) * 1.2 / mpu, py + (R() - .5) * 1.2 / mpu, undefined, .7 + R() * .7))
    if (f.type === 1 && f.k === 'shrub') f.g.forEach(r => r.forEach(q => put('vegShrub', q.x, q.y)))
    if (f.type === 3 && f.k === 'playground') playground(f)
    if (f.type === 3 && f.k === 'pitch') pitch(f)
  }
  // Fehlen Laternen in der Karte, bekommen Stadtstraßen welche im üblichen Abstand
  if (lamps < 40 && t.urban) for (const r of t.roads) if (r.walk && !r.br) { let s = 1; along(r.l, 32 / mpu, (px, py, a) => { s = -s; const o = (r.w / 2 + .6) * s / mpu, X = px + Math.sin(a) * o, Y = py + Math.cos(a) * o; if (count('stLampModern') < 700 && t.isHouse(X, Y) < 110 && t.isRoad(X, Y) < 60) put('stLampModern', X, Y, a + (s > 0 ? Math.PI / 2 : -Math.PI / 2)) }) }
  // ----- Parkende Autos: Lage ist nicht kartiert, nur dort wo die Straße breit genug ist -----
  const near = (px, py, r) => t.cross.some(c => Math.hypot(c.x - px, c.y - py) * mpu < r), body = ['mvHatch', 'mvHatch', 'mvSedan', 'mvKombi', 'mvKombi', 'mvSUV', 'mvSUV', 'mvVan'], cols = low ? 3 : 4; let cars = 0
  for (const r of t.roads) if (r.park && !r.br) for (const s of [-1, 1]) {
    const N = r.l, E = [N[0], N[N.length - 1]]
    along(N, 5.7 / mpu, (px, py, a) => {
      if (R() > .74 || cars > (low ? 500 : 1500)) return; const o = (r.w / 2 - 1.05) * s / mpu, X = px + Math.sin(a) * o, Y = py + Math.cos(a) * o
      if (E.some(e => Math.hypot(e.x - X, e.y - Y) * mpu < 9) || near(X, Y, 7) || t.isHouse(X, Y) > 110) return
      const c = t.near(X, Y, q => q !== r && q.car); if (c && c.d < c.r.w / 2 + 4) return
      put(body[R() * 8 | 0] + '#' + (R() * cols | 0), X + Math.cos(a) * (R() - .5) * .5 / mpu, Y, a + (s > 0 ? 0 : Math.PI) + (R() - .5) * .04); cars++
    })
  }

  function playground(f) { // Fläche und Ort sind echt, die Geräte darauf plausibel verteilt, wenn sie nicht kartiert sind
    const g = tagsOf(f.p), T = Object.entries(g).map(e => e.join('=')).join(' '), area = poly(f.g) * mpu * mpu, used = [], fits = (px, py, r) => t.free(px, py) && [0, 1, 2, 3, 4, 5, 6, 7].every(i => within(f.g, px + Math.cos(i * .785) * r * .75 / mpu, py + Math.sin(i * .785) * r * .75 / mpu)) && !used.some(u => Math.hypot(u[0] - px, u[1] - py) * mpu < u[2] + r)
    const list = [['stSlideTower', 4, /slide|structure|climbing/], ['stSwing', 3.6, /swing/], ['stSandbox', 2.4, /sand/], ['stSpring', 1.3, /spring/], ['stSpring', 1.3], ['stSeesaw', 2.4, /seesaw/], ['stClimbNet', 4, /climb|net/], ['stNestSwing', 3, /basket/], ['stCarousel', 2.2, /round/], ['stBalance', 2.6, /balance/], ['stClimbFrame', 2.8, /climbingframe/], ['stPlayhouse', 2, /playhouse/], ['stSpring', 1.3], ['stTableTennis', 2.6], ['stSwing', 3.6], ['stBalance', 2.6], ['stSlideTower', 4], ['stCarousel', 2.2]]
    list.sort((a, b) => (b[2]?.test(T) ? 1 : 0) - (a[2]?.test(T) ? 1 : 0)); let budget = area * .62; const ang = R() * 6.28
    for (const [n, r] of list) { if (budget < r * r * 3) continue; for (let k = 0; k < 40; k++) { const px = f.bb[0] + R() * (f.bb[2] - f.bb[0]), py = f.bb[1] + R() * (f.bb[3] - f.bb[1]); if (fits(px, py, r)) { put(n, px, py, ang + (R() * 4 | 0) * 1.571 + (R() - .5) * .3); used.push([px, py, r]); budget -= r * r * 3.4; break } } }
    for (let k = 0, m = 0; k < 60 && m < Math.min(4, area / 150); k++) { const r = f.g[0], i = R() * (r.length - 1) | 0, h = R(), px = r[i].x + (r[i + 1].x - r[i].x) * h, py = r[i].y + (r[i + 1].y - r[i].y) * h, c = cen(f.g[0]), e = 1.2 / mpu / (Math.hypot(c.x - px, c.y - py) || 1), X = px + (c.x - px) * e, Y = py + (c.y - py) * e; if (t.free(X, Y) && !used.some(u => Math.hypot(u[0] - X, u[1] - Y) * mpu < u[2] + .8)) { put('stBenchBack', X, Y, Math.atan2(-(c.y - Y), c.x - X)); used.push([X, Y, 1.4]); m++ } }
  }
  function pitch(f) {
    const g = tagsOf(f.p), s = g.sport || '', b = box(f.g[0]); f.box = b; f.sport = s; const [l, w] = [b.l * mpu, b.w * mpu], end = (e, n, i, z = 1) => put(n, b.x + Math.cos(b.a) * (b.l / 2 - i / mpu) * e, b.y - Math.sin(b.a) * (b.l / 2 - i / mpu) * e, b.a + (e > 0 ? Math.PI : 0), z)
    if (/table_tennis/.test(s)) { put('stTableTennis', b.x, b.y, b.a); return }
    if (/soccer|multi|handball/.test(s) && l > 12) for (const e of [1, -1]) end(e, 'stGoal', 1, Math.max(.42, Math.min(1, w * .3 / 7.32)))
    if (/basketball|multi|streetball/.test(s) && l > 9) for (const e of [1, -1]) end(e, 'stBasket', .6)
  }
  function grid(f, d, cb) { for (let y = Math.ceil(f.bb[1] / d) * d; y < f.bb[3]; y += d) for (let x = Math.ceil(f.bb[0] / d) * d; x < f.bb[2]; x += d) if (within(f.g, x, y)) cb(x, y) }
  return P
}
export function along(l, step, cb) { let left = step / 2; for (let i = 0; i + 1 < l.length; i++) { const a = l[i], b = l[i + 1], n = Math.hypot(b.x - a.x, b.y - a.y); if (!n) continue; const g = Math.atan2(-(b.y - a.y), b.x - a.x); for (; left < n; left += step) cb(a.x + (b.x - a.x) * left / n, a.y + (b.y - a.y) * left / n, g); left -= n } }
export const poly = rs => { let s = 0; for (const r of rs) for (let i = 0; i + 1 < r.length; i++) s += r[i].x * r[i + 1].y - r[i + 1].x * r[i].y; return Math.abs(s / 2) }
export const within = (rs, x, y) => { let c = false; for (const r of rs) if (inRing(r._f ||= r.map(q => [q.x, q.y]), x, y)) c = !c; return c }
export const cen = r => { let x = 0, y = 0; for (const q of r) { x += q.x; y += q.y } return { x: x / r.length, y: y / r.length } }
export function box(r) { // umschließendes Rechteck entlang der längsten Kante
  let m = 0, a = 0; for (let i = 0; i + 1 < r.length; i++) { const d = Math.hypot(r[i + 1].x - r[i].x, r[i + 1].y - r[i].y); if (d > m) { m = d; a = Math.atan2(r[i + 1].y - r[i].y, r[i + 1].x - r[i].x) } }
  const c = Math.cos(a), s = Math.sin(a); let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9; for (const q of r) { const u = q.x * c + q.y * s, v = -q.x * s + q.y * c; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v) }
  let l = u1 - u0, w = v1 - v0; const u = (u0 + u1) / 2, v = (v0 + v1) / 2; if (w > l) { [l, w] = [w, l]; a += Math.PI / 2 } return { x: u * c - v * s, y: u * s + v * c, l, w, a: -a }
}
