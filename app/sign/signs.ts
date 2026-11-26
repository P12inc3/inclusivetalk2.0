/**
 * Word signs from the lexicon (HamNoSys descriptions imported from Mimora,
 * see scripts/import-mimora-signs.py) turned into avatar motion.
 */
import * as THREE from 'three'
import lexicon from './lexicon.json'
import type { HandPose } from './handModel'
import { applyHandPose, buildHand, lerpHandPose } from './handModel'
import { type BodyPose, type FaceState, type HandState, type Orient, NEUTRAL_FACE, orientQuat } from './pose'
import {
  type ShapeSpec, f, EXT, FIST, HOOK, ROUND, CUP, BEAK, BENT, CLAW, spread, T_SIDE, T_OUT, T_OPEN, T_ALONG, T_TUCK, T_ACROSS,
  hold, ring, cGap, shape, resolveShape,
} from './shapes'
import type { SignLang } from './alphabets'
import type { Body } from './skinnedAvatar'

interface Cfg { hs?: string; mods?: string[]; ext?: string; palm?: string }
interface Move { k: string; d?: string; arc?: string }
export interface SignSpec {
  desc: string
  sym?: boolean; alt?: boolean
  dom: Cfg; nd?: Cfg; to?: Cfg
  loc: string; touch?: boolean
  moves?: Move[]; size?: 's' | 'l'; rep?: 1 | 2
  nm?: string[]
}
interface Lexicon {
  status: string
  signs: Record<SignLang, Record<string, SignSpec>>
  words: Record<'ru' | 'kk' | 'en', Record<string, string>>
}
export const LEXICON = lexicon as unknown as Lexicon

export function getSign(lang: SignLang, code: string): SignSpec | undefined {
  return LEXICON.signs[lang][code] ?? LEXICON.signs.rsl[code]
}

// ── Handshapes ────────────────────────────────────────────────────────────────
const FINGER_MOD: Record<string, 'index' | 'middle' | 'ring' | 'pinky'> = {
  indexfinger: 'index', middlefinger: 'middle', ringfinger: 'ring', pinky: 'pinky',
}
const shapeCache = new Map<string, ShapeSpec>()

export function cfgShape(cfg: Cfg): ShapeSpec {
  const key = `${cfg.hs}|${(cfg.mods ?? []).join(',')}`
  const hit = shapeCache.get(key)
  if (hit) return hit
  const mods = new Set(cfg.mods ?? [])
  const thumbOut = mods.has('thumboutmod'), thumbAcross = mods.has('thumbacrossmod'), thumbOpen = mods.has('thumbopenmod')
  const bend = mods.has('fingerbendmod'), hook = mods.has('fingerhookmod')
  const selected = [...mods].map(m => FINGER_MOD[m]).filter(Boolean)
  const sel = (p: typeof EXT) => (hook ? HOOK : bend ? BENT : p)
  let s: ShapeSpec
  switch (cfg.hs) {
    case 'fist': {
      // A fist with selected fingers extended (e.g. fist + pinky + thumb out = Y).
      const ext = (n: string) => (selected.includes(n as never) && !mods.has('between') ? EXT : FIST)
      s = shape(ext('index'), ext('middle'), ext('ring'), spread(ext('pinky'), 6), thumbOut ? T_OUT : thumbAcross ? T_ACROSS : T_SIDE)
      break
    }
    case 'flathand': {
      const base = bend && !selected.length ? BENT : EXT
      const fp = (n: 'index' | 'middle' | 'ring' | 'pinky') => (selected.includes(n) && bend ? f(60, 30, 15) : base)
      s = shape(fp('index'), fp('middle'), fp('ring'), fp('pinky'), thumbOut ? T_OPEN : thumbOpen ? T_OUT : thumbAcross ? T_TUCK : T_ALONG)
      break
    }
    case 'finger2':
      s = shape(sel(EXT), FIST, FIST, FIST, thumbOut ? T_OUT : hold('middle'))
      break
    case 'finger23':
      s = shape(sel(EXT), sel(EXT), FIST, FIST, thumbOut ? T_OUT : hold('ring'))
      break
    case 'finger23spread':
      s = shape(spread(sel(EXT), 10), spread(sel(EXT), 10), mods.has('ringfinger') ? spread(EXT, 8) : FIST, FIST, thumbOut ? T_OUT : hold(mods.has('ringfinger') ? 'pinky' : 'ring'))
      break
    case 'finger2345': {
      const p = bend ? CLAW : EXT
      s = shape(spread(p, 10), spread(p, 3), spread(p, 5), spread(p, 12), thumbAcross ? T_TUCK : T_OPEN)
      break
    }
    case 'pinch12':
      s = shape(f(48, 62, 38), FIST, FIST, FIST, ring('index'))
      break
    case 'pinch12open': {
      // F-hand; "thumb fingertip <finger>" = thumb meets that finger instead (Russian 6, 7 …)
      const target = mods.has('thumb') && selected.length ? selected[0] : 'index'
      const fp = (n: 'index' | 'middle' | 'ring' | 'pinky') => (n === target ? ROUND : spread(EXT, n === 'pinky' ? 10 : 5))
      s = shape(fp('index'), fp('middle'), fp('ring'), fp('pinky'), ring(target))
      break
    }
    case 'pinchall':
      s = shape(BEAK, BEAK, BEAK, BEAK, ring('middle'))
      break
    case 'ceeall':
      s = shape(CUP, CUP, CUP, CUP, cGap('middle'))
      break
    case 'cee12':
      s = shape(CUP, FIST, FIST, FIST, cGap('index'))
      break
    default:
      s = shape(EXT, EXT, EXT, EXT, T_ALONG)
  }
  shapeCache.set(key, s)
  return s
}

