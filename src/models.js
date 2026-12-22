// Alle Einzelmodelle, komplett im Code erzeugt.
import { Mesh, KIND as K } from './mesh.js'
import { rng } from './geo.js'

function cards(m, R, n, cx, cy, cz, rx, rz, size, col, inner = .55) {
  for (let i = 0; i < n; i++) {
    const a = R() * 6.283, w = R() * 2 - 1, q = Math.sqrt(1 - w * w), k = inner + (1 - inner) * R(), nx = Math.cos(a) * q, ny = Math.sin(a) * q
    const x = cx + nx * rx * k, y = cy + ny * rx * k, z = cz + w * rz * k, s = size * (.75 + R() * .5)
    const b = R() * 6.283, e = (R() - .5) * 1.6, U = [Math.cos(b) * s, Math.sin(b) * s, 0], V = [-Math.sin(b) * Math.sin(e) * s, Math.cos(b) * Math.sin(e) * s, Math.cos(e) * s], f = .78 + R() * .4
    m.quad([x - U[0] - V[0], y - U[1] - V[1], z - V[2]], [x + U[0] - V[0], y + U[1] - V[1], z - V[2]], [x + U[0] + V[0], y + U[1] + V[1], z + V[2]], [x - U[0] + V[0], y - U[1] + V[1], z + V[2]],
      col.map(c => c * f), [K.leaf, R(), .5 + w * .5, 0], null, null, [nx * .8, ny * .8, w * .6 + .4])
  }
}
export function broadleaf() {
  const m = new Mesh(1024), R = rng(5), bark = [92, 76, 60]
  m.lathe(0, 0, -.5, [[.24, 0], [.17, 1.2], [.14, 3.4], [.08, 5.5]], 6, bark)
  for (let i = 0; i < 6; i++) { const a = i * 1.05 + .3, h = 2.6 + i * .35; m.beam([0, 0, h], [Math.cos(a) * 1.5, Math.sin(a) * 1.5, h + 1.9], .1, bark); m.beam([Math.cos(a) * .8, Math.sin(a) * .8, h + 1], [Math.cos(a + .7) * 1.7, Math.sin(a + .7) * 1.7, h + 2.4], .06, bark) }
  cards(m, R, 46, 0, 0, 5.4, 2.4, 2.5, 1.05, [66, 84, 44]); return m
}
export function conifer() {
  const m = new Mesh(1024), R = rng(9); m.lathe(0, 0, -.5, [[.22, 0], [.05, 10]], 6, [84, 66, 50])
  for (let i = 0; i < 9; i++) { const f = i / 9; cards(m, R, 7 - (i / 2 | 0), 0, 0, 2 + f * 8, 1.9 * (1 - f) + .1, .4, 1.0 - f * .5, [40, 66, 42], .6) }
  for (const p of m.feat.keys()) if (p % 4 === 3 && m.feat[p - 3] === K.leaf) m.feat[p] = 1 // immergrün
  return m
}
export function palm() {
  const m = new Mesh(512), R = rng(3); m.lathe(0, 0, -.5, [[.26, 0], [.16, 2], [.14, 8]], 7, [140, 118, 92])
  for (let i = 0; i < 14; i++) {
    const a = i * .449 * 2, d = .1 + R() * .9, c = Math.cos(a), s = Math.sin(a), col = [70 + R() * 24, 104, 48]; let p = [0, 0, 7.4], e = .9 - d
    for (let k = 0; k < 4; k++) { const q = [p[0] + c * .85, p[1] + s * .85, p[2] + e * .8], w = [.28, .42, .36, .2, .03]; e -= .55; m.quad([p[0] - s * w[k], p[1] + c * w[k], p[2] - .12], [p[0] + s * w[k], p[1] - c * w[k], p[2] - .12], [q[0] + s * w[k + 1], q[1] - c * w[k + 1], q[2] - .12], [q[0] - s * w[k + 1], q[1] + c * w[k + 1], q[2] - .12], col, [0], null, null, [0, 0, 1]); p = q }
  }
  return m
}
export function lampPost() { // Ausleger zeigt nach +x
  const m = new Mesh(256), c = [58, 62, 64]
  m.lathe(0, 0, -.3, [[.13, 0], [.12, 1], [.06, 1.1], [.05, 5.8]], 6, c); m.beam([0, 0, 5.5], [1.3, 0, 5.9], .07, c)
  m.box(1.3, 0, 5.84, .7, .24, .1, c); m.box(1.3, 0, 5.79, .6, .18, .05, [255, 214, 150], [K.lamp]); return m
}

