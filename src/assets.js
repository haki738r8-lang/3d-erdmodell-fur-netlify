// Lädt fertige 3D-Modelle (GLB) und stellt sie tausendfach per GPU-Instancing auf.
const cache = new Map(), enc = new TextEncoder(), dec = new TextDecoder()
export function load(name) {
  let p = cache.get(name); if (p) return p
  p = (async () => {
    const r = await fetch(`assets/${name}.glb`); if (!r.ok || !/octet|gltf|binary/.test(r.headers.get('content-type') || 'binary')) return null
    const b = new Uint8Array(await r.arrayBuffer()), v = new DataView(b.buffer); if (v.getUint32(0, true) !== 0x46546C67) return null
    const jl = v.getUint32(12, true); return { j: JSON.parse(dec.decode(b.subarray(20, 20 + jl))), bin: b.subarray(28 + jl, 28 + jl + v.getUint32(20 + jl, true)) }
  })().catch(e => { console.warn('Modell', name, e); cache.delete(name); return null })
  cache.set(name, p); return p
}
const lin = c => c.map(v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 })
// Werkstoffname → [Nachtleuchten, Spiegelung, Blattwerk], ausgewertet im Shader über emissiveFactor
const GLOW = { person: [0, 0, 0], stA: [0, 0, 0], lampF: [1, .6, 0], lampR: [.45, .6, 0], sigR: [.8, .3, 0], sigY: [0, .3, 0], sigG: [0, .3, 0], paint: [0, .35, 0], glass: [0, 1, 0], chrome: [0, .8, 0] }
export function build(a, { inst, paint, skinned, vary } = {}) {
  const j = structuredClone(a.j)
  for (const i of j.images || []) if (i.uri && !/^(https?|data):/.test(i.uri)) i.uri = new URL('assets/' + i.uri, location.href).href
  for (const m of j.materials || []) {
    const g = GLOW[m.name] || (m.alphaMode === 'MASK' ? [0, 0, 1] : [0, 0, 0]); m.emissiveFactor = g; delete m.emissiveTexture; delete m.normalTexture; delete m.occlusionTexture; delete m.extensions
    const p = m.pbrMetallicRoughness ||= {}; delete p.metallicRoughnessTexture; if (m.name === 'paint' && paint) p.baseColorFactor = [...lin(paint), 1]
    if (/^sig[YG]$/.test(m.name)) { const f = p.baseColorFactor || [1, 1, 1, 1]; p.baseColorFactor = [f[0] * .12, f[1] * .12, f[2] * .12, 1] } // es brennt nur Rot
  }
  if (j.extensionsUsed) j.extensionsUsed = j.extensionsUsed.filter(e => /webp|instancing|quantization|texture_transform/.test(e))
  if (j.extensionsRequired) j.extensionsRequired = j.extensionsRequired.filter(e => /webp|quantization|texture_transform/.test(e))
  let extra = null, n0 = a.bin.length + 3 & ~3
  if (inst && !skinned) { // inst: Float32Array [x, y, z, Drehung, Größe] …
    const c = inst.length / 5, t = new Float32Array(c * 3), q = new Float32Array(c * 4), s = new Float32Array(c * 3), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]
    for (let i = 0; i < c; i++) { const o = i * 5; for (let k = 0; k < 3; k++) { const v = t[i * 3 + k] = inst[o + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; s[i * 3 + k] = inst[o + 4] } if (vary) { const w = .88 + ((inst[o + 3] * 977) % 1) * .26; s[i * 3] *= w; s[i * 3 + 1] *= 1.76 + .26 - w } q[i * 4 + 2] = Math.sin(inst[o + 3] / 2); q[i * 4 + 3] = Math.cos(inst[o + 3] / 2) }
    extra = new Uint8Array(c * 40); extra.set(new Uint8Array(t.buffer), 0); extra.set(new Uint8Array(q.buffer), c * 12); extra.set(new Uint8Array(s.buffer), c * 28)
    const bv = j.bufferViews.length, ac = j.accessors.length
    j.bufferViews.push({ buffer: 0, byteOffset: n0, byteLength: c * 12 }, { buffer: 0, byteOffset: n0 + c * 12, byteLength: c * 16 }, { buffer: 0, byteOffset: n0 + c * 28, byteLength: c * 12 })
    j.accessors.push({ bufferView: bv, componentType: 5126, type: 'VEC3', count: c, min: lo, max: hi }, { bufferView: bv + 1, componentType: 5126, type: 'VEC4', count: c }, { bufferView: bv + 2, componentType: 5126, type: 'VEC3', count: c })
    for (const n of j.nodes) if (n.mesh != null) n.extensions = { EXT_mesh_gpu_instancing: { attributes: { TRANSLATION: ac, ROTATION: ac + 1, SCALE: ac + 2 } } }
    j.extensionsUsed = [...new Set([...(j.extensionsUsed || []), 'EXT_mesh_gpu_instancing'])]; j.extensionsRequired = [...new Set([...(j.extensionsRequired || []), 'EXT_mesh_gpu_instancing'])]
  }
  const bl = n0 + (extra?.length || 0); j.buffers = [{ byteLength: bl }]
  const js = enc.encode(JSON.stringify(j)), jl = js.length + 3 & ~3, out = new Uint8Array(28 + jl + bl), d = new DataView(out.buffer)
  d.setUint32(0, 0x46546C67, true); d.setUint32(4, 2, true); d.setUint32(8, out.length, true); d.setUint32(12, jl, true); d.setUint32(16, 0x4E4F534A, true); out.fill(32, 20, 20 + jl); out.set(js, 20)
  d.setUint32(20 + jl, bl, true); d.setUint32(24 + jl, 0x004E4942, true); out.set(a.bin, 28 + jl); if (extra) out.set(extra, 28 + jl + n0)
  return out
}
export const PAINT = [[214, 216, 218], [24, 25, 28], [96, 101, 106], [150, 154, 158], [34, 62, 104], [132, 26, 28], [52, 64, 56], [186, 172, 146]]

