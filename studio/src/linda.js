// Miss Linda: joints, eyelids, earrings that swing, and arms that reach for real places.
import * as THREE from 'three'
import { loader, cloth, V } from './stage.js'
const Q = () => new THREE.Quaternion(), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const CLOTH = { /* grain matched to the Cycles render */ Cocoa_fleece: { scale: 120, bump: .8, mottle: .40, fuzz: .04 }, Kingston_silk: { scale: 130, bump: .55, mottle: .30, fuzz: .05 }, Lagoon: { scale: 130, bump: .55, mottle: .26, fuzz: .05 }, Berry_velvet: { scale: 130, bump: .5, mottle: .26, fuzz: .07 }, Hibiscus: { scale: 130, bump: .5, mottle: .22, fuzz: .07 }, Ebony_curls: { scale: 110, bump: .9, mottle: .5, fuzz: .16 }, Tongue: { scale: 120, bump: .5, mottle: .3, fuzz: .05 } }
const RX = .21, RY = .22, RZ = .175
export async function loadLinda(base) {
  const g = await loader().loadAsync(base + 'assets/linda.glb'), J = {}, root = g.scene; root.traverse(o => { const m = /^J_(\w+)$/.exec(o.name.trim()); if (m) J[m[1]] = o })
  root.traverse(o => { if (!o.isMesh) return; const nm = o.name.includes('~') ? o.name : o.parent.name, [kind, mat] = nm.split('~'), src = o.material, m = new THREE.MeshStandardMaterial({ color: src.color, roughness: src.roughness ?? .7, metalness: src.metalness ?? 0, side: kind === 'nap' || mat === 'Inside' || mat === 'Marquee' ? 2 : 0 })
    if (mat === 'Catchlight') { o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.6, 1.6) }); return }
    if (mat === 'Porcelain') m.roughness = .34; if (mat === 'Inside') { m.color.setRGB(.035, .006, .014); m.roughness = 1; m.envMapIntensity = .15 } if (mat === 'Pupil') { m.roughness = .14; m.metalness = 0 } if (mat === 'Marquee' || mat === 'Polished_gold' || mat === 'Emerald') { m.emissive.copy(src.emissive); m.emissiveIntensity = (src.emissiveIntensity || 1) * (mat === 'Marquee' ? .6 : 1) }
    if (CLOTH[mat]) { m.roughness = 1; m.envMapIntensity = .45; cloth(m, o, CLOTH[mat]) } o.material = m; o.castShadow = kind !== 'nap'; o.receiveShadow = true; o.frustumCulled = false })
  root.updateMatrixWorld(true)
  const pos = o => o.getWorldPosition(V()), keep = n => ({ o: J[n], p: J[n].position.clone(), q: J[n].quaternion.clone() }), B = keep('Body'), H = keep('Head'), Jw = keep('Jaw'), arm = {}, S = {}, sp0 = pos(J.Body)
  for (const s of ['L', 'R']) { S[s] = { lid: keep('Lid_' + s), pup: keep('Pupil_' + s), ball: keep('Ball_' + s), brow: keep('Brow_' + s), ear: keep('Ear_' + s) }; const A = J['Shoulder_' + s], E = J['Elbow_' + s], W = J['Wrist_' + s]; arm[s] = { S: A, E, W, s0: pos(A), e0: pos(E), w0: pos(W), l1: pos(A).distanceTo(pos(E)), l2: pos(E).distanceTo(pos(W)) } }
  const bq = Q(), T = V(), Sh = V(), d = V(), n = V(), E0 = V(), u = V(), v = V(), q1 = Q(), q2 = Q(), q3 = Q(), t1 = Q(), eu = new THREE.Euler(), N = V(0, 0, 1), pc = V(0, 0, RZ), rot = (k, x, y, z) => k.o.quaternion.copy(k.q).multiply(t1.setFromEuler(eu.set(x, y, z, 'YXZ')))
  function reach(s, h) { // hands stay on the table while the body leans; with weight they go to a real point
    const a = arm[s], sg = s === 'L' ? -1 : 1, w = h.w || 0; T.copy(a.w0); if (h.t) T.lerp(h.t, w); Sh.copy(a.s0).sub(sp0).applyQuaternion(bq).add(sp0); Sh.y += J.Body.position.y - B.p.y
    d.subVectors(T, Sh); let L = d.length(); const mx = (a.l1 + a.l2) * .985; if (L > mx) { T.copy(Sh).addScaledVector(d, mx / L); L = mx } d.normalize(); const c = clamp((a.l1 * a.l1 + L * L - a.l2 * a.l2) / (2 * a.l1 * L), -1, 1), sn = Math.sqrt(1 - c * c)
    n.subVectors(a.e0, a.s0).applyQuaternion(bq); n.x += sg * (h.out || 0) * w; n.addScaledVector(d, -n.dot(d)).normalize(); E0.copy(Sh).addScaledVector(d, a.l1 * c).addScaledVector(n, a.l1 * sn)
    q1.setFromUnitVectors(u.subVectors(a.e0, a.s0).normalize(), v.subVectors(E0, Sh).normalize()); q2.setFromUnitVectors(u.subVectors(a.w0, a.e0).normalize(), v.subVectors(T, E0).normalize()); q3.identity(); if (h.q) q3.slerp(h.q, w)
    a.S.quaternion.copy(t1.copy(bq).invert().multiply(q1)); a.E.quaternion.copy(t1.copy(q1).invert().multiply(q2)); a.W.quaternion.copy(t1.copy(q2).invert().multiply(q3)) }
  function pose(p, t = 0) {
    bq.setFromEuler(eu.set(p.lean, p.twist, p.sway, 'YXZ')); B.o.quaternion.copy(bq); B.o.position.copy(B.p); B.o.position.y += p.breathe || 0
    rot(H, p.nod, p.yaw, p.roll); H.o.position.copy(H.p); H.o.position.y += p.bob || 0; H.o.position.z += p.crane || 0; rot(Jw, .63 * p.jaw, 0, 0); Jw.o.position.copy(Jw.p); Jw.o.position.z += .135 * p.jaw        // the same travel as the Talk control in Blender
    const vv = p.vel || [0, 0]
    for (const s of ['L', 'R']) { const k = S[s], gx = clamp(p.gx, -1, 1) * .108, gy = clamp(p.gy, -1, 1) * .105, dz = RZ * Math.sqrt(Math.max(.1, 1 - (gx / RX) ** 2 - (gy / RY) ** 2)), sg = s === 'L' ? 1 : -1; u.set(gx / RX ** 2, gy / RY ** 2, dz / RZ ** 2).normalize(); q1.setFromUnitVectors(N, u); k.pup.o.quaternion.copy(k.pup.q).multiply(q1); v.copy(pc).applyQuaternion(q1); u.set(gx, gy, dz).sub(v).applyQuaternion(k.pup.q); k.pup.o.position.copy(k.pup.p).add(u)
      const bk = clamp(Math.max(p.lid, 0) * 1.0 + (1 - clamp(p.lid)) * (p.squint * .30 - p.wide * .40 + (s === 'L' ? p.lidL || 0 : p.lidR || 0)), -.42, 1), shrink = 1 - .5 * Math.max(0, (bk - .73) / .27); rot(k.lid, 1.89 * bk, 0, 0); k.ball.o.scale.setScalar(shrink); k.pup.o.visible = bk < .8     // and the same blink
      const bw = s === 'L' ? p.browL : p.browR; k.brow.o.position.copy(k.brow.p); k.brow.o.position.y += bw * .055 - Math.max(0, bk) * .03; k.brow.o.position.z += Math.max(0, bw) * .012; rot(k.brow, 0, 0, sg * p.tilt * .34); rot(k.ear, clamp(vv[1] * .10, -.5, .5) - p.nod, 0, clamp(vv[0] * .16, -.6, .6) - p.roll) }
    root.updateMatrixWorld(true); for (const s of ['L', 'R']) reach(s, p.hands[s]) ; root.updateMatrixWorld(true) }
  return { root, J, arm, pose }
}
