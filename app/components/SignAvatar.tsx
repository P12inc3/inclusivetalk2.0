'use client'

import { useEffect, useRef, useState } from 'react'
import { AvatarScene, type AvatarView } from '../sign/avatarScene'
import type { Body, AvatarId } from '../sign/skinnedAvatar'
import { type Cursor, type Timeline, restPose, sampleTimeline } from '../sign/timeline'
import { type BodyPose, clonePose } from '../sign/pose'
import { prefersReducedMotion } from '../constants'

export interface SignAvatarProps {
  avatar: AvatarId
  /** Built for the current avatar's body (null while it loads). */
  timeline: Timeline | null
  playing: boolean
  speed: number
  /** Repeat the content (without returning to rest between rounds). */
  loop: boolean
  view: AvatarView
  /** Change to restart playback from the beginning. */
  restartKey: number
  /** Jump to a token / letter — change `key` to trigger. */
  seek?: Cursor & { key: number }
  onReady: (body: Body) => void
  onCursor?: (c: Cursor) => void
  onEnd?: () => void
  label: string
  messages?: { loading: string; error: string }
}

export default function SignAvatar(props: SignAvatarProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const sceneRef = useRef<AvatarScene | null>(null)
  const bodyRef = useRef<Body | null>(null)
  const propsRef = useRef(props)
  const timeRef = useRef(0)
  const wrapRef = useRef<BodyPose | null>(null)
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')

  useEffect(() => { propsRef.current = props })

  useEffect(() => {
    timeRef.current = 0
    wrapRef.current = null
  }, [props.timeline, props.restartKey])

  const seekKey = props.seek?.key
  useEffect(() => {
    const s = propsRef.current.seek
    const tl = propsRef.current.timeline
    if (!s || !tl) return
    const clip = tl.clips.find(c => c.token === s.token && (s.letter === -1 || c.letter === s.letter))
    if (clip) { timeRef.current = clip.arrive; wrapRef.current = null }
  }, [seekKey])

  useEffect(() => { sceneRef.current?.setView(props.view) }, [props.view])

  // Load / switch avatar.
  useEffect(() => {
    const scene = sceneRef.current
    if (!scene) return
    let cancelled = false
    setStatus('loading')
    scene.loadAvatar(props.avatar).then(
      body => { if (!cancelled) { bodyRef.current = body; setStatus('ready'); propsRef.current.onReady(body) } },
      err => { if (!cancelled && err?.message !== 'superseded') setStatus('error') },
    )
    return () => { cancelled = true }
  }, [props.avatar])

  // Scene lifecycle and render loop.
  useEffect(() => {
    const canvas = canvasRef.current!
    let scene: AvatarScene
    try {
      scene = new AvatarScene(canvas)
    } catch {
      queueMicrotask(() => setStatus('error'))
      return
    }
    sceneRef.current = scene
    scene.setView(propsRef.current.view, true)
    scene.loadAvatar(propsRef.current.avatar).then(
      body => { bodyRef.current = body; setStatus('ready'); propsRef.current.onReady(body) },
      err => { if (err?.message !== 'superseded') setStatus('error') },
    )

    const ro = new ResizeObserver(([e]) => scene.resize(e.contentRect.width, e.contentRect.height))
    ro.observe(canvas)

    let pose: BodyPose | null = null
    let raf = 0
    let last = performance.now()
    let lastCursor = ''
    let ended = false

    const frame = (now: number) => {
      const dt = Math.min(0.1, (now - last) / 1000)
      last = now
      const p = propsRef.current
      const body = bodyRef.current
      const tl = p.timeline
      if (body && tl) {
        pose ??= restPose(body)
        if (p.playing && tl.clips.length) {
          timeRef.current += dt * p.speed
          if (p.loop && timeRef.current > tl.contentEnd) {
            const endPose = clonePose(pose)
            sampleTimeline(tl, tl.contentEnd, body, endPose)
            wrapRef.current = endPose
            timeRef.current = tl.clips[0].start
          }
          if (!p.loop && timeRef.current >= tl.duration) {
            timeRef.current = tl.duration
            if (!ended) { ended = true; p.onEnd?.() }
          } else ended = false
        }
        const t = timeRef.current
        const wrap = wrapRef.current && t < (tl.clips[0]?.arrive ?? 0) ? wrapRef.current : undefined
        const cur = sampleTimeline(tl, t, body, pose, wrap)
        const key = `${cur.token}:${cur.letter}`
        if (key !== lastCursor) { lastCursor = key; p.onCursor?.(cur) }
        scene.setPose(pose)
      }
      scene.render(dt, prefersReducedMotion())
      raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)

    // Drag to look around the avatar.
    let drag: { x: number; y: number } | null = null
    const down = (e: PointerEvent) => { drag = { x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId) }
    const move = (e: PointerEvent) => {
      if (!drag) return
      scene.orbit(-(e.clientX - drag.x) * 0.008, (e.clientY - drag.y) * 0.006)
      drag = { x: e.clientX, y: e.clientY }
    }
    const up = () => { drag = null }
    const key = (e: KeyboardEvent) => {
      const step = 0.15
      if (e.key === 'ArrowLeft') scene.orbit(step, 0)
      else if (e.key === 'ArrowRight') scene.orbit(-step, 0)
      else if (e.key === 'ArrowUp') scene.orbit(0, step)
      else if (e.key === 'ArrowDown') scene.orbit(0, -step)
      else if (e.key === '0' || e.key === 'Home') scene.resetOrbit()
      else return
      e.preventDefault()
    }
    const dbl = () => scene.resetOrbit()
    canvas.addEventListener('pointerdown', down)
    canvas.addEventListener('pointermove', move)
    canvas.addEventListener('pointerup', up)
    canvas.addEventListener('pointercancel', up)
    canvas.addEventListener('keydown', key)
    canvas.addEventListener('dblclick', dbl)

    return () => {
      cancelAnimationFrame(raf)
      ro.disconnect()
      canvas.removeEventListener('pointerdown', down)
      canvas.removeEventListener('pointermove', move)
      canvas.removeEventListener('pointerup', up)
      canvas.removeEventListener('pointercancel', up)
      canvas.removeEventListener('keydown', key)
      canvas.removeEventListener('dblclick', dbl)
      scene.dispose()
      sceneRef.current = null
    }
  }, [])

  return (
    <div className="relative w-full h-full">
      <canvas
        ref={canvasRef}
        role="img"
        aria-label={props.label}
        tabIndex={0}
        aria-keyshortcuts="ArrowLeft ArrowRight ArrowUp ArrowDown 0"
        className="block w-full h-full touch-none cursor-grab active:cursor-grabbing rounded-2xl"
      >
        {props.messages?.error ?? '3D-аватар недоступен: браузер не поддерживает WebGL.'}
      </canvas>
      {status !== 'ready' && (
        <p role="status" className="absolute inset-0 flex items-center justify-center text-center px-6 text-lg font-medium text-gray-800">
          {status === 'loading'
            ? props.messages?.loading ?? 'Загружаем аватар…'
            : props.messages?.error ?? 'Не удалось показать 3D-аватар. Обновите страницу или попробуйте другой браузер.'}
        </p>
      )}
    </div>
  )
}