// ---------- Aufstellen mit Detailstufen rund um die Kamera ----------
// Stufen: [Dateiendung, ab Meter, bis Meter]
export function levels(name, q) {
  const k = { low: .5, mid: 1, high: 1.6 }[q], base = name.split('#')[0]
  if (base === 'vegHedge') return [['', 0, 150 * k]]
  if (base === 'vegFlowers') return [['', 0, 90 * k]]
  if (base === 'vegShrub') return [['_near', 0, 22 * k], ['_mid', 22 * k, 160 * k]]
  if (base.startsWith('veg')) return [['_near', 0, 34 * k], ['_mid', 34 * k, 190 * k], ['_far', 190 * k, 0]]
  if (base === 'mvBike') return [['_near', 0, 20 * k], ['_far', 20 * k, 90 * k]]
  if (base.startsWith('mv')) return [['_near', 0, 26 * k], ['_far', 26 * k, 300 * k]]
  if (/Lamp|Traffic/.test(base)) return [['', 0, 45 * k], ['_far', 45 * k, 380 * k]]
  if (/Tower|ClimbNet|Goal|BusStop/.test(base)) return [['', 0, 60 * k], ['_far', 60 * k, 300 * k]]
  if (/Fence|Wall/.test(base)) return [['', 0, 60 * k], ['_far', 60 * k, 180 * k]]
  return [['', 0, 32 * k], ['_far', 32 * k, 140 * k]]
}
export class Props {
  constructor({ model, prims, frame, shaderFor, C }) { Object.assign(this, { model, prims, frame, shaderFor, C }); this.sets = new Map(); this.busy = 0 }
  file(name, ext, winter) { const b = name.split('#')[0]; return b + (winter && /^veg[ABCD]$/.test(b) ? 'w' : '') + ext }
  clear(k) { for (const [id, s] of this.sets) if (!k || id.startsWith(k + '|')) { s.dead = true; if (s.m) this.prims.remove(s.m); this.sets.delete(id) } }
  update(tiles, cam, alt, q, winter) { // cam(tile) → Kameraposition im Kachelrahmen
    const jobs = []
    for (const [key, t] of tiles) {
      if (!t.put) continue; const c = cam(t), out = Math.max(0, Math.abs(c[0]) - 1300, Math.abs(c[1]) - 1300)
      for (const name in t.put) for (const [ext, from, to] of levels(name, q)) {
        const id = `${key}|${name}|${ext}`, s = this.sets.get(id), R = to * 1.3 + 4, on = !to || (out < R && c[2] - (t.put[name][2] || 0) < R + 30)
        if (!on) { if (s) { s.dead = true; if (s.m) this.prims.remove(s.m); this.sets.delete(id) } continue }
        if (s && (s.load || !to || Math.hypot(c[0] - s.c[0], c[1] - s.c[1], c[2] - s.c[2]) < to * .24 + 3)) continue
        jobs.push([/^veg[ABCDPT]/.test(name) && ext !== '_near' ? 0 : to, id, t, name, ext, from, to, R, c, s])
      }
    }
    jobs.sort((a, b) => a[0] - b[0]); for (const j of jobs) { if (this.busy >= 10) break; this.make(j, winter) }
  }
  async make([, id, t, name, ext, from, to, R, c, s], winter) {
    s ||= { m: null }; s.load = true; s.c = c; this.sets.set(id, s); this.busy++
    try {
      const a = winter && name === 'vegFlowers' ? null : await load(this.file(name, ext, winter)); let d = t.put[name]
      if (to) { const o = []; for (let i = 0; i < d.length; i += 5) if (Math.hypot(d[i] - c[0], d[i + 1] - c[1], d[i + 2] - c[2]) < R) o.push(d[i], d[i + 1], d[i + 2], d[i + 3], d[i + 4]); d = Float32Array.from(o) }
      let m = null
      if (a && d.length) { const p = name.split('#')[1]; m = await this.model(build(a, { inst: d, vary: /^veg[ABCDPT]$/.test(name), paint: PAINT[+p || 0] }), this.frame(t.lon, t.lat, 0), { customShader: this.shaderFor(from, to, name.startsWith('veg') ? 1 : 0), shadows: ext === '_far' ? this.C.ShadowMode.DISABLED : this.C.ShadowMode.ENABLED }) }
      if (s.dead) { m?.destroy(); return } const old = s.m; s.m = m
      if (m) { this.prims.add(m); await new Promise(r => { if (m.ready) return r(); m.readyEvent.addEventListener(r); setTimeout(r, 4000) }) } if (old) this.prims.remove(old)
    } catch (e) { console.warn('Ausstattung', id, e) } finally { s.load = false; this.busy-- }
  }
}
