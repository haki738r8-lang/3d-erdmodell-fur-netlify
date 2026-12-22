// Häuser: Grundriss -> fertige Geometrie. buildHouse = für alle Häuser, detailHouses = Mikrodetails im Nahbereich.
import earcut from 'earcut'
import { dist, rng } from './geo.js'
import { KIND as K } from './mesh.js'
import { WINT, SHU, DOORC, FRM, HK, USE } from './shader.js'

// ---------- Regionale Baustile ----------
// st: 0 Putz, 1 Ziegel, 2 Haussmann, 3 Glas, 4 Moderne, 5 Holz, 6 Lehm/Sandstein
const RED = [[146, 92, 74], [132, 84, 70], [156, 104, 84], [116, 80, 70]], GREY = [[84, 88, 94], [98, 102, 108], [70, 74, 80]]
export const REG = {
  france: { st: [2, 2, 2, 0], roof: 'mansard', rc: [[112, 122, 134], [98, 108, 120], [124, 130, 138]], wc: [[226, 214, 190], [216, 202, 176], [232, 222, 202], [208, 196, 172]], h: 20, pitched: .85 },
  britain: { st: [1, 1, 1, 0], roof: 'hip', rc: GREY, wc: [[150, 92, 70], [168, 120, 86], [178, 140, 104], [222, 214, 198]], h: 11, pitched: .75 },
  central: { st: [0, 0, 0, 1], roof: 'hip', rc: RED, wc: [[232, 222, 200], [222, 198, 156], [208, 214, 206], [226, 190, 160], [240, 236, 226], [196, 186, 168]], h: 15, pitched: .8 },
  nordic: { st: [0, 1, 5, 0], roof: 'hip', rc: [[72, 70, 72], [140, 66, 48]], wc: [[222, 178, 110], [184, 92, 66], [228, 216, 190], [206, 160, 110]], h: 14, pitched: .8 },
  med: { st: [0, 0, 0, 6], roof: 'hip', rc: [[158, 98, 70], [144, 86, 62], [170, 114, 82]], wc: [[230, 196, 150], [222, 172, 128], [240, 222, 190], [214, 156, 116], [236, 208, 170]], h: 15, pitched: .7 },
  america: { st: [1, 4, 1, 4, 0], roof: 'hip', rc: GREY, wc: [[142, 84, 66], [176, 150, 124], [196, 188, 176], [120, 74, 60], [160, 140, 122]], h: 12, pitched: .12, house: 5 },
  arid: { st: [6, 6, 0, 4], roof: 'flat', rc: [[200, 180, 150]], wc: [[218, 194, 156], [206, 178, 138], [232, 216, 188], [196, 168, 130]], h: 11, pitched: .02 },
  asia: { st: [4, 4, 0, 4], roof: 'hip', rc: [[78, 84, 92], [92, 84, 80], [60, 74, 88]], wc: [[220, 218, 212], [196, 192, 184], [206, 196, 178], [176, 178, 180], [232, 230, 226]], h: 12, pitched: .25 },
  tropic: { st: [0, 4, 0, 4], roof: 'hip', rc: [[168, 96, 66], [120, 120, 118]], wc: [[232, 224, 204], [206, 216, 210], [236, 206, 160], [214, 196, 180], [190, 206, 214]], h: 9, pitched: .4 },
}
export function region(lon, lat) {
  const b = (a, c, d, e) => lon > a && lat > c && lon < d && lat < e
  if (b(-5, 43.6, 6.3, 51)) return REG.france
  if (b(-11, 49.8, 2, 61)) return REG.britain
  if (lat > 54.5 && lon > 4 && lon < 45) return REG.nordic
  if (b(-10, 35, 30, 45.6) || b(26, 35.5, 45, 42)) return REG.med
  if (b(2, 45.6, 45, 55)) return REG.central
  if (lon < -52 && lat > 24) return REG.america
  if (b(-18, 14, 63, 37.5) || b(60, 24, 72, 45)) return REG.arid
  if (lon > 73 && lat > 21 || lon > 45 && lat > 45) return REG.asia
  return REG.tropic
}

export const area2 = r => { let a = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += (r[j][0] * r[i][1] - r[i][0] * r[j][1]); return a / 2 }
export function clean(r, min = .35) { // doppelte und kollineare Punkte raus
  let o = r.filter((p, i) => { const q = r[(i + 1) % r.length]; return Math.hypot(p[0] - q[0], p[1] - q[1]) > min })
  o = o.filter((p, i) => {
    const a = o[(i + o.length - 1) % o.length], c = o[(i + 1) % o.length], ux = p[0] - a[0], uy = p[1] - a[1], vx = c[0] - p[0], vy = c[1] - p[1]
    return Math.abs(ux * vy - uy * vx) / (Math.hypot(ux, uy) * Math.hypot(vx, vy) || 1) > .05
  })
  return o
}
export function offset(r, d) { // d > 0 nach innen (Ring gegen den Uhrzeigersinn)
  const n = r.length, o = []
  for (let i = 0; i < n; i++) {
    const a = r[(i + n - 1) % n], p = r[i], c = r[(i + 1) % n]
    let ux = p[0] - a[0], uy = p[1] - a[1], vx = c[0] - p[0], vy = c[1] - p[1]; const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy); ux /= lu; uy /= lu; vx /= lv; vy /= lv
    const k = 1 + ux * vx + uy * vy; if (k < .25) return null
    o.push([p[0] + (-uy - vy) * d / k, p[1] + (ux + vx) * d / k])
  }
  if (d > 0) for (let i = 0; i < n; i++) {
    const a = r[i], b = r[(i + 1) % n], p = o[i], q = o[(i + 1) % n], dx = q[0] - p[0], dy = q[1] - p[1]
    if ((b[0] - a[0]) * dx + (b[1] - a[1]) * dy <= 0 || Math.hypot(dx, dy) < .25) return null
  }
  return o
}
function cap(m, outer, holes, z, col, f) {
  const flat = [], hi = []; for (const p of outer) flat.push(p[0], p[1])
  for (const h of holes) { hi.push(flat.length / 2); for (const p of h) flat.push(p[0], p[1]) }
  const t = earcut(flat, hi), s = m.n
  for (let i = 0; i < flat.length; i += 2) m.v(flat[i], flat[i + 1], z, 0, 0, 1, flat[i], flat[i + 1], col, f)
  for (let i = 0; i < t.length; i += 3) {
    const [a, b, c] = [t[i], t[i + 1], t[i + 2]], cr = (flat[b * 2] - flat[a * 2]) * (flat[c * 2 + 1] - flat[a * 2 + 1]) - (flat[c * 2] - flat[a * 2]) * (flat[b * 2 + 1] - flat[a * 2 + 1])
    cr > 0 ? m.t(s + a, s + b, s + c) : m.t(s + a, s + c, s + b)
  }
}

export const inRing = (r, x, y) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c }
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]
const elen = (r, i) => { const a = r[i], b = r[(i + 1) % r.length]; return Math.hypot(b[0] - a[0], b[1] - a[1]) }
const mul = (c, k) => c.map(v => clamp(v * k, 0, 255))

// ---------- Gebäudeart aus echten Daten ----------
const CLS = {}; for (const [k, v] of Object.entries({
  church: 'church cathedral chapel monastery temple', garage: 'garage garages shed hut carport_closed allotment_house service bicycle_parking', canopy: 'roof canopy carport', hall: 'industrial warehouse hangar manufacture factory barn farm_auxiliary cowshed stable sports_centre sports_hall storage_tank transportation', office: 'office commercial government public civic university hospital train_station library', shop: 'retail supermarket kiosk', glass: 'greenhouse glasshouse', school: 'school kindergarten college', house: 'house detached semidetached_house bungalow terrace cabin farm villa residential static_caravan',
})) for (const n of v.split(' ')) CLS[n] = k
const MATS = { plaster: 0, brick: 1, stone: 2, glass: 3, concrete: 4, cement_block: 4, wood: 5, clay: 6, metal: 7, timber_framing: 8, sandstone: 2, limestone: 2, masonry: 2, stucco: 0, tiles: 4 }
const ROOF = { flat: 'flat', gabled: 'gable', gable: 'gable', hipped: 'hip', hip: 'hip', half_hipped: 'half', 'half-hipped': 'half', pyramidal: 'hip', mansard: 'mansard', gambrel: 'gambrel', skillion: 'skillion', dome: 'dome', onion: 'onion', round: 'round', saltbox: 'gable', sawtooth: 'saw' }
const RMAT = { roof_tiles: 'tile', tiles: 'tile', slate: 'slate', metal: 'zinc', copper: 'zinc', concrete: 'gravel', tar_paper: 'gravel', eternit: 'slate', gravel: 'gravel', glass: 'glass', thatch: 'thatch', solar_panels: 'solar' }
const LANG = new Map([[REG.france, 0], [REG.central, 1], [REG.nordic, 1], [REG.med, 3]])
const VIVID = c => { const g = (c[0] + c[1] + c[2]) / 3; return c.map(v => clamp(g + (v - g) * .8, 22, 236)) } // Datenfarben etwas brechen, sonst wirken sie wie Plastik

function spec(b) { // alles Weitere (Shaderparameter, Dach, Raster) leitet sich hieraus ab; deterministisch aus seed
  if (b._s) return b._s
  const R = rng(Math.floor(b.seed * 1024) * 7331 + 17), reg = region(b.lon ?? 10, b.lat ?? 50), k = CLS[b.cls] || CLS[b.sub] || '', fr = reg === REG.france, br = reg === REG.britain, am = reg === REG.america, ce = reg === REG.central, no = reg === REG.nordic
  const small = b.area < 260 && b.h < 11.5, H = b.h - b.minh; let mat = b.fmat != null && MATS[b.fmat] != null ? MATS[b.fmat] : b.st
  const s = { k, reg, small, use: 0 }
  if (b.fmat == null) { if (k === 'church') mat = ce && R() < .5 ? 1 : 2; else if (k === 'hall') mat = R() < .75 ? 7 : 1; else if (k === 'office' && b.st < 3 && !fr && R() < .4) mat = 4; else if (ce && small && b.st === 0 && R() < .09) mat = 8; if (mat === 2 && small && fr) mat = 0 }
  let wc = b.fcol ? VIVID(b.fcol) : b.wc
  if (!b.fcol && b.fmat && mat !== b.st) wc = ({ 1: reg.wc === REG.britain.wc ? [158, 100, 78] : [152, 92, 72], 2: [212, 198, 170], 3: [118, 142, 154], 4: [186, 184, 178], 5: [170, 150, 122], 6: [206, 178, 140], 7: [172, 178, 182], 8: [226, 216, 194] })[mat] || wc
  if (k === 'hall' && !b.fcol) wc = [[176, 182, 186], [148, 160, 168], [204, 204, 198], [120, 132, 128]][R() * 4 | 0]; if (k === 'church' && !b.fcol) wc = mat === 1 ? [140, 84, 66] : [198, 184, 158]
  if (mat === 1 && !b.fcol && wc[0] - wc[2] < 40) wc = [168, 116, 86]
  s.mat = mat; s.wc = wc
  s.win = k === 'church' ? 7 : k === 'hall' ? 8 : k === 'garage' || k === 'glass' ? 9 : mat === 3 ? 3 : mat === 4 || k === 'office' && !fr ? 4 : mat === 2 ? (fr || !small ? 2 : 0) : mat === 1 ? (br || am ? 1 : fr ? 2 : small ? 5 : 0) : mat === 5 ? 5 : mat === 6 ? 6 : mat === 8 ? 5 : fr && !small ? 2 : am ? 1 : small ? 5 : 0
  if (b.area < 30 && H < 4) s.win = 9
  const n = s.win >= 7 && s.win < 9 ? 1 : b.floors > 0 && b.floors < 130 ? b.floors : 0; s.floors = n
  const housey = k === 'house' || small
  s.shop = s.win < 7 && s.win !== 3 && (k === 'shop' || !housey && !k && H > 9 && mat !== 6 && R() < (fr ? .62 : .5) || k === 'office' && R() < .25 || b.cls === 'apartments' && H > 11 && R() < .3)
  if (s.shop) s.use |= USE.shop; if (k === 'garage' && b.area < 420) s.use |= USE.garage
  if ((mat === 0 || mat === 1) && (ce || reg === REG.med || reg === REG.tropic) && R() < .55) s.use |= USE.roller
  else if (s.win < 7 && s.win !== 3 && s.win !== 4 && !br && !am && !no && (mat === 0 || mat === 2 && fr || mat === 8) && R() < (fr ? .35 : .5)) s.use |= USE.shutter
  if ((mat === 0 || mat === 1) && s.win < 7 && R() < .55) s.use |= USE.frame; if ((mat === 0 || mat === 1 || mat === 2) && !small && s.win < 7 && R() < .3) s.use |= USE.quoin
  s.fr = mat === 3 || k === 'office' ? 4 : R() < .62 ? [0, 1, 2, 6][R() * 4 | 0] : [3, 4, 5, 7][R() * 4 | 0]; s.sh = R() * 8 | 0; s.lang = LANG.get(reg) ?? 2; s.ca = s.lang + s.fr * 4 + s.sh * 32
  // Dach
  let roof = b.rshape && ROOF[b.rshape] || b.roof; if (!b.rshape) { if (k === 'church' && b.minh < .1) roof = 'gable'; else if (k === 'hall') roof = R() < .5 && b.area < 3000 ? 'gable' : 'flat'; else if (k === 'garage') roof = R() < .4 ? 'gable' : 'flat'; else if (roof === 'hip' && small && !(b.ring.length === 4) && R() < .6) roof = 'gable' }
  if (b.minh > .1 && !b.rshape) roof = 'flat'; s.roof = roof
  const rm = b.rmat && RMAT[b.rmat], dark = b.rc[0] - b.rc[2] < 26
  s.rk = rm || (roof === 'mansard' ? 'zinc' : k === 'hall' ? 'zinc' : reg === REG.med ? 'barrel' : dark ? 'slate' : 'tile'); if (rm === 'tile' && reg === REG.med) s.rk = 'barrel'
  s.rc = b.rcol ? VIVID(b.rcol) : b.rmat === 'copper' ? [112, 150, 132] : rm && !dark && s.rk === 'slate' ? [92, 96, 102] : rm === 'thatch' ? [138, 118, 84] : (s.rk === 'tile' || s.rk === 'barrel') && dark ? [150, 88, 66] : k === 'hall' ? [150, 156, 160] : b.rc
  if (s.rk === 'gravel' && !b.rcol) s.rc = [118, 116, 112]
  s.rf = s.rk === 'zinc' ? [K.zinc, b.seed, 0, 0] : s.rk === 'gravel' ? [K.gravel, b.seed] : s.rk === 'glass' ? [K.glass, 1, 1] : s.rk === 'solar' ? [HK.solar, b.seed] : [K.tile, b.seed, { tile: 0, barrel: 1, slate: 2, thatch: 3 }[s.rk] ?? 0]
  s.trim = mat === 1 ? [196, 186, 166] : mul(wc, 1.07); s.tan = b.rk === 'thatch' ? 1 : reg === REG.med ? .42 : k === 'hall' ? .22 : k === 'church' ? 1.25 : ce || no ? .82 : fr ? .75 : .6
  return b._s = s
}

