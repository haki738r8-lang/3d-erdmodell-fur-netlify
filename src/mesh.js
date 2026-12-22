// Kleiner Mesh-Builder mit GLB-Ausgabe. KIND steuert im Shader das Material.
export const KIND = { plain: 0, wall: 1, tile: 2, zinc: 3, gravel: 4, leaf: 5, lamp: 6, glass: 7, deck: 8, iron: 9, interior: 10, cloth: 11 }

export class Mesh {
  constructor(cap = 4096) { this.n = 0; this.m = 0; this.alloc(cap); this.idx = new Uint32Array(cap * 2) }
  alloc(cap) {
    const g = (T, k, old) => { const a = new T(cap * k); if (old) a.set(old); return a }
    this.pos = g(Float32Array, 3, this.pos); this.nrm = g(Int8Array, 4, this.nrm); this.uv = g(Float32Array, 2, this.uv)
    this.col = g(Uint8Array, 4, this.col); this.feat = g(Float32Array, 4, this.feat); this.dim = g(Float32Array, 2, this.dim); this.cap = cap
  }
  v(x, y, z, nx, ny, nz, u, v, c, f, d) {
    if (this.n === this.cap) this.alloc(this.cap * 2)
    const n = this.n++, a = n * 3, b = n * 4, e = n * 2
    this.pos[a] = x; this.pos[a + 1] = y; this.pos[a + 2] = z
    this.nrm[b] = nx * 127; this.nrm[b + 1] = ny * 127; this.nrm[b + 2] = nz * 127
    this.uv[e] = u; this.uv[e + 1] = v
    this.col[b] = c[0]; this.col[b + 1] = c[1]; this.col[b + 2] = c[2]; this.col[b + 3] = 255
    this.feat[b] = f[0]; this.feat[b + 1] = f[1] || 0; this.feat[b + 2] = f[2] || 0; this.feat[b + 3] = f[3] || 0
    if (d) { this.dim[e] = d[0]; this.dim[e + 1] = d[1] } else { this.dim[e] = this.dim[e + 1] = 0 }
    return n
  }
  t(a, b, c) {
    if (this.m + 3 > this.idx.length) { const i = new Uint32Array(this.idx.length * 2); i.set(this.idx); this.idx = i }
    this.idx[this.m++] = a; this.idx[this.m++] = b; this.idx[this.m++] = c
  }
  // Viereck gegen den Uhrzeigersinn; Normale wird berechnet
  quad(a, b, c, d, col, f, uv, dim, n) {
    if (!n) {
      const ux = c[0] - a[0], uy = c[1] - a[1], uz = c[2] - a[2], wx = d[0] - b[0], wy = d[1] - b[1], wz = d[2] - b[2]
      n = [uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx]
      const l = Math.hypot(...n) || 1; n = [n[0] / l, n[1] / l, n[2] / l]
    }
    uv ??= [0, 0, 1, 0, 1, 1, 0, 1]
    const p = [a, b, c, d], i = this.n
    for (let k = 0; k < 4; k++) this.v(p[k][0], p[k][1], p[k][2], n[0], n[1], n[2], uv[k * 2], uv[k * 2 + 1], col, f, dim)
    this.t(i, i + 1, i + 2); this.t(i, i + 2, i + 3)
  }
  tri(a, b, c, col, f, uv, dim) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], wx = c[0] - a[0], wy = c[1] - a[1], wz = c[2] - a[2]
    let n = [uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx]; const l = Math.hypot(...n) || 1; n = n.map(q => q / l)
    uv ??= [0, 0, 1, 0, .5, 1]
    const p = [a, b, c], i = this.n
    for (let k = 0; k < 3; k++) this.v(...p[k], ...n, uv[k * 2], uv[k * 2 + 1], col, f, dim)
    this.t(i, i + 1, i + 2)
  }
  // Quader: Mittelpunkt unten (x,y,z), Halbachse in Richtung (dx,dy)
  box(x, y, z, w, d, h, col, f = [0], dx = 1, dy = 0, bottom = true) {
    const hw = w / 2, hd = d / 2, P = (a, b, c) => [x + dx * a - dy * b, y + dy * a + dx * b, z + c]
    const c = [P(-hw, -hd, 0), P(hw, -hd, 0), P(hw, hd, 0), P(-hw, hd, 0), P(-hw, -hd, h), P(hw, -hd, h), P(hw, hd, h), P(-hw, hd, h)]
    const U = (a, b) => [0, 0, a, 0, a, b, 0, b]
    this.quad(c[0], c[1], c[5], c[4], col, f, U(w, h)); this.quad(c[1], c[2], c[6], c[5], col, f, U(d, h))
    this.quad(c[2], c[3], c[7], c[6], col, f, U(w, h)); this.quad(c[3], c[0], c[4], c[7], col, f, U(d, h))
    this.quad(c[4], c[5], c[6], c[7], col, f, U(w, d)); if (bottom) this.quad(c[3], c[2], c[1], c[0], col, f, U(w, d))
  }
  // Strebe von a nach b
  beam(a, b, t, col, f = [0]) {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d) || 1, k = d.map(q => q / l)
    const r = Math.abs(k[2]) > .9 ? [1, 0, 0] : [0, 0, 1]
    let u = [k[1] * r[2] - k[2] * r[1], k[2] * r[0] - k[0] * r[2], k[0] * r[1] - k[1] * r[0]]; const m = Math.hypot(...u); u = u.map(q => q / m * t / 2)
    const w = [(k[1] * u[2] - k[2] * u[1]), (k[2] * u[0] - k[0] * u[2]), (k[0] * u[1] - k[1] * u[0])]
    const P = (o, s, q) => [o[0] + u[0] * s + w[0] * q, o[1] + u[1] * s + w[1] * q, o[2] + u[2] * s + w[2] * q]
    const S = [[-1, -1], [1, -1], [1, 1], [-1, 1]]
    for (let i = 0; i < 4; i++) { const p = S[i], q = S[(i + 1) % 4]; this.quad(P(a, ...p), P(a, ...q), P(b, ...q), P(b, ...p), col, f) }
  }
  // Rotationskörper: Profil [[radius, höhe], ...] von unten nach oben
  lathe(x, y, z, prof, seg, col, f = [0], rot = 0, sx = 1, sy = 1) {
    for (let j = 0; j + 1 < prof.length; j++) {
      const [r0, h0] = prof[j], [r1, h1] = prof[j + 1], sl = Math.hypot(h1 - h0, r1 - r0) || 1, nr = (h1 - h0) / sl, nz = (r0 - r1) / sl
      const s = this.n
      for (let i = 0; i <= seg; i++) {
        const a = rot + i / seg * Math.PI * 2, c = Math.cos(a), q = Math.sin(a)
        this.v(x + c * r0 * sx, y + q * r0 * sy, z + h0, c * nr, q * nr, nz, i / seg * r0 * 6.283, h0, col, f)
        this.v(x + c * r1 * sx, y + q * r1 * sy, z + h1, c * nr, q * nr, nz, i / seg * r0 * 6.283, h1, col, f)
      }
      for (let i = 0; i < seg; i++) { const k = s + i * 2; this.t(k, k + 2, k + 3); this.t(k, k + 3, k + 1) }
    }
  }
}