// ---------- Fahrzeuge (fahren in +x) ----------
export function car(col, type = 0) {
  const m = new Mesh(2048), G = [20, 24, 28], g = [K.glass], bodyF = [K.glass, 1]
  const lathe = (P, w0, w1, c, f) => { // Seitenprofil quer extrudiert, oben schmaler
    const n = P.length, L = [], Rr = [], zs = P.map(p => p[1]), a = Math.min(...zs), b = Math.max(...zs)
    for (const p of P) { const w = w0 + (w1 - w0) * (p[1] - a) / (b - a); L.push([p[0], w, p[1]]); Rr.push([p[0], -w, p[1]]) }
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; m.quad(Rr[i], L[i], L[j], Rr[j], c, f) }
    const cx = P.reduce((s, p) => s + p[0], 0) / n, cz = P.reduce((s, p) => s + p[1], 0) / n, cw = (w0 + w1) / 2
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; m.tri([cx, -cw, cz], Rr[i], Rr[j], c, f); m.tri([cx, cw, cz], L[j], L[i], c, f) }
  }
  let len = 4.4, W = .9, wx = 1.35, wr = .33
  if (type === 0) {
    lathe([[2.2, .32], [2.24, .55], [2.1, .72], [1.0, .92], [-1.6, .98], [-2.1, .9], [-2.2, .6], [-2.15, .3]].reverse(), .88, .84, col, bodyF)
    lathe([[1.05, .9], [.25, 1.38], [-.95, 1.42], [-1.85, .96]].reverse(), .8, .6, G, g); lathe([[.3, 1.375], [.1, 1.43], [-.8, 1.46], [-1.05, 1.4]].reverse(), .62, .56, col, bodyF)
    for (const s of [-1, 1]) for (const [x0, z0, x1, z1] of [[1.0, .93, .27, 1.38], [-.32, .95, -.34, 1.42], [-1.8, .97, -.98, 1.43]]) m.beam([x0, s * .8, z0], [x1, s * .615, z1], .07, col, bodyF)
  } else if (type === 1) { // Transporter
    len = 5.4; W = .98; wx = 1.7
    lathe([[2.7, .35], [2.7, .95], [2.1, 1.25], [1.45, 2.05], [1.1, 2.2], [-2.6, 2.2], [-2.7, .35]].reverse(), .98, .92, col, bodyF)
    m.quad([2.13, -.8, 1.27], [2.13, .8, 1.27], [1.5, .78, 2.03], [1.5, -.78, 2.03], G, g); for (const s of [-1, 1]) m.box(1.15, s * .945, 1.3, .8, .06, .6, G, g)
  } else { // Bus
    len = 11.6; W = 1.25; wx = 3.6; wr = .48
    m.box(0, 0, .35, 11.6, 2.5, 2.65, col, bodyF); m.box(0, 0, 1.35, 11.3, 2.54, 1.15, G, g); m.box(5.72, 0, 1.0, .2, 2.3, 1.7, G, g); m.box(5.76, 0, 2.62, .16, 1.6, .26, [255, 170, 40], [K.lamp]); m.box(-1, 0, 3, 5, 1.6, .25, [210, 212, 214])
    for (let x = -4.5; x < 5; x += 1.5) for (const s of [-1, 1]) m.box(x, s * 1.28, 1.35, .1, .03, 1.15, col, bodyF)
  }
  for (const x of [-wx, wx]) for (const s of [-1, 1]) {
    const seg = 12, y0 = s * (W - .2), y1 = s * (W + .01)
    for (let i = 0; i < seg; i++) {
      const a = i / seg * 6.283, b = (i + 1) / seg * 6.283, p = (t, y, r) => [x + Math.cos(t) * r, y, wr + Math.sin(t) * r]
      const q = [p(a, y0, wr), p(a, y1, wr), p(b, y1, wr), p(b, y0, wr)]; if (s < 0) q.reverse(); m.quad(...q, [22, 22, 24], [0])
      const T = (r, y, c, f) => s > 0 ? m.tri([x, y, wr], p(b, y, r), p(a, y, r), c, f) : m.tri([x, y, wr], p(a, y, r), p(b, y, r), c, f)
      T(wr, y1, [26, 26, 28], [0]); T(wr * .62, y1 + s * .01, i % 2 ? [150, 152, 156] : [96, 98, 102], [K.zinc])
    }
  }
  const f = len / 2, hz = type === 2 ? .75 : type ? .85 : .62
  for (const s of [-1, 1]) { m.box(f - .03, s * W * .74, hz, .1, .34, .13, [255, 246, 224], [K.lamp, 1]); m.box(-f + .03, s * W * .74, hz + .08, .1, .3, .14, [255, 30, 20], [K.lamp, 1]); if (type < 2) m.box(type ? 1.7 : .72, s * (W + .08), type ? 1.35 : .95, .12, .2, .13, col, bodyF) }
  m.box(-f - .01, 0, .55, .03, .5, .11, [236, 236, 230]); m.box(f + .01, 0, .42, .03, .5, .11, [236, 236, 230])
  return m
}
export function person(top, legs, skin, hair) { // K.cloth: Beine/Arme schwingen im Vertex-Shader
  const m = new Mesh(512), c = (s, a) => [K.cloth, s, a]
  for (const s of [-1, 1]) {
    m.lathe(0, s * .1, .06, [[.055, 0], [.07, .42], [.085, .84]], 7, legs, c(s, .88)); m.box(.05, s * .1, 0, .26, .1, .09, [32, 30, 30], c(s, .88))
    m.lathe(0, s * .25, .78, [[.04, 0], [.05, .3], [.062, .62]], 6, top, c(-s, 1.4)); m.lathe(0, s * .25, .68, [[.02, 0], [.045, .05], [.035, .12]], 6, skin, c(-s, 1.4))
  }
  m.lathe(0, 0, .84, [[.15, 0], [.17, .1], [.2, .45], [.17, .58], [.06, .64], [.055, .7]], 10, top, c(0, 0), 0, .72, 1.1)
  m.lathe(0, 0, 1.52, [[.03, 0], [.085, .05], [.1, .14], [.085, .22], [.03, .27]], 10, skin, c(0, 0)); m.lathe(-.015, 0, 1.63, [[.108, 0], [.108, .08], [.075, .16], [0, .19]], 10, hair, c(0, 0)); return m
}
export function plane() { // ~ A320, 37 m
  const m = new Mesh(2048), W = [236, 238, 240], B = [36, 92, 150], seg = 16, prof = [[18.6, .05, -.3], [18, .7, -.2], [16.8, 1.35, -.05], [14.8, 1.85, 0], [12, 1.98, 0], [-7, 1.98, 0], [-12, 1.5, .4], [-16.5, .7, 1], [-18.6, .15, 1.3]]
  for (let j = 0; j + 1 < prof.length; j++) for (let i = 0; i < seg; i++) { const p = (k, t) => { const a = t / seg * 6.283, q = prof[k]; return [q[0], Math.cos(a) * q[1], q[2] + Math.sin(a) * q[1]] }; m.quad(p(j, i), p(j, i + 1), p(j + 1, i + 1), p(j + 1, i), W, [K.glass, 1]) }
  const wing = (P, t, c) => { const u = P.map(p => [p[0], p[1], p[2] + t]); const s = P[1][1] > P[0][1]; const a = s ? [...u].reverse() : u, b = s ? P : [...P].reverse(); m.quad(...(s ? u.slice().reverse() : u), c, [0], null, null, [0, 0, 1]); m.quad(...(s ? P : P.slice().reverse()), c, [0], null, null, [0, 0, -1]); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; m.quad(P[i], P[j], u[j], u[i], c, [0]); m.quad(u[i], u[j], P[j], P[i], c, [0]) } }
  for (const s of [-1, 1]) {
    wing([[3.6, s * 1.6, -1.1], [-2.2, s * 17, .2], [-3.8, s * 17, .2], [-3.2, s * 1.6, -1.1]], .3, [206, 210, 214]); wing([[-14, s * .5, 1.1], [-17, s * 6, 1.4], [-18.2, s * 6, 1.4], [-17.4, s * .5, 1.1]], .18, [206, 210, 214])
    m.box(-3, s * 17, .3, 1.5, .1, 1.9, B)
    for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283, b = (i + 1) / 12 * 6.283, p = (x, t, r) => [x, s * 5.7 + Math.cos(t) * r, -2 + Math.sin(t) * r]; m.quad(p(3.4, a, 1), p(3.4, b, 1), p(-.6, b, .75), p(-.6, a, .75), B, [K.glass, 1]); m.tri([3.2, s * 5.7, -2], p(3.4, b, .95), p(3.4, a, .95), [30, 32, 36], [0]); m.tri([3.2, s * 5.7, -2], p(3.4, a, .95), p(3.4, b, .95), [30, 32, 36], [0]) }
    for (let x = -10; x < 14; x += .9) m.box(x, s * 1.95, .4, .28, .06, .4, [255, 236, 190], [K.lamp])
    m.box(-3.6, s * 17.2, .3, .4, .2, .2, s > 0 ? [255, 40, 30] : [40, 255, 90], [K.lamp])
  }
  const F = [[-12.4, 0, 1.6], [-17.8, 0, 1.6], [-19, 0, 7.6], [-16.9, 0, 7.6]]; for (const s of [-.14, .14]) { const q = F.map(p => [p[0], s, p[2]]); m.quad(...(s > 0 ? q.reverse() : q), B, [0]) }
  m.quad([-12.4, -.14, 1.6], [-12.4, .14, 1.6], [-16.9, .14, 7.6], [-16.9, -.14, 7.6], B, [0]); m.box(17, 0, .5, 1.1, 1.7, .5, [24, 28, 34], [K.glass]); return m
}
export function station() { // ISS, vereinfacht
  const m = new Mesh(1024), w = [220, 222, 226]
  m.beam([0, -54, 0], [0, 54, 0], 3, [170, 172, 176]); m.beam([-26, 0, -3], [28, 0, -3], 4.4, w); m.beam([14, -10, -3], [14, 12, -3], 4.2, w)
  for (const y of [-49, -34, 34, 49]) for (const s of [-1, 1]) m.box(s * 20, y, 0, 34, 11, .3, [44, 58, 120], [K.glass]); return m
}