// ---------- Fensterraster (identisch in GLSL): n Etagen, fh Regelgeschoss, gf Erdgeschoss ----------
function grid(s, len, h) {
  const w = WINT[s.win]; let n = s.floors ? Math.max(1, Math.min(s.floors, Math.floor(h / 2.2))) : Math.max(1, Math.round(h / w[5])), fh = h / n
  if (s.shop && n > 1) { const gf = Math.min(4.3, fh * 1.32); fh = (h - gf) / (n - 1) }
  const bays = Math.max(1, Math.round(len / w[4])); return { n, fh, gf: h - (n - 1) * fh, bays, bw: len / bays }
}
export function wallGrid(st, len, h) { len = Math.round(len * 48) / 48; h = Math.round(h * 48) / 48; const w = WINT[[0, 1, 2, 3, 4, 5, 6][st] ?? 0], n = Math.max(1, Math.round(h / w[5])), bays = Math.max(1, Math.round(len / w[4])); return { n, fh: h / n, bays, bw: len / bays } }
const doorWall = (r, i) => { const l = elen(r, i); if (l < 3) return false; if (l > 9) return true; for (let k = 0; k < r.length; k++) if (elen(r, k) > l + .01) return false; return true }

function walls(m, ring, z0, z1, under, b, s, hole = false) {
  const h = z1 - z0; if (h < .1) return
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i], c = ring[(i + 1) % ring.length], dx = c[0] - a[0], dy = c[1] - a[1], len = Math.hypot(dx, dy); if (len < .05) continue
    const g = grid(s, len, h); let use = s.use; if (hole) use &= ~USE.shop; if (!hole && s.win < 7 && s.win !== 3 && doorWall(ring, i)) use |= USE.door; if (use & USE.garage && !(doorWall(ring, i) && len > 2.3)) use &= ~USE.garage
    const f = [K.wall + 32 * (s.win + 16 * use), s.mat + b.seed, len < 1.5 || s.win === 9 && !(use & USE.garage) ? 0 : g.bw, g.fh], q = m.n
    m.quad([a[0], a[1], z0 - under], [c[0], c[1], z0 - under], [c[0], c[1], z1], [a[0], a[1], z1], s.wc, f, [0, -under, len, -under, len, h, 0, h], [len, h], [dy / len, -dx / len, 0])
    for (let k = q; k < m.n; k++) m.col[k * 4 + 3] = s.ca
  }
}

// ---------- Gerades Skelett (Straight Skeleton) für Umriss mit Höfen ----------
// Liefert je Kante die Dachfläche als Polygon aus Knoten {x,y,d}; d = Abstand zur Traufe. null, wenn nicht sauber lösbar.
export function skeleton(loops) {
  const E = [], V = [], arcs = [], act = new Set(), node = (x, y, d) => ({ x, y, d })
  for (const r of loops) {
    const b = E.length, n = r.length, N = r.map(p => node(p[0], p[1], 0)), vs = []
    for (let i = 0; i < n; i++) { const p = r[i], q = r[(i + 1) % n], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l < 1e-3) return null; const tx = (q[0] - p[0]) / l, ty = (q[1] - p[1]) / l; E.push({ tx, ty, nx: -ty, ny: tx, c: -ty * p[0] + tx * p[1], a: N[i], b: N[(i + 1) % n], arcs: [] }) }
    for (let i = 0; i < n; i++) vs.push({ eL: b + (i + n - 1) % n, eR: b + i, node: N[i], t: 0 })
    vs.forEach((v, i) => { v.next = vs[(i + 1) % n]; v.prev = vs[(i + n - 1) % n]; V.push(v) })
  }
  const setup = v => {
    const L = E[v.eL], R = E[v.eR], det = L.nx * R.ny - L.ny * R.nx, dot = L.nx * R.nx + L.ny * R.ny
    if (Math.abs(det) < 1e-5) { v.anti = dot < 0; v.vx = v.anti ? 0 : L.nx; v.vy = v.anti ? 0 : L.ny; v.qx = v.node.x - v.vx * v.t; v.qy = v.node.y - v.vy * v.t; v.reflex = false }
    else { v.qx = (L.c * R.ny - R.c * L.ny) / det; v.qy = (R.c * L.nx - L.c * R.nx) / det; v.vx = (R.ny - L.ny) / det; v.vy = (L.nx - R.nx) / det; v.reflex = det < 0; v.anti = false }
    act.add(v)
  }
  const at = (v, t) => [v.qx + v.vx * t, v.qy + v.vy * t]
  const arc = (v, n) => { if (v.node !== n) { const a = [v.node, n]; E[v.eL].arcs.push(a); E[v.eR].arcs.push(a) } }
  V.forEach(setup); let now = 0, guard = V.length * 8 + 20
  const kill2 = v => { // Schleife aus zwei Punkten = First
    if (v.next === v) { act.delete(v); return true } if (v.next.next === v) { arc({ node: v.node, eL: v.eL, eR: v.eR }, v.next.node); act.delete(v); act.delete(v.next); return true } return false }
  const merge = (v, w, x, y, t) => { // Kante v→w kollabiert
    const n = node(x, y, t); arc(v, n); arc(w, n); act.delete(v); act.delete(w); if (v.prev === w) return
    const u = { eL: v.eL, eR: w.eR, node: n, t, prev: v.prev, next: w.next }; u.prev.next = u; u.next.prev = u; if (kill2(u)) return; setup(u)
    if (u.anti) { const p = at(u.prev, t), q = at(u.next, t), dp = Math.hypot(p[0] - x, p[1] - y), dq = Math.hypot(q[0] - x, q[1] - y); if (--guard < 0) return; dq <= dp ? merge(u, u.next, q[0], q[1], t) : merge(u.prev, u, p[0], p[1], t) }
  }
  while (act.size) {
    if (--guard < 0) return null
    let bt = 1e9, ev = null
    for (const v of act) {
      const e = E[v.eR], w = v.next, dv = (v.vx - w.vx) * e.tx + (v.vy - w.vy) * e.ty, ds = (w.qx - v.qx) * e.tx + (w.qy - v.qy) * e.ty
      if (dv > 1e-9) { const t = ds / dv; if (t > now - 1e-5 && t < bt - 1e-7) { bt = t; ev = [v, null] } }
      if (v.reflex) for (const a of act) {
        if (a.eR === v.eL || a.eR === v.eR) continue; const o = E[a.eR], den = 1 - (o.nx * v.vx + o.ny * v.vy); if (den < 1e-7) continue
        const t = (o.nx * v.qx + o.ny * v.qy - o.c) / den; if (t < now - 1e-5 || t < v.t - 1e-5 || t >= bt - 1e-7) continue
        const p = at(v, t), A = at(a, t), B = at(a.next, t), s = p[0] * o.tx + p[1] * o.ty; if (s < A[0] * o.tx + A[1] * o.ty - 1e-4 || s > B[0] * o.tx + B[1] * o.ty + 1e-4) continue
        bt = t; ev = [v, a]
      }
    }
    if (!ev || bt > 500) return null
    now = Math.max(now, bt); const [v, a] = ev, p = at(v, now)
    if (!a) merge(v, v.next, p[0], p[1], now)
    else {
      const n = node(p[0], p[1], now), c = a.next; arc(v, n); act.delete(v)
      const u = { eL: v.eL, eR: a.eR, node: n, t: now, prev: v.prev, next: c }, w = { eL: a.eR, eR: v.eR, node: n, t: now, prev: a, next: v.next }
      if (a === v.prev || c === v) return null
      u.prev.next = u; c.prev = u; a.next = w; w.next.prev = w
      if (!kill2(u)) setup(u); if (act.has(w.next) || w.next === a) { if (!kill2(w)) setup(w) }
    }
  }
  const faces = []; let sum = 0
  for (const e of E) { // Bögen von b nach a verketten
    const f = [e.a, e.b], left = e.arcs.slice(); let cur = e.b
    while (cur !== e.a) { const i = left.findIndex(q => q[0] === cur || q[1] === cur); if (i < 0) return null; const [q] = left.splice(i, 1); cur = q[0] === cur ? q[1] : q[0]; if (cur !== e.a) f.push(cur) }
    const g = f.filter((q, i) => { const p = f[(i + f.length - 1) % f.length]; return i < 2 || Math.hypot(p.x - q.x, p.y - q.y) > 1e-3 }); if (left.length) return null
    let A = 0; for (let i = 0; i < g.length; i++) { const p = g[i], q = g[(i + 1) % g.length]; A += p.x * q.y - q.x * p.y } if (A < -1e-3) return null; sum += A / 2; faces.push({ e, p: g })
  }
  const want = loops.reduce((q, r) => q + area2(r), 0); return Math.abs(sum - want) < want * .01 + .05 ? faces : null
}

// Dachprofil: Liste [Abstand, Höhe] ab Wandflucht
const pz = (pr, d) => { let i = 1; while (i < pr.length - 1 && d > pr[i][0]) i++; const a = pr[i - 1], b = pr[i], t = (d - a[0]) / (b[0] - a[0] || 1); return a[1] + (b[1] - a[1]) * (i === pr.length - 1 ? Math.min(t, 1) : t) }
function roofFaces(b, s, ov) { // Flächen + Giebelkanten; ov = Dachüberstand
  const r = b.ring, pts = r.length + b.holes.reduce((q, h) => q + h.length, 0); if (pts > 64) return null
  const eave = offset(r, -ov), eh = b.holes.map(q => offset(q, -ov)); if (!eave || eh.some(q => !q)) return null
  const fs = skeleton([eave, ...eh]); if (!fs) return null
  const gab = []
  if (s.roof === 'gable' || s.roof === 'gambrel' || s.roof === 'half' || s.roof === 'round') {
    const tri = fs.map((f, i) => i).filter(i => i < r.length && fs[i].p.length === 3); let use = tri
    if (tri.length === 4 && r.length === 4) use = elen(r, 0) < elen(r, 1) ? [0, 2] : [1, 3]
    else use = tri.filter(i => { const n = r.length, u = fs[(i + n - 1) % n].e, v = fs[(i + 1) % n].e; return u.tx * v.tx + u.ty * v.ty < -.7 }) // nur wo beide Nachbarwände parallel laufen
    const seen = new Set()
    for (const i of use) {
      const f = fs[i], e = f.e; let A = f.p[2]; if (seen.has(A)) { const B = { ...A }; const pre = fs[(i + r.length - 1) % r.length], nxt = fs[(i + 1) % r.length]; for (const h of [pre, nxt]) { const j = h.p ? h.p.indexOf(A) : -1; if (j < 0) continue; h === pre ? h.p.splice(j, 0, B) : h.p.splice(j + 1, 0, B) } A = B } seen.add(A)
      const u = (A.x - e.a.x) * e.tx + (A.y - e.a.y) * e.ty, M = { x: e.a.x + e.tx * u, y: e.a.y + e.ty * u }, half = s.roof === 'half' ? .55 : 1, a = e.a, c = e.b, mk = (p, t) => ({ x: p.x + (M.x - p.x) * t, y: p.y + (M.y - p.y) * t, d: A.d * t })
      if (half < 1) { const qa = mk(a, half), qc = mk(c, half); for (let j = 0; j < fs.length; j++) { if (j === i) continue; const P = fs[j].p; for (let k = 0; k < P.length; k++) { const p = P[k], q = P[(k + 1) % P.length]; if (p === a && q === A || p === A && q === a) { P.splice(k + 1, 0, qa); k++ } else if (p === c && q === A || p === A && q === c) { P.splice(k + 1, 0, qc); k++ } } } A.x = M.x + (A.x - M.x) * (1 - half); A.y = M.y + (A.y - M.y) * (1 - half); f.p = [qa, qc, A]; f.lift = 1 } else { A.x = M.x; A.y = M.y; f.p = null }
      gab.push({ i, d: A.d, half, e, M })
    }
    if (tri.length === 4 && r.length === 4) for (const f of fs) if (f.p) f.p = f.p.filter((q, k) => k < 2 || f.p.indexOf(q) === k)
  }
  return { fs, gab, eave, eh, D: Math.max(...fs.flatMap(f => f.p ? f.p.map(q => q.d) : [0]), ...gab.map(g => g.d)) - ov }
}
const split = (p, d, up) => { const o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], A = up ? a.d >= d - 1e-6 : a.d <= d + 1e-6, B = up ? b.d >= d - 1e-6 : b.d <= d + 1e-6; if (A) o.push(a); if (A !== B) { const t = (d - a.d) / (b.d - a.d); o.push({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, d }) } } return o }
function poly3(m, P, n, uvs, col, f) { // ebenes Polygon über Grundrissprojektion
  const t = P.length === 3 ? [0, 1, 2] : earcut(P.flatMap(p => [p[0], p[1]])), s = m.n; P.forEach((p, i) => m.v(p[0], p[1], p[2], n[0], n[1], n[2], uvs[i][0], uvs[i][1], col, f))
  for (let i = 0; i < t.length; i += 3) { const [a, b, c] = [P[t[i]], P[t[i + 1]], P[t[i + 2]]]; (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) > 0 ? m.t(s + t[i], s + t[i + 1], s + t[i + 2]) : m.t(s + t[i], s + t[i + 2], s + t[i + 1]) }
}

