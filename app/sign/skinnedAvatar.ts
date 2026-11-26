/**
 * Drives a rigged human avatar (Microsoft Rocketbox, 3ds Max Biped skeleton)
 * from a `BodyPose`.
 *
 * Each bone is aligned to a target frame — primary axis along the bone,
 * secondary axis on its bending axis — taken from the kinematic hand model.
 * Only rotations are set, so the skeleton keeps its own bone lengths and the
 * skin deforms the way the artist weighted it.
 */
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { FINGERS, type FingerName, type HandDims, type HandRig, applyHandPose, buildHand, setHandDims } from './handModel'
import type { BodyPose, FaceState, HandState } from './pose'
import { orientQuat } from './pose'
import { REST_HAND } from './shapes'

export const AVATARS = {
  aigerim: { file: '/avatars/aigerim.glb', label: 'Айгерим' },
  daniyar: { file: '/avatars/daniyar.glb', label: 'Данияр' },
} as const
export type AvatarId = keyof typeof AVATARS

/**
 * A place on the body: surface point (dominant side = −X), the direction the
 * hand approaches from, and which part of the hand makes contact.
 */
export interface BodyLoc { p: THREE.Vector3; n: THREE.Vector3; contact: 'near' | 'tip' }

/** Body landmarks in avatar space (dominant side = −X). */
export interface Body {
  locs: Record<string, BodyLoc>
  /** Where fingerspelling happens. */
  spell: THREE.Vector3
  /** Neutral signing space in front of the chest. */
  neutral: THREE.Vector3
  restRight: HandState
  /** Left hand at rest, in mirrored right-hand space. */
  restLeft: HandState
  /** Wrist → hand centre distance along the fingers. */
  handCenter: number
}

type Side = 'R' | 'L'
const FINGER_BONE: Record<FingerName | 'thumb', number> = { thumb: 0, index: 1, middle: 2, ring: 3, pinky: 4 }

interface BoneCal {
  bone: THREE.Bone
  restWorld: THREE.Quaternion
  /** Rest frame (world): columns = primary, secondary, primary×secondary. */
  restFrame: THREE.Matrix4
}

interface ArmCal {
  side: Side
  upper: BoneCal
  fore: BoneCal
  hand: BoneCal
  fingers: Record<FingerName | 'thumb', BoneCal[]>
  shoulder: THREE.Vector3
  upperLen: number
  foreLen: number
  /** Sign so that the hinge axis cross(upper, fore) matches the bones' secondary axis. */
  hingeSign: number
  /** Hand orientation relative to the forearm at rest (for sharing the wrist twist). */
  handInFore: THREE.Matrix4
  /** Last forearm twist angle (radians), for unwrapping. */
  lastTwist: number
  /** Elbow position last frame (keeps the elbow steady). */
  lastElbow: THREE.Vector3 | null
  rig: HandRig
}

const v1 = new THREE.Vector3()
const v2 = new THREE.Vector3()
const v3 = new THREE.Vector3()
const m1 = new THREE.Matrix4()
const m2 = new THREE.Matrix4()
const q1 = new THREE.Quaternion()
const q2 = new THREE.Quaternion()
const MIRROR = new THREE.Vector3(-1, 1, 1)

function frame(primary: THREE.Vector3, secondary: THREE.Vector3, out = new THREE.Matrix4()) {
  const p = primary.clone().normalize()
  const s = secondary.clone().addScaledVector(p, -secondary.dot(p)).normalize()
  const c = new THREE.Vector3().crossVectors(p, s)
  return out.makeBasis(p, s, c)
}

function worldAxis(bone: THREE.Object3D, axis: 'x' | 'y' | 'z', out = new THREE.Vector3()) {
  const q = bone.getWorldQuaternion(q1)
  return out.set(axis === 'x' ? 1 : 0, axis === 'y' ? 1 : 0, axis === 'z' ? 1 : 0).applyQuaternion(q)
}
const wpos = (o: THREE.Object3D, out = new THREE.Vector3()) => o.getWorldPosition(out)

/** Rotate a bone so its rest frame lands on `target` (world). */
function alignBone(cal: BoneCal, target: THREE.Matrix4) {
  // delta = target · restFrameᵀ  (both orthonormal; proper rotation even for mirrored frames)
  m1.copy(cal.restFrame).transpose()
  m2.multiplyMatrices(target, m1)
  q2.setFromRotationMatrix(m2).multiply(cal.restWorld) // desired world rotation
  const parent = cal.bone.parent!
  parent.updateWorldMatrix(true, false)
  parent.getWorldQuaternion(q1)
  cal.bone.quaternion.copy(q1.invert().multiply(q2))
  cal.bone.updateWorldMatrix(false, false)
}