// ---------- Wahrzeichen ----------
const mix = (a, b, t) => a + (b - a) * t
function table(T, h) { for (let i = 0; i + 1 < T.length; i++) if (h <= T[i + 1][0]) return mix(T[i][1], T[i + 1][1], (h - T[i][0]) / (T[i + 1][0] - T[i][0])); return T[T.length - 1][1] }
function eiffel() {
  const m = new Mesh(1 << 16), c = [116, 98, 82], f = [K.iron], O = [[0, 62.4], [20, 50.5], [40, 40.5], [57.6, 33.5], [80, 26.2], [100, 21], [115.7, 18.4], [150, 13.2], [190, 9.2], [230, 6.6], [276, 4.6], [300, 2.6]]
  const I = [[0, 37.2], [20, 30], [40, 22.6], [57.6, 17], [80, 11.6], [100, 7.6], [115.7, 5.6]]
  const X = (a, b, d, e, t) => { m.beam(a, e, t, c, f); m.beam(b, d, t, c, f) }
  const hs = []; for (let h = 0; h < 115; h += 5.24) hs.push(h); hs.push(115.7)
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    const P = (u, v, h) => { const o = table(O, h), i = table(I, h); return [sx * (u ? o : i), sy * (v ? o : i), h] }, R = [[0, 0], [1, 0], [1, 1], [0, 1]]
    for (let k = 0; k + 1 < hs.length; k++) for (let j = 0; j < 4; j++) {
      const a = R[j], b = R[(j + 1) % 4], h0 = hs[k], h1 = hs[k + 1], t = mix(1, .7, h0 / 115)
      m.beam(P(...a, h0), P(...a, h1), t, c, f); m.beam(P(...a, h1), P(...b, h1), t * .55, c, f); X(P(...a, h0), P(...b, h0), P(...a, h1), P(...b, h1), t * .42)
      const M = (h, q) => { const A = P(...a, h), B = P(...b, h); return A.map((v, i) => mix(v, B[i], q)) }
      m.beam(M(h0, .5), M(h1, .5), t * .35, c, f); X(M(h0, .25), M(h0, .75), M(h1, .25), M(h1, .75), .22)
    }
    m.box(sx * 49.8, sy * 49.8, -3, 27, 27, 5, [176, 166, 148])
  }
  for (let h = 115.7; h < 296; h += 5) {
    const h1 = Math.min(h + 5, 300), t = mix(.8, .4, (h - 115) / 185), P = (i, H) => { const o = table(O, H); return [[-o, -o, H], [o, -o, H], [o, o, H], [-o, o, H]][i % 4] }
    for (let i = 0; i < 4; i++) { m.beam(P(i, h), P(i, h1), t, c, f); m.beam(P(i, h1), P(i + 1, h1), t * .6, c, f); const a = P(i, h), b = P(i + 1, h), d = P(i, h1), e = P(i + 1, h1), q = (u, v, s) => u.map((k, j) => mix(k, v[j], s)); if (h < 190) { X(a, q(a, b, .5), d, q(d, e, .5), t * .45); X(q(a, b, .5), b, q(d, e, .5), e, t * .45); m.beam(q(a, b, .5), q(d, e, .5), t * .5, c, f) } else X(a, b, d, e, t * .5) }
  }
  const deck = (h, w, t, hole) => { for (let s = 0; s < 4; s++) { const a = s * Math.PI / 2, dx = Math.cos(a), dy = Math.sin(a), d = (w - hole) / 2; m.box(-dy * (w - d) / 2 * -1 * -1, dx * (w - d) / 2, h, w, d, t, c, f, dx, dy); for (let u = -w / 2; u <= w / 2; u += 1.6) m.beam([dx * u - dy * w / 2, dy * u + dx * w / 2, h + t], [dx * u - dy * w / 2, dy * u + dx * w / 2, h + t + 1.5], .12, c, f); m.beam([-dx * w / 2 - dy * w / 2, -dy * w / 2 + dx * w / 2, h + t + 1.5], [dx * w / 2 - dy * w / 2, dy * w / 2 + dx * w / 2, h + t + 1.5], .2, c, f) } }
  deck(55, 71, 3.4, 26); deck(113.5, 41, 3, 0); deck(274, 16.5, 2, 0)
  m.box(0, 0, 58.4, 46, 46, 0.1, c, f); m.box(0, 26, 58.4, 38, 9, 5, [120, 96, 74], [K.glass]); m.box(0, -26, 58.4, 38, 9, 5, [120, 96, 74], [K.glass]); m.box(0, 0, 116.5, 22, 22, 4.5, [120, 96, 74], [K.glass]); m.box(0, 0, 276, 11, 11, 5, c, f)
  m.lathe(0, 0, 281, [[5.4, 0], [5.2, 2.6], [3.2, 6], [2.4, 9], [2.4, 12], [1.2, 15], [.7, 18], [.5, 30], [.25, 49]], 12, c, f)
  for (let s = 0; s < 4; s++) { // Bögen
    const a = s * Math.PI / 2, dx = Math.cos(a), dy = Math.sin(a), p = (t, r, w) => { const u = Math.cos(t) * r, h = 14 + Math.sin(t) * r * 1.02, o = table(O, Math.min(57, h)) - w; return [dx * u - dy * o, dy * u + dx * o, h] }
    for (let i = 0; i < 28; i++) { const t0 = .12 + i / 28 * 2.9, t1 = .12 + (i + 1) / 28 * 2.9; for (const w of [0, 3]) { m.beam(p(t0, 37, w), p(t1, 37, w), .9, c, f); m.beam(p(t0, 34, w), p(t1, 34, w), .7, c, f); m.beam(p(t0, 37, w), p(t1, 34, w), .35, c, f); m.beam(p(t0, 34, w), p(t1, 37, w), .35, c, f) } m.beam(p(t0, 37, 0), p(t0, 37, 3), .4, c, f) }
  }
  return m
}
// Wand mit Rundbogenöffnung, Dicke d entlang y
function arch(m, x, y0, z, w, h, aw, ah, d, c, f, dx = 1, dy = 0, ox = 0, oy = 0) {
  const P = (u, v, q) => [ox + dx * (x + u) - dy * (y0 + v), oy + dy * (x + u) + dx * (y0 + v), z + q], r = aw / 2, sp = ah - r, n = 10
  const seg = (u0, q0, u1, q1) => { m.quad(P(u0, 0, q0), P(u1, 0, q1), P(u1, 0, h), P(u0, 0, h), c, f); m.quad(P(u1, d, q1), P(u0, d, q0), P(u0, d, h), P(u1, d, h), c, f); m.quad(P(u0, d, q0), P(u1, d, q1), P(u1, 0, q1), P(u0, 0, q0), c, f) }
  for (const s of [-1, 1]) { const a = s < 0 ? -w / 2 : r, b = s < 0 ? -r : w / 2; if (b - a > .01) { m.quad(P(a, 0, 0), P(b, 0, 0), P(b, 0, h), P(a, 0, h), c, f); m.quad(P(b, d, 0), P(a, d, 0), P(a, d, h), P(b, d, h), c, f) } const q = [P(s * r, 0, 0), P(s * r, d, 0), P(s * r, d, sp), P(s * r, 0, sp)]; if (s > 0) q.reverse(); m.quad(...q, c, f); const e = [P(s * w / 2, 0, 0), P(s * w / 2, d, 0), P(s * w / 2, d, h), P(s * w / 2, 0, h)]; if (s < 0) e.reverse(); m.quad(...e, c, f) }
  for (let i = 0; i < n; i++) { const a = Math.PI - i / n * Math.PI, b = Math.PI - (i + 1) / n * Math.PI; seg(Math.cos(a) * r, sp + Math.sin(a) * r, Math.cos(b) * r, sp + Math.sin(b) * r) }
  m.quad(P(-w / 2, 0, h), P(w / 2, 0, h), P(w / 2, d, h), P(-w / 2, d, h), c, f)
}
function arc() {
  const m = new Mesh(8192), c = [216, 202, 174], t = [226, 214, 190], f = [0]
  // vier Pfeiler + Gewölbe: große Bögen vorn/hinten, kleine seitlich
  arch(m, 0, -11, 0, 44.8, 36, 14.6, 29.2, 22, c, f)
  for (const s of [-1, 1]) for (const x of [-15, 15]) { m.box(x, s * 11.5, 0, 12, 1.4, 4, t); m.box(x, s * 11.4, 7, 8, 1.6, 12, [204, 188, 158]); m.box(x, s * 11.5, 23, 11, .8, 5, t) ; for (let k = 0; k < 4; k++) m.lathe(x - 3 + k * 2, s * 12.3, 6 + (k % 2) * 1.5, [[.7, 0], [.9, 2], [.7, 4], [.35, 5], [.5, 5.8], [.1, 6.4]], 7, [198, 182, 152]) }
  for (const s of [-1, 1]) m.box(s * 22.45, 0, 0, .5, 8.4, 18.7, [58, 54, 48]), m.box(s * 22.6, 0, 23, .5, 18, 5, t)
  m.box(0, 0, 36, 47.5, 24.6, 1.6, t); m.box(0, 0, 37.6, 44.8, 22.2, 9.5, c); m.box(0, 0, 47.1, 47, 24.4, 1.3, t); m.box(0, 0, 48.4, 44, 21.6, 1.4, c)
  for (let i = -9; i <= 9; i++) for (const s of [-1, 1]) { m.box(i * 2.35, s * 11.2, 38.6, .9, .4, 7.4, t); m.lathe(i * 2.35, s * 11.3, 41, [[0, 0], [.7, .3], [.7, 1.1], [0, 1.4]], 8, t) }
  return m
}
function gate() { // lange Achse = x
  const m = new Mesh(8192), c = [214, 196, 160], t = [224, 208, 176]
  for (let i = 0; i < 6; i++) { const x = [-15.4, -9.7, -4, 4, 9.7, 15.4][i] * 1.02; m.box(x, 0, 0, 1.6, 9.4, 14.6, c); for (const y of [-5.4, 5.4]) { m.box(x, y, 0, 2.3, 2.3, .5, t); m.lathe(x, y, .5, [[1.05, 0], [.9, .4], [.86, 6], [.74, 13], [.95, 13.4]], 16, t); m.box(x, y, 13.9, 2.2, 2.2, .7, t) } }
  m.box(0, 0, 14.6, 35.5, 13.4, 2, t); for (let i = 0; i < 24; i++) for (const y of [-6.75, 6.75]) m.box(-16.6 + i * 1.44, y, 15.1, .55, .14, 1.1, [196, 178, 142])
  m.box(0, 0, 16.6, 36.6, 14.4, .7, t); m.box(0, 0, 17.3, 26, 11, 2.7, c); m.box(0, 0, 20, 27, 12, .5, t); m.box(0, 0, 20.5, 9, 7, 1, c)
  const g = [96, 134, 118]; for (let i = 0; i < 4; i++) { const x = -2.4 + i * 1.6; m.lathe(x, -1.8, 22.6, [[.05, 0], [.42, .2], [.45, .7], [.1, 1]], 8, g, [0], 0, 1, 2.6); m.beam([x, -2.8, 23.4], [x, -3.5, 24.6], .4, g); m.box(x, -3.7, 24.4, .3, .8, .35, g); for (const y of [-2.6, -.9]) for (const s of [-.2, .2]) m.beam([x + s, y, 21.5], [x + s, y, 22.8], .16, g) }
  m.lathe(0, 1.2, 21.5, [[1.1, 0], [1.2, 1], [1.05, 1.4]], 12, g); m.lathe(0, 1.2, 22.4, [[.5, 0], [.35, 1.3], [.45, 2], [.12, 2.5], [.25, 2.8], [0, 3.1]], 9, g); m.beam([.6, .8, 22.5], [.6, .8, 27.4], .12, g); m.lathe(.6, .8, 26.6, [[0, 0], [.5, .4], [0, .8]], 10, g)
  for (const s of [-1, 1]) { m.box(s * 24.6, -1, 0, 10, 13, 8.6, c); m.box(s * 24.6, -1, 8.6, 11, 14, .6, t); for (let k = -2; k <= 2; k++) m.lathe(s * 24.6 + k * 2.1, -8.1, 0, [[.5, 0], [.4, 7.8]], 10, t) } return m
}
function tvtower() {
  const m = new Mesh(8192), c = [196, 194, 188]
  m.lathe(0, 0, 0, [[16, 0], [11, 5], [8.6, 14], [7.6, 40], [6.2, 110], [5.2, 180], [4.6, 200]], 28, c); m.lathe(0, 0, 200, [[4.6, 0], [8.5, 2.4], [12.6, 6], [15.2, 11], [16, 16], [15.2, 21], [12.6, 26], [8.5, 29.6], [4.4, 32]], 32, [188, 194, 200], [K.zinc])
  m.lathe(0, 0, 203.4, [[12, 0], [14.6, 3.4]], 32, [30, 40, 50], [K.glass]); m.lathe(0, 0, 208.4, [[15.9, 0], [16.1, 2.8]], 32, [30, 40, 50], [K.glass]); m.lathe(0, 0, 232, [[4.4, 0], [3.6, 10], [3, 18]], 20, c)
  for (let i = 0; i < 10; i++) m.lathe(0, 0, 250 + i * 11.8, [[2.4 - i * .2, 0], [2.3 - i * .2, 11.8]], 12, i % 2 ? [236, 236, 236] : [200, 40, 34]); m.box(0, 0, 366, .8, .8, .8, [255, 40, 30], [K.lamp])
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; m.beam([Math.cos(a) * 12, Math.sin(a) * 12, 7], [Math.cos(a) * 28, Math.sin(a) * 28, i % 2 ? 1 : 5], 1.2, [226, 226, 222]) } return m
}
function bigben() {
  const m = new Mesh(8192), c = [198, 170, 118], t = [216, 190, 136], w = 11.8
  m.box(0, 0, -1, w + 1.6, w + 1.6, 4, t); m.box(0, 0, 0, w, w, 55, c); for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { m.box(i * w / 2, j * w / 2, 0, 1.7, 1.7, 69, t); m.lathe(i * w / 2, j * w / 2, 69, [[.9, 0], [.6, 1], [0, 5]], 6, t) }
  for (let s = 0; s < 4; s++) {
    const a = s * Math.PI / 2, x = Math.cos(a), y = Math.sin(a), P = (u, v, h) => [x * u - y * v, y * u + x * v, h]
    for (let k = -3; k <= 3; k++) { m.box(...P(k * 1.45, w / 2, 3), .3, .4, 50, t, [0], x, y); if (k < 3) for (let h = 5; h < 50; h += 8.8) m.box(...P(k * 1.45 + .72, w / 2 + .02, h), .5, .1, 6, [40, 44, 48], [K.glass], x, y) }
    m.box(...P(0, w / 2, 53), w, 1.2, 1, t, [0], x, y); m.box(...P(0, w / 2 + .3, 54.4), 9.6, .9, 9.6, [52, 46, 40], [0], x, y)
    const C = [0, w / 2 + .84, 59.2], ring = (r0, r1, col, f, o) => { for (let i = 0; i < 36; i++) { const p = i / 36 * 6.283, q = (i + 1) / 36 * 6.283, z = (t, r) => P(-Math.cos(t) * r, C[1] + o, C[2] + Math.sin(t) * r); m.quad(z(p, r0), z(p, r1), z(q, r1), z(q, r0), col, f) } }
    ring(0, 3.4, [250, 244, 220], [K.lamp], 0); ring(3.4, 3.8, [196, 156, 70], [0], .04); ring(2.5, 2.62, [30, 40, 60], [0], .03)
    for (let i = 0; i < 12; i++) { const p = i * Math.PI / 6; m.beam(P(Math.cos(p) * 2.7, C[1] + .05, C[2] + Math.sin(p) * 2.7), P(Math.cos(p) * 3.3, C[1] + .05, C[2] + Math.sin(p) * 3.3), .14, [24, 30, 48]) }
    m.beam(P(0, C[1] + .1, C[2]), P(1.2, C[1] + .1, C[2] + 1.3), .24, [20, 26, 44]); m.beam(P(0, C[1] + .1, C[2]), P(-.6, C[1] + .1, C[2] + 2.9), .18, [20, 26, 44])
    for (let k = -2; k <= 2; k++) arch(m, k * 2.1, w / 2 - .6, 65, 2.1, 5, 1.3, 4.2, .8, t, [0], x, y)
  }
  m.box(0, 0, 55, w + .6, w + .6, 10, c); m.box(0, 0, 70, w + 2, w + 2, 1, t); const g = [74, 82, 84]; m.lathe(0, 0, 71, [[8.6, 0], [5, 9.5]], 4, g, [K.zinc], Math.PI / 4); m.lathe(0, 0, 80.5, [[4.4, 0], [4.4, 4]], 4, t, [0], Math.PI / 4); m.lathe(0, 0, 84.5, [[5.2, 0], [1.6, 7], [.3, 11.5]], 4, g, [K.zinc], Math.PI / 4); m.beam([0, 0, 95], [0, 0, 98], .2, [206, 166, 70]); return m
}
function colosseum() {
  const m = new Mesh(1 << 15), c = [206, 178, 136], N = 80, E = (a, k) => [Math.cos(a) * (94 - k), Math.sin(a) * (78 - k)]
  const ring = (k, lv, part, d) => { for (let i = 0; i < N; i++) { const a = i / N * 6.283, b = (i + 1) / N * 6.283; if (part && (a > 3.5 && a < 5.95)) continue; const p = E(a, k), q = E(b, k), w = Math.hypot(q[0] - p[0], q[1] - p[1]), dx = (p[0] - q[0]) / w, dy = (p[1] - q[1]) / w, ox = (p[0] + q[0]) / 2, oy = (p[1] + q[1]) / 2, v = .9 + (i * 37 % 11) / 60, col = c.map(z => Math.min(255, z * v)); for (let l = 0; l < lv; l++) { const z = l * 11.6; if (l < 3) { arch(m, 0, 0, z, w, 11.6, w * .62, 8, d, col, [0], dx, dy, ox, oy); m.lathe(p[0], p[1], z, [[.6, 0], [.5, 9.6], [.75, 10.2]], 6, col); m.box(ox, oy, z + 10.4, w, 1.6, .8, col, [0], dx, dy) } else { m.box(ox - (-dy) * 0, oy, z, w, 2.2, 13.4, col, [0], dx, dy); if (i % 2) m.box(ox * 1.013, oy * 1.013, z + 6, 1.5, .2, 2, [58, 48, 38], [0], dx, dy) } } } }
  ring(0, 4, true, 3); ring(12, 3, false, 3)
  const S = [[14, 31], [26, 23], [38, 13], [47, 5]]; for (let j = 0; j < 3; j++) for (let i = 0; i < N; i++) { const a = i / N * 6.283, b = (i + 1) / N * 6.283, p = E(a, S[j][0]), q = E(b, S[j][0]), r = E(b, S[j + 1][0]), s = E(a, S[j + 1][0]), h = S[j][1] + (i * 13 % 5) * .3; m.quad([...s, S[j + 1][1]], [...r, S[j + 1][1]], [...q, h], [...p, h], c.map(v => v * (.72 + (i % 5) * .05)), [0]); m.quad([...p, 0], [...s, 0], [...s, S[j + 1][1]], [...p, h], c.map(v => v * .6), [0]) }
  for (let i = 0; i < N; i++) { const a = i / N * 6.283, b = (i + 1) / N * 6.283, p = E(a, 47), q = E(b, 47); m.quad([...q, 0], [...p, 0], [...p, 5], [...q, 5], c.map(v => v * .8), [0]); m.tri([0, 0, .6], [...p, .6], [...q, .6], [190, 160, 116], [0]) }
  for (let i = -5; i <= 5; i++) { const L = 40 * Math.sqrt(1 - (i / 6.4) ** 2); m.box(0, i * 4.4, .5, L * 2, 1, 3.4, [168, 128, 94]) } return m
}
function taj() {
  const m = new Mesh(1 << 14), w = [244, 240, 232], g = [226, 220, 210], f = [0], dome = (x, y, z, r, k = 1) => { m.lathe(x, y, z, [[r * .94, 0], [r * .94, r * .5 * k], [r * 1.04, r * .85 * k], [r * 1.06, r * 1.15 * k], [r * .94, r * 1.55 * k], [r * .66, r * 1.95 * k], [r * .3, r * 2.25 * k], [0, r * 2.5 * k]], 28, w); m.lathe(x, y, z + r * 2.45 * k, [[.03 * r, 0], [.06 * r, r * .1], [.02 * r, r * .2], [.05 * r, r * .3], [0, r * .6]], 8, [206, 170, 80]) }
  m.box(0, 0, 0, 95, 95, 6, w); m.box(0, 0, 6, 49, 57, 21, w); m.box(0, 0, 6, 57, 49, 21, w); m.lathe(0, 0, 27, [[12.5, 0], [12.5, 4]], 28, g); dome(0, 0, 30, 10.6)
  for (let s = 0; s < 4; s++) { const x = Math.cos(s * Math.PI / 2), y = Math.sin(s * Math.PI / 2), P = (u, v, z) => [x * u - y * v, y * u + x * v, z]; arch(m, 0, -31, 6, 20, 27, 12, 21, 3, w, f, x, y); m.box(...P(0, -28.9, 6), 13, .2, 21, [120, 112, 104], f, x, y); for (const k of [-19, 19]) for (const z of [6.4, 16.4]) { m.box(...P(k, -28.7, z), 7, .6, 9, g, f, x, y); m.box(...P(k, -28.95, z + .8), 4.4, .3, 6.6, [128, 120, 112], f, x, y) } m.box(...P(0, -31.2, 32), 20.4, .5, .8, [150, 130, 104], f, x, y) }
  for (const i of [-1, 1]) for (const j of [-1, 1]) { m.lathe(i * 15, j * 15, 27, [[4, 0], [4, .6]], 8, g); for (let k = 0; k < 8; k++) m.lathe(i * 15 + Math.cos(k * .785) * 3.4, j * 15 + Math.sin(k * .785) * 3.4, 27.6, [[.35, 0], [.35, 5]], 6, w); dome(i * 15, j * 15, 32.6, 3.7, .8); m.lathe(i * 45, j * 45, 6, [[2.9, 0], [2.5, 11], [3.4, 11.4], [3.4, 12], [2.4, 12], [2.1, 22], [3, 22.4], [3, 23], [2, 23], [1.8, 32], [2.7, 32.5], [2.7, 33]], 16, w); for (let k = 0; k < 8; k++) m.lathe(i * 45 + Math.cos(k * .785) * 1.8, j * 45 + Math.sin(k * .785) * 1.8, 39, [[.16, 0], [.16, 2.6]], 5, w); dome(i * 45, j * 45, 41.4, 2.1, .7) } return m
}
function giza() {
  const m = new Mesh(1 << 14), R = rng(7), pyr = (x, y, z, b, h, capT) => { const n = 58; for (let i = 0; i < n; i++) { const f = i / n, s = b * (1 - f), k = .9 + R() * .16, c = (capT && f > .76 ? [226, 212, 186] : [204, 178, 134]).map(v => v * k); m.box(x, y, z + h * f, s, s, h / n + .05, c, [0], 1, 0, false) } }
  pyr(0, 0, 0, 230.3, 138.5); pyr(-335, -355, 8, 215.3, 136.4, true); pyr(-575, -735, 8, 103, 62); for (let i = 0; i < 3; i++) { pyr(155, -5 - i * 52, 0, 46, 24); pyr(-560 - i * 46, -830, 8, 40, 24) }
  const c = [206, 172, 122]; m.box(420, -440, -36, 46, 11, 9, c); for (const s of [-1, 1]) m.box(450, -440 + s * 5, -36, 24, 3.4, 4, c); m.lathe(439, -440, -27, [[4, 0], [4.6, 3], [4, 7], [2.4, 9.5], [0, 10]], 12, c); return m
}
export const landmark = { eiffel, arc, gate, tvtower, bigben, colosseum, taj, giza }