// Einmal berechnen, von buildHouse und detailHouses genutzt: Traufhöhe zt (relativ), Dachprofil
function plan(b) {
  if (b._p) return b._p
  const s = spec(b), H = b.h - b.minh, base = b.minh; let p = { kind: 'flat', zt: b.h }
  if (s.k === 'canopy' || b.cls === 'roof') return b._p = { kind: 'canopy', zt: b.h }
  if (['dome', 'onion'].includes(s.roof)) { const rise = clamp(b.rh || Math.sqrt(b.area) * .5, 1, H * .7); p = { kind: 'dome', zt: b.h - rise, rise } }
  else if (s.roof === 'skillion') { const rise = clamp(b.rh || Math.sqrt(b.area) * .16, .4, H * .5); p = { kind: 'skillion', zt: b.h - rise, rise } }
  else if (s.roof !== 'flat' && b.area > 7) {
    let h = b.h; const tower = s.k === 'church' && b.area > 90 && s.roof === 'gable'; if (tower) h = Math.min(b.h, Math.max(7, Math.sqrt(b.area) * .85))
    const ov = s.roof === 'mansard' ? .12 : s.k === 'hall' ? .15 : s.k === 'church' ? .25 : b.area < 40 ? .2 : .45, F = roofFaces(b, s, ov)
    if (F && F.D > .3) {
      const cap2 = b.rh ? clamp(b.rh, .3, (h - base) * .75) : Math.min(s.k === 'church' ? 9 : 5.6, (h - base) * .52); let pr
      if (s.roof === 'mansard' || s.roof === 'gambrel') { const d1 = Math.min(1.15, F.D * .4), z1 = Math.min(2.75, cap2), up = b.rh ? Math.max(cap2 - z1, .1) : Math.min((F.D - d1) * .28, 1.5); pr = [[0, 0], [d1, z1], [Math.min(F.D, d1 + up / .28), z1 + up]] }
      else if (s.roof === 'round') { const rise = Math.min(cap2, F.D * .7); pr = [0, .08, .22, .42, .68, 1].map(t => [F.D * t, rise * Math.sqrt(1 - (1 - t) ** 2)]) }
      else { const rise = b.rh ? cap2 : Math.min(F.D * s.tan, cap2); pr = [[0, 0], [b.rh ? F.D : Math.min(F.D, rise / s.tan), rise]] }
      p = { kind: 'skel', F, pr, ov, zt: h - pr[pr.length - 1][1], tower }
    } else p = { kind: 'ring', zt: 0 }
    if (p.kind === 'ring') { let ok = 0; for (const [d, r0] of s.roof === 'mansard' ? [[1.25, 2.9], [.8, 2.2]] : [[4.5, 3.1], [3, 2.3], [1.8, 1.5], [1, .9]]) { const i = offset(b.ring, d), e = offset(b.ring, -.35); if (!i || !e || Math.abs(area2(i)) < 1) continue; const hi = b.holes.map(q => offset(q, d)); if (hi.some(q => !q)) continue; p = { kind: 'ring', d, i, e, hi, zt: b.h - Math.min(r0, H * .45) }; ok = 1; break } if (!ok) p = { kind: 'flat', zt: b.h } }
  }
  return b._p = p
}

function dome(m, x, y, z, r, rise, onion, col, f, seg = 20) { const p = []; for (let i = 0; i <= 9; i++) { const t = i / 9; p.push(onion ? [r * (t < .12 ? .86 + t * 1.6 : Math.max(.02, 1.06 * Math.cos((t - .12) / .88 * 1.57) ** .75 * (1 - .28 * t))), rise * t] : [r * Math.cos(t * 1.5708), rise * Math.sin(t * 1.5708)]) } m.lathe(x, y, z, p, seg, col, f); m.beam([x, y, z + rise * .98], [x, y, z + rise * 1.12 + .6], .09, [196, 170, 96], [HK.metal, 0]) }

export function buildHouse(m, b) {
  const s = spec(b), p = plan(b), { ring, holes, z0, minh, seed, area } = b, base = z0 + minh, top = z0 + b.h, under = minh > 0 ? 0 : 6, ze = z0 + p.zt, tr = s.trim, tf = [HK.paint, seed]
  if (p.kind === 'canopy') { // offenes Dach auf Stützen
    const t = Math.min(.35, b.h * .1); cap(m, ring, holes, top, [170, 170, 166], [K.gravel, seed]); const c0 = m.m; cap(m, ring, holes, top - t, [205, 203, 196], [0]); for (let i = c0; i < m.m; i += 3) { const q = m.idx[i]; m.idx[i] = m.idx[i + 1]; m.idx[i + 1] = q } for (let i = m.n - ring.length - holes.reduce((q, h) => q + h.length, 0); i < m.n; i++) m.nrm[i * 4 + 2] = -127
    ring.forEach((q, i) => { const n = ring[(i + 1) % ring.length]; m.quad([...q, top - t], [...n, top - t], [...n, top], [...q, top], [150, 156, 160], [HK.metal, seed]) }); const inn = offset(ring, .5) || ring, st = Math.max(1, Math.ceil(inn.length / 24))
    inn.forEach((q, i) => { if (i % st) return; const n = Math.max(1, Math.round(elen(inn, i) / 6)); for (let k = 0; k < n; k++) { const c = lerp(q, inn[(i + 1) % inn.length], k / n); m.beam([c[0], c[1], z0 - 2], [c[0], c[1], top - t], .16, [120, 126, 130], [HK.metal, seed]) } }); return
  }
  walls(m, ring, base, ze, under, b, s); for (const q of holes) walls(m, q, base, ze, under, b, s, true)
  const l = elen(ring, 0) || 1, ex = (ring[1][0] - ring[0][0]) / l, ey = (ring[1][1] - ring[0][1]) / l, R = rng(seed * 1e6)
  if (p.kind === 'skel') {
    const { F, pr, ov } = p, slope0 = (pr[1][1] - pr[0][1]) / (pr[1][0] - pr[0][0]), Z = d => ze + (d < ov ? (d - ov) * slope0 : pz(pr, d - ov))
    for (const f of F.fs) {
      if (!f.p) continue; const e = f.e, rings = [f.p]
      if (pr.length > 2 || p.pr[pr.length - 1][0] < F.D - .02) { let cur = f.p; rings.length = 0; for (let i = 1; i < pr.length; i++) { const d = pr[i][0] + ov, lo = split(cur, d, false); if (lo.length > 2) rings.push(lo); cur = split(cur, d, true); if (cur.length < 3) break } if (cur.length > 2) rings.push(cur) }
      for (const q of rings) {
        const mid = q.reduce((a, c) => a + c.d, 0) / q.length, sl = (Z(mid + .01) - Z(mid - .01)) / .02, c = Math.hypot(1, sl), n = [-e.nx * sl / c, -e.ny * sl / c, 1 / c], flat = Math.abs(sl) < .02
        const fe = s.rk === 'zinc' && s.roof === 'mansard' && sl > 1.2 && s.win === 2 ? (() => { const L = Math.hypot(e.b.x - e.a.x, e.b.y - e.a.y), g = grid(s, L, p.zt - minh); return L > 2.5 ? [K.zinc, seed, g.bw, 0] : s.rf })() : flat && s.rk !== 'zinc' ? [K.gravel, seed] : s.rf
        poly3(m, q.map(v => [v.x, v.y, Z(v.d)]), n, q.map(v => [(v.x - e.a.x) * e.tx + (v.y - e.a.y) * e.ty, (v.d - (fe[2] > .1 && s.rk === 'zinc' ? ov : 0)) * c]), flat && s.rk !== 'zinc' ? [132, 130, 126] : s.rc, fe)
      }
    }
    // Traufe: Brett und Untersicht; Giebel: Wand, Ortgang
    const loops = [[ring, F.eave], ...holes.map((q, i) => [q, F.eh[i]])], zu = Z(0), gi = new Map(F.gab.map(g => [g.i, g])), fas = s.roof === 'mansard' ? .3 : .2, white = s.mat === 1 || s.mat === 5 || s.small ? [222, 218, 208] : tr
    loops.forEach(([w, e], li) => { for (let k = 0; k < w.length; k++) { if (!li && gi.has(k)) continue; const n = (k + 1) % w.length; m.quad([...e[k], zu - fas], [...e[n], zu - fas], [...e[n], zu + .02], [...e[k], zu + .02], white, tf); m.quad([...w[k], zu - fas], [...w[n], zu - fas], [...e[n], zu - fas], [...e[k], zu - fas], mul(white, .85), tf, null, null, [0, 0, -1]) } })
    for (const g of F.gab) {
      const a = ring[g.i], c = ring[(g.i + 1) % ring.length], L = elen(ring, g.i), e = g.e, u = (g.M.x - a[0]) * e.tx + (g.M.y - a[1]) * e.ty, H = p.zt - minh, dA = g.d - ov, ds = pr.map(q => q[0]).filter(d => d > 0 && d < dA * g.half - .01), end = g.half
      const side = (o, dir) => ds.map(d => [o + dir(d), pz(pr, d)]); const prof = [[0, 0], [L, 0], ...ds.map(d => [L + (u - L) * d / dA, pz(pr, d)]), ...(end < 1 ? [[L + (u - L) * end, pz(pr, dA * end)], [u * end, pz(pr, dA * end)]] : [[u, pz(pr, dA)]]), ...ds.slice().reverse().map(d => [u * d / dA, pz(pr, d)])]
      const f = [K.wall + 32 * (s.win + 16 * (s.use & 64)), s.mat + seed, 0, H], q = m.n, rise = pz(pr, dA); for (const v of prof) m.v(a[0] + e.tx * v[0], a[1] + e.ty * v[0], ze + v[1], -e.nx, -e.ny, 0, v[0], H + v[1], s.wc, f, [L, -rise]); const t = earcut(prof.flat()); for (let i = 0; i < t.length; i += 3) { const [x, y, z] = [prof[t[i]], prof[t[i + 1]], prof[t[i + 2]]]; (y[0] - x[0]) * (z[1] - x[1]) - (z[0] - x[0]) * (y[1] - x[1]) > 0 ? m.t(q + t[i], q + t[i + 1], q + t[i + 2]) : m.t(q + t[i], q + t[i + 2], q + t[i + 1]) }
      for (let k = q; k < m.n; k++) m.col[k * 4 + 3] = s.ca
      // Ortgangbretter entlang der Schräge, außen und unten
      for (const [o, sgn] of [[e.a, 1], [e.b, -1]]) { const st = [0, ...ds.map(d => d + ov), ...(end < 1 ? [g.d * end] : [g.d])]; for (let i = 0; i + 1 < st.length; i++) { const P = (d, dz, inw) => { const t = d / g.d; return [o.x + (g.M.x - o.x) * t + e.nx * inw, o.y + (g.M.y - o.y) * t + e.ny * inw, Z(d) + dz] }, A0 = P(st[i], -.2, 0), A1 = P(st[i + 1], -.2, 0), B0 = P(st[i], .03, 0), B1 = P(st[i + 1], .03, 0), C0 = P(st[i], -.2, ov), C1 = P(st[i + 1], -.2, ov); if (sgn > 0) { m.quad(A0, A1, B1, B0, white, tf); m.quad(C0, C1, A1, A0, mul(white, .8), tf) } else { m.quad(A1, A0, B0, B1, white, tf); m.quad(C1, C0, A0, A1, mul(white, .8), tf) } } }
    }
    // Schornsteine an der Dachfläche nahe First
    if (s.k !== 'hall' && s.k !== 'church' && s.k !== 'garage' && s.k !== 'glass' && area > 45) {
      const big = area > 260, nc = s.roof === 'mansard' ? Math.min(5, 1 + (area / 150 | 0)) : big ? Math.min(3, 1 + (area / 300 | 0)) : 1, all = F.fs.filter(f => f.p && f.p.length > 2)
      p.ch = []; for (let k = 0; k < nc * 2 && p.ch.length < nc; k++) { const f = all[R() * all.length | 0], hi = f.p.reduce((a, c) => c.d > a.d ? c : a), e = f.e, x = hi.x - e.nx * .7 + e.tx * .5, y = hi.y - e.ny * .7 + e.ty * .5; if (hi.d < 1.3 + ov || !inRing(ring, x, y) || holes.some(q => inRing(q, x, y))) continue
        const w = s.roof === 'mansard' ? 1.9 : big ? 1.2 : .62, zr = Z(hi.d), ct = zr + (s.roof === 'mansard' ? 1.5 : .95), cc = s.mat === 1 || s.roof === 'mansard' || R() < .7 ? [140, 86, 68] : mul(s.wc, .92); m.box(x, y, zr - 1.6, w, .55, ct - zr + 1.6, cc, [HK.brick, seed, ct - zr + 1.6], e.tx, e.ty, false); m.box(x, y, ct, w + .14, .69, .1, [150, 146, 138], [HK.stone, seed], e.tx, e.ty)
        p.ch.push([x, y, ct, e, w]) } }
    if (p.tower) tower(m, b, s, F, ze)
    return
  }
  if (p.kind === 'ring') {
    const { d, i, e, hi } = p, rise = top - ze, mans = s.roof === 'mansard'
    const slope = (lo, up, src) => { for (let k = 0; k < lo.length; k++) { const n = (k + 1) % lo.length, len = Math.hypot(src[n][0] - src[k][0], src[n][1] - src[k][1]), g = grid(s, len, p.zt - minh), sl = Math.hypot(d, rise)
      m.quad([...lo[k], ze], [...lo[n], ze], [...up[n], top], [...up[k], top], s.rc, s.rk === 'zinc' ? [K.zinc, seed, mans && len > 2.5 ? g.bw : 0, rise] : s.rf, [0, 0, len, 0, len, sl, 0, sl], [len, sl])
      m.quad([...lo[k], ze - .3], [...lo[n], ze - .3], [...lo[n], ze], [...lo[k], ze], tr, tf); m.quad([...src[k], ze - .3], [...src[n], ze - .3], [...lo[n], ze - .3], [...lo[k], ze - .3], mul(tr, .85), tf, null, null, [0, 0, -1]) } }
    slope(e, i, ring); holes.forEach((q, k) => slope(offset(q, -.35) || q, hi[k], q)); cap(m, i, hi, top, [132, 130, 126], [K.gravel, seed])
    const nc = Math.min(5, 1 + (area / 160 | 0)); for (let k = 0; k < nc; k++) { const a = i[R() * i.length | 0], c = i[R() * i.length | 0], x = (a[0] + c[0]) / 2, y = (a[1] + c[1]) / 2; if (!inRing(i, x, y) || hi.some(q => inRing(q, x, y))) continue; m.box(x, y, top - .3, 1.9, .6, 1.7, [140, 88, 70], [HK.brick, seed, 1.7], ex, ey, false); for (let q = -1; q <= 1; q++) m.box(x + ex * q * .55, y + ey * q * .55, top + 1.4, .24, .24, .45, [164, 92, 66], [0], ex, ey, false) }
    return
  }
  const cx = ring.reduce((q, v) => q + v[0], 0) / ring.length, cy = ring.reduce((q, v) => q + v[1], 0) / ring.length
  if (p.kind === 'skillion') { // Pultdach quer zur längsten Seite
    let k = 0; ring.forEach((q, i) => { if (elen(ring, i) > elen(ring, k)) k = i }); const a = ring[k], c = ring[(k + 1) % ring.length], L = elen(ring, k), nx = -(c[1] - a[1]) / L, ny = (c[0] - a[0]) / L, o = offset(ring, -.25) || ring, ds = o.map(q => (q[0] - a[0]) * nx + (q[1] - a[1]) * ny), D = Math.max(...ds) || 1, z = q => ze + .05 + clamp(((q[0] - a[0]) * nx + (q[1] - a[1]) * ny) / D, -.1, 1) * p.rise, sl = p.rise / D, h = Math.hypot(1, sl)
    poly3(m, o.map(q => [q[0], q[1], z(q)]), [-nx * sl / h, -ny * sl / h, 1 / h], o.map(q => [(q[0] - a[0]) * ny - (q[1] - a[1]) * nx, ((q[0] - a[0]) * nx + (q[1] - a[1]) * ny) * h]), s.rc, s.rf)
    ring.forEach((q, i) => { const n = ring[(i + 1) % ring.length], u = o[i], v = o[(i + 1) % o.length], len = elen(ring, i), H = p.zt - minh, zq = z(q) - ze, zn = z(n) - ze; m.quad([...q, ze], [...n, ze], [...n, ze + zn], [...q, ze + zq], s.wc, [K.wall + 32 * 9, s.mat + seed, 0, H], [0, H, len, H, len, H + zn, 0, H + zq], [len, -1]); m.quad([...u, z(u) - .2], [...v, z(v) - .2], [...v, z(v) + .02], [...u, z(u) + .02], tr, tf); m.quad([...q, z(u) - .2], [...n, z(v) - .2], [...v, z(v) - .2], [...u, z(u) - .2], mul(tr, .8), tf) }); return
  }
  if (p.kind === 'dome') { cap(m, ring, holes, ze, [140, 138, 132], [K.gravel, seed]); let r = 1e9; ring.forEach((q, i) => { const n = ring[(i + 1) % ring.length], L = elen(ring, i) || 1; r = Math.min(r, Math.abs((n[0] - q[0]) * (cy - q[1]) - (cx - q[0]) * (n[1] - q[1])) / L) }); dome(m, cx, cy, ze, r * .96, p.rise, s.roof === 'onion', s.rc, s.rk === 'zinc' || s.rk === 'gravel' ? [K.zinc, seed] : s.rf); return }
  // Flachdach mit Attika, Abdeckblech, Dachaufbauten
  const H = b.h - minh, inn = H > 3.5 && area > 24 ? offset(ring, .28) : null
  if (inn) {
    const out = offset(ring, -.05) || ring, cop = s.mat === 7 || s.mat === 3 || s.mat === 4 ? [HK.metal, seed] : [HK.stone, seed], cc = s.mat === 3 || s.mat === 7 ? [130, 136, 140] : mul(tr, .96)
    for (let k = 0; k < ring.length; k++) { const n = (k + 1) % ring.length; m.quad([...out[k], top - .02], [...out[n], top - .02], [...out[n], top + .06], [...out[k], top + .06], cc, cop); m.quad([...out[k], top + .06], [...out[n], top + .06], [...inn[n], top + .06], [...inn[k], top + .06], cc, cop, null, null, [0, 0, 1]); m.quad([...inn[n], top - .6], [...inn[k], top - .6], [...inn[k], top + .06], [...inn[n], top + .06], mul(s.wc, .85), tf) }
    if (s.rk === 'glass' || s.k === 'glass') cap(m, inn, holes, top - .1, [150, 176, 180], [K.glass, 1, 1]); else cap(m, inn, holes, top - .6, s.rk === 'gravel' && b.rcol ? s.rc : [142, 139, 132], [K.gravel, seed])
    if (area > 140 && !holes.length && s.k !== 'glass') {
      const q = Math.sqrt(area); if (inRing(inn, cx, cy) && s.k !== 'hall') { m.box(cx, cy, top - .6, Math.min(6, q * .3), Math.min(4, q * .25), 2.7, mul(s.wc, .92), [HK.paint, seed], ex, ey, false); m.box(cx, cy, top + 2.1, Math.min(6, q * .3) + .2, Math.min(4, q * .25) + .2, .12, [140, 142, 142], [HK.metal, 0], ex, ey) }
      p.top = []; for (let k = 0; k < Math.min(7, area / 90); k++) { const x = cx + (R() - .5) * q * .75, y = cy + (R() - .5) * q * .75, w = 1 + R() * 1.4, d = .9 + R() * .8, h = .7 + R() * .7; if (inRing(inn, x, y) && inRing(inn, x + 1, y + 1)) { m.box(x, y, top - .45, w, d, h, [176, 178, 178], [HK.metal, seed], ex, ey, false); p.top.push([x, y, top - .45, w, d, h]) } }
      if (b.h > 120) m.beam([cx, cy, top], [cx, cy, top + b.h * .1], .7, [180, 182, 186], [HK.metal, 0])
    }
  } else cap(m, ring, holes, top, s.rk === 'glass' ? [150, 176, 180] : [140, 138, 132], s.rk === 'glass' ? [K.glass, 1, 1] : [K.gravel, seed])
}