// ── Directions ────────────────────────────────────────────────────────────────
/** HamNoSys direction letters → avatar space. Signer's left = +X. */
export function dirVec(code: string | undefined, mirror = false): THREE.Vector3 {
  const v = new THREE.Vector3()
  for (const c of code ?? '') {
    if (c === 'u') v.y += 1
    else if (c === 'd') v.y -= 1
    else if (c === 'o') v.z += 1
    else if (c === 'i') v.z -= 1
    else if (c === 'l') v.x += mirror ? -1 : 1
    else if (c === 'r') v.x -= mirror ? -1 : 1
  }
  return v.lengthSq() ? v.normalize() : v
}

const FORWARD = new THREE.Vector3(0, 0, 1)
const UP = new THREE.Vector3(0, 1, 0)

/**
 * HamNoSys palm orientation is relative to the extended-finger direction: it
 * reads literally for fingers pointing forward ("o"); for other directions the
 * hand is first turned from forward to that direction. So fingers up + palm
 * "down" means the palm faces away from the signer (toward the viewer).
 */
function cfgOrient(cfg: Cfg, mirror = false): Orient {
  const fingers = dirVec(cfg.ext ?? 'u', mirror)
  const turn = new THREE.Quaternion()
  if (fingers.dot(FORWARD) < -0.999) turn.setFromAxisAngle(UP, Math.PI)
  else turn.setFromUnitVectors(FORWARD, fingers)
  const palm = (cfg.palm ? dirVec(cfg.palm, mirror) : new THREE.Vector3(0, -1, 0)).applyQuaternion(turn)
  // Fingers pointing straight forward read better tilted slightly upward.
  if (Math.abs(fingers.y) < 0.2) fingers.y += 0.25
  return { fingers: fingers.toArray() as Orient['fingers'], palm: palm.toArray() as Orient['palm'] }
}

// ── Placement ─────────────────────────────────────────────────────────────────
const placeRig = buildHand()
const HEAD_LOCS = new Set(['headtop', 'forehead', 'eyes', 'nose', 'cheek', 'ear', 'lips', 'chin'])
const ND_LOCS = new Set(['palm', 'handback', 'fingertip', 'indexfinger', 'between', 'thumbball', 'wristback', 'elbow', 'elbowinside', 'Upperarm'])

