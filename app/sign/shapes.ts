/**
 * Handshape library shared by fingerspelling letters and word signs.
 */
import type { FingerName, FingerPose, HandPose, ThumbPose, ThumbTouch } from './handModel'
import { handDimsVersion, solveThumb } from './handModel'

export interface ShapeSpec {
  index: FingerPose; middle: FingerPose; ring: FingerPose; pinky: FingerPose
  thumb: ThumbPose | ThumbTouch
}

// ── Finger presets ────────────────────────────────────────────────────────────
export const f = (mcp: number, pip: number, dip: number, spread = 0): FingerPose => ({ mcp, pip, dip, spread })
export const EXT = f(0, 0, 0)
export const FIST = f(88, 100, 65)
export const HOOK = f(12, 92, 70)
export const ROUND = f(42, 58, 40)
export const CUP = f(34, 46, 30)
export const BEAK = f(62, 20, 8)
export const HALF = f(48, 62, 42)
export const BENT = f(75, 6, 4)
export const CLAW = f(28, 62, 45)
export const spread = (p: FingerPose, s: number): FingerPose => ({ ...p, spread: s })

// ── Thumb presets ─────────────────────────────────────────────────────────────
export const t = (spreadDeg: number, palmar: number, twist: number, mcp: number, ip: number): ThumbPose =>
  ({ spread: spreadDeg, palmar, twist, mcp, ip })
export const T_SIDE = t(6, 4, -30, 4, -4)       // up along the side of the fist (А)
export const T_OUT = t(78, 8, -18, 0, -6)       // stretched out sideways (Г, L, У, thumbs up)
export const T_OPEN = t(45, 22, -35, 4, 0)      // relaxed open thumb of a flat / 5 hand
export const T_ALONG = t(4, 10, -40, 6, 4)      // along the side of a flat hand
export const T_TUCK = t(2, 28, -88, 48, 24)     // folded over the palm (В, B)
export const T_ACROSS = t(8, 40, -92, 30, 18)   // across the front of the fist (S)
export const T_C = t(36, 55, -75, 22, 26)       // opposed, curved (С, C)
export const T_REST = t(30, 24, -45, 10, 10)

const HINT_HOLD = t(10, 40, -90, 28, 16)
const HINT_RING = t(30, 58, -78, 18, 18)

/** Thumb presses folded fingers down (pad on the back of the middle phalanx). */
export const hold = (finger: FingerName): ThumbTouch => ({ touch: finger, seg: 1, at: 0.55, side: 'back', hint: HINT_HOLD })
/** Thumb tip meets a fingertip (rings: О, Е, F …). */
export const ring = (finger: FingerName): ThumbTouch => ({ touch: finger, seg: 2, at: 1, side: 'tip', hint: HINT_RING })
/** Thumb opposite the fingertips with an open gap: the С / C arc. */
export const cGap = (finger: FingerName): ThumbTouch => ({ touch: finger, seg: 2, at: 1, side: 'tip', hint: T_C, offset: [0, -0.042, 0.012] })

export const shape = (index: FingerPose, middle: FingerPose, ringF: FingerPose, pinky: FingerPose, thumb: ThumbPose | ThumbTouch): ShapeSpec =>
  ({ index, middle, ring: ringF, pinky, thumb })

export const REST_HAND: HandPose = {
  index: f(14, 18, 8, 2), middle: f(18, 22, 10), ring: f(22, 26, 12, 2), pinky: f(26, 30, 14, 4), thumb: T_REST,
}

const resolved = new WeakMap<ShapeSpec, { v: number; pose: HandPose }>()

/** Turn a handshape into concrete joint angles (solving thumb contacts once, then cached). */
export function resolveShape(spec: ShapeSpec): HandPose {
  const v = handDimsVersion()
  const hit = resolved.get(spec)
  if (hit && hit.v === v) return hit.pose
  const fingers = { index: spec.index, middle: spec.middle, ring: spec.ring, pinky: spec.pinky }
  const thumb = 'touch' in spec.thumb ? solveThumb(fingers, spec.thumb) : spec.thumb
  const pose: HandPose = { ...fingers, thumb }
  resolved.set(spec, { v, pose })
  return pose
}