function tower(m, b, s, F, ze) { // Kirchturm an der Giebelseite, quadratisch, mit Schallfenstern, Uhr und Helm
  const g = F.gab[0]; if (!g) return; const r = b.ring, i = g.i, e = g.e, L = elen(r, i), w = clamp(L * .42, 2.6, 7), c = lerp(r[i], r[(i + 1) % r.length], clamp(((g.M.x - r[i][0]) * e.tx + (g.M.y - r[i][1]) * e.ty) / L, .3, .7)), x = c[0] + e.nx * (w / 2 - .4), y = c[1] + e.ny * (w / 2 - .4)
  const h = b.h > (ze - b.z0) * 1.5 ? b.h * .66 : (ze - b.z0) * 1.75, spire = b.h > h * 1.2 ? b.h - h : w * 2.1, P = (u, v) => [x + e.tx * u * w / 2 + e.nx * v * w / 2, y + e.ty * u * w / 2 + e.ny * v * w / 2], ring = [P(-1, -1), P(1, -1), P(1, 1), P(-1, 1)], zt = b.z0 + h
  walls(m, ring, b.z0, zt, 6, b, { ...s, win: 9, use: USE.quoin, shop: false }); const pf = [HK.stone, b.seed]; m.box(x, y, zt - .35, w + .5, w + .5, .4, s.trim, pf, e.tx, e.ty); m.box(x, y, b.z0 + h * .62, w + .24, w + .24, .22, s.trim, pf, e.tx, e.ty)
  for (const [nx, ny, tx, ty] of [[-e.nx, -e.ny, e.tx, e.ty], [e.nx, e.ny, -e.tx, -e.ty], [e.tx, e.ty, e.nx, e.ny], [-e.tx, -e.ty, -e.nx, -e.ny]]) {
    const q = d => [x + nx * (w / 2 + d), y + ny * (w / 2 + d)], o = q(.02); m.box(o[0], o[1], zt - 3.6, w * .34, .16, 2.5, s.trim, pf, tx, ty); m.box(q(.06)[0], q(.06)[1], zt - 3.5, w * .26, .16, 2.3, [70, 62, 54], [HK.louvre, b.seed], tx, ty)
    const z = zt - 5, k = m.n, R = Math.min(.95, w * .2), D = [240, 236, 222]; m.v(q(.1)[0], q(.1)[1], z, nx, ny, 0, 0, 0, D, [0]); for (let a = 0; a <= 20; a++) { const t = a / 20 * 6.2832; m.v(q(.1)[0] + tx * Math.cos(t) * R, q(.1)[1] + ty * Math.cos(t) * R, z + Math.sin(t) * R, nx, ny, 0, 0, 0, D, [0]) } const cw = tx * ny - ty * nx < 0; for (let a = 1; a <= 20; a++) cw ? m.t(k, k + a, k + a + 1) : m.t(k, k + a + 1, k + a)
    const G = [[q(.13), R * .85, .5], [q(.13), R * .6, 2.2]]; for (const [O, l, a] of G) m.beam([O[0], O[1], z], [O[0] + tx * Math.cos(a) * l, O[1] + ty * Math.cos(a) * l, z + Math.sin(a) * l], .06, [40, 36, 30]) }
  const S = [P(-1.1, -1.1), P(1.1, -1.1), P(1.1, 1.1), P(-1.1, 1.1)], sf = s.rk === 'zinc' ? [K.zinc, b.seed] : [K.tile, b.seed, 2], sc = s.rk === 'tile' || s.rk === 'barrel' ? s.rc : [92, 100, 104]; for (let k = 0; k < 4; k++) m.tri([...S[k], zt + .05], [...S[(k + 1) % 4], zt + .05], [x, y, zt + spire], sc, sf, [0, 0, w * 1.1, 0, w * .55, spire])
  m.beam([x, y, zt + spire - .2], [x, y, zt + spire + 1.6], .09, [190, 164, 92], [HK.metal, 0]); m.beam([x - e.tx * .4, y - e.ty * .4, zt + spire + 1.1], [x + e.tx * .4, y + e.ty * .4, zt + spire + 1.1], .08, [190, 164, 92], [HK.metal, 0])
}

// ---------- Nahbereich: echte Geometrie, am Fensterraster des Shaders ausgerichtet ----------
const PLANT = [[70, 104, 48], [88, 116, 58], [58, 88, 50], [104, 122, 66]], BLOOM = [[176, 58, 62], [198, 120, 140], [214, 178, 84], [206, 202, 196]], IRON = [38, 40, 42], ZINC = [142, 148, 150], WHITE = [226, 223, 214]
const PF = [HK.paint, .3], MF = [HK.metal, .4], SF = [HK.stone, .2], WF = [HK.wood, .3]
let TRIS = 9e5

function sweep(m, P, u0, u1, v, prof, col, f, caps = true) { // Profil [[Tiefe, Höhe]...] entlang der Wand ziehen (von unten nach oben)
  for (let i = 0; i + 1 < prof.length; i++) { const [a, h] = prof[i], [b, k] = prof[i + 1], L = u1 - u0, y = Math.hypot(b - a, k - h); m.quad(P(u0, v + h, a), P(u1, v + h, a), P(u1, v + k, b), P(u0, v + k, b), col, f, [u0, h, u0 + L, h, u0 + L, h + y, u0, h + y]) }
  if (caps) for (let i = 1; i + 1 < prof.length; i++) { const q = j => prof[j]; m.tri(P(u1, v + q(0)[1], q(0)[0]), P(u1, v + q(i + 1)[1], q(i + 1)[0]), P(u1, v + q(i)[1], q(i)[0]), col, f); m.tri(P(u0, v + q(0)[1], q(0)[0]), P(u0, v + q(i)[1], q(i)[0]), P(u0, v + q(i + 1)[1], q(i + 1)[0]), col, f) }
}
const CORN = [[0, 0], [.06, 0], [.09, .07], [.09, .10], [.22, .20], [.27, .28], [.36, .30], [.36, .38], [.40, .40], [.40, .44], [0, .50]], CORNS = [[0, 0], [.05, 0], [.07, .05], [.16, .13], [.20, .13], [.20, .19], [0, .22]], BAND = [[0, 0], [.05, .02], [.08, .07], [.08, .12], [.03, .16], [0, .17]], SILL = [[0, -.09], [.11, -.09], [.13, -.10], [.15, -.085], [.15, -.05], [0, -.015]]