export class SkinnedAvatar {
  readonly root: THREE.Object3D
  readonly body: Body
  private arms: Record<Side, ArmCal>
  private head: { bone: THREE.Bone; rest: THREE.Quaternion; neck: THREE.Bone; neckRest: THREE.Quaternion }
  private morphMeshes: THREE.Mesh[] = []

  static async load(id: AvatarId): Promise<SkinnedAvatar> {
    const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(AVATARS[id].file)
    return new SkinnedAvatar(gltf.scene)
  }

  private constructor(root: THREE.Object3D) {
    this.root = root
    root.traverse(o => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      m.frustumCulled = false
      if (m.morphTargetDictionary) this.morphMeshes.push(m)
      for (const mat of [m.material].flat() as THREE.MeshStandardMaterial[]) {
        if (mat.map) mat.map.anisotropy = 4
        // Hair / eyelash cards use a texture with alpha.
        if (/opacity/i.test(mat.name)) { mat.alphaTest = 0.4; mat.side = THREE.DoubleSide }
      }
    })
    root.updateMatrixWorld(true)
    const bone = (n: string) => {
      const b = root.getObjectByName(n) as THREE.Bone | undefined
      if (!b) throw new Error(`Avatar bone missing: ${n}`)
      return b
    }

    // Calibrate the kinematic hand to the avatar's right hand.
    setHandDims(measureHand(bone, 'R'))
    this.arms = { R: this.calibrateArm(bone, 'R'), L: this.calibrateArm(bone, 'L') }

