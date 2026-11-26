/**
 * Shared pose types. Everything is expressed in avatar space: +X is the
 * avatar's left, +Y up, +Z toward the viewer (the avatar faces +Z).
 *
 * The left hand is described in *mirrored* right-hand space, so the same
 * handshapes, orientations and motions work for both hands; the avatar
 * mirrors it back when posing the left arm.
 */
import * as THREE from 'three'
import { type HandPose, lerpHandPose } from './handModel'

/** Finger direction and palm direction. */
export interface Orient { fingers: [number, number, number]; palm: [number, number, number] }

export interface HandState {
  hand: HandPose
  quat: THREE.Quaternion
  /** Centre of the hand (knuckle line), where the viewer looks. */
  center: THREE.Vector3
}

export interface FaceState {
  /** −1 furrowed … 0 neutral … +1 raised eyebrows. */
  brows: number
  /** Head rotation in degrees: nod (pitch), shake (yaw), tilt (roll). */
  pitch: number
  yaw: number
  roll: number
}

export interface BodyPose { right: HandState; left: HandState; face: FaceState }

export const NEUTRAL_FACE: FaceState = { brows: 0, pitch: 0, yaw: 0, roll: 0 }

const basis = new THREE.Matrix4()
const vy = new THREE.Vector3()
const vz = new THREE.Vector3()
const vx = new THREE.Vector3()

export function orientQuat(o: Orient, out = new THREE.Quaternion()): THREE.Quaternion {
  vy.set(...o.fingers).normalize()
  vz.set(...o.palm)
  vz.addScaledVector(vy, -vz.dot(vy))
  if (vz.lengthSq() < 1e-4) vz.set(0, 0, -1).addScaledVector(vy, -vy.z) // palm parallel to fingers: pick a sane palm
  vz.normalize()
  vx.crossVectors(vy, vz)
  return out.setFromRotationMatrix(basis.makeBasis(vx, vy, vz))
}

export function cloneHand(s: HandState): HandState {
  return { hand: s.hand, quat: s.quat.clone(), center: s.center.clone() }
}

export function clonePose(p: BodyPose): BodyPose {
  return { right: cloneHand(p.right), left: cloneHand(p.left), face: { ...p.face } }
}

export function copyPose(src: BodyPose, out: BodyPose): BodyPose {
  out.right.hand = src.right.hand; out.right.quat.copy(src.right.quat); out.right.center.copy(src.right.center)
  out.left.hand = src.left.hand; out.left.quat.copy(src.left.quat); out.left.center.copy(src.left.center)
  Object.assign(out.face, src.face)
  return out
}

function lerpHand(a: HandState, b: HandState, t: number, out: HandState) {
  out.hand = lerpHandPose(a.hand, b.hand, t)
  out.quat.copy(a.quat).slerp(b.quat, t)
  out.center.copy(a.center).lerp(b.center, t)
}

export function lerpPose(a: BodyPose, b: BodyPose, t: number, out: BodyPose): BodyPose {
  lerpHand(a.right, b.right, t, out.right)
  lerpHand(a.left, b.left, t, out.left)
  for (const k of ['brows', 'pitch', 'yaw', 'roll'] as const) out.face[k] = a.face[k] + (b.face[k] - a.face[k]) * t
  return out
}

export function emptyPose(hand: HandPose): BodyPose {
  const h = (): HandState => ({ hand, quat: new THREE.Quaternion(), center: new THREE.Vector3() })
  return { right: h(), left: h(), face: { ...NEUTRAL_FACE } }
}