// GLB schreiben; inst = {t:[x,y,z..], r:[Winkel um Hochachse..], s:[Skalierung..]} für GPU-Instancing
// raw = Texturkoordinaten als float lassen; sonst werden uv, feat und dim auf 16 Bit gepackt (Entpacken: FT/DM/TC in shader.js)
export const PK = { uv: 64, dim: 48, off: 200 }
export function glb(m, { doubleSided = false, inst, raw } = {}) {
  if (!m.n || (inst && !inst.s.length)) return null
  const views = [], acc = [], parts = []; let off = 0
  const add = (arr, comp, type, count, extra = {}, stride, target) => {
    const b = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength), v = { buffer: 0, byteOffset: off, byteLength: b.length }
    if (stride) v.byteStride = stride
    if (target) v.target = target
    views.push(v); parts.push([off, b]); off += (b.length + 3) & ~3
    acc.push({ bufferView: views.length - 1, componentType: comp, type, count, ...extra }); return acc.length - 1
  }
  let uv, feat, dim; const c16 = v => v < -32768 ? -32768 : v > 32767 ? 32767 : Math.round(v), u16 = v => v < 0 ? 0 : v > 65535 ? 65535 : Math.round(v)
  if (!raw) {
    uv = new Int16Array(m.n * 2); dim = new Int16Array(m.n * 2); feat = new Uint16Array(m.n * 4)
    for (let i = 0; i < m.n * 2; i++) { uv[i] = c16(m.uv[i] * PK.uv); dim[i] = c16(m.dim[i] * PK.dim) }
    for (let i = 0; i < m.n * 4; i += 4) { feat[i] = u16(m.feat[i]); feat[i + 1] = u16((m.feat[i + 1] + 8) * 1024); feat[i + 2] = u16((m.feat[i + 2] + PK.off) * PK.dim); feat[i + 3] = u16((m.feat[i + 3] + PK.off) * PK.dim) }
  }
  const n = m.n, mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]
  for (let i = 0; i < n * 3; i++) { const v = m.pos[i], k = i % 3; if (v < mn[k]) mn[k] = v; if (v > mx[k]) mx[k] = v }
  const at = {
    POSITION: add(m.pos.subarray(0, n * 3), 5126, 'VEC3', n, { min: mn, max: mx }, 0, 34962),
    NORMAL: add(m.nrm.subarray(0, n * 4), 5120, 'VEC3', n, { normalized: true }, 4, 34962),
    TEXCOORD_0: raw ? add(m.uv.subarray(0, n * 2), 5126, 'VEC2', n, {}, 0, 34962) : add(uv, 5122, 'VEC2', n, {}, 4, 34962),
    COLOR_0: add(m.col.subarray(0, n * 4), 5121, 'VEC4', n, { normalized: true }, 0, 34962),
    ...(raw ? {} : { _FEAT: add(feat, 5123, 'VEC4', n, {}, 8, 34962), _DIM: add(dim, 5122, 'VEC2', n, {}, 4, 34962) }),
  }
  const indices = add(m.idx.subarray(0, m.m), 5125, 'SCALAR', m.m, {}, 0, 34963)
  const node = { mesh: 0 }
  if (inst) {
    const c = inst.s.length, q = new Float32Array(c * 4), s = new Float32Array(c * 3), t = new Float32Array(inst.t)
    const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]
    for (let i = 0; i < c; i++) {
      q[i * 4 + 2] = Math.sin(inst.r[i] / 2); q[i * 4 + 3] = Math.cos(inst.r[i] / 2); s[i * 3] = s[i * 3 + 1] = s[i * 3 + 2] = inst.s[i]
      for (let k = 0; k < 3; k++) { a[k] = Math.min(a[k], t[i * 3 + k]); b[k] = Math.max(b[k], t[i * 3 + k]) }
    }
    node.extensions = { EXT_mesh_gpu_instancing: { attributes: { TRANSLATION: add(t, 5126, 'VEC3', c, { min: a, max: b }), ROTATION: add(q, 5126, 'VEC4', c), SCALE: add(s, 5126, 'VEC3', c) } } }
  }
  const j = {
    asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [node],
    meshes: [{ primitives: [{ attributes: at, indices, material: 0 }] }],
    materials: [{ doubleSided, pbrMetallicRoughness: { metallicFactor: 0, roughnessFactor: 1 } }],
    accessors: acc, bufferViews: views, buffers: [{ byteLength: off }],
  }
  const ex = [...(inst ? ['EXT_mesh_gpu_instancing'] : []), ...(raw ? [] : ['KHR_mesh_quantization'])]; if (ex.length) j.extensionsUsed = j.extensionsRequired = ex
  let js = new TextEncoder().encode(JSON.stringify(j)); const jl = (js.length + 3) & ~3
  const out = new Uint8Array(28 + jl + off), dv = new DataView(out.buffer)
  dv.setUint32(0, 0x46546C67, true); dv.setUint32(4, 2, true); dv.setUint32(8, out.length, true)
  dv.setUint32(12, jl, true); dv.setUint32(16, 0x4E4F534A, true); out.fill(32, 20, 20 + jl); out.set(js, 20)
  dv.setUint32(20 + jl, off, true); dv.setUint32(24 + jl, 0x004E4942, true)
  for (const [o, b] of parts) out.set(b, 28 + jl + o)
  return out
}