function leafy(m, p, w, h, seed, col, n = 3) { // kleiner Busch aus gekreuzten Laubkarten
  for (let i = 0; i < n; i++) { const a = i / n * 3.1416 + seed * 6, x = Math.cos(a) * w / 2, y = Math.sin(a) * w / 2, A = [p[0] - x, p[1] - y, p[2]], B = [p[0] + x, p[1] + y, p[2]], C = [B[0], B[1], B[2] + h], D = [A[0], A[1], A[2] + h], f = [K.leaf, seed, .9, 1], n2 = [0, 0, 1]; m.quad(A, B, C, D, col, f, null, null, n2); m.quad(B, A, D, C, col, f, [1, 0, 0, 0, 0, 1, 1, 1], null, n2) }
}

export function detailHouses(m, houses, o, lon, lat, r, max = 9e5) { TRIS = max; // o = Versatz der Kachel im Zielrahmen
  const near = []; for (const b of houses) { const d = dist(b.lon, b.lat, lon, lat) - Math.sqrt(b.area) * .6; if (d < r) near.push([d, b]) } near.sort((a, b) => a[0] - b[0])
  const [vx, vy] = [-o[0], -o[1]], boxes = near.map(([, b]) => { let a = 1e9, c = 1e9, d = -1e9, e = -1e9; for (const p of b.ring) { a = Math.min(a, p[0]); c = Math.min(c, p[1]); d = Math.max(d, p[0]); e = Math.max(e, p[1]) } return [a, c, d, e, b] })
  // Liegt ein Punkt vor der Wand in einem Nachbarhaus? Dann Brandwand: keine Fensterläden, Balkone ...
  const hidden = (x, y, z, self) => { for (const [a, c, d, e, b] of boxes) if (b !== self && x > a && x < d && y > c && y < e && b.z0 + b.h > z && inRing(b.ring, x, y) && !b.holes.some(q => inRing(q, x, y))) return true; return false }
  for (const [d, b] of near) { if (m.m / 3 > TRIS) break; try { detailOne(m, b, o, Math.max(0, d), hidden, vx, vy) } catch (e) { console.warn('Hausdetail', e) } }
}

