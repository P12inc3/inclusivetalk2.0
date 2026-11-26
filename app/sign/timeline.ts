/**
 * Sequence of signs and fingerspelled letters → pose at any moment.
 *
 * Joint angles are interpolated (never positions), so every segment keeps its
 * length during transitions: the hands cannot distort between two signs.
 */
import * as THREE from 'three'
import type { SignLang } from './alphabets'
import { letterMap } from './alphabets'
import { sampleMotion, type MotionSample } from './motions'
import { type BodyPose, type FaceState, NEUTRAL_FACE, clonePose, copyPose, emptyPose, lerpPose, orientQuat } from './pose'
import { REST_HAND, resolveShape } from './shapes'
import { buildSignClip, getSign } from './signs'
import type { Body } from './skinnedAvatar'
import type { Token } from './translate'

interface Clip {
  /** Index of the token (word) and of the letter inside it (−1 for a whole sign or a pause). */
  token: number
  letter: number
  start: number
  arrive: number
  end: number
  sample(u: number, out: BodyPose): void
}

export interface Timeline {
  clips: Clip[]
  duration: number
  tokens: Token[]
  /** End of the content (before returning to rest) — loop playback wraps here. */
  contentEnd: number
}

export interface Cursor { token: number; letter: number }

const TIMING = { first: 0.55, letterTrans: 0.28, letterHold: 0.55, letterMotion: 0.8, signTrans: 0.36, wordGap: 0.12, rest: 0.6 }

const QUESTION_FACE: Record<'wh' | 'yn', FaceState> = {
  wh: { ...NEUTRAL_FACE, brows: -0.7, pitch: 3 },
  yn: { ...NEUTRAL_FACE, brows: 0.8, pitch: -3 },
}

export function restPose(body: Body): BodyPose {
  const p = emptyPose(REST_HAND)
  copyPose({ right: body.restRight, left: body.restLeft, face: NEUTRAL_FACE }, p)
  return p
}

const motionTmp: MotionSample = { offset: new THREE.Vector3(), twist: 0 }
const twistQ = new THREE.Quaternion()
const Y = new THREE.Vector3(0, 1, 0)

export function buildTimeline(tokens: Token[], lang: SignLang, body: Body): Timeline {
  const letters = letterMap(lang)
  const clips: Clip[] = []
  let time = 0
  const rest = restPose(body)

  const push = (token: number, letter: number, trans: number, hold: number, sample: Clip['sample']) => {
    const t = clips.length ? trans : TIMING.first
    clips.push({ token, letter, start: time, arrive: time + t, end: time + t + hold, sample })
    time += t + hold
  }

  tokens.forEach((tok, ti) => {
    const face = tok.question ? QUESTION_FACE[tok.question] : NEUTRAL_FACE
    if (tok.kind === 'sign' && tok.code) {
      const spec = getSign(lang, tok.code)
      if (!spec) return
      const clip = buildSignClip(spec, body, face)
      push(ti, -1, TIMING.signTrans, clip.duration, clip.sample)
      return
    }
    // Fingerspelling: letter by letter beside the shoulder, the other hand resting.
    let prev = ''
    ;[...tok.text.toUpperCase()].forEach((ch, li) => {
      const def = letters.get(ch)
      if (!def) return
      const center = body.spell.clone()
      const down = -new THREE.Vector3(...def.orient.fingers).normalize().y
      if (down > 0) center.y -= 0.08 * down
      if (ch === prev) center.x -= 0.03 // doubled letter: shown again slightly aside
      prev = ch
      const hand = resolveShape(def.shape)
      const quat = orientQuat(def.orient)
      push(ti, li, TIMING.letterTrans, def.motion ? TIMING.letterMotion : TIMING.letterHold, (u, out) => {
        sampleMotion(def.motion, u, motionTmp)
        out.right.hand = hand
        out.right.center.copy(center).add(motionTmp.offset)
        out.right.quat.copy(quat)
        if (motionTmp.twist) out.right.quat.multiply(twistQ.setFromAxisAngle(Y, THREE.MathUtils.degToRad(motionTmp.twist)))
        out.left.hand = rest.left.hand; out.left.quat.copy(rest.left.quat); out.left.center.copy(rest.left.center)
        Object.assign(out.face, face)
      })
    })
    time += TIMING.wordGap
  })

  const contentEnd = time
  if (clips.length) {
    push(-1, -1, TIMING.rest, 0, (_u, out) => { copyPose(rest, out) })
  }
  return { clips, duration: time, tokens, contentEnd }
}

const ease = (u: number) => u * u * (3 - 2 * u)

/**
 * Pose at time t. With `wrapFrom` (loop playback), the first clip blends in
 * from that pose instead of from rest. Returns what is being shown.
 */
export function sampleTimeline(tl: Timeline, t: number, body: Body, out: BodyPose, wrapFrom?: BodyPose): Cursor {
  const clips = tl.clips
  if (!clips.length) { copyPose(restPose(body), out); return { token: -1, letter: -1 } }
  let i = clips.findIndex(c => t < c.end)
  if (i === -1) i = clips.length - 1
  const c = clips[i]
  if (t >= c.arrive) {
    c.sample(c.end > c.arrive ? (Math.min(t, c.end) - c.arrive) / (c.end - c.arrive) : 1, out)
    return { token: c.token, letter: c.letter }
  }
  // Transition from the previous clip's last pose (or rest / loop wrap).
  let from: BodyPose
  if (i > 0) { from = clonePose(out); clips[i - 1].sample(1, from) }
  else from = wrapFrom ? clonePose(wrapFrom) : restPose(body)
  const to = clonePose(out)
  c.sample(0, to)
  const a = ease(Math.max(0, (t - c.start) / (c.arrive - c.start)))
  lerpPose(from, to, a, out)
  // Hands travel in an arc in front of the body, not in a straight line past the shoulder.
  for (const side of ['right', 'left'] as const) {
    const dist = from[side].center.distanceTo(to[side].center)
    out[side].center.z += Math.min(0.12, dist * 0.35) * Math.sin(Math.PI * a)
  }
  const prev = i > 0 ? clips[i - 1] : null
  return a > 0.5 || !prev ? { token: c.token, letter: c.letter } : { token: prev.token, letter: prev.letter }
}
