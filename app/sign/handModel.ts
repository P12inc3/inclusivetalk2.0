/**
 * Kinematic hand model — the source of every hand pose.
 *
 * The visible avatar's finger bones copy the orientation of each segment of
 * this model. Poses are plain joint angles (degrees) clamped to anatomical
 * limits, so a finger can never bend backwards or twist.
 *
 * Hand-local frame (right hand): wrist at the origin, fingers along +Y,
 * palm facing +Z, thumb on the +X side. Dimensions are calibrated to the
 * loaded avatar (see `setHandDims`) so thumb contacts land exactly.
 */
import * as THREE from 'three'

export const FINGERS = ['index', 'middle', 'ring', 'pinky'] as const
export type FingerName = (typeof FINGERS)[number]

export interface FingerPose { mcp: number; pip: number; dip: number; spread: number }
export interface ThumbPose { spread: number; palmar: number; twist: number; mcp: number; ip: number }
export interface HandPose {
  index: FingerPose
  middle: FingerPose
  ring: FingerPose
  pinky: FingerPose
  thumb: ThumbPose
}

// ── Dimensions (metres) ───────────────────────────────────────────────────────
export interface FingerDims { base: [number, number, number]; len: [number, number, number]; r: number; side: 1 | -1 }
export interface HandDims {
  fingers: Record<FingerName, FingerDims>
  thumb: { base: [number, number, number]; len: [number, number, number]; r: number }
}

const DEFAULT_DIMS: HandDims = {
  fingers: {
    index:  { base: [ 0.0300, 0.090, 0], len: [0.043, 0.025, 0.019], r: 0.0099, side:  1 },
    middle: { base: [ 0.0102, 0.093, 0], len: [0.047, 0.029, 0.020], r: 0.0103, side:  1 },
    ring:   { base: [-0.0095, 0.090, 0], len: [0.044, 0.027, 0.019], r: 0.0096, side: -1 },
    pinky:  { base: [-0.0280, 0.083, 0], len: [0.034, 0.020, 0.017], r: 0.0086, side: -1 },
  },
  thumb: { base: [0.032, 0.020, 0.007], len: [0.040, 0.031, 0.025], r: 0.0112 },
}

let dims: HandDims = DEFAULT_DIMS
let version = 0

/** Calibrate the model to the avatar's real finger lengths. */
export function setHandDims(d: HandDims) {
  dims = d
  version++
  solverRig = null
}
export function getHandDims(): HandDims { return dims }
/** Changes whenever the dimensions change, so cached solved poses are recomputed. */
export function handDimsVersion(): number { return version }

// ── Anatomical limits (degrees) ───────────────────────────────────────────────
const FINGER_LIMITS = { mcp: [-15, 95], pip: [0, 110], dip: [-5, 85], spread: [-20, 25] } as const
export const THUMB_LIMITS: Record<keyof ThumbPose, readonly [number, number]> = {
  spread: [-25, 85], palmar: [-15, 85], twist: [-115, 0], mcp: [-10, 75], ip: [-15, 85],
}
const clamp = (v: number, [lo, hi]: readonly [number, number]) => Math.min(hi, Math.max(lo, v))
const rad = THREE.MathUtils.degToRad

// ── Rig ───────────────────────────────────────────────────────────────────────
export interface FingerRig { mcp: THREE.Group; pip: THREE.Group; dip: THREE.Group }
export interface HandRig {
  root: THREE.Group
  fingers: Record<FingerName, FingerRig>
  thumb: { cmc: THREE.Group; mcp: THREE.Group; ip: THREE.Group; contact: THREE.Object3D }
  version: number
}

function joint(parent: THREE.Object3D, y: number) {
  const g = new THREE.Group()
  g.position.y = y
  parent.add(g)
  return g
}

/** Build an invisible hand rig with the current dimensions. */
export function buildHand(): HandRig {
  const root = new THREE.Group()
  const fingers = {} as Record<FingerName, FingerRig>
  for (const name of FINGERS) {
    const d = dims.fingers[name]
    const mcp = new THREE.Group()
    mcp.position.set(...d.base)
    root.add(mcp)
    const pip = joint(mcp, d.len[0])
    const dip = joint(pip, d.len[1])
    fingers[name] = { mcp, pip, dip }
  }
  const t = dims.thumb
  const cmc = new THREE.Group()
  cmc.position.set(...t.base)
  root.add(cmc)
  const tMcp = joint(cmc, t.len[0])
  const tIp = joint(tMcp, t.len[1])
  const contact = new THREE.Object3D()
  contact.position.set(0, t.len[2] * 0.78, t.r * 0.5) // thumb pad
  tIp.add(contact)
  return { root, fingers, thumb: { cmc, mcp: tMcp, ip: tIp, contact }, version }
}

const tmpQ = new THREE.Quaternion()
const AX = new THREE.Vector3(1, 0, 0)
const AY = new THREE.Vector3(0, 1, 0)
const AZ = new THREE.Vector3(0, 0, 1)

export function applyThumb(rig: HandRig, t: ThumbPose) {
  const q = rig.thumb.cmc.quaternion
  q.setFromAxisAngle(AZ, -rad(clamp(t.spread, THUMB_LIMITS.spread)))
  q.multiply(tmpQ.setFromAxisAngle(AX, rad(clamp(t.palmar, THUMB_LIMITS.palmar))))
  q.multiply(tmpQ.setFromAxisAngle(AY, rad(clamp(t.twist, THUMB_LIMITS.twist))))
  rig.thumb.mcp.rotation.set(rad(clamp(t.mcp, THUMB_LIMITS.mcp)), 0, 0)
  rig.thumb.ip.rotation.set(rad(clamp(t.ip, THUMB_LIMITS.ip)), 0, 0)
}