function detailOne(m, b, o, dh, hidden, vx, vy) {
  const s = spec(b), p = plan(b), R = rng(Math.floor(b.seed * 1024) * 977 + 5), z0 = b.z0, { mat, win } = s; if (p.kind === 'canopy' || b.minh > 6) return
  const zt = p.zt, H = zt - b.minh, hx = (n) => R() < n, tf = [HK.paint, b.seed], sf = [HK.stone, b.seed], base = s.wc, trim = s.trim, stone = mat === 1 ? [186, 176, 156] : mul(base, 1.05), fr = s.reg === REG.france && !s.small, am = s.reg === REG.america
  const doorc = DOORC[Math.floor(b.seed * 8191) % 8], balMode = win === 2 && fr ? 9 : s.k === 'house' || s.small || s.k && s.k !== 'house' && b.cls !== 'apartments' || win === 3 || win > 6 ? 0 : R() < .62 ? 1 + (R() * 3 | 0) : 0, balCol = R() * 3 | 0, awn = R() < .55, acu = [REG.asia, REG.med, REG.tropic, REG.arid].includes(s.reg) ? .16 : am ? .10 : .01, fire = am && mat === 1 && !s.small && H > 12 && R() < .7, ant = R(), boxf = R()
  if (dh < 170) for (const [x, y, ct, e, w] of p.ch || []) { const np = Math.max(1, Math.round(w / .42)); for (let q = 0; q < np; q++) { const c = (q - (np - 1) / 2) * .42; m.box(x + e.tx * c + o[0], y + e.ty * c + o[1], ct + .1 + o[2], .22, .22, .4, [164, 92, 66], [0], e.tx, e.ty, false) } }
  const rings = [b.ring, ...b.holes]
  rings.forEach((ring, ri) => { const n = ring.length; for (let i = 0; i < n; i++) {
    if (m.m / 3 > TRIS) return
    const a = ring[i], q = ring[(i + 1) % n], len = elen(ring, i); if (len < 1.2) continue
    const ux = (q[0] - a[0]) / len, uy = (q[1] - a[1]) / len, nx = uy, ny = -ux, mx = (a[0] + q[0]) / 2, my = (a[1] + q[1]) / 2, face = (vx - a[0]) * nx + (vy - a[1]) * ny
    const along = clamp((vx - a[0]) * ux + (vy - a[1]) * uy, 0, len), D = Math.hypot(vx - a[0] - ux * along, vy - a[1] - uy * along), L0 = D < 48 && face > -4, L1 = D < 100 && face > -10; if (!L1 && D > 170 || face < -40 && D > 60) continue
    const hid = hidden(mx + nx * .5, my + ny * .5, z0 + H * .6, b), g = grid(s, len, H), P = (u, v, w) => [a[0] + ux * u + nx * w + o[0], a[1] + uy * u + ny * w + o[1], z0 + b.minh + v + o[2]]
    const bx = (u, v, w, h, d, c, f = PF, w0 = 0) => { const c0 = P(u + w / 2, v, w0 + d / 2); m.box(c0[0], c0[1], c0[2], w, d, h, c, f, ux, uy) }
    const tilt = (u, v, w0, w, h, th, col, f) => { const A = P(u, v, w0), B = P(u + w, v, w0), C = P(u + w, v + h, w0 + th), D2 = P(u, v + h, w0 + th); m.quad(A, B, C, D2, col, f, [0, 0, w, 0, w, Math.hypot(h, th), 0, Math.hypot(h, th)]); m.quad(B, A, D2, C, col, f, [w, 0, 0, 0, 0, Math.hypot(h, th), w, Math.hypot(h, th)]) }
    if (hid && zt < 40) { if (p.kind !== 'flat') continue; continue }
    const W = WINT[win], shop = s.shop && ri === 0 && g.n > 1, garage = s.use & USE.garage && doorWall(ring, i) && len > 2.3 && !ri, door = !ri && win < 7 && win !== 3 && doorWall(ring, i) ? Math.floor(b.seed * 7919) % g.bays : -1
    // Traufgesims, Etagenbänder, Sockel
    const flat = p.kind === 'flat'
    if (mat < 3 || mat === 6) { if (H > 5) sweep(m, P, -.02, len + .02, H - (fr || H > 11 ? .52 : .24) - (flat ? .12 : .22), fr || H > 11 && (b.seed * 53 % 1) < .6 ? CORN : CORNS, trim, tf); if (g.n > 1 && L1 && (win === 2 || s.use & USE.frame)) { sweep(m, P, 0, len, g.gf - .15, BAND, trim, tf); if (win === 2 && g.n > 4) sweep(m, P, 0, len, g.gf + (g.n - 2) * g.fh - .15, BAND, trim, tf) } }
    if (fr && H > 9 && L0) for (let u = .25; u < len - .1; u += .42) bx(u, H - .68, .15, .15, .20, trim, tf) // Konsolen unter dem Gesims
    if ((mat === 0 || mat === 2 || mat === 1) && L1 && !shop) { // Sockel, an Türen unterbrochen
      const dw = Math.min(1.5, g.bw * .62), dx = door >= 0 ? (door + .5) * g.bw - dw / 2 - .16 : -1; const sock = (u, v) => v - u > .05 && !garage && sweep(m, P, u, v, 0, [[0, -1], [.05, -1], [.05, .40], [0, .45]], mat === 1 ? [150, 142, 128] : mul(base, .72), sf, false); if (dx >= 0) { sock(0, dx); sock(dx + dw + .32, len) } else sock(0, len) }
    if (s.use & USE.quoin && L0 && H > 4 && len > 3) for (let v = .5, k = 0; v < H - .8; v += .34, k++) { const w = k % 2 ? .34 : .52; bx(-.02, v + .01, w, .315, .035, mat === 1 ? [190, 178, 154] : mul(base, 1.03), sf); bx(len - w + .02, v + .01, w, .315, .035, mat === 1 ? [190, 178, 154] : mul(base, 1.03), sf) }
    // Dachrinne und Fallrohr
    if (['skel', 'ring'].includes(p.kind) && L1 && s.k !== 'church' && !(p.F?.gab.some(q => q.i === i) && !ri)) {
      const ov = p.ov ?? .35, slope = p.pr ? (p.pr[1][1] / p.pr[1][0]) : .7, vz = H - (p.pr ? ov * slope : 0) - .13, gr = s.rk === 'zinc' || s.reg === REG.france || s.reg === REG.central ? ZINC : WHITE, pr = []; for (let k = 0; k <= (L0 ? 6 : 3); k++) { const t = k / (L0 ? 6 : 3) * 3.1416; pr.push([ov + .02 + .065 - Math.cos(t) * .065, .065 - Math.sin(t) * .065]) }
      sweep(m, P, -ov * .9, len + ov * .9, vz, pr, gr, MF); if (L0) { const inn = pr.map(q => [q[0], q[1] + .008]).reverse(); sweep(m, P, -ov * .9, len + ov * .9, vz, inn, mul(gr, .6), MF, false); for (let u = .3; u < len; u += .8) bx(u, vz - .012, .025, .085, .16, mul(gr, .8), MF, ov) }
      const du = .22, C = (v, w) => P(du, v, w), t = .095; const seg = (A, B) => m.beam(A, B, t, gr, MF); if ((i % 2 === 0 || len > 14) && len > 2) { seg(C(vz, ov + .08), C(vz - .22, ov + .08)); seg(C(vz - .2, ov + .08), C(vz - .55, .12)); const lo = P(du, .02, .12); m.lathe(lo[0], lo[1], lo[2], [[.05, 0], [.05, vz - .55]], L0 ? 10 : 6, gr, MF); if (L0) for (let v = .5; v < vz - .6; v += 2) { const c = P(du, v, .12); m.lathe(c[0], c[1], c[2], [[.058, 0], [.064, .01], [.064, .05], [.058, .06]], 10, mul(gr, .8), MF); bx(du - .015, v + .01, .03, .035, .1, mul(gr, .7), MF) } }
      if (L0 && s.rk !== 'zinc' && s.reg === REG.central && p.pr && slope > .4) for (const k of [0, 1]) { const v = H + (.9 + k * .16) * slope, A = P(0, v, -.9 - k * .16 + 0), B = P(len, v, -.9 - k * .16); m.beam([A[0], A[1], A[2] + .08], [B[0], B[1], B[2] + .08], .03, mul(ZINC, .8), MF) } // Schneefang
    }
    if (garage && L0) { const gw = g.bw * .84; for (let c = 0; c < g.bays; c++) { const u = c * g.bw + (g.bw - gw) / 2, h = Math.min(2.35, g.gf * .86); bx(u - .08, 0, .08, h + .08, .05, WHITE); bx(u + gw, 0, .08, h + .08, .05, WHITE); bx(u, h, gw, .08, .05, WHITE); bx(u + gw / 2 - .09, .95, .18, .035, .06, IRON, MF) } const c = P(len / 2, Math.min(2.7, H - .2), .1); m.box(c[0], c[1], c[2], .22, .12, .16, IRON, MF, ux, uy); m.box(c[0] + nx * .02, c[1] + ny * .02, c[2] - .03, .16, .1, .03, [255, 226, 180], [K.lamp, 0], ux, uy) }
    if (win >= 7) { if (win === 7 && L1 && H > 5) { for (let c = 0; c <= g.bays; c++) { const u = clamp(c * g.bw, .35, len - .35); bx(u - .35, -.5, .7, H * .55 + .5, .7, stone, sf); bx(u - .35, H * .55, .7, H * .22, .4, stone, sf); tilt(u - .35, H * .55, .7, .7, .35, -.3, mul(stone, .9), sf) } sweep(m, P, 0, len, H * .19, BAND, stone, sf) } if (win === 8 && L0) for (let u = 2; u < len; u += 9) { const v = Math.min(3.6, H * .7); bx(u, 0, 3.4, v, .06, [122, 130, 134], [HK.louvre, 0]); bx(u - .12, 0, .12, v + .12, .1, [206, 170, 60], MF); bx(u + 3.4, 0, .12, v + .12, .1, [206, 170, 60], MF); bx(u, v, 3.4, .12, .1, [150, 152, 150], MF) } continue }
    if (win === 3) { if (L1) for (let f = 1; f < g.n && m.m / 3 < TRIS; f++) bx(0, g.gf + (f - 1) * g.fh - .05, len, .1, .09, [120, 126, 130], MF); if (L0) for (let c = 0; c <= g.bays; c++) bx(c * g.bw - .03, 0, .06, Math.min(H, 60), .12, [120, 126, 130], MF); continue }
    // ---- Etagen und Achsen ----
    const shc = SHU[s.sh], shu = s.use & USE.shutter, balRoom = !hidden(mx + nx * 1.7, my + ny * 1.7, z0 + H * .5, b), feu = fire && !ri && balRoom && len > 5 ? Math.min(g.bays - 1, Math.floor(b.seed * 331) % g.bays) : -1
    for (let f = 0; f < g.n; f++) {
      const v0 = f ? g.gf + (f - 1) * g.fh : 0, fh = f ? g.fh : g.gf, ground = f === 0
      if (ground && shop) { shopFront(); continue }
      const long = balMode === 9 && !ri && len > 5 && balRoom && (f === 2 && g.n > 3 || f === g.n - 1 && g.n > 4)
      if (long) { balcony(.35, v0 - .04, len - .7, .8, 2); for (let u = .7; u < len - .5; u += g.bw) if (L0) bx(u - .1, v0 - .42, .2, .38, .5, trim, tf) }
      for (let c = 0; c < g.bays; c++) {
        const u0 = c * g.bw + g.bw * (1 - W[0]) / 2, w = g.bw * W[0], y0 = v0 + fh * W[1], h = fh * (W[2] - W[1]), wd = Math.hypot(vx - a[0] - ux * (u0 + w / 2), vy - a[1] - uy * (u0 + w / 2)), n0 = wd < 45, n1 = wd < 85, rr = R(), r2 = R(), r3 = R()
        if (ground && c === door) { doorAt(c); continue } if (!n1 && !L1) continue
        // Sohlbank mit Tropfkante
        if (mat !== 5 && mat !== 8 || n0) sweep(m, P, u0 - .1, u0 + w + .1, y0, n0 ? SILL : [[0, -.09], [.15, -.09], [.15, -.05], [0, -.015]], mat === 5 || mat === 8 ? WHITE : r3 < 0 ? ZINC : s.reg === REG.central && mat === 0 ? [150, 154, 154] : stone, s.reg === REG.central && mat === 0 ? MF : sf, n0)
        if (n1 && mat !== 4) {
          if (win === 2 && fr) { // Haussmann: profilierte Gewände, Verdachung, Schlussstein
            for (const u of [u0 - .15, u0 + w + .02]) { bx(u, y0, .13, h + .02, .045, trim, tf); if (n0) bx(u + .03, y0, .07, h, .07, trim, tf) } bx(u0 - .15, y0 + h + .02, w + .3, .14, .05, trim, tf); if (f === 1 || f === 2) { sweep(m, P, u0 - .22, u0 + w + .22, y0 + h + .2, CORNS, trim, tf); if (n0) for (const u of [u0 - .17, u0 + w + .06]) bx(u, y0 + h - .06, .11, .28, .13, trim, tf) } else if (n0) bx(u0 + w / 2 - .09, y0 + h - .02, .18, .26, .09, trim, tf)
          } else if (mat === 1) { for (let k = 0; k < (n0 ? 1 : 0); k++) sweep(m, P, u0 - .16, u0 + w + .16, y0 + h, [[0, 0], [.035, 0], [.035, .2], [0, .2]], s.use & USE.frame ? stone : mul(base, .86), s.use & USE.frame ? sf : [HK.brick, b.seed, 2]); if (n0 && s.use & USE.frame) bx(u0 + w / 2 - .1, y0 + h - .01, .2, .26, .06, stone, sf) }
          else if (s.use & USE.frame) { for (const u of [u0 - .13, u0 + w]) bx(u, y0, .13, h, .03, trim, tf); bx(u0 - .13, y0 + h, w + .26, .16, .035, trim, tf); if (f === 1 && H > 10) sweep(m, P, u0 - .2, u0 + w + .2, y0 + h + .18, CORNS, trim, tf) }
          else if (mat === 5) { for (const u of [u0 - .11, u0 + w]) bx(u, y0 - .05, .11, h + .05, .035, WHITE); bx(u0 - .15, y0 + h, w + .3, .14, .05, WHITE) }
        }
        if (shu && n1) { // Klappläden mit Rahmen, Lamellen und Beschlag
          const sw = Math.min(w * .5, (g.bw - w) * .5 - .06), closed = rr > .93, amt = [HK.louvre, b.seed]; if (sw > .15) for (const e of [0, 1]) { const u = closed ? u0 + e * w / 2 : e ? u0 + w + .02 : u0 - .02 - sw, sw2 = closed ? w / 2 : sw; bx(u, y0, sw2, h, .035, shc, amt, .012); if (n0) { for (const q2 of [0, h * .48, h - .08]) bx(u, y0 + q2, sw2, .08, .046, mul(shc, 1.08), tf, .012); for (const q2 of [0, sw2 - .055]) bx(u + q2, y0, .055, h, .046, mul(shc, 1.08), tf, .012); for (const q2 of [.18, .82]) bx(e ? u : u + sw2 - .16, y0 + h * q2, .16, .025, .055, IRON, MF, .012) } } }
        const hasB = !long && !ground && balRoom && !ri && (balMode === 1 && c % 3 === 1 || balMode === 2 && c % 2 === 0 || balMode === 3 && (c + 1) % 4 < 2 && g.bays > 3) && f < g.n
        if (hasB && c !== feu) balcony(c * g.bw + .12, v0 - .02, Math.min(g.bw - .24, len), 1.25, balCol, r2)
        else if (!long && win === 2 && n1) { rail(u0 - .02, y0, w + .04, .12, .9, n0 ? .115 : .23, true) } // Fenstergitter
        else if (n0 && boxf < .5 && rr < .22 && !ground) { bx(u0 + .06, y0 + .0, w - .12, .17, .19, r2 < .5 ? [118, 72, 52] : [66, 64, 60], WF, .02); for (let k = 0; k < 4; k++) { const c2 = P(u0 + .2 + k * (w - .4) / 3, y0 + .13, .12); leafy(m, c2, .34, .3, (k * 31 + (r2 * 97 | 0)) % 97 / 100, r3 < .55 && k % 2 ? BLOOM[(r2 * 40 | 0) % 4] : PLANT[(k + (r3 * 9 | 0)) % 4], 2) } }
        if (n0 && r3 < acu && !ground && c !== feu) { const u = u0 + w + .06 + .05, v = v0 + .12, aw = Math.min(.8, g.bw - w - .2); if (am) { bx(u0 + w * .15, y0 + .02, w * .7, .4, .42, [206, 206, 200], [HK.louvre, 0]) } else if (aw > .5) { bx(u, v, aw, .55, .3, [218, 218, 212], MF, .08); const c3 = P(u + aw * .4, v + .28, .39), k0 = m.n; m.v(...c3, nx, ny, 0, 0, 0, [60, 62, 64], MF); for (let k = 0; k <= 12; k++) { const t = k / 12 * 6.2832; m.v(c3[0] + ux * Math.cos(t) * .2, c3[1] + uy * Math.cos(t) * .2, c3[2] + Math.sin(t) * .2, nx, ny, 0, 0, 0, [60, 62, 64], MF) } for (let k = 1; k <= 12; k++) m.t(k0, k0 + k, k0 + k + 1); for (const e of [.12, aw - .15]) bx(u + e, v - .05, .03, .05, .4, IRON, MF); m.beam(P(u + aw - .05, v + .1, .1), P(u + aw - .05, v - .9, .04), .035, [214, 212, 204], PF) } }
        else if (n0 && r2 > .985 && !ground) { const c3 = P(u0 + w + .3, y0 + .4, .45); m.beam(P(u0 + w + .3, y0 + .3, 0), c3, .04, ZINC, MF); dish(m, c3, nx, ny) }
      }
      if (feu >= 0 && f && L1) { // New Yorker Feuertreppe
        const u = Math.max(.1, feu * g.bw - .3), w = Math.min(len - u - .1, g.bw * 1.7 + .5), d2 = 1.15; for (let k = 0; k <= (L0 ? 9 : 3); k++) m.beam(P(u, v0 - .05, .08 + k * (d2 - .1) / (L0 ? 9 : 3)), P(u + w, v0 - .05, .08 + k * (d2 - .1) / (L0 ? 9 : 3)), .035, IRON, MF); for (const e of [0, w]) m.beam(P(u + e, v0 - .08, 0), P(u + e, v0 - .08, d2), .06, IRON, MF); for (const e of [0, w]) m.beam(P(u + e, v0 - .7, 0), P(u + e, v0 - .1, d2 * .8), .035, IRON, MF); rail(u, v0 - .05, w, d2, .95, L0 ? .15 : .4, false, true)
        if (f < g.n - 1) { const up = g.fh, sx = f % 2 ? 1 : -1, ua = u + (sx > 0 ? .35 : w - .35), ub = ua + sx * (w - .9); for (const e of [.45, .95]) m.beam(P(ua, v0, e), P(ub, v0 + up, e), .05, IRON, MF); if (L0) for (let k = 1; k < 13; k++) { const t = k / 13, q2 = P(ua + (ub - ua) * t, v0 + up * t, .7); m.box(q2[0], q2[1], q2[2], .2, .5, .025, IRON, MF, ux, uy) } }
        if (f === 1) { m.beam(P(u + .3, v0, d2 - .05), P(u + .3, 2.3, d2 - .05), .04, IRON, MF); m.beam(P(u + .7, v0, d2 - .05), P(u + .7, 2.3, d2 - .05), .04, IRON, MF); for (let v = 2.4; v < v0; v += .3) m.beam(P(u + .3, v, d2 - .05), P(u + .7, v, d2 - .05), .025, IRON, MF) } }
    }
    // Holzhaus: Eckbretter; Fachwerk: vorstehende Balken
    if (mat === 5 && L1) for (const u of [-.03, len - .09]) bx(u, 0, .12, H, .035, WHITE)
    if (mat === 8 && L1) { const wd = [58, 42, 32], s2 = g.bw / 2, nk = Math.round(len / s2); for (let k = 0; k <= nk; k++) { let seg = [[0, H]]; if (k % 2) seg = Array.from({ length: g.n }, (_, f) => [(f ? g.gf + (f - 1) * g.fh : 0), (f ? g.gf + (f - 1) * g.fh : 0) + (f ? g.fh : g.gf) * W[1]]); for (const [v, e] of seg) bx(clamp(k * s2 - .085, -.02, len - .15), v, .17, e - v, .035, wd, [HK.wood, b.seed, 1]) } for (let f = 0; f <= g.n; f++) bx(0, (f ? g.gf + (f - 1) * g.fh : 0) - (f ? .1 : 0), len, .2, .045, wd, [HK.wood, b.seed]) }

    function rail(u, v, w, d, h, step, orn, sides = false) { // Gitter: Handlauf, Stäbe, Zierkreise
      const f = MF; m.beam(P(u, v + h, d), P(u + w, v + h, d), .045, IRON, f); m.beam(P(u, v + .08, d), P(u + w, v + .08, d), .028, IRON, f); if (orn) m.beam(P(u, v + h - .16, d), P(u + w, v + h - .16, d), .02, IRON, f)
      const k = Math.max(1, Math.round(w / step)); for (let j = 0; j <= k; j++) m.beam(P(u + w * j / k, v + .02, d), P(u + w * j / k, v + h, d), j % 8 === 0 ? .032 : .016, IRON, f)
      if (orn && step < .2 && w < 12) for (let j = 0; j < Math.floor(w / .46); j++) { const c = u + w * (j + .5) / Math.floor(w / .46); for (let q2 = 0; q2 < 6; q2++) { const t0 = q2 / 6 * 6.283, t1 = (q2 + 1) / 6 * 6.283; m.beam(P(c + Math.cos(t0) * .15, v + .4 + Math.sin(t0) * .2, d + .01), P(c + Math.cos(t1) * .15, v + .4 + Math.sin(t1) * .2, d + .01), .02, IRON, f) } }
      if (sides) for (const e of [u, u + w]) { m.beam(P(e, v + h, 0), P(e, v + h, d), .045, IRON, f); m.beam(P(e, v + .08, 0), P(e, v + .08, d), .028, IRON, f); const n2 = Math.max(1, Math.round(d / step)); for (let j = 1; j < n2; j++) m.beam(P(e, v + .02, d * j / n2), P(e, v + h, d * j / n2), .016, IRON, f) }
    }
    function balcony(u, v, w, d, kind, r = R()) { // kind: 0 Stäbe, 1 Glas, 2 Haussmann/massiv
      const hau = win === 2 && fr, c0 = hau ? trim : [186, 184, 178]; hau ? sweep(m, P, u, u + w, v - .16, [[0, 0], [d - .14, 0], [d - .06, .05], [d - .06, .09], [d, .12], [d, .18], [0, .2]], c0, sf) : bx(u, v - .16, w, .18, d, c0, [HK.stone, b.seed]); const cu = u + w / 2, wd = Math.hypot(vx - a[0] - ux * cu, vy - a[1] - uy * cu), n0 = wd < 45 + w / 2, st = n0 ? .115 : .26
      if (hau) { rail(u + .03, v + .04, w - .06, d - .06, .95, st, true, true) }
      else if (kind === 1) { for (const [A, B, C, E2] of [[u, d - .04, w, 0]]) { m.quad(P(u, v + .1, d - .03), P(u + w, v + .1, d - .03), P(u + w, v + 1, d - .03), P(u, v + 1, d - .03), [128, 150, 152], [K.glass, 1]); m.quad(P(u + w, v + .1, d - .05), P(u, v + .1, d - .05), P(u, v + 1, d - .05), P(u + w, v + 1, d - .05), [128, 150, 152], [K.glass, 1]) } for (const e of [u + .02, u + w - .02]) { m.quad(P(e, v + .1, d - .03), P(e, v + .1, 0), P(e, v + 1, 0), P(e, v + 1, d - .03), [128, 150, 152], [K.glass, 1]); m.quad(P(e, v + .1, 0), P(e, v + .1, d - .03), P(e, v + 1, d - .03), P(e, v + 1, 0), [128, 150, 152], [K.glass, 1]) } m.beam(P(u, v + 1.03, d - .04), P(u + w, v + 1.03, d - .04), .05, ZINC, MF); for (let k = 0; k <= Math.ceil(w / 1.2); k++) m.beam(P(u + .02 + (w - .04) * k / Math.ceil(w / 1.2), v, d - .04), P(u + .02 + (w - .04) * k / Math.ceil(w / 1.2), v + 1.03, d - .04), .04, ZINC, MF) }
      else if (kind === 2) { bx(u, v, w, .95, .1, mul(base, .95), tf, d - .1); for (const e of [u, u + w - .1]) { const c = P(e + .05, v, d / 2 - .05); m.box(c[0], c[1], c[2], .1, d - .1, .95, mul(base, .95), tf, ux, uy) } bx(u - .02, v + .95, w + .04, .05, .15, [170, 168, 162], sf, d - .125) }
      else rail(u + .03, v + .02, w - .06, d - .05, 1, n0 ? .12 : .28, false, true)
      if (!n0 || w > 9 && !hau) return; const fl = v + .02, pc = (k) => PLANT[(k + (r * 9 | 0)) % 4]
      const np = hau ? Math.min(6, w / 2.4 | 0) : r < .75 ? 2 : 0; for (let k = 0; k < np; k++) { const pu = hau ? u + (k + .3 + (k * 37 % 10) / 25) * w / np : u + .22 + k * .42, c = P(pu, fl, d - .3); m.lathe(c[0], c[1], c[2], [[.09, 0], [.13, .22], [.14, .24], [.12, .24]], 8, [150, 84, 60], PF); leafy(m, [c[0], c[1], c[2] + .2], .5, .55 + (k % 3) * .15, ((k * 13 + (r * 89 | 0)) % 97) / 100, pc(k)) }
      if (!hau && r > .3 && w > 1.7) { const c = P(u + w - .55, fl, .5); for (const [e, g2] of [[-.18, -.18], [.18, -.18], [.18, .18], [-.18, .18]]) m.beam([c[0] + ux * e + nx * g2, c[1] + uy * e + ny * g2, c[2]], [c[0] + ux * e + nx * g2, c[1] + uy * e + ny * g2, c[2] + (g2 < 0 ? .82 : .43)], .025, [92, 96, 98], MF); m.box(c[0], c[1], c[2] + .42, .42, .42, .03, r > .6 ? [150, 116, 80] : [84, 92, 94], WF, ux, uy); m.box(c[0] - nx * .18, c[1] - ny * .18, c[2] + .62, .4, .025, .2, r > .6 ? [150, 116, 80] : [84, 92, 94], WF, ux, uy) }
      if (!hau && r > .78) { m.beam(P(u + .1, fl + 1.55, d * .55), P(u + w - .1, fl + 1.55, d * .55), .012, [210, 210, 206], PF); for (let k = 0; k < 4; k++) { const x = u + .3 + k * (w - .7) / 4, lw = .3 + (k * 7 % 3) * .08, lh = .45 + (k * 5 % 3) * .15, col = [[206, 206, 200], [92, 108, 128], [168, 120, 108], [188, 180, 150]][(k + (r * 50 | 0)) % 4]; tilt(x, fl + 1.55 - lh, d * .55 + .03, lw, lh, -.03, col, [K.cloth, 0]) } }
    }
    function doorAt(c) {
      const dw = Math.min(1.5, g.bw * .62), dhh = Math.min(2.6, g.gf * .82), u = (c + .5) * g.bw - dw / 2, tcol = mat === 5 ? WHITE : stone; if (!L1) return
      for (const e of [u - .16, u + dw]) { bx(e, 0, .16, dhh, .07, tcol, sf); if (L0) bx(e + .04, .3, .08, dhh - .5, .09, tcol, sf) } bx(u - .16, dhh, dw + .32, .18, .08, tcol, sf); sweep(m, P, u - .26, u + dw + .26, dhh + .2, CORNS, tcol, sf); const st = s.small ? 2 : 1; for (let k = 0; k < st; k++) bx(u - .2 - k * .15, -.4 - k * .16, dw + .4 + k * .3, .53, .42 + k * .3, [158, 154, 146], sf); if (!L0) return
      // Türblatt mit Füllungen, Griff, Schloss sitzt in der Laibung (Shader); davor Beschlag, Klingel, Hausnummer, Leuchte
      m.beam(P(u + dw * .84, 1.02, -.02), P(u + dw * .84, 1.32, -.02), .028, [188, 164, 104], MF); const lz = Math.min(2.25, dhh - .1), lp = P(u - .34, lz, .1); m.box(lp[0], lp[1], lp[2], .11, .13, .22, IRON, MF, ux, uy); m.box(lp[0] + nx * .01, lp[1] + ny * .01, lp[2] + .03, .125, .125, .13, [255, 224, 176], [K.lamp, .7], ux, uy)
      const pu = u + dw + .24; if (pu + .2 < len) { const plate = (x, v, w, h, col, f) => { bx(x - .012, v - .012, w + .024, h + .024, .018, mul(col, .6), MF); m.quad(P(x, v, .021), P(x + w, v, .021), P(x + w, v + h, .021), P(x, v + h, .021), col, f) }; plate(pu, 1.3, .13, s.small ? .13 : .22, [150, 150, 146], [HK.bells, 0]); const num = 1 + Math.floor(b.seed * 5003) % 148, ds = String(num), nw = ds.length * .085 + .05; bx(pu - .02, 1.78, nw + .02, .17, .015, s.reg === REG.france ? [34, 58, 104] : [48, 52, 56], MF); [...ds].forEach((q2, k) => { const x = pu + .015 + k * .085, col = s.reg === REG.france ? [34, 58, 104] : [48, 52, 56]; m.quad(P(x, 1.785, .017), P(x + .08, 1.785, .017), P(x + .08, 1.945, .017), P(x, 1.945, .017), col, [HK.digit, 0, +q2]) }) }
      if (s.small || R() < .3) { const v = dhh + .5; tilt(u - .35, v + .3, .02, dw + .7, -.22, 1, s.small && s.rk !== 'zinc' ? s.rc : [110, 116, 120], s.small && s.rk !== 'zinc' ? s.rf : MF); for (const e of [u - .25, u + dw + .25]) m.beam(P(e, v - .35, .03), P(e, v + .1, .85), .06, s.small ? [120, 92, 66] : IRON, s.small ? WF : MF); bx(u - .35, v + .05, dw + .7, .05, .04, WHITE, PF, 1) }
      if (s.small) { const c2 = P(u + dw + .75, 0, .4); if (u + dw + 1 < len) { m.lathe(c2[0], c2[1], c2[2], [[.14, 0], [.2, .34], [.22, .36], [.19, .36]], 10, [150, 86, 62], PF); leafy(m, [c2[0], c2[1], c2[2] + .3], .7, .8, (b.seed * 83) % .97, PLANT[1], 4) } bx(u, -.02 + .13, dw, .02, .4, [84, 66, 50], [K.cloth, 0], .02) }
    }
    function shopFront() { // je drei Achsen ein Laden, exakt wie im Shader
      const fc = g.gf, hs = v => { const x = Math.sin(v * 12.9898) * 43758.5453; return x - Math.floor(x) }; for (let u = 0, k = 0; u < len - .4; u += g.bw * 3, k++) {
        const w = Math.min(g.bw * 3, len - u), sr = (k * .61803 + b.seed * 37.3) % 1, col = sr >= .86 ? [172, 162, 145] : sr < .3 ? [62, 65, 65] : mul(SHU[Math.floor(sr * 61) % 8], .85), id = s.lang * 8 + Math.floor(sr * 7.99); if (!L1) { bx(u + .02, fc * .77, w - .04, fc * .15, .1, col); continue }
        for (let j = 0; j <= Math.round(w / g.bw); j++) { const x = clamp(u + j * g.bw, u + .06, u + w - .06); bx(x - .06, 0, .12, fc * .76, .07, col, tf); if (L0) { bx(x - .085, 0, .17, .42, .1, col, tf); bx(x - .085, fc * .72, .17, .1, .1, col, tf) } } sweep(m, P, u + .02, u + w - .02, fc * .925, CORNS, col, tf); bx(u + .04, .38, w - .08, .055, .12, mul(col, 1.1), tf)
        const y0 = fc * .77, hh = fc * .15, sw = w - .3; bx(u + .15, y0, sw, hh, .09, col, tf); const as = sw / hh / (512 / 56); if (as > 1) { const tw = hh * 512 / 56, x = u + w / 2 - tw / 2; m.quad(P(x, y0, .12), P(x + tw, y0, .12), P(x + tw, y0 + hh, .12), P(x, y0 + hh, .12), col, [HK.sign, sr > .5 ? .6 : .2, id]) } else { const th = sw * 56 / 512, v = y0 + (hh - th) / 2; m.quad(P(u + .15, v, .12), P(u + .15 + sw, v, .12), P(u + .15 + sw, v + th, .12), P(u + .15, v + th, .12), col, [HK.sign, sr > .5 ? .6 : .2, id]) }
        if (L0) { for (let j = 0; j < 3 && w > 4; j++) { const x = u + w * (j + .5) / 3; m.beam(P(x, fc * .94, .1), P(x, fc * .97, .42), .025, IRON, MF); const c = P(x, fc * .955, .42); m.lathe(c[0], c[1], c[2] - .06, [[.09, 0], [.05, .07], [.02, .1]], 8, IRON, MF); m.box(c[0], c[1], c[2] - .07, .07, .07, .015, [255, 226, 180], [K.lamp, .7]) } }
        if (awn && hs(k * 9.1 + b.seed * 17) < .55 && balRoom) { const cw = sr > .5 ? [150, 62, 54] : sr > .25 ? [62, 92, 78] : [70, 86, 112], y = fc * .75, d = 1.15, drop = .55, wa = w - .3, x = u + .15, L = Math.hypot(d, drop), F2 = [HK.fabric, 0, .5, hs(k * 5.3 + b.seed * 7) < .6 ? 1 : 0]; m.quad(P(x, y - drop, d), P(x + wa, y - drop, d), P(x + wa, y, .06), P(x, y, .06), cw, F2, [0, 0, wa, 0, wa, L, 0, L]); m.quad(P(x + wa, y - drop - .01, d), P(x, y - drop - .01, d), P(x, y - .01, .06), P(x + wa, y - .01, .06), cw, F2, [wa, 0, 0, 0, 0, L, wa, L]); m.quad(P(x, y - drop - .2, d), P(x + wa, y - drop - .2, d), P(x + wa, y - drop, d), P(x, y - drop, d), cw, F2, [0, 0, wa, 0, wa, .2, 0, .2]); m.beam(P(x, y - drop, d - .01), P(x + wa, y - drop, d - .01), .035, ZINC, MF); for (const e of [x + .05, x + wa - .05]) m.beam(P(e, y - .75, .05), P(e, y - drop, d - .03), .025, ZINC, MF)
          if (L0 && hs(k * 2.9 + b.seed * 77) < .5 && w > 5) for (let j = 0; j < Math.floor(w / 2.1); j++) { const tu = u + 1.1 + j * 2.1, c = P(tu, 0, 1.15); m.lathe(c[0], c[1], c[2], [[.22, 0], [.22, .02], [.03, .04], [.025, .7], [.34, .71], [.34, .735], [0, .735]], 12, [70, 70, 68], MF); for (const e of [-1, 1]) { const cc = P(tu + e * .58, 0, 1.15), cl = sr > .5 ? [150, 108, 70] : [70, 96, 84]; m.box(cc[0], cc[1], cc[2] + .44, .4, .4, .03, cl, WF, ux, uy); m.box(cc[0] + ux * e * .19, cc[1] + uy * e * .19, cc[2] + .6, .025, .38, .26, cl, WF, ux, uy); for (const [x1, y1] of [[-.17, -.17], [.17, -.17], [.17, .17], [-.17, .17]]) m.beam([cc[0] + ux * x1 + nx * y1, cc[1] + uy * x1 + ny * y1, cc[2]], [cc[0] + ux * x1 + nx * y1, cc[1] + uy * x1 + ny * y1, cc[2] + (x1 * e > 0 ? .86 : .44)], .022, mul(cl, .7), WF) } } }
      }
    }
  } })
  // ---------- Dach ----------
  if (dh > 110 || m.m / 3 > TRIS) return
  const G = (x, y, z) => [x + o[0], y + o[1], z + o[2]]
  if (p.kind === 'skel' && s.k !== 'church') {
    const { F, pr, ov } = p, ze = z0 + zt, sl0 = pr[1][1] / pr[1][0], mans = s.roof === 'mansard', ang = Math.hypot(1, sl0)
    F.fs.forEach((f, fi) => { if (!f.p || f.p.length < 3) return; const e = f.e, L = Math.hypot(e.b.x - e.a.x, e.b.y - e.a.y), Q = (u, d) => [e.a.x + e.tx * u + e.nx * d, e.a.y + e.ty * u + e.ny * d]; if (hidden(...Q(L / 2, -.6), ze + 1.5, b)) return; const inside = (u, d, w) => { const P2 = f.p.map(v => [(v.x - e.a.x) * e.tx + (v.y - e.a.y) * e.ty, v.d]); return inRing(P2, u - w, d) && inRing(P2, u + w, d) }
      if (mans && fi < b.ring.length && s.win === 2) { // Gauben auf dem Mansarddach im Raster der Fassade
        const g = grid(s, L, H); if (L > 2.5) for (let c = 0; c < g.bays; c++) { const u = (c + .5) * g.bw, w = 1.12, z = ze + .28, h = 1.9, d1 = pr[1][0] + ov; if (u < .9 || u > L - .9) continue; const dp = d1 - .05, c0 = Q(u, .02 + dp / 2), wc = [214, 208, 194], B = (uu, v, ww, hh, d0, d2, col, ff) => { const q = Q(uu, d0 + d2 / 2); m.box(...G(q[0], q[1], z + v), ww, d2, hh, col, ff, e.tx, e.ty) }
          B(u - w / 2, 0, .13, h, .02, dp, wc, tf); B(u + w / 2, 0, .13, h, .02, dp, wc, tf); B(u, h - .16, w + .13, .18, .0, dp, wc, tf); B(u, -.06, w + .2, .08, -.08, .3, ZINC, MF); const t = 7, r0 = w / 2 + .16; for (let k = 0; k < t; k++) { const A = a2 => { const th = a2 / t * 3.1416; return [u - Math.cos(th) * r0, h + Math.sin(th) * .34] }, [ua, va] = A(k), [ub, vb] = A(k + 1), q1 = Q(ua, -.06), q2 = Q(ub, -.06), q3 = Q(ub, dp + .1), q4 = Q(ua, dp + .1); m.quad(G(q2[0], q2[1], z + vb), G(q1[0], q1[1], z + va), G(q4[0], q4[1], z + va), G(q3[0], q3[1], z + vb), [138, 146, 152], [K.zinc, 0]); const qc = Q(u, -.05); m.tri(G(q1[0], q1[1], z + va), G(q2[0], q2[1], z + vb), G(qc[0], qc[1], z + h), wc, tf) }
          const x1 = u - w / 2 + .065, x2 = u + w / 2 - .065, qa = Q(x1, .10), qb = Q(x2, .10), f3 = [K.wall + 32 * 2, 3 + b.seed, 0, 9]; m.quad(G(qa[0], qa[1], z), G(qb[0], qb[1], z), G(qb[0], qb[1], z + h - .14), G(qa[0], qa[1], z + h - .14), [70, 78, 86], [K.glass, 1]); for (const uu of [x1 + .03, u, x2 - .03]) B(uu, 0, uu === u ? .07 : .06, h - .16, .06, .06, WHITE, PF); for (const v of [0, .06 + (h - .2) * .68, h - .22]) B(u, v, w - .14, .055, .065, .05, WHITE, PF)
          if (dh < 60) { const y = z + .42; for (let k = 0; k <= 8; k++) { const q = Q(x1 + (x2 - x1) * k / 8, -.02); m.beam(G(q[0], q[1], z), G(q[0], q[1], y), .016, IRON, MF) } const q = Q(x1, -.02), q2 = Q(x2, -.02); m.beam(G(q[0], q[1], y), G(q2[0], q2[1], y), .03, IRON, MF) } } return }
      const plane = (u, d, up, w, len2, col, ff, lift, uv) => { const c = [[u - w / 2, d], [u + w / 2, d], [u + w / 2, d + len2 / ang], [u - w / 2, d + len2 / ang]].map(([x, y]) => { const q = Q(x, y); return G(q[0] - e.nx * lift * sl0 / ang, q[1] - e.ny * lift * sl0 / ang, ze + (y - ov) * sl0 + lift / ang) }), c0 = [[u - w / 2, d], [u + w / 2, d], [u + w / 2, d + len2 / ang], [u - w / 2, d + len2 / ang]].map(([x, y]) => { const q = Q(x, y); return G(q[0], q[1], ze + (y - ov) * sl0) }); m.quad(...c, col, ff, uv || [0, 0, w, 0, w, len2, 0, len2]); for (let k = 0; k < 4; k++) m.quad(c0[k], c0[(k + 1) % 4], c[(k + 1) % 4], c[k], mul(col, .8), MF) }
      const D = Math.max(...f.p.map(q => q.d)), run = Math.min(D, pr[1][0] + ov) - ov; if (L < 3.5 || run < 1.6 || sl0 < .2 || mans) return
      const kind = R(), sun = -e.ny * Math.sign(b.lat || 1) // Südseite: e.n zeigt nach innen, die Fläche blickt nach -n
      if (s.rk === 'solar' || s.rk === 'glass') return
      if (s.small && sun < -.0 && -e.ny * (b.lat > 0 ? 1 : -1) < 0 && b.seed * 31 % 1 < .14 && run * ang > 2.2) { const nr = Math.min(3, Math.floor((run * ang - .6) / 1.75)), nc = Math.min(8, Math.floor((L - 2) / 1.05)); for (let y = 0; y < nr; y++) for (let x = 0; x < nc; x++) { const u = L / 2 + (x - (nc - 1) / 2) * 1.05, d = ov + .35 + y * 1.75 / ang; if (inside(u, d + 1.7 / ang, .5)) plane(u, d, 0, 1.0, 1.68, [30, 36, 54], [HK.solar, .1], .12) } return }
      if (s.rk === 'thatch') return
      const nw = Math.min(s.small ? 3 : 7, Math.floor(L / (s.small ? 3 : 3.6))), dorm = kind > .62 && run > 2.6 && s.k !== 'hall' && s.k !== 'garage' && b.area > 60; if (s.k === 'hall' || s.k === 'garage' || b.area < 45) return
      for (let c = 0; c < nw; c++) { const u = (c + .5) * L / nw; if (dorm) { const w = 1.3, d = ov + .75, zb = ze + .75 * sl0, h = 1.35, dp = (h + .45) / sl0; if (!inside(u, d + h / sl0, .9)) continue; const col = s.mat === 5 ? WHITE : mul(base, 1.02), q = Q(u, d + h / sl0 / 2), bq = (uu, v, ww, hh, dd, d2, c2, f2) => { const y = Q(uu, d + dd + d2 / 2); m.box(...G(y[0], y[1], zb + v), ww, d2, hh, c2, f2, e.tx, e.ty) }
          for (const x of [-1, 1]) { const A = Q(u + x * w / 2, d), B = Q(u + x * w / 2, d + h / sl0), T = [G(A[0], A[1], zb - .1), G(B[0], B[1], zb + h), G(A[0], A[1], zb + h)]; x > 0 ? m.tri(T[0], T[1], T[2], col, tf) : m.tri(T[1], T[0], T[2], col, tf) } bq(u - w / 2 + .1, -.1, .2, h + .1, 0, .08, col, tf); bq(u + w / 2 - .1, -.1, .2, h + .1, 0, .08, col, tf); bq(u, -.1, w - .4, .28, 0, .08, col, tf); bq(u, h - .16, w - .4, .16, 0, .08, col, tf); { const A = Q(u - w / 2 + .18, d + .06), B = Q(u + w / 2 - .18, d + .06); m.quad(G(A[0], A[1], zb + .1), G(B[0], B[1], zb + .1), G(B[0], B[1], zb + h - .1), G(A[0], A[1], zb + h - .1), [70, 78, 86], [K.glass, 1]) } for (const uu of [-w / 2 + .23, 0, w / 2 - .23]) bq(u + uu, .16, .06, h - .3, .02, .05, WHITE, PF); bq(u, .16, w - .4, .06, .02, .05, WHITE, PF)
          const gz = .5, r1 = w / 2 + .18; for (const x of [-1, 1]) { const A = Q(u + x * r1, d - .18), B = Q(u, d - .18), C = Q(u, d + (h + gz) / sl0), E2 = Q(u + x * r1, d + h / sl0), za = zb + h - .04, zc = zb + h + gz, V4 = [G(A[0], A[1], za), G(E2[0], E2[1], za), G(C[0], C[1], zc), G(B[0], B[1], zc)]; x > 0 ? m.quad(...V4, s.rc, s.rf, [0, 0, h / sl0, 0, h / sl0, .95, 0, .95]) : m.quad(V4[1], V4[0], V4[3], V4[2], s.rc, s.rf, [0, 0, h / sl0, 0, h / sl0, .95, 0, .95]) } const A = Q(u - w / 2, d), B = Q(u + w / 2, d), C = Q(u, d); m.tri(G(A[0], A[1], zb + h), G(B[0], B[1], zb + h), G(C[0], C[1], zb + h + gz * .85), col, tf)
        } else if (kind > .18 && R() < .7) { const d = ov + Math.min(run * .45, 1.9); if (!inside(u, d + 1.2 / ang, .6)) continue; plane(u, d, 0, .94, 1.34, [70, 74, 78], MF, .07); plane(u, d + .08 / ang, 0, .76, 1.16, [70, 80, 90], [K.glass, 1], .085) } }
      if (R() < .6 && run > 2) { const u = L * (.2 + R() * .6), d = ov + run * .75, q = Q(u, d), zz = ze + (d - ov) * sl0; if (inside(u, d, .3)) { m.lathe(...G(q[0], q[1], zz - .1), [[.06, 0], [.06, .45], [.1, .46], [.1, .52], [0, .56]], 8, [120, 116, 110], MF) } }
    })
    // First- und Gratziegel
    if (dh < 70 && !mans && s.rk !== 'zinc' && s.rk !== 'thatch') { const seen = new Set(), top = ov + pr[pr.length - 1][0]; F.fs.forEach((f, fi) => { if (!f.p) return; for (let k = 0; k < f.p.length; k++) { const A = f.p[k], B = f.p[(k + 1) % f.p.length]; if (A.d < .01 && B.d < .01 || A.d > top + .02 || B.d > top + .02) continue; const key = [A.x + A.y * 1e3, B.x + B.y * 1e3].sort().map(v => v.toFixed(2)).join(); if (!seen.has(key)) { seen.add(key); continue } const Z = d => ze + (d < ov ? (d - ov) * sl0 : pz(pr, d - ov)); if (Math.abs(A.d - B.d) < .3 || s.small) { const a3 = G(A.x, A.y, Z(A.d) + .02), b3 = G(B.x, B.y, Z(B.d) + .02), l = Math.hypot(b3[0] - a3[0], b3[1] - a3[1], b3[2] - a3[2]), n = Math.min(60, Math.ceil(l / .38)); for (let j = 0; j < n; j++) { const t0 = j / n, t1 = (j + 1.1) / n, q = (t, z) => [a3[0] + (b3[0] - a3[0]) * t, a3[1] + (b3[1] - a3[1]) * t, a3[2] + (b3[2] - a3[2]) * t + z]; m.beam(q(t0, .012), q(Math.min(1, t1), -.004), .17, mul(s.rc, .92 + (j * 37 % 9) * .018), PF) } } } }) }
    // Schornstein: Blecheinfassung, Antenne, Schüssel
    for (const [x, y, z, e, w] of p.ch || []) { m.box(...G(x, y, z - .98), w + .18, .74, .1, ZINC, MF, e.tx, e.ty); if (ant < .55) { antenna(m, G(x + e.tx * w * .3, y + e.ty * w * .3, z), e); break } }
  }
  if (p.kind === 'flat' && b.area > 24) {
    for (const [x, y, z, w, d, h] of p.top || []) { const l = elen(b.ring, 0), ex = (b.ring[1][0] - b.ring[0][0]) / l, ey = (b.ring[1][1] - b.ring[0][1]) / l; m.box(...G(x, y, z + h * .2), w + .03, d * .8, h * .55, [120, 124, 124], [HK.louvre, 0], ex, ey); m.lathe(...G(x, y, z + h), [[w * .28, 0], [w * .3, .12], [w * .26, .13]], 14, [92, 96, 98], MF); m.lathe(...G(x + ex * (w * .5 + .4), y + ey * (w * .5 + .4), z - .12), [[.09, 0], [.09, .6], [.17, .62], [.02, .78]], 8, ZINC, MF) }
    if (b.area > 60 && ant < .5) { const i = offset(b.ring, .8); if (i) { antenna(m, G(i[0][0], i[0][1], z0 + b.h - .6), { tx: 1, ty: 0 }); if (R() < .5) { const c = G(i[1][0], i[1][1], z0 + b.h + .5); m.beam([c[0], c[1], c[2] - 1.1], c, .05, ZINC, MF); dish(m, c, 0, b.lat > 0 ? -1 : 1) } } }
    if (am && b.h > 16 && b.area > 150 && b.seed * 67 % 1 < .45) { const i = offset(b.ring, 3) ; if (i) { const c = G(i[2 % i.length][0], i[2 % i.length][1], z0 + b.h - .6), wd = [104, 78, 58]; for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) m.beam([c[0] + x, c[1] + y, c[2]], [c[0] + x * .8, c[1] + y * .8, c[2] + 2.6], .14, IRON, MF); m.lathe(c[0], c[1], c[2] + 2.6, [[0, 0], [1.6, 0], [1.6, .1], [1.55, 3], [1.75, 3.02], [.1, 4.1], [0, 4.1]], 18, wd, [HK.wood, 0, 1]); for (const v of [.4, 1.1, 1.8, 2.5]) m.lathe(c[0], c[1], c[2] + 2.6 + v, [[1.6, 0], [1.62, .02], [1.62, .06], [1.6, .08]], 18, IRON, MF) } }
  }
}
function dish(m, c, nx, ny) { const k = m.n, S = 14, R = .34, tx = -ny, ty = nx, col = [204, 204, 198]; for (let j = 0; j <= 2; j++) { const r = R * j / 2, d = .1 * (j / 2) ** 2; for (let i = 0; i <= S; i++) { const a = i / S * 6.2832, u = Math.cos(a) * r, v = Math.sin(a) * r; m.v(c[0] + tx * u + nx * (d + .05), c[1] + ty * u + ny * (d + .05), c[2] + v + .02, nx * .9 - tx * u, ny * .9 - ty * u, .3 - v, u, v, col, MF) } } for (let j = 0; j < 2; j++) for (let i = 0; i < S; i++) { const a = k + j * (S + 1) + i, b = a + S + 1; m.t(a, b, b + 1); m.t(a, b + 1, a + 1); m.t(a, b + 1, b); m.t(a, a + 1, b + 1) } m.beam([c[0] + nx * .05, c[1] + ny * .05, c[2] - .3], [c[0] + nx * .42, c[1] + ny * .42, c[2] - .02], .02, IRON, MF); m.box(c[0] + nx * .42, c[1] + ny * .42, c[2] - .05, .06, .1, .06, [190, 190, 186], MF, tx, ty) }
function antenna(m, c, e) { const h = 1.9; m.beam(c, [c[0], c[1], c[2] + h], .035, ZINC, MF); for (const [v, l] of [[h - .1, 1.1], [h - .55, .7]]) { const a = [c[0] - e.tx * l / 2, c[1] - e.ty * l / 2, c[2] + v], b = [c[0] + e.tx * l / 2, c[1] + e.ty * l / 2, c[2] + v]; m.beam(a, b, .022, ZINC, MF); for (let k = 0; k < 8; k++) { const t = k / 7, s = .28 - .1 * t, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t; m.beam([x - e.ty * s, y + e.tx * s, a[2]], [x + e.ty * s, y - e.tx * s, a[2]], .01, ZINC, MF) } } }