    const head = bone('Bip01_Head'), neck = bone('Bip01_Neck')
    this.head = { bone: head, rest: head.quaternion.clone(), neck, neckRest: neck.quaternion.clone() }
    this.body = this.measureBody(bone)
    this.applyPose({ right: this.body.restRight, left: this.body.restLeft, face: { brows: 0, pitch: 0, yaw: 0, roll: 0 } })
  }

  private calibrateArm(bone: (n: string) => THREE.Bone, side: Side): ArmCal {
    const p = `Bip01_${side}_`
    const upper = bone(p + 'UpperArm'), fore = bone(p + 'Forearm'), hand = bone(p + 'Hand')
    const hf = handFrame(bone, side) // physical axes: Y fingers, X thumb side, Z palm
    const cal = (b: THREE.Bone, primary: THREE.Vector3, secondary: THREE.Vector3): BoneCal =>
      ({ bone: b, restWorld: b.getWorldQuaternion(new THREE.Quaternion()), restFrame: frame(primary, secondary) })

    // Bones point along local X; Biped bends fingers around local Z.
    const along = (b: THREE.Bone) => worldAxis(b, 'x', new THREE.Vector3())
    const zTo = (b: THREE.Bone, ref: THREE.Vector3) => {
      const z = worldAxis(b, 'z', new THREE.Vector3())
      return z.dot(ref) < 0 ? z.negate() : z
    }
    const upperDir = v1.subVectors(wpos(fore), wpos(upper)).normalize().clone()
    const foreDir = v2.subVectors(wpos(hand), wpos(fore)).normalize().clone()
    const hinge = new THREE.Vector3().crossVectors(upperDir, foreDir).normalize()
    const foreZ = worldAxis(fore, 'z', new THREE.Vector3())

    const fingers = {} as ArmCal['fingers']
    for (const name of ['thumb', ...FINGERS] as const) {
      const i = FINGER_BONE[name]
      const ref = name === 'thumb' ? hf.z : hf.x
      fingers[name] = [`${i}`, `${i}1`, `${i}2`].map(s => {
        const b = bone(`${p}Finger${s}`)
        return cal(b, along(b), zTo(b, ref))
      })
    }
    const handCal = cal(hand, along(hand), zTo(hand, hf.x))
    const foreCal = cal(fore, foreDir, foreZ)
    const handInFore = foreCal.restFrame.clone().transpose().multiply(handCal.restFrame)

    return {
      side,
      upper: cal(upper, upperDir, foreZ.dot(hinge) >= 0 ? hinge : hinge.clone().negate()),
      fore: foreCal,
      hand: handCal,
      fingers,
      shoulder: wpos(upper),
      upperLen: wpos(fore).distanceTo(wpos(upper)),
      foreLen: wpos(hand).distanceTo(wpos(fore)),
      hingeSign: foreZ.dot(hinge) >= 0 ? 1 : -1,
      handInFore,
      lastTwist: 0,
      lastElbow: null,
      rig: buildHand(),
    }
  }

  private measureBody(bone: (n: string) => THREE.Bone): Body {
    const P = (n: string) => wpos(bone(n))
    const nose = P('Bip01_MNose'), brow = P('Bip01_MMiddleEyebrow'), lip = P('Bip01_MBottomLip')
    const eye = P('Bip01_REye'), cheek = P('Bip01_RCheek'), headB = P('Bip01_Head')
    const spine2 = P('Bip01_Spine2'), spine1 = P('Bip01_Spine1'), shoulder = P('Bip01_R_UpperArm')
    const faceZ = brow.z
    const chestZ = spine2.z + 0.13
    const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z)
    const loc = (p: THREE.Vector3, n: THREE.Vector3, contact: BodyLoc['contact'] = 'near'): BodyLoc => ({ p, n: n.normalize(), contact })
    // Signs at the head approach from the side (temple, cheek, ear) or from below with the
    // fingertips (chin, lips, nose, eyes), so the hand never hides the face.
    const locs: Record<string, BodyLoc> = {
      headtop: loc(V(-0.03, brow.y + 0.12, headB.z + 0.02), V(0, 1, 0.2)),
      forehead: loc(V(eye.x - 0.045, brow.y + 0.02, faceZ - 0.04), V(-0.9, 0.1, 0.45)),
      eyes: loc(V(eye.x - 0.01, eye.y - 0.005, faceZ + 0.01), V(-0.3, 0, 1), 'tip'),
      nose: loc(nose.clone().setZ(nose.z + 0.01), V(0, -0.2, 1), 'tip'),
      cheek: loc(V(cheek.x - 0.022, cheek.y - 0.015, cheek.z - 0.02), V(-0.8, 0, 0.6)),
      ear: loc(V(eye.x - 0.06, eye.y - 0.01, headB.z + 0.02), V(-1, 0, 0.15)),
      lips: loc(V(0, (lip.y + P('Bip01_MUpperLip').y) / 2, lip.z + 0.008), V(0, -0.25, 1), 'tip'),
      chin: loc(V(0, lip.y - 0.035, lip.z - 0.005), V(0, -0.5, 1), 'tip'),
      shoulders: loc(V(shoulder.x * 0.6, shoulder.y + 0.01, shoulder.z + 0.1), V(0, 0, 1)),
      chest: loc(V(0, spine2.y - 0.02, chestZ), V(0, 0, 1)),
      stomach: loc(V(0, spine1.y - 0.06, spine1.z + 0.12), V(0, 0, 1)),
    }
    const handCenter = wpos(bone('Bip01_R_Finger2')).distanceTo(wpos(bone('Bip01_R_Hand'))) * 0.85
    const restOrient = orientQuat({ fingers: [0.45, -0.3, 0.85], palm: [0.75, 0.35, -0.35] })
    const restRight: HandState = { hand: REST_HAND, quat: restOrient, center: new THREE.Vector3(-0.1, spine1.y - 0.1, chestZ + 0.08) }
    return {
      locs,
      spell: new THREE.Vector3(shoulder.x + 0.035, shoulder.y - 0.02, chestZ + 0.2),
      neutral: new THREE.Vector3(0, spine2.y - 0.06, chestZ + 0.24),
      restRight,
      restLeft: { hand: REST_HAND, quat: restOrient.clone(), center: restRight.center.clone().add(new THREE.Vector3(-0.02, -0.02, -0.01)) },
      handCenter,
    }
  }

  applyPose(pose: BodyPose) {
    this.poseArm(this.arms.R, pose.right)
    this.poseArm(this.arms.L, pose.left)
    this.poseFace(pose.face)
  }

  private poseArm(arm: ArmCal, s: HandState) {
    const mirror = arm.side === 'L'
    const mv = (v: THREE.Vector3) => (mirror ? v.multiply(MIRROR) : v)

    // Kinematic hand in avatar space (right-hand space, mirrored afterwards for the left).
    const rig = arm.rig
    rig.root.quaternion.copy(s.quat)
    rig.root.position.set(0, 0, 0)
    applyHandPose(rig, s.hand)
    rig.root.updateMatrixWorld(true)
    const segAxes = (o: THREE.Object3D) => {
      const q = o.getWorldQuaternion(q1)
      return { y: mv(new THREE.Vector3(0, 1, 0).applyQuaternion(q)), x: mv(new THREE.Vector3(1, 0, 0).applyQuaternion(q)) }
    }

    // Hand frame target: fingers = hand Y, thumb side = hand X.
    const hY = mv(new THREE.Vector3(0, 1, 0).applyQuaternion(s.quat))
    const hX = mv(new THREE.Vector3(1, 0, 0).applyQuaternion(s.quat))
    const center = mv(s.center.clone())
    const wrist = center.clone().addScaledVector(hY, -this.body.handCenter)

    // Two-bone IK: shoulder → elbow → wrist, elbow bent down and out.
    const S = arm.shoulder
    const toW = v1.subVectors(wrist, S)
    // Never let the arm lock fully straight: near full reach the distance is eased into
    // 90–97 % of the arm length (a locked elbow makes the next bend start with a jolt).
    const reach = arm.upperLen + arm.foreLen
    const raw = Math.max(0.05, toW.length())
    const knee = 0.9 * reach, span = 0.07 * reach
    const d = raw <= knee ? raw : knee + span * Math.tanh((raw - knee) / span)
    const dir = toW.normalize().clone()
    const a = (arm.upperLen ** 2 - arm.foreLen ** 2 + d * d) / (2 * d)
    const h = Math.sqrt(Math.max(0, arm.upperLen ** 2 - a * a))
    // Elbow: of all positions that keep both bone lengths (a circle around the shoulder→wrist
    // line), take the one closest to where the elbow was last frame, gently pulled toward its
    // natural place (down and out). This keeps the elbow steady instead of swinging around
    // when the hand passes close to the shoulder.
    const natural = S.clone().addScaledVector(mv(new THREE.Vector3(-0.55, -0.8, -0.15)).normalize(), arm.upperLen)
    const wish = arm.lastElbow ? arm.lastElbow.clone().lerp(natural, 0.12) : natural
    const C = S.clone().addScaledVector(dir, a)
    const pole = wish.sub(C)
    pole.addScaledVector(dir, -pole.dot(dir))
    if (pole.lengthSq() < 1e-8) { pole.copy(mv(new THREE.Vector3(-1, 0, 0))); pole.addScaledVector(dir, -pole.dot(dir)) }
    pole.normalize()
    const elbow = C.addScaledVector(pole, h)
    arm.lastElbow = elbow.clone()
    const upperDir = elbow.clone().sub(S).normalize()
    const foreDir = wrist.clone().sub(elbow).normalize()
    // Bend axis from the IK plane — stays defined even when the arm is almost straight.
    const hinge = new THREE.Vector3().crossVectors(pole, dir).normalize().multiplyScalar(arm.hingeSign)

    alignBone(arm.upper, frame(upperDir, hinge, m2.clone()))

    // Forearm twist: pronation lives in the forearm, so it takes 70 % of the wrist's turn.
    // Measured as an angle around the forearm and unwrapped frame to frame, so it never flips.
    // Swing-twist: how much the hand is turned around the forearm axis, compared with rest.
    const handTarget = frame(hY, hX)
    const noTwist = frame(foreDir, hinge)
    m1.copy(noTwist).transpose().multiply(handTarget).multiply(m2.copy(arm.handInFore).transpose())
    q1.setFromRotationMatrix(m1)
    let twist = 2 * Math.atan2(q1.x, q1.w) // rotation about the forearm (frame axis X)
    while (twist - arm.lastTwist > Math.PI) twist -= 2 * Math.PI
    while (twist - arm.lastTwist < -Math.PI) twist += 2 * Math.PI
    arm.lastTwist = twist
    const foreSec = hinge.clone().applyAxisAngle(foreDir, 0.7 * twist)
    alignBone(arm.fore, frame(foreDir, foreSec))
    alignBone(arm.hand, handTarget)

    // Fingers copy the kinematic segments.
    for (const name of FINGERS) {
      const segs = rig.fingers[name]
      ;[segs.mcp, segs.pip, segs.dip].forEach((g, i) => {
        const ax = segAxes(g)
        alignBone(arm.fingers[name][i], frame(ax.y, ax.x))
      })
    }
    ;[rig.thumb.cmc, rig.thumb.mcp, rig.thumb.ip].forEach((g, i) => {
      const ax = segAxes(g)
      alignBone(arm.fingers.thumb[i], frame(ax.y, ax.x))
    })
  }

  private blinkT = 0
  private poseFace(f: FaceState) {
    const rad = THREE.MathUtils.degToRad
    const e = new THREE.Euler(rad(f.pitch), rad(f.yaw), rad(f.roll), 'YXZ')
    const delta = new THREE.Quaternion().setFromEuler(e)
    // Rotate in world space on top of the rest pose; the neck takes 40 %, the head the rest.
    const apply = (b: THREE.Bone, rest: THREE.Quaternion, share: number) => {
      b.quaternion.copy(rest)
      b.updateWorldMatrix(true, false)
      const world = b.getWorldQuaternion(new THREE.Quaternion())
      const d = new THREE.Quaternion().slerp(delta, share)
      const target = d.multiply(world)
      b.parent!.getWorldQuaternion(q1)
      b.quaternion.copy(q1.invert().multiply(target))
      b.updateWorldMatrix(false, false)
    }
    apply(this.head.neck, this.head.neckRest, 0.4)
    apply(this.head.bone, this.head.rest, 0.6)

    const up = Math.max(0, f.brows), down = Math.max(0, -f.brows)
    this.setMorph('AK_03_BrowInnerUp', up * 0.9)
    this.setMorph('AK_04_BrowOuterUpLeft', up * 0.8)
    this.setMorph('AK_05_BrowOuterUpRight', up * 0.8)
    this.setMorph('AK_21_EyeWideLeft', up * 0.3)
    this.setMorph('AK_22_EyeWideRight', up * 0.3)
    this.setMorph('AK_01_BrowDownLeft', down * 0.85)
    this.setMorph('AK_02_BrowDownRight', down * 0.85)
    this.setMorph('AK_19_EyeSquintLeft', down * 0.35)
    this.setMorph('AK_20_EyeSquintRight', down * 0.35)
  }

  /** Idle life: blinking and a slight friendly expression. */
  idle(dt: number, calm: boolean) {
    this.blinkT += dt
    const period = 4.2
    const ph = this.blinkT % period
    const blink = calm ? 0 : ph < 0.12 ? Math.sin((ph / 0.12) * Math.PI) : 0
    this.setMorph('AK_09_EyeBlinkLeft', blink)
    this.setMorph('AK_10_EyeBlinkRight', blink)
    this.setMorph('AK_44_MouthSmileLeft', 0.18)
    this.setMorph('AK_45_MouthSmileRight', 0.18)
  }

  private setMorph(name: string, value: number) {
    for (const m of this.morphMeshes) {
      const i = m.morphTargetDictionary![name]
      if (i !== undefined && m.morphTargetInfluences) m.morphTargetInfluences[i] = value
    }
  }
}

