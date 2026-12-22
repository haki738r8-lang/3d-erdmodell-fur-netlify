// Zeichnet den Boden als Material (Asphalt, Platten, Rasen, Sand …) statt des Satellitenfotos.
import { rng } from './geo.js'
import { tagsOf } from './data.js'
import { box } from './scatter.js'

const TEX = { gdAsphalt: 4, gdAsphaltOld: 3, gdSlab: 1.8, gdPaver: 1.9, gdCobble: 2, gdFan: 2.5, gdGrass: 2, gdGrass2: 2, gdForest: 3, gdGravel: 2, gdSand: 2.1, gdTrack: 2, gdSoil: 2 }
const PX = 512; let mips
const canvas = (w, h = w) => new OffscreenCanvas(w, h)
const load = () => mips ??= (async () => {
  const o = {}
  await Promise.all(Object.keys(TEX).map(async n => { const b = await createImageBitmap(await (await fetch(`assets/${n}.webp`)).blob()), m = [b]; for (let s = b.width >> 1; s >= 4; s >>= 1) { const c = canvas(s), g = c.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(m[m.length - 1], 0, 0, s, s); m.push(c) } o[n] = m }))
  // große, weiche Flecken gegen sichtbare Wiederholung
  const c = canvas(256), g = c.getContext('2d', { willReadFrequently: true }), R = rng(5), im = g.createImageData(256, 256), lat = [8, 16, 32, 64].map(k => [k, Float32Array.from({ length: k * k }, R)])
  for (let j = 0; j < 256; j++) for (let i = 0; i < 256; i++) { let v = 0, a = .5; for (const [k, L] of lat) { const x = i / 256 * k, y = j / 256 * k, X = x | 0, Y = y | 0, u = x - X, w = y - Y, s = u * u * (3 - 2 * u), q = w * w * (3 - 2 * w), f = (a, b) => L[(b % k) * k + a % k]; v += a * ((f(X, Y) * (1 - s) + f(X + 1, Y) * s) * (1 - q) + (f(X, Y + 1) * (1 - s) + f(X + 1, Y + 1) * s) * q); a *= .55 } v = (v / 1.05 - .5) * 2.4; const q = (j * 256 + i) * 4; im.data[q] = im.data[q + 1] = im.data[q + 2] = v > 0 ? 255 : 0; im.data[q + 3] = Math.min(255, Math.abs(v) * 150) }
  g.putImageData(im, 0, 0); o.noise = c; return o
})().catch(e => { mips = undefined; throw e })

