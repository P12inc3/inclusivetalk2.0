/**
 * Three.js scene with a realistic signing avatar (Microsoft Rocketbox).
 * Soft studio light, plain background (interpreter practice), camera framing
 * the upper body or a close-up of the signing space.
 */
import * as THREE from 'three'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import type { BodyPose } from './pose'
import { type AvatarId, type Body, SkinnedAvatar } from './skinnedAvatar'

export type AvatarView = 'body' | 'hand'

export class AvatarScene {
  private renderer: THREE.WebGLRenderer
  private scene = new THREE.Scene()
  private camera = new THREE.PerspectiveCamera(28, 1, 0.05, 20)
  private avatar: SkinnedAvatar | null = null
  private view: AvatarView = 'body'
  private yaw = 0
  private pitch = 0
  private camTarget = new THREE.Vector3(0, 1.32, 0)
  private camDist = 1.6
  private desired = new THREE.Vector3()
  private disposed = false
  private loadId = 0

  constructor(canvas: HTMLCanvasElement) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true })
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    this.renderer.outputColorSpace = THREE.SRGBColorSpace
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping
    this.renderer.toneMappingExposure = 1.0
    this.renderer.setClearColor(0x000000, 0)

    // Soft image-based light plus a key and a rim light.
    const pmrem = new THREE.PMREMGenerator(this.renderer)
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
    this.scene.environmentIntensity = 0.55
    pmrem.dispose()
    const key = new THREE.DirectionalLight(0xfff4e8, 1.6)
    key.position.set(-1.2, 2.6, 2.4)
    const fill = new THREE.DirectionalLight(0xe8f0ff, 0.5)
    fill.position.set(1.8, 1.6, 1.8)
    const rim = new THREE.DirectionalLight(0xffffff, 0.9)
    rim.position.set(0.4, 2.2, -2)
    this.scene.add(key, fill, rim, new THREE.HemisphereLight(0xffffff, 0x6b6f78, 0.35))
  }

  /** Load (or switch) the avatar. Resolves with the new avatar's body landmarks. */
  async loadAvatar(id: AvatarId): Promise<Body> {
    const my = ++this.loadId
    const avatar = await SkinnedAvatar.load(id)
    if (this.disposed || my !== this.loadId) throw new Error('superseded')
    if (this.avatar) {
      this.scene.remove(this.avatar.root)
      disposeTree(this.avatar.root)
    }
    this.avatar = avatar
    this.scene.add(avatar.root)
    this.updateCamera(1)
    return avatar.body
  }

  setPose(p: BodyPose) { this.avatar?.applyPose(p) }

  setView(v: AvatarView, snap = false) {
    this.view = v
    if (snap) this.updateCamera(1)
  }

  orbit(dYaw: number, dPitch: number) {
    this.yaw = THREE.MathUtils.clamp(this.yaw + dYaw, -1.2, 1.2)
    this.pitch = THREE.MathUtils.clamp(this.pitch + dPitch, -0.45, 0.5)
  }

  resetOrbit() { this.yaw = 0; this.pitch = 0 }

  resize(w: number, h: number) {
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / Math.max(1, h)
    this.camera.updateProjectionMatrix()
  }

  private updateCamera(k: number) {
    const body = this.avatar?.body
    const hand = this.view === 'hand'
    if (body) {
      if (hand) this.desired.copy(body.spell).add(new THREE.Vector3(0.04, -0.03, -0.08))
      else this.desired.set(0, (body.locs.chest.p.y + body.locs.forehead.p.y) / 2 - 0.06, 0.02)
    } else this.desired.set(0, 1.32, 0)
    const narrow = this.camera.aspect < 0.8 ? 1.3 : 1
    const dist = (hand ? 0.85 : 1.7) * narrow
    this.camTarget.lerp(this.desired, k)
    this.camDist += (dist - this.camDist) * k
    const p = this.pitch + 0.03
    this.camera.position.set(
      this.camTarget.x + this.camDist * Math.sin(this.yaw) * Math.cos(p),
      this.camTarget.y + this.camDist * Math.sin(p),
      this.camTarget.z + this.camDist * Math.cos(this.yaw) * Math.cos(p),
    )
    this.camera.lookAt(this.camTarget)
  }

  /** Advance idle life and draw. `calm` = reduced motion (no blinking, instant camera). */
  render(dt: number, calm: boolean) {
    this.avatar?.idle(dt, calm)
    this.updateCamera(calm ? 1 : 1 - Math.exp(-dt * 7))
    this.renderer.render(this.scene, this.camera)
  }

  dispose() {
    this.disposed = true
    if (this.avatar) disposeTree(this.avatar.root)
    this.scene.environment?.dispose()
    this.renderer.dispose()
  }
}

function disposeTree(root: THREE.Object3D) {
  root.traverse(o => {
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    m.geometry.dispose()
    for (const mat of [m.material].flat() as THREE.MeshStandardMaterial[]) {
      for (const tex of [mat.map, mat.normalMap, mat.alphaMap]) tex?.dispose()
      mat.dispose()
    }
  })
}