/** Physical hand axes at rest: Y = toward the middle finger, X = thumb side, Z = palm. */
function handFrame(bone: (n: string) => THREE.Bone, side: Side) {
  const p = `Bip01_${side}_`
  const w = wpos(bone(p + 'Hand'))
  const y = wpos(bone(p + 'Finger2')).sub(w).normalize()
  const x = wpos(bone(p + 'Finger1')).sub(wpos(bone(p + 'Finger4')))
  x.addScaledVector(y, -x.dot(y)).normalize()
  // For a right hand X×Y is the palm normal; a left hand is mirrored, so flip it.
  const z = new THREE.Vector3().crossVectors(x, y)
  if (side === 'L') z.negate()
  return { x, y, z, w }
}

/** Measure finger positions and lengths of the avatar's hand, in the model's hand frame. */
function measureHand(bone: (n: string) => THREE.Bone, side: Side): HandDims {
  const p = `Bip01_${side}_`
  const hf = handFrame(bone, side)
  const local = (v: THREE.Vector3): [number, number, number] => {
    v3.subVectors(v, hf.w)
    return [v3.dot(hf.x), v3.dot(hf.y), v3.dot(hf.z)]
  }
  const chain = (i: number) => [`${i}`, `${i}1`, `${i}2`].map(s => wpos(bone(`${p}Finger${s}`)))
  const lens = (c: THREE.Vector3[]): [number, number, number] => {
    const a = c[0].distanceTo(c[1]), b = c[1].distanceTo(c[2])
    return [a, b, b * 0.85]
  }
  const midLen = chain(2)[0].distanceTo(chain(2)[1])
  const k = midLen / 0.047 // scale of radii relative to the default hand
  const fingers = {} as HandDims['fingers']
  const radii: Record<FingerName, number> = { index: 0.0099, middle: 0.0103, ring: 0.0096, pinky: 0.0086 }
  for (const name of FINGERS) {
    const c = chain(FINGER_BONE[name])
    fingers[name] = { base: local(c[0]), len: lens(c), r: radii[name] * k, side: name === 'index' || name === 'middle' ? 1 : -1 }
  }
  const tc = chain(0)
  const tl = lens(tc)
  return { fingers, thumb: { base: local(tc[0]), len: [tl[0], tl[1], tl[1] * 0.72], r: 0.0112 * k } }
}