/** Points of the hand (relative to its centre) that can make contact. `tips` = fingertips only. */
function contactOffsets(hand: HandPose, quat: THREE.Quaternion, centerDist: number, tips = false): THREE.Vector3[] {
  placeRig.root.quaternion.copy(quat)
  placeRig.root.position.set(0, 0, 0)
  applyHandPose(placeRig, hand)
  placeRig.root.updateMatrixWorld(true)
  const c = new THREE.Vector3(0, centerDist, 0).applyQuaternion(quat)
  const pts: THREE.Vector3[] = tips ? [] : [new THREE.Vector3(0, centerDist * 0.6, 0.016).applyQuaternion(quat)] // palm
  for (const fr of Object.values(placeRig.fingers)) {
    pts.push(fr.dip.localToWorld(new THREE.Vector3(0, 0.02, 0)))
    if (!tips) pts.push(fr.pip.localToWorld(new THREE.Vector3(0, 0, 0)))
  }
  if (tips) pts.push(placeRig.thumb.ip.localToWorld(new THREE.Vector3(0, 0.02, 0)))
  return pts.map(p => p.sub(c))
}

/** Hand centre so that the hand's nearest point sits `gap` in front of `point` along `normal`. */
function placeAt(point: THREE.Vector3, normal: THREE.Vector3, gap: number, hand: HandPose, quat: THREE.Quaternion, body: Body, tips = false) {
  const offs = contactOffsets(hand, quat, body.handCenter, tips)
  let best = offs[0]
  for (const o of offs) if (o.dot(normal) < best.dot(normal)) best = o
  // Fingertip contact: that fingertip goes to the point. Otherwise the hand centre stays
  // level with the point and only backs off along the approach direction.
  if (tips) return point.clone().addScaledVector(normal, gap).sub(best)
  return point.clone().addScaledVector(normal, gap - best.dot(normal))
}

// ── Motion ────────────────────────────────────────────────────────────────────
const ease = (u: number) => (u < 0.5 ? 2 * u * u : 1 - (-2 * u + 2) ** 2 / 2)

interface Track { offset: THREE.Vector3; rot: THREE.Quaternion; shapeT: number; wiggle: number }

const OSCILLATIONS = new Set(['swing', 'nod', 'pulse', 'twist', 'wavy', 'fingerplay'])

/** Smooth 0→1→0 envelope: oscillations fade in and out instead of starting/stopping abruptly. */
function envelope(u: number) {
  const k = Math.min(1, u / 0.18, (1 - u) / 0.18)
  return k <= 0 ? 0 : ease(k)
}

/**
 * Motion of one hand at progress u ∈ [0, 1].
 * - Path movements (move / arc / circle) follow `m`; a repeated sign goes
 *   there, comes back smoothly and goes again — never rewinding oscillations.
 * - Oscillations (wave, nod, twist, finger play) run continuously over the
 *   whole sign inside a fade-in/fade-out envelope; repeating adds cycles.
 * `phase` (radians) shifts oscillations for alternating two-handed signs.
 */
