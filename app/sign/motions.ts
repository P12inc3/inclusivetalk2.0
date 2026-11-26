/**
 * Movements of dynamic letters. A motion maps progress u ∈ [0, 1] to a wrist
 * offset (metres, avatar space) and an extra twist of the hand around its own
 * finger axis (degrees). Paths are drawn from the signer's point of view.
 */
import * as THREE from 'three'

export type MotionName =
  | 'bounce' | 'down' | 'forward' | 'circle' | 'twist' | 'twistIn' | 'shiftOut'
  | 'arcDown' | 'flickUp' | 'draw3' | 'drawZ' | 'drawJ'

export interface MotionSample { offset: THREE.Vector3; twist: number }

const ease = (u: number) => (u < 0.5 ? 4 * u * u * u : 1 - (-2 * u + 2) ** 3 / 2)

/** Signer's right is the avatar's −X, so path x is flipped into avatar space. */
function pathFn(points: [number, number][]) {
  const curve = new THREE.CatmullRomCurve3(points.map(([x, y]) => new THREE.Vector3(-x, y, 0)), false, 'centripetal')
  const start = curve.getPoint(0)
  return (u: number, out: THREE.Vector3) => out.copy(curve.getPointAt(ease(u))).sub(start)
}

const PATHS = {
  // «З» like the digit 3
  draw3: pathFn([[-0.022, 0.04], [0.012, 0.048], [0.028, 0.03], [0.002, 0.008], [0.03, -0.012], [0.02, -0.036], [-0.022, -0.042]]),
  drawZ: pathFn([[-0.03, 0.035], [0.03, 0.035], [-0.03, -0.035], [0.03, -0.035]]),
  drawJ: pathFn([[0, 0.02], [0, -0.025], [-0.012, -0.042], [-0.032, -0.035]]),
}

export function sampleMotion(name: MotionName | undefined, u: number, out: MotionSample): MotionSample {
  out.offset.set(0, 0, 0)
  out.twist = 0
  if (!name) return out
  const s = Math.sin(Math.PI * u)
  switch (name) {
    case 'bounce': out.offset.y = -0.016 * Math.abs(Math.sin(2 * Math.PI * u)); break
    case 'down': out.offset.y = -0.05 * ease(u); break
    case 'forward': out.offset.z = 0.045 * s; out.offset.y = 0.01 * s; break
    case 'circle': out.offset.set(0.02 * Math.sin(2 * Math.PI * ease(u)), 0.02 * (Math.cos(2 * Math.PI * ease(u)) - 1), 0); break
    case 'twist': out.twist = 40 * s; break
    case 'twistIn': out.twist = 45 * ease(u); out.offset.x = 0.03 * ease(u); break
    case 'shiftOut': out.offset.x = -0.04 * ease(u); break
    case 'arcDown': out.offset.set(0.018 * s, -0.045 * ease(u), 0); break
    case 'flickUp': out.offset.set(0, 0.03 * s, 0.03 * s); break
    case 'draw3': PATHS.draw3(u, out.offset); break
    case 'drawZ': PATHS.drawZ(u, out.offset); break
    case 'drawJ': PATHS.drawJ(u, out.offset); out.twist = -70 * ease(u); break
  }
  return out
}