export function applyFinger(rig: HandRig, name: FingerName, f: FingerPose) {
  const r = rig.fingers[name]
  const side = dims.fingers[name].side
  // Spread first (in the palm plane), then flexion toward the palm.
  r.mcp.rotation.set(rad(clamp(f.mcp, FINGER_LIMITS.mcp)), 0, -side * rad(clamp(f.spread, FINGER_LIMITS.spread)), 'ZXY')
  r.pip.rotation.set(rad(clamp(f.pip, FINGER_LIMITS.pip)), 0, 0)
  r.dip.rotation.set(rad(clamp(f.dip, FINGER_LIMITS.dip)), 0, 0)
}

export function applyHandPose(rig: HandRig, p: HandPose) {
  for (const n of FINGERS) applyFinger(rig, n, p[n])
  applyThumb(rig, p.thumb)
}

export function lerpHandPose(a: HandPose, b: HandPose, t: number): HandPose {
  if (a === b) return a
  const lf = (x: FingerPose, y: FingerPose): FingerPose => ({
    mcp: x.mcp + (y.mcp - x.mcp) * t, pip: x.pip + (y.pip - x.pip) * t,
    dip: x.dip + (y.dip - x.dip) * t, spread: x.spread + (y.spread - x.spread) * t,
  })
  const th = a.thumb, tb = b.thumb
  return {
    index: lf(a.index, b.index), middle: lf(a.middle, b.middle), ring: lf(a.ring, b.ring), pinky: lf(a.pinky, b.pinky),
    thumb: {
      spread: th.spread + (tb.spread - th.spread) * t, palmar: th.palmar + (tb.palmar - th.palmar) * t,
      twist: th.twist + (tb.twist - th.twist) * t, mcp: th.mcp + (tb.mcp - th.mcp) * t, ip: th.ip + (tb.ip - th.ip) * t,
    },
  }
}

// ── Thumb contact solver ──────────────────────────────────────────────────────
export type ContactSide = 'pad' | 'back' | 'tip'
export interface ThumbTouch {
  /** Finger the thumb pad touches. */
  touch: FingerName
  /** 0 = proximal, 1 = middle, 2 = distal phalanx. */
  seg: 0 | 1 | 2
  /** Position along the phalanx, 0..1. */
  at: number
  side: ContactSide
  /** Preferred thumb pose: the solver stays close to it (avoids odd solutions). */
  hint: ThumbPose
  /** Shift of the target in hand space (metres) — leaves a gap, e.g. for С / C. */
  offset?: [number, number, number]
}

let solverRig: HandRig | null = null
const target = new THREE.Vector3()
const probe = new THREE.Vector3()

function contactTarget(rig: HandRig, t: ThumbTouch, out: THREE.Vector3) {
  const f = rig.fingers[t.touch]
  const seg = [f.mcp, f.pip, f.dip][t.seg]
  const d = dims.fingers[t.touch]
  const len = d.len[t.seg]
  const gap = d.r + dims.thumb.r * 0.85
  if (t.side === 'tip') out.set(0, len + dims.thumb.r * 0.55, d.r * 0.35)
  else out.set(0, len * t.at, t.side === 'pad' ? gap : -gap)
  seg.updateWorldMatrix(true, false)
  seg.localToWorld(out)
  if (t.offset) out.add(new THREE.Vector3(...t.offset))
  return out
}

/**
 * Find thumb angles that put the thumb pad exactly on the requested spot of a
 * finger (rings like О/Е/F, a thumb holding folded fingers, …). Numeric search
 * over the 5 thumb joints, always inside the anatomical limits.
 */
export function solveThumb(fingers: Omit<HandPose, 'thumb'>, touch: ThumbTouch): ThumbPose {
  solverRig ??= buildHand()
  const rig = solverRig
  for (const n of FINGERS) applyFinger(rig, n, fingers[n])
  rig.root.updateMatrixWorld(true)
  contactTarget(rig, touch, target)

  const keys = ['spread', 'palmar', 'twist', 'mcp', 'ip'] as const
  const p: ThumbPose = { ...touch.hint }
  const cost = (q: ThumbPose) => {
    applyThumb(rig, q)
    rig.thumb.cmc.updateMatrixWorld(true)
    rig.thumb.contact.getWorldPosition(probe)
    let reg = 0
    for (const k of keys) {
      const span = THUMB_LIMITS[k][1] - THUMB_LIMITS[k][0]
      reg += ((q[k] - touch.hint[k]) / span) ** 2
    }
    return probe.distanceToSquared(target) + 4e-7 * reg
  }
  let best = cost(p)
  for (let step = 12; step > 0.05; ) {
    let improved = false
    for (const k of keys) {
      for (const dir of [1, -1]) {
        const v = clamp(p[k] + dir * step, THUMB_LIMITS[k])
        if (v === p[k]) continue
        const q = { ...p, [k]: v }
        const c = cost(q)
        if (c < best) { best = c; Object.assign(p, q); improved = true }
      }
    }
    if (!improved) step /= 2
  }
  return p
}
