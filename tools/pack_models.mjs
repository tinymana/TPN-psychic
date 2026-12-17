// Shrinks the raw Blender exports for the web: thins the fur a little, then quantizes and compresses.   node tools/pack_models.mjs <work dir>
import { NodeIO } from '@gltf-transform/core'
import { EXTMeshoptCompression, KHRMeshQuantization, KHRMaterialsEmissiveStrength } from '@gltf-transform/extensions'
import { weld, simplifyPrimitive, quantize, reorder, dedup, prune } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer'
import fs from 'node:fs'
const W = process.argv[2] || 'work', A = 'studio/assets/'; await MeshoptEncoder.ready; await MeshoptSimplifier.ready
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization, KHRMaterialsEmissiveStrength]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder })
const KEEP = { curl: [.4, .004], 'body~Emerald': [.34, .003], 'body~Polished_gold': [.5, .002], 'body~Rubber': [.3, .004], 'body~Hibiscus': [.5, .004], BULBS: [.12, .01], STARS: [1, 0] }
async function pack(src, dst, bits) {
  if (!fs.existsSync(src)) return console.log('skipped', src)
  const d = await io.read(src); await d.transform(dedup(), weld())
  for (const n of d.getRoot().listNodes()) { const m = n.getMesh(), k = KEEP[n.getName().split('~')[0]] || KEEP[n.getName().split('~').slice(0, 2).join('~')]; if (m && k) for (const p of m.listPrimitives()) simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ratio: k[0], error: k[1] }) }
  let tri = 0; for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) tri += p.getIndices().getCount() / 3
  await d.transform(prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: bits, quantizeNormal: 10, quantizeTexcoord: 16 }))
  d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
  await io.write(dst, d); console.log(dst, Math.round(tri), 'triangles', (fs.statSync(dst).size / 1e6).toFixed(2), 'MB')
}
await pack(`${W}/linda_raw.glb`, A + 'linda.glb', 14); await pack(`${W}/set_raw.glb`, A + 'set.glb', 16)