function moveTrack(spec: SignSpec, u: number, phase: number, out: Track, handQuat: THREE.Quaternion) {
  out.offset.set(0, 0, 0)
  out.rot.identity()
  out.wiggle = 0
  out.shapeT = ease(Math.min(1, u * 1.4))
  const moves = spec.moves ?? []
  const size = spec.size === 's' ? 0.07 : spec.size === 'l' ? 0.2 : 0.12
  const rep = spec.rep ?? 0

  // Path progress: forward (0.4) · back (0.2) · forward (0.4) for a repeat; there-and-back for "reverse".
  let m = u
  if (rep === 1) m = u < 0.4 ? u / 0.4 : u < 0.6 ? 1 - (u - 0.4) / 0.2 : (u - 0.6) / 0.4
  else if (rep === 2) m = u < 0.5 ? u / 0.5 : 1 - (u - 0.5) / 0.5

  const paths = moves.filter(mv => !OSCILLATIONS.has(mv.k))
  const n = Math.max(1, paths.length)
  paths.forEach((mv, i) => {
    const e = ease(THREE.MathUtils.clamp(m * n - i, 0, 1))
    switch (mv.k) {
      case 'move':
        out.offset.addScaledVector(dirVec(mv.d), size * e)
        if (mv.arc) out.offset.addScaledVector(dirVec(mv.arc), size * 0.35 * Math.sin(Math.PI * e))
        break
      case 'arc':
        out.offset.addScaledVector(dirVec(mv.d), size * 0.4 * Math.sin(Math.PI * e))
        break
      case 'circle': {
        const axis = dirVec(mv.d || 'o')
        const a = new THREE.Vector3(1, 0, 0)
        if (Math.abs(axis.x) > 0.9) a.set(0, 1, 0)
        const b1 = a.addScaledVector(axis, -a.dot(axis)).normalize()
        const b2 = new THREE.Vector3().crossVectors(axis, b1)
        const ang = 2 * Math.PI * e
        const r = size * 0.4
        out.offset.addScaledVector(b1, r * Math.sin(ang)).addScaledVector(b2, r * (Math.cos(ang) - 1))
        break
      }
    }
  })

  const env = envelope(u)
  const cycles = rep ? 3 : 2
  const wave = (c: number) => Math.sin(2 * Math.PI * c * u + phase) * env
  const axisAngle = (axis: THREE.Vector3, angle: number) => out.rot.premultiply(new THREE.Quaternion().setFromAxisAngle(axis, angle))
  for (const mv of moves) {
    switch (mv.k) {
      case 'swing': axisAngle(new THREE.Vector3(0, 0, 1).applyQuaternion(handQuat), 0.3 * wave(cycles)); break
      case 'nod': axisAngle(new THREE.Vector3(1, 0, 0).applyQuaternion(handQuat), 0.32 * wave(cycles)); break
      case 'pulse': axisAngle(new THREE.Vector3(1, 0, 0).applyQuaternion(handQuat), 0.15 * wave(cycles + 1)); break
      case 'twist': axisAngle(new THREE.Vector3(0, 1, 0).applyQuaternion(handQuat), 0.8 * env * (rep ? (1 - Math.cos(4 * Math.PI * u)) / 2 : 1)); break
      case 'wavy': out.offset.addScaledVector(new THREE.Vector3(0, 0, 1).applyQuaternion(handQuat), 0.015 * wave(2)); break
      case 'fingerplay': out.wiggle = env; break
    }
  }
}

function wiggleHand(h: HandPose, amount: number, time: number): HandPose {
  if (!amount) return h
  const w = (p: typeof EXT, ph: number) => ({ ...p, mcp: p.mcp + 28 * amount * Math.sin(time * 18 + ph) })
  return { ...h, index: w(h.index, 0), middle: w(h.middle, 1.3), ring: w(h.ring, 2.6), pinky: w(h.pinky, 3.9) }
}

// ── Non-manual (face/head) markers ────────────────────────────────────────────
function faceAt(nm: string[] | undefined, u: number, base: FaceState, out: FaceState) {
  Object.assign(out, base)
  const env = Math.sin(Math.PI * Math.min(1, u * 1.15))
  for (const code of nm ?? []) {
    if (code === 'RB') out.brows = Math.max(out.brows, 0.9 * env)
    else if (code === 'FU') out.brows = Math.min(out.brows, -0.9 * env)
    else if (code === 'NO') out.pitch += 9 * Math.sin(4 * Math.PI * u) * env
    else if (code === 'SH') out.yaw += 12 * Math.sin(4 * Math.PI * u) * env
    else if (code === 'NF') out.pitch += 7 * env
    else if (code === 'TR') out.roll -= 8 * env
    else if (code === 'TL') out.roll += 8 * env
    else if (code === 'SL') out.yaw += 10 * env
    else if (code === 'SR') out.yaw -= 10 * env
  }
}

// ── Clip ──────────────────────────────────────────────────────────────────────
export interface SignClip {
  duration: number
  sample(u: number, out: BodyPose): void
}