const PAVE = /^(residential|commercial|retail|neighbourhood|suburb|quarter|industrial)$/
export async function ground(t, x, y, z) {
  const T = await load(), cv = canvas(PX), g = cv.getContext('2d', { willReadFrequently: true }), k = 2 ** (z - 14), s = PX * k / 4096, ox = (x - t.x * k) * PX, oy = (y - t.y * k) * PX, mpp = t.mpu / s, tile = t.mpu * 4096, R = rng(x * 73 + y * 179)
  const bb = [ox / s, oy / s, (ox + PX) / s, (oy + PX) / s], hit = (b, m = 0) => { const e = m / t.mpu; return b[0] - e < bb[2] && b[2] + e > bb[0] && b[1] - e < bb[3] && b[3] + e > bb[1] }
  const pat = (n, mul = 1) => { // nahtlos über alle Kacheln: ganze Zahl von Wiederholungen je z14-Kachel
    const per = PX * k / Math.round(tile / (TEX[n] * mul)); let i = 0; while (i < T[n].length - 1 && T[n][i + 1].width >= per) i++
    const im = T[n][i], p = g.createPattern(im, 'repeat'), q = per / im.width; p.setTransform(new DOMMatrix([q, 0, 0, q, -(ox % per), -(oy % per)])); return p
  }
  const noise = (m, a) => { const per = PX * k / Math.round(tile / m), p = g.createPattern(T.noise, 'repeat'), q = per / 256; p.setTransform(new DOMMatrix([q, 0, 0, q, -(ox % per), -(oy % per)])); g.globalAlpha = a; g.fillStyle = p; g.fillRect(0, 0, PX, PX); g.globalAlpha = 1 }
  const path = rs => { g.beginPath(); for (const r of rs) { r.forEach((q, i) => i ? g.lineTo(q.x * s - ox, q.y * s - oy) : g.moveTo(q.x * s - ox, q.y * s - oy)); g.closePath() } }
  const area = (rs, style, a = 1) => { path(rs); g.globalAlpha = a; g.fillStyle = style; g.fill('evenodd'); g.globalAlpha = 1 }
  const line = (l, w, c, dash, off = 0, cap = 'round') => {
    g.lineCap = cap; g.lineJoin = 'round'; g.strokeStyle = c; g.lineWidth = w; g.setLineDash(dash ? dash.map(d => d / mpp) : []); g.beginPath()
    l.forEach((p, i) => { let u = p.x * s - ox, v = p.y * s - oy; if (off) { const a = l[Math.max(0, i - 1)], b = l[Math.min(l.length - 1, i + 1)], d = Math.hypot(b.x - a.x, b.y - a.y) || 1; u -= (b.y - a.y) / d * off; v += (b.x - a.x) / d * off } i ? g.lineTo(u, v) : g.moveTo(u, v) }); g.stroke(); g.setLineDash([])
  }
  // 1. Grund
  const LC = t.vt.layers.landcover, LU = t.vt.layers.landuse
  g.fillStyle = pat(t.urban ? 'gdPaver' : 'gdSoil'); g.fillRect(0, 0, PX, PX)
  if (!t.urban && LU) for (let i = 0; i < LU.length; i++) { const f = LU.feature(i); if (PAVE.test(f.properties.class)) area(f.loadGeometry(), pat('gdGravel')) }
  // 2. Rasen nach Karte und Luftbild
  const m = t.gimg ||= (() => { const c = canvas(1024), h = c.getContext('2d', { willReadFrequently: true }), d = h.createImageData(1024, 1024); for (let i = 0; i < 1 << 20; i++) d.data[i * 4 + 3] = t.grass[i]; h.putImageData(d, 0, 0); return c })()
  const c2 = canvas(PX), h = c2.getContext('2d', { willReadFrequently: true }); h.imageSmoothingQuality = 'high'; h.drawImage(m, bb[0] / 4, bb[1] / 4, (bb[2] - bb[0]) / 4, (bb[3] - bb[1]) / 4, 0, 0, PX, PX)
  { // ausgefranste statt verwaschene Rasenkante
    const e = h.getImageData(0, 0, PX, PX), q = e.data, sf = 2.2 / mpp > 1 ? 1 : 0; let v = (x * 7919 + y * 104729) >>> 0 || 1
    for (let i = 3; i < q.length; i += 4) { const a = q[i]; if (a < 40) { q[i] = 0; continue } if (a > 225) { q[i] = 255; continue } v ^= v << 13; v ^= v >>> 17; v ^= v << 5; q[i] = Math.max(0, Math.min(255, (a - 118 + (sf ? ((v >>> 0) % 90 - 45) : 0)) * 3.2 + 128)) } h.putImageData(e, 0, 0)
  } h.globalCompositeOperation = 'source-in'
  h.fillStyle = pat('gdGrass'); h.fillRect(0, 0, PX, PX); h.globalCompositeOperation = 'source-atop'; h.globalAlpha = .45; h.fillStyle = pat('gdGrass2', 1.7); h.fillRect(0, 0, PX, PX); g.drawImage(c2, 0, 0)
  if (LC) for (let i = 0; i < LC.length; i++) { const f = LC.feature(i), c = f.properties.class; if (c === 'wood') area(f.loadGeometry(), pat('gdForest'), .8); else if (c === 'sand') area(f.loadGeometry(), pat('gdSand')); else if (c === 'farmland') area(f.loadGeometry(), pat('gdSoil'), .35) }
  noise(38, .22)
  // 3. Besondere Flächen
  for (const f of t.feat) {
    if (f.type !== 3 || !hit(f.bb, 2)) continue; const tag = () => f.tag ||= tagsOf(f.p)
    switch (f.k) {
      case 'wood': case 'forest': area(f.g, pat('gdForest'), .75); break
      case 'sand': case 'beach': area(f.g, pat('gdSand')); break
      case 'plaza': case 'pedestrian': area(f.g, pat(/cobble|sett/.test(tag().surface) ? 'gdFan' : 'gdSlab')); break
      case 'parking': if (!/underground|multi|rooftop/.test(tag().parking || '')) { area(f.g, pat('gdAsphalt')); bays(f) } break
      case 'railway': area(f.g, pat('gdGravel')); break
      case 'track': area(f.g, pat('gdTrack')); break
      case 'flowerbed': area(f.g, pat('gdSoil')); break
      case 'playground': { const u = tag().surface || ''; area(f.g, pat(/grass/.test(u) ? 'gdGrass' : /tartan|rubber/.test(u) ? 'gdTrack' : /asphalt|paved|concrete/.test(u) ? 'gdPaver' : /wood|bark/.test(u) ? 'gdForest' : 'gdSand')); path(f.g); g.strokeStyle = '#8f8a80'; g.lineWidth = Math.max(.6, .12 / mpp); g.stroke(); break }
      case 'pitch': pitch(f, tag()); break
    }
  }
  function bays(f) { if (mpp > .5) return; const b = f.box ||= box(f.g[0]); g.save(); path(f.g); g.clip('evenodd'); g.translate(b.x * s - ox, b.y * s - oy); g.rotate(-b.a); g.strokeStyle = 'rgba(228,228,222,.75)'; g.lineWidth = .11 / mpp; const L = b.l * t.mpu, W = b.w * t.mpu; g.beginPath(); for (let v = -W / 2; v < W / 2; v += 16) for (let u = -L / 2 + 1; u < L / 2; u += 2.5) { g.moveTo(u / mpp, v / mpp); g.lineTo(u / mpp, (v + 5) / mpp); g.moveTo(u / mpp, (v + 11) / mpp); g.lineTo(u / mpp, (v + 16) / mpp) } g.stroke(); g.restore() }
  function pitch(f, a) {
    const u = a.surface || '', sp = a.sport || ''; area(f.g, pat(/tartan|rubber|clay/.test(u) || /tennis$/.test(sp) && !u ? 'gdTrack' : /asphalt|concrete|paved/.test(u) || /basketball|table_tennis|skate/.test(sp) ? 'gdAsphalt' : /sand/.test(u) || /beach|boules/.test(sp) ? 'gdSand' : /gravel|compacted|dirt|ground/.test(u) ? 'gdGravel' : 'gdGrass'))
    if (mpp > .5 || /table_tennis|boules|skate|equest/.test(sp)) return
    const b = f.box ||= box(f.g[0]), L = b.l * t.mpu - 1.6, W = b.w * t.mpu - 1.6; if (L < 8 || W < 4) return
    g.save(); g.translate(b.x * s - ox, b.y * s - oy); g.rotate(-b.a); g.scale(1 / mpp, 1 / mpp); g.strokeStyle = 'rgba(240,240,236,.85)'; g.lineWidth = .1; g.strokeRect(-L / 2, -W / 2, L, W); g.beginPath(); g.moveTo(0, -W / 2); g.lineTo(0, W / 2)
    if (/tennis/.test(sp)) for (const e of [-1, 1]) { g.moveTo(-L / 2, e * W * .37); g.lineTo(L / 2, e * W * .37); g.moveTo(e * L * .27, -W * .37); g.lineTo(e * L * .27, W * .37) }
    else { const r = Math.min(9.15, W * .16); g.moveTo(r, 0); g.arc(0, 0, r, 0, 7); for (const e of [-1, 1]) { const w = /basket/.test(sp) ? 4.9 : Math.min(40, W * .55), d = /basket/.test(sp) ? 5.8 : Math.min(16.5, L * .15); g.rect(e > 0 ? L / 2 - d : -L / 2, -w / 2, d, w) } }
    g.stroke(); g.restore()
  }
  // 4. Straßen
  const ord = { path: -1, track: -1, service: 0, minor: 1, tertiary: 2, secondary: 3, primary: 4, trunk: 5, motorway: 6 }, RS = t.roads.filter(r => !r.br && hit(r.bb, 14)).sort((a, b) => (ord[a.p.class] ?? 0) - (ord[b.p.class] ?? 0)), px = m => m / mpp, dirt = !t.urban
  const slab = pat('gdSlab'), asph = pat('gdAsphalt'), old = pat('gdAsphaltOld'), cob = pat('gdCobble'), fan = pat('gdFan')
  for (const r of RS) if (r.walk && !dirt) line(r.l, px(r.w + r.pw * 2), fan)
  for (const r of RS) if (r.walk) line(r.l, px(r.w + r.pw * (dirt ? 1.1 : 1.45)), slab)
  for (const r of RS) if (!r.car) { const p = r.p; line(r.l, px(r.w), p.subclass === 'pedestrian' ? slab : p.surface === 'unpaved' || p.class === 'track' || t.isGrass(r.l[0].x, r.l[0].y) > 120 ? pat('gdGravel') : slab) }
  for (const r of RS) if (r.walk) { line(r.l, px(r.w + .62), 'rgba(40,38,34,.35)'); line(r.l, px(r.w + .5), '#b3afa6'); }
  function hash(r) { return ((r.l[0].x * 928371 + r.l[0].y * 12377) >>> 0) % 1000 / 1000 }
  for (const r of RS) if (r.car) line(r.l, px(r.w), r.p.surface === 'unpaved' ? pat('gdGravel') : hash(r) < (['minor', 'service'].includes(r.p.class) && t.urban ? .22 : 0) ? cob : hash(r) > .7 ? old : asph)
  if (mpp < .6) for (const r of RS) if (r.car && r.p.surface !== 'unpaved') {
    if (r.walk) { line(r.l, px(.34), 'rgba(30,29,27,.32)', null, px(r.w / 2 - .17), 'butt'); line(r.l, px(.34), 'rgba(30,29,27,.32)', null, -px(r.w / 2 - .17), 'butt') } // Rinnstein
    const o = r.p.oneway ? 0 : r.w * .22; for (const e of o ? [-o, o] : [0]) for (const w of [-.75, .75]) line(r.l, px(.5), 'rgba(22,22,24,.10)', null, px(e + w), 'butt') // Reifenspuren
  }
  const white = 'rgba(232,232,226,.86)'
  if (mpp < .75) for (const r of RS) {
    const c = r.p.class, W = r.w
    if (['primary', 'secondary', 'tertiary', 'trunk'].includes(c)) { line(r.l, px(.14), white, r.p.oneway ? [3, 6] : [4, 4], 0, 'butt'); if (W > 10) for (const o of [-1, 1]) line(r.l, px(.12), white, [3, 6], px(o * W * .25), 'butt') }
    if (c === 'motorway') for (const o of [-1, 1]) { line(r.l, px(.16), white, null, px(o * (W / 2 - .5)), 'butt'); line(r.l, px(.14), white, [6, 12], px(o * W * .16), 'butt') }
    if (r.park && mpp < .2) for (const o of [-1, 1]) line(r.l, px(.1), 'rgba(226,226,220,.5)', [.5, 5.2], px(o * (W / 2 - 2.05)), 'butt')
  }
  // 5. Zebrastreifen, Fußgängerfurten, Haltelinien an ihren echten Positionen
  if (mpp < .5) for (const c of t.cross || []) {
    if (!hit([c.x, c.y, c.x, c.y], 12) || c.none) continue; g.save(); g.translate(c.x * s - ox, c.y * s - oy); g.rotate(-c.ang); g.scale(1 / mpp, 1 / mpp); g.fillStyle = white
    if (c.zebra) { for (let v = -c.w / 2 + .3; v < c.w / 2 - .3; v += 1) g.fillRect(-1.9, v, 3.8, .5) } else { g.strokeStyle = white; g.lineWidth = .14; g.setLineDash([.5, .3]); for (const u of [-1.8, 1.8]) { g.beginPath(); g.moveTo(u, -c.w / 2 + .2); g.lineTo(u, c.w / 2 - .2); g.stroke() } g.setLineDash([]) }
    if (c.sig) { g.fillRect(-4.2, .1, .45, c.w / 2 - .3); g.fillRect(3.75, -c.w / 2 + .2, .45, c.w / 2 - .3) } g.restore()
  }
  // 6. Kleinkram: Flicken, Gullys, Ölflecken, Kaugummi, Schmutz an Hauswänden
  if (mpp < .16) {
    for (const r of RS) if (r.car && r.p.surface !== 'unpaved') { const q = rng(r.l[0].x * 31 + r.l[0].y * 17), len = r.l.length; for (let i = 0; i + 1 < len; i++) { const a = r.l[i], b = r.l[i + 1], n = Math.hypot(b.x - a.x, b.y - a.y) * t.mpu, A = Math.atan2(b.y - a.y, b.x - a.x); for (let d = 4 + q() * 9; d < n; d += 6 + q() * 13) { const f = d / n, o = (q() - .5) * r.w * .8, kind = q(), sz = q(), X = (a.x + (b.x - a.x) * f) * s - ox - Math.sin(A) * px(o), Y = (a.y + (b.y - a.y) * f) * s - oy + Math.cos(A) * px(o); if (X < -90 || Y < -90 || X > PX + 90 || Y > PX + 90) continue
      g.save(); g.translate(X, Y); g.rotate(A); g.scale(1 / mpp, 1 / mpp)
      if (kind < .3) { g.fillStyle = 'rgba(28,28,30,.35)'; g.fillRect(-1 - sz, -.5, 2 + sz * 2, .7 + sz * .6); g.strokeStyle = 'rgba(12,12,12,.5)'; g.lineWidth = .04; g.strokeRect(-1 - sz, -.5, 2 + sz * 2, .7 + sz * .6) }
      else if (kind < .42) { g.fillStyle = '#4a4846'; g.beginPath(); g.arc(0, 0, .33, 0, 7); g.fill(); g.strokeStyle = '#2b2a29'; g.lineWidth = .05; g.stroke(); g.lineWidth = .025; for (let e = -2; e < 3; e++) { g.beginPath(); g.moveTo(-.25, e * .1); g.lineTo(.25, e * .1); g.stroke() } }
      else if (kind < .7) { const e = g.createRadialGradient(0, 0, 0, 0, 0, .3 + sz * .5); e.addColorStop(0, 'rgba(14,14,16,.38)'); e.addColorStop(1, 'rgba(14,14,16,0)'); g.fillStyle = e; g.fillRect(-1, -1, 2, 2) }
      else { g.strokeStyle = 'rgba(20,20,20,.55)'; g.lineWidth = .025; g.beginPath(); let u = -1.4, v = 0; g.moveTo(u, v); for (let e = 0; e < 9; e++) { u += .25 + q() * .2; v += (q() - .5) * .3; g.lineTo(u, v) } g.stroke() }
      g.restore() } } }
    for (let i = 0; i < 90; i++) { g.fillStyle = R() < .5 ? 'rgba(30,28,24,.28)' : 'rgba(210,206,196,.2)'; const q = px(.02 + R() * .03); g.beginPath(); g.arc(R() * PX, R() * PX, Math.max(.5, q), 0, 7); g.fill() }
  }
  if (mpp < .6) for (const rs of t.foot) { const b = rs.bb ||= rs[0].reduce((b, q) => [Math.min(b[0], q.x), Math.min(b[1], q.y), Math.max(b[2], q.x), Math.max(b[3], q.y)], [1e9, 1e9, -1e9, -1e9]); if (!hit(b, 2)) continue; path(rs); for (const [w, a] of [[1.8, .1], [.9, .13], [.35, .18]]) { g.strokeStyle = `rgba(24,20,16,${a})`; g.lineWidth = px(w); g.stroke() } }
  noise(11, .13)
  // 7. Wasser ausstanzen (eigene Wellenfläche liegt darüber)
  const W = t.vt.layers.water; if (W) { g.fillStyle = '#2c3a38'; for (let i = 0; i < W.length; i++) area(W.feature(i).loadGeometry(), '#2c3a38') }
  return createImageBitmap(cv, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
}