// ---------- Eingerichtete Wohnung (innen, x: 0..W, y: 0..T) ----------
export function apartment(seed) {
  const m = new Mesh(1 << 14), R = rng(seed), H = 2.7, f = [K.interior], B = (x, y, z, w, d, h, c) => m.box(x + w / 2, y + d / 2, z, w, d, h, c, f)
  const wood = [[168, 122, 80], [142, 100, 64], [190, 150, 106]][R() * 3 | 0], wall = [[238, 232, 220], [226, 230, 226], [236, 226, 214]][R() * 3 | 0], ac = [[52, 104, 110], [184, 92, 62], [86, 104, 72], [70, 84, 126]][R() * 4 | 0], W = 10, T = 8, wh = [244, 242, 238], dk = [58, 52, 48]
  for (let y = 0; y < T; y += .2) { let x = -R() * 1.4; while (x < W) { const l = Math.min(1.6, W - x), x0 = Math.max(0, x), k = .88 + R() * .2; B(x0, y, -.05, x + l - x0 - .006, .194, .05, wood.map(v => Math.min(255, v * k))); x += l } }
  B(0, 0, H, W, T, .1, [246, 244, 240])
  const outer = (len, put) => { let u = 0; for (let c = 1.1; c + 1.4 < len; c += 2.5) { put(u, 0, c - u, H); put(c, 0, 1.4, .85); put(c, 2.3, 1.4, H - 2.3); u = c + 1.4 } put(u, 0, len - u, H) }
  outer(W, (u, z, l, h) => { B(u, -.18, z, l, .18, h, wall); B(u, T, z, l, .18, h, wall) }); outer(T, (u, z, l, h) => { B(-.18, u, z, .18, l, h, wall); B(W, u, z, .18, l, h, wall) })
  for (let c = 1.1; c + 1.4 < W; c += 2.5) for (const y of [-.1, T + .04]) { B(c, y, .85, 1.4, .06, .06, wh); B(c, y, 2.24, 1.4, .06, .06, wh); for (const u of [0, .67, 1.34]) B(c + u, y, .85, .06, .06, 1.45, wh); const s = y < 0 ? .06 : T - .14; for (const u of [-.32, 1.36]) B(c + u, s, .1, .28, .08, 2.4, ac) }
  // Innenwände mit Türöffnungen: Wohnen | Küche / Schlafen | Bad
  const iw = (x, y, l, dr, vert) => { const p = (u, z, w, h) => vert ? B(x, y + u, z, .12, w, h, wall) : B(x + u, y, z, w, .12, h, wall); p(0, 0, dr, H); p(dr, 2.1, .95, H - 2.1); p(dr + .95, 0, l - dr - .95, H); for (const u of [dr - .06, dr + .95]) vert ? B(x - .02, y + u, 0, .16, .06, 2.14, wh) : B(x + u, y - .02, 0, .06, .16, 2.14, wh) }
  iw(5.8, 0, 4.2, 2.8, true); iw(5.8, 4.2, 3.8, .4, true); iw(5.92, 4.2, 4.08, 2.7, false); iw(8.0, 4.32, 0, 0, true)
  for (const [x, y, w, d] of [[0, 0, 5.8, .02], [0, T - .02, 5.8, .02]]) B(x, y, 0, w, d, .1, wh)
  // Wohnzimmer
  B(1.2, 2.2, 0, 3.2, 2.3, .02, ac.map(v => Math.min(255, v * 1.35))); B(1.3, 4.6, .12, 2.9, .95, .32, ac); B(1.3, 5.35, .12, 2.9, .24, .75, ac); for (const x of [1.1, 4.1]) B(x, 4.6, .1, .24, 1, .55, ac); for (let i = 0; i < 3; i++) B(1.5 + i * .95, 5.05, .46, .5, .18, .42, [226, 206, 170])
  B(2.1, 3.1, .36, 1.4, .75, .05, wood); for (const x of [2.15, 3.4]) for (const y of [3.15, 3.75]) B(x, y, 0, .05, .05, .36, dk); B(2.4, 3.3, .41, .32, .24, .05, [180, 60, 50]); m.lathe(3.1, 3.45, .41, [[.07, 0], [.1, .12], [.05, .24]], 10, [220, 224, 226], f)
  B(1.6, .15, 0, 2.6, .42, .42, dk); B(2.0, .28, .55, 1.8, .06, 1.02, [16, 18, 22]); B(.06, 6.1, 0, .36, 1.7, 2.1, wood); for (let s = 0; s < 5; s++) { B(.05, 6.14, .1 + s * .4, .38, 1.62, .03, dk); for (let y = 6.18; y < 7.6;) { const w = .03 + R() * .05; B(.16, y, .13 + s * .4, .27, w, .2 + R() * .12, [60 + R() * 170, 50 + R() * 120, 50 + R() * 120]); y += w + .004 } }
  m.lathe(.7, .8, 0, [[.18, 0], [.03, .05], [.03, 1.5]], 10, dk, f); m.lathe(.7, .8, 1.45, [[.24, 0], [.16, .3]], 14, [255, 226, 170], [K.lamp, 2]); m.lathe(5.2, .7, 0, [[.17, 0], [.22, .4]], 12, [214, 206, 194], f); cards(m, R, 26, 5.2, .7, 1.1, .4, .55, .22, [70, 112, 58], .2)
  // Esstisch
  B(3.2, 6.3, .72, 1.7, .9, .05, wood); for (const x of [3.25, 4.8]) for (const y of [6.35, 7.1]) B(x, y, 0, .06, .06, .72, wood); for (const [x, y, s] of [[3.5, 5.85, -1], [4.3, 5.85, -1], [3.5, 7.35, 1], [4.3, 7.35, 1]]) { B(x, y, .42, .42, .42, .05, wh); B(x, s > 0 ? y + .38 : y, .45, .42, .04, .5, wh); for (const a of [0, .37]) for (const b of [0, .37]) B(x + a, y + b, 0, .04, .04, .42, dk) } m.lathe(4.05, 6.75, 1.75, [[.32, 0], [.06, .26], [.01, .95]], 16, [255, 220, 160], [K.lamp, 2])
  // Küche (vorn rechts)
  B(6.1, .05, 0, 3.8, .62, .88, [226, 226, 220]); B(6.05, .03, .88, 3.9, .68, .04, [64, 62, 62]); for (let i = 0; i < 6; i++) { B(6.13 + i * .63, .66, .12, .6, .03, .72, ac.map(v => Math.min(255, v * 1.15))); B(6.35 + i * .63, .69, .72, .18, .03, .02, [190, 190, 190]) } B(7.4, .15, .925, .7, .45, .01, [16, 16, 18]); for (const x of [7.55, 7.92]) m.lathe(x, .37, .935, [[.11, 0], [.11, .004], [.0, .005]], 14, [70, 40, 36], f); B(8.6, .2, .9, .55, .36, .04, [170, 174, 178]); m.beam([8.87, .14, .92], [8.87, .14, 1.22], .03, [200, 200, 204], f); m.beam([8.87, .14, 1.22], [8.87, .36, 1.18], .03, [200, 200, 204], f); B(9.25, 1.2, 0, .65, .7, 1.9, [206, 210, 212]); B(9.22, 1.25, .95, .03, .04, .5, [120, 122, 124]); B(6.9, 2.3, .9, 1.6, .7, .05, wood); B(7.0, 2.4, 0, 1.4, .5, .9, wh); m.lathe(7.4, 2.65, .95, [[.08, 0], [.16, .1], [.15, .1]], 12, [230, 160, 70], f)
  // Schlafzimmer
  B(6.6, 6.0, .1, 2.1, 1.75, .25, wood); B(6.6, 6.0, .35, 2.05, 1.7, .22, wh); B(6.55, 5.95, .45, 1.45, 1.8, .16, ac.map(v => Math.min(255, v * 1.25))); B(8.68, 5.95, .1, .08, 1.85, 1.0, wood); for (const y of [6.1, 6.95]) B(8.15, y, .57, .42, .68, .14, [250, 250, 248]); for (const y of [5.4, 7.82 - .4]) B(8.3, y - .02, 0, .42, .4, .48, wood); m.lathe(8.5, 5.55, .48, [[.05, 0], [.02, .2]], 8, dk, f); m.lathe(8.5, 5.55, .66, [[.14, 0], [.09, .2]], 12, [255, 222, 170], [K.lamp, 2]); B(9.35, 4.6, 0, .6, 2.2, 2.2, wh); for (let i = 0; i < 4; i++) B(9.33, 4.62 + i * .55, .05, .02, .53, 2.1, wall.map(v => v * .94))
  for (const [x, y, z, w, d, h] of [[5.76, 1, 1.3, .03, 1.1, .8], [5.76, 5.8, 1.35, .03, .8, 1]]) { B(x, y, z, w, d, h, dk); for (let k = 0; k < 5; k++) B(x - .01, y + .06 + k * (d - .12) / 5, z + .06, .02, (d - .12) / 5, h - .12, [80 + R() * 150, 90 + R() * 110, 90 + R() * 120]) }
  return m
}