export function buildSignClip(spec: SignSpec, body: Body, sentenceFace: FaceState = NEUTRAL_FACE): SignClip {
  const domShape = resolveShape(cfgShape(spec.dom))
  const domQuat = orientQuat(cfgOrient(spec.dom))
  const toCfg: Cfg | undefined = spec.to ? { ...spec.dom, ...spec.to, mods: spec.to.hs ? spec.to.mods : spec.dom.mods } : undefined
  const endShape = toCfg ? resolveShape(cfgShape(toCfg)) : domShape
  const endQuat = toCfg && (spec.to?.ext || spec.to?.palm) ? orientQuat(cfgOrient(toCfg)) : domQuat

  // Non-dominant hand: mirrored copy (symmetric), its own base hand, or resting.
  let left: HandState = body.restLeft
  if (spec.nd) {
    const q = orientQuat(cfgOrient(spec.nd, true))
    left = { hand: resolveShape(cfgShape(spec.nd)), quat: q, center: body.neutral.clone().add(new THREE.Vector3(-0.03, -0.04, -0.04)) }
  }

  // Where the dominant hand starts.
  const loc = spec.loc
  const touchGap = spec.touch && !(spec.moves?.length) ? 0.04 : spec.touch ? 0.012 : HEAD_LOCS.has(loc) ? 0.035 : 0.06
  let center: THREE.Vector3
  if (ND_LOCS.has(loc) && spec.nd) {
    const n = new THREE.Vector3(0, 0, 1).applyQuaternion(left.quat) // nd palm normal (right space)
    if (loc === 'handback' || loc === 'wristback') n.negate()
    const surface = left.center.clone().addScaledVector(n, 0.014)
    // The hands are on opposite sides of the body: bring the base hand's point into the dominant's space.
    const pt = surface.multiply(new THREE.Vector3(-1, 1, 1))
    const nW = n.clone().multiply(new THREE.Vector3(-1, 1, 1))
    center = placeAt(pt, nW, spec.touch ? 0.01 : 0.03, domShape, domQuat, body)
  } else if (loc === 'neutralspace' || !body.locs[loc]) {
    center = body.neutral.clone().add(new THREE.Vector3(spec.sym ? -0.12 : -0.06, 0, 0))
  } else {
    const L = body.locs[loc]
    const p = L.p.clone()
    // Torso signs sit on the dominant side; two-handed ones are spread to both sides.
    if (!HEAD_LOCS.has(loc)) p.x += spec.sym ? -0.12 : -0.07
    else if (spec.sym && L.contact === 'tip') p.x -= 0.05
    center = placeAt(p, L.n, touchGap, domShape, domQuat, body, L.contact === 'tip')
  }
  // Keep the hand in front of the face/body even if a movement heads inward.
  const startCenter = center
  const nMoves = spec.moves?.length ?? 0
  const repeats = spec.rep ? 1.6 : 1
  const duration = (nMoves ? 0.55 + 0.25 * (nMoves - 1) : 0.45) * repeats + 0.15
  // A contact sign without movement taps the body: approach the last few cm.
  const tap = spec.touch && !nMoves

  const track: Track = { offset: new THREE.Vector3(), rot: new THREE.Quaternion(), shapeT: 0, wiggle: 0 }
  const trackL: Track = { offset: new THREE.Vector3(), rot: new THREE.Quaternion(), shapeT: 0, wiggle: 0 }
  const tmpQ = new THREE.Quaternion()

  return {
    duration,
    sample(u, out) {
      const t = u * duration
      moveTrack(spec, Math.min(1, u * 1.1), 0, track, domQuat)
      const r = out.right
      r.hand = wiggleHand(lerpHandPose(domShape, endShape, track.shapeT), track.wiggle, t)
      r.quat.copy(tmpQ.copy(domQuat).slerp(endQuat, track.shapeT)).premultiply(track.rot)
      r.center.copy(startCenter).add(track.offset)
      if (tap) r.center.z -= 0.028 * Math.sin(Math.PI * Math.min(1, u * 1.3))

      const l = out.left
      if (spec.sym) {
        moveTrack(spec, Math.min(1, u * 1.1), spec.alt ? Math.PI : 0, trackL, domQuat)
        l.hand = wiggleHand(lerpHandPose(domShape, endShape, trackL.shapeT), trackL.wiggle, t + (spec.alt ? 0.2 : 0))
        l.quat.copy(tmpQ.copy(domQuat).slerp(endQuat, trackL.shapeT)).premultiply(trackL.rot)
        l.center.copy(startCenter).add(spec.alt ? trackL.offset.negate() : trackL.offset)
      } else {
        l.hand = left.hand; l.quat.copy(left.quat); l.center.copy(left.center)
      }
      faceAt(spec.nm, u, sentenceFace, out.face)
    },
  }
}
