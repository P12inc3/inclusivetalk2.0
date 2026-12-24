import Fastify, { type FastifyRequest, type FastifyReply } from 'fastify'
import cors from '@fastify/cors'
import websocketPlugin from '@fastify/websocket'
import { WebSocket } from 'ws'
import { createHash, randomUUID } from 'node:crypto'
import {
  appendCaption, createLesson, editCaption, findCaption, findParticipantLesson, finishLesson,
  grantDownload, lectureText, openArchive, closeArchive, maintainArchive, recentCaptions, type Caption,
} from './lessonArchive.js'
import { correctionAvailable, suggestCorrection } from './captionSuggestions.js'
import { defaultCaptionGlossary, glossarySuggestion, lessonGlossary, parseCaptionGlossary } from './captionGlossary.js'
import { exportLecture, lectureFormats } from './lectureExport.js'

// ── Constants ─────────────────────────────────────────────────────────────────

const GRACE_PERIOD_MS = 60_000       // 60 s before room is closed after teacher disconnect
const HEARTBEAT_INTERVAL_MS = 30_000 // ping all sockets every 30 s
const MAX_TRANSCRIPT_LEN = 3_000
const VALID_SIGNALS = ['confused', 'repeat', 'slow', 'question', 'understood']
const VALID_LANGUAGES = ['ru', 'kk', 'en'] as const
type CaptionLanguage = typeof VALID_LANGUAGES[number]
type RoomLanguage = CaptionLanguage | 'mixed'

// ── Room state ────────────────────────────────────────────────────────────────

interface Student {
  id: string
  name: string
  socket: WebSocket
  joinedAt: number
}

interface Feedback {
  message?: Record<string, unknown>
  status: 'pending' | 'delivered' | 'seen' | 'cancelled'
}

interface Room {
  feedback: Map<string, Feedback>
  lessonId: string
  teacher: WebSocket | null
  teacherToken: string
  gracePeriodTimer: ReturnType<typeof setTimeout> | null
  students: Map<string, Student>
  language: RoomLanguage
  micOn: boolean
  aiEnabled: boolean
  aiBusy: boolean
  glossary: ReturnType<typeof lessonGlossary>
}

interface SocketMeta {
  code: string
  role: 'teacher' | 'student'
  name?: string
  studentId?: string
}

const rooms = new Map<string, Room>()
const socketMeta = new Map<WebSocket, SocketMeta>()
const isAlive = new WeakMap<WebSocket, boolean>()

// ── Helpers ───────────────────────────────────────────────────────────────────

function send(socket: WebSocket, msg: object): void {
  if (socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify(msg))
  }
}

function broadcastStudents(room: Room, msg: object): void {
  for (const student of room.students.values()) send(student.socket, msg)
}

// Preserve wire order through async writes, including disconnects and end markers.
// A slow write in one room does not block other rooms.
const queues = new Map<string, Promise<void>>()
function enqueue(code: string, job: () => Promise<void> | void, failure: () => void) {
  const previous = queues.get(code) ?? Promise.resolve()
  const next = previous.then(job).catch(failure).finally(() => {
    if (queues.get(code) === next) queues.delete(code)
  })
  queues.set(code, next)
}

async function closeRoom(code: string, reason: 'ended_by_teacher' | 'teacher_timeout'): Promise<void> {
  const room = rooms.get(code)
  if (!room) return
  const expiresAt = await finishLesson(room.lessonId, reason === 'teacher_timeout')
  if (room.gracePeriodTimer) clearTimeout(room.gracePeriodTimer)
  broadcastStudents(room, { type: 'room_closed', reason, expiresAt })
  rooms.delete(code)
  for (const { socket } of room.students.values()) {
    socketMeta.delete(socket)
    socket.close()
  }
  app.log.info('Room closed')
}

async function reviewCaption(code: string, room: Room, caption: Caption): Promise<void> {
  const { combined, topic } = room.glossary
  const dictionaryText = glossarySuggestion(combined, caption.text)
  if (dictionaryText && dictionaryText.length <= MAX_TRANSCRIPT_LEN && room.teacher) {
    send(room.teacher, {
      type: 'caption_suggestion', id: caption.id, version: caption.version, source: 'glossary', text: dictionaryText,
    })
    return
  }
  if (!room.aiEnabled || room.aiBusy) return
  room.aiBusy = true
  try {
    const previous = (await recentCaptions(room.lessonId, 4)).filter(line => line.seq < caption.seq)
    const text = await suggestCorrection(caption, previous, combined.terms, topic)
    if (text && rooms.get(code) === room && room.aiEnabled && room.teacher
      && (await findCaption(room.lessonId, caption.id))?.version === caption.version) {
      send(room.teacher, { type: 'caption_suggestion', id: caption.id, version: caption.version, source: 'ai', text })
    }
  } finally {
    room.aiBusy = false
  }
}

/** Client-generated id of a signal/question/gesture (for "Undo" and "Seen"); short printable string or ''. */
function toFeedbackId(raw: unknown): string {
  const id = String(raw ?? '')
  return /^[\w-]{1,64}$/.test(id) ? id : ''
}

function toLang(raw: string): CaptionLanguage {
  return (VALID_LANGUAGES as readonly string[]).includes(raw)
    ? (raw as CaptionLanguage)
    : 'ru'
}

function roomLanguage(value: unknown): RoomLanguage {
  return value === 'mixed' ? 'mixed' : toLang(String(value ?? ''))
}

// ── Server ────────────────────────────────────────────────────────────────────

const app = Fastify({ logger: { level: 'info' }, disableRequestLogging: true })

try {
  await openArchive()
} catch {
  app.log.error('Cannot open lesson archive. Check database configuration and connectivity.')
  process.exit(1)
}

await app.register(cors, { origin: true })
await app.register(websocketPlugin)

app.get('/', async () => ({ status: 'ok', rooms: rooms.size }))

type LessonRequest = FastifyRequest<{ Params: { lessonId: string }; Querystring: { format?: unknown } }>
async function handleLesson(request: LessonRequest, reply: FastifyReply, statusOnly: boolean) {
  const token = request.headers.authorization?.match(/^Bearer ([\w-]{43})$/i)?.[1]
  const { lessonId } = request.params
  const lesson = token ? await findParticipantLesson(lessonId, token) : undefined
  reply.header('Cache-Control', 'private, no-store')
  if (!lesson) return reply.code(404).send({ code: 'lecture_unavailable' })
  if (statusOnly) return lesson
  if (lesson.expiresAt === null) return reply.code(409).send({ code: 'lesson_active' })

  const format = request.query.format === undefined ? 'txt' : request.query.format
  if (format !== 'txt' && format !== 'docx' && format !== 'pdf') {
    return reply.code(400).send({ code: 'unsupported_format' })
  }
  const file = await exportLecture(await lectureText(lessonId), format)
  return reply
    .type(lectureFormats[format])
    .header('X-Content-Type-Options', 'nosniff')
    .header('Content-Disposition', 'attachment; filename="InclusiveTalk-' + lessonId + '.' + format + '"')
    .send(file)
}

for (const resource of ['status', 'transcript']) {
  app.get('/lessons/:lessonId/' + resource, async (request: LessonRequest, reply) => {
    try {
      return await handleLesson(request, reply, resource === 'status')
    } catch {
      app.log.error('Lecture request failed')
      return reply.code(503).send({ code: 'archive_unavailable' })
    }
  })
}

app.get('/ws', { websocket: true }, (socket: WebSocket) => {
  isAlive.set(socket, true)
  socket.on('pong', () => isAlive.set(socket, true))

  let queueCode: string | undefined
  let failed = false
  function fail() {
    failed = true
    socket.close(1011, 'Message processing failed')
  }
  socket.on('message', (raw) => {
    let msg: Record<string, unknown>
    try {
      msg = JSON.parse(raw.toString())
      if (!msg || typeof msg !== 'object') return
    } catch { return fail() }
    if (!queueCode) {
      if (msg.type !== 'register') return
      const code = String(msg.code ?? '')
      if (!/^\d{6}$/.test(code)) {
        send(socket, { type: 'error', code: 'room_not_found', message: 'Неверный код урока' })
        socket.close()
        return
      }
      queueCode = code
    }
    const code = queueCode
    enqueue(code, async () => {
      // A failed write must not be followed by an end_lesson from this socket.
      // The teacher will reconnect and replay unacknowledged captions.
      if (failed) return
      if (msg.type === 'register') {
        const role = String(msg.role ?? '')
        if (socketMeta.has(socket) || String(msg.code) !== code || socket.readyState !== WebSocket.OPEN) return

        if (role === 'teacher') {
          const language = roomLanguage(msg.language)
          const existingRoom = rooms.get(code)

          if (!existingRoom) {
            if (msg.token) {
              send(socket, { type: 'error', code: 'lesson_expired', message: 'Этот урок уже завершён. Начните новый урок.' })
              socket.close()
              return
            }
            // New room — generate token
            const teacherToken = randomUUID()
            rooms.set(code, {
              lessonId: await createLesson(),
              teacher: null,
              teacherToken,
              gracePeriodTimer: null,
              micOn: true,
              aiEnabled: false,
              aiBusy: false,
              glossary: lessonGlossary(msg.subject, msg.topic, parseCaptionGlossary(msg.glossary) ?? defaultCaptionGlossary),
              students: new Map<string, Student>(),
              feedback: new Map(),
              language,
            })
            app.log.info('Room created')
          } else {
            // Existing room — validate token
            const providedToken = String(msg.token ?? '')
            if (providedToken !== existingRoom.teacherToken) {
              send(socket, { type: 'error', code: 'room_taken', message: 'Комната уже занята' })
              socket.close()
              return
            }
            // Cancel grace period if active
            if (existingRoom.gracePeriodTimer) {
              clearTimeout(existingRoom.gracePeriodTimer)
              existingRoom.gracePeriodTimer = null
            }
            existingRoom.language = language
          }

          const room = rooms.get(code)!
          const isReconnect = room.teacher === null && existingRoom !== undefined
          room.teacher?.close()
          room.teacher = socket
          socketMeta.set(socket, { code, role: 'teacher' })

          const studentsList = Array.from(room.students.values()).map(s => ({
            studentId: s.id,
            name: s.name,
            joinedAt: s.joinedAt,
          }))
          send(socket, {
            type: 'registered', students: studentsList, teacherToken: room.teacherToken,
            captions: await recentCaptions(room.lessonId), aiAvailable: correctionAvailable, aiEnabled: room.aiEnabled,
            glossary: room.glossary.combined.source,
            subject: room.glossary.subject, topic: room.glossary.topic, subjectTerms: room.glossary.subjectTerms,
          })

          // A resumed tab can still display an item cancelled during the outage.
          // Replay the cancellation as well as pending and unread messages.
          for (const [key, item] of room.feedback) {
            if (item.message) send(socket, item.message)
            else if (item.status === 'cancelled') {
              const [studentId, signalId] = key.split(':')
              send(socket, { type: 'signal_cancelled', studentId, signalId })
            }
          }
          if (isReconnect) {
            broadcastStudents(room, { type: 'teacher_reconnected' })
            app.log.info('Teacher reconnected, grace period cancelled')
          } else {
            app.log.info('Teacher registered room')
          }

        } else if (role === 'student') {
          const room = rooms.get(code)
          const resuming = typeof msg.lessonId === 'string' || typeof msg.downloadToken === 'string'
          const token = typeof msg.downloadToken === 'string' ? msg.downloadToken : ''
          const previous = typeof msg.lessonId === 'string' ? await findParticipantLesson(msg.lessonId, token) : undefined
          if (previous?.expiresAt != null) {
            send(socket, { type: 'room_closed', expiresAt: previous.expiresAt, reason: previous.interrupted ? 'teacher_timeout' : 'ended_by_teacher' })
            socket.close()
            return
          }
          if (!room || (resuming && (msg.lessonId !== room.lessonId || !previous))) {
            send(socket, { type: 'error', code: 'room_not_found', message: 'Комната не найдена' })
            socket.close()
            return
          }
          const name = String(msg.name ?? '').trim()
          if (!name || name.length > 50) {
            send(socket, { type: 'error', code: 'name_required', message: 'Имя обязательно' })
            socket.close()
            return
          }
          const downloadToken = resuming ? token : await grantDownload(room.lessonId)
          // A verified participant keeps the same inbox across socket replacements.
          const studentId = createHash('sha256').update('student:' + downloadToken).digest('hex')
          const old = room.students.get(studentId)
          if (old) {
            socketMeta.delete(old.socket)
            old.socket.close()
          }
          const joinedAt = Date.now()
          const student: Student = { id: studentId, name, socket, joinedAt }
          room.students.set(studentId, student)
          socketMeta.set(socket, { code, role: 'student', name, studentId })
          send(socket, {
            type: 'joined', studentId, language: room.language, micOn: room.micOn,
            lessonId: room.lessonId, downloadToken, teacherConnected: room.teacher !== null,
            captions: await recentCaptions(room.lessonId),
          })

          if (Array.isArray(msg.awaiting)) {
            for (const rawId of msg.awaiting) {
              const feedbackId = toFeedbackId(rawId)
              if (room.feedback.get(studentId + ':' + feedbackId)?.status === 'seen') {
                send(socket, { type: 'acknowledged', feedbackId })
              }
            }
          }
          if (room.teacher) {
            if (!old) send(room.teacher, { type: 'student_joined', studentId, name, joinedAt })
          } else {
            // Teacher is temporarily disconnected
            send(socket, { type: 'teacher_disconnected' })
          }
          app.log.info('Student joined room')
        }

      // ── transcript (teacher → students) ─────────────────────────────────
      } else if (msg.type === 'end_lesson') {
        // ── end_lesson (teacher): close the room right away, no grace period
        const meta = socketMeta.get(socket)
        if (!meta || meta.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        await closeRoom(meta.code, 'ended_by_teacher')
        socketMeta.delete(socket)
        send(socket, { type: 'lesson_ended' })
        socket.close()

      } else if (msg.type === 'received' || msg.type === 'ack' || msg.type === 'clear_feedback') {
        const meta = socketMeta.get(socket)
        if (meta?.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        if (msg.type === 'clear_feedback') {
          for (const item of room.feedback.values()) {
            if (item.status === 'delivered') item.message = undefined
          }
          return
        }
        const feedbackId = toFeedbackId(msg.feedbackId)
        const studentId = String(msg.studentId ?? '')
        const item = room.feedback.get(studentId + ':' + feedbackId)
        if (!item || item.status === 'cancelled') return
        if (msg.type === 'ack') {
          item.status = 'seen'
          item.message = undefined
          send(socket, { type: 'ack_confirmed', studentId, feedbackId })
        } else if (item.status === 'pending') {
          item.status = 'delivered'
        }
        const student = room.students.get(studentId)
        if (student) send(student.socket, { type: item.status === 'seen' ? 'acknowledged' : 'delivered', feedbackId })

      } else if (msg.type === 'language') {
        // ── language (teacher → students): lesson language switched mid-lesson
        const meta = socketMeta.get(socket)
        if (!meta || meta.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        const language = roomLanguage(msg.language)
        if (language === room.language) return
        room.language = language
        broadcastStudents(room, { type: 'lesson_language', language })
        app.log.info('Lesson language changed')

      } else if (msg.type === 'mic') {
        // ── mic (teacher → students): teacher paused / resumed the microphone
        const meta = socketMeta.get(socket)
        if (!meta || meta.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        const on = msg.on === true
        if (room.micOn === on) return
        room.micOn = on
        broadcastStudents(room, { type: 'teacher_mic', on })
        app.log.info('Teacher microphone toggled')

      } else if (msg.type === 'transcript') {
        const meta = socketMeta.get(socket)
        if (!meta || meta.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        const text = String(msg.text ?? '').trim()
        // Older clients don't supply an id or a language per phrase.
        const id = toFeedbackId(msg.id) || randomUUID()
        if (!text || text.length > MAX_TRANSCRIPT_LEN) return
        const { caption, inserted } = await appendCaption(room.lessonId, id, text, toLang(String(msg.lang ?? room.language)))
        send(socket, { type: 'caption', caption })
        if (inserted) {
          broadcastStudents(room, { type: 'transcript', ...caption })
          void reviewCaption(meta.code, room, caption).catch(() => app.log.warn('Caption review failed'))
        }

      } else if (msg.type === 'caption_edit') {
        const meta = socketMeta.get(socket)
        if (meta?.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        const id = toFeedbackId(msg.id)
        const text = typeof msg.text === 'string' ? msg.text.trim() : ''
        if (!id || !text || text.length > MAX_TRANSCRIPT_LEN || typeof msg.version !== 'number'
          || !Number.isSafeInteger(msg.version) || msg.version < 1) return
        const edited = await editCaption(room.lessonId, id, msg.version, text)
        const caption = edited ?? await findCaption(room.lessonId, id)
        send(socket, { type: edited ? 'caption' : 'caption_conflict', id, caption })
        if (edited && caption) broadcastStudents(room, { type: 'caption_updated', caption })

      } else if (msg.type === 'caption_ai') {
        const meta = socketMeta.get(socket)
        if (meta?.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        room.aiEnabled = correctionAvailable && msg.enabled === true
        send(socket, { type: 'caption_ai', enabled: room.aiEnabled })

      } else if (msg.type === 'caption_glossary') {
        const meta = socketMeta.get(socket)
        if (meta?.role !== 'teacher') return
        const room = rooms.get(meta.code)
        if (!room || room.teacher !== socket) return
        const glossary = parseCaptionGlossary(msg.glossary)
        if (!glossary) {
          send(socket, { type: 'caption_glossary', error: true })
          return
        }
        room.glossary = lessonGlossary(room.glossary.subject, room.glossary.topic, glossary)
        send(socket, { type: 'caption_glossary', glossary: glossary.source })

      } else if (msg.type === 'signal' || msg.type === 'question' || msg.type === 'gesture' || msg.type === 'signal_cancel') {
        const meta = socketMeta.get(socket)
        if (meta?.role !== 'student' || !meta.studentId) return
        const room = rooms.get(meta.code)
        if (!room || room.students.get(meta.studentId)?.socket !== socket) return
        const studentId = meta.studentId
        const feedbackId = toFeedbackId(msg.signalId ?? msg.feedbackId)
        if (!feedbackId) return
        const key = studentId + ':' + feedbackId
        const existing = room.feedback.get(key)
        if (msg.type === 'signal_cancel') {
          if (existing?.status === 'seen') {
            send(socket, { type: 'acknowledged', feedbackId })
            return
          }
          if (existing?.message?.type === 'signal') {
            room.feedback.set(key, { status: 'cancelled' })
            if (room.teacher) send(room.teacher, { type: 'signal_cancelled', signalId: feedbackId, studentId })
          }
          send(socket, { type: 'cancel_confirmed', feedbackId })
          return
        }
        if (existing) {
          // Replaying an unconfirmed send must never produce a duplicate question.
          if (existing.status === 'delivered' || existing.status === 'seen') {
            send(socket, { type: existing.status === 'seen' ? 'acknowledged' : 'delivered', feedbackId })
          }
          return
        }
        const message: Record<string, unknown> = {
          type: msg.type, studentId, name: meta.name, timestamp: Date.now(), feedbackId,
        }
        if (msg.type === 'signal') {
          if (!VALID_SIGNALS.includes(String(msg.signalType))) return
          message.signalId = feedbackId
          message.signalType = String(msg.signalType)
        } else if (msg.type === 'question') {
          const text = String(msg.text ?? '').trim()
          if (!text || text.length > 500) return
          message.text = text
        } else {
          const letter = String(msg.letter ?? '').trim()
          if (!letter || letter.length > 32) return
          message.letter = letter
        }
        if (room.feedback.size >= 5000) {
          const disposable = Array.from(room.feedback).find(([, item]) => !item.message)
          if (!disposable) {
            send(socket, { type: 'feedback_full', feedbackId })
            return
          }
          room.feedback.delete(disposable[0])
        }
        room.feedback.set(key, { status: 'pending', message })
        if (room.teacher) send(room.teacher, message)
      }
    }, fail)
  })

  socket.on('close', () => {
    if (queueCode) enqueue(queueCode, onClose, () => app.log.error('Disconnect processing failed'))
  })

  function onClose() {
    const meta = socketMeta.get(socket)
    if (!meta) return
    socketMeta.delete(socket)

    const room = rooms.get(meta.code)
    if (!room) return

    if (meta.role === 'teacher') {
      // Only start grace period if this socket is still the active teacher
      if (room.teacher !== socket) return
      room.teacher = null
      broadcastStudents(room, { type: 'teacher_disconnected' })
      const expire = () => enqueue(meta.code, async () => {
        if (rooms.get(meta.code) === room && !room.teacher) await closeRoom(meta.code, 'teacher_timeout')
      }, () => {
        app.log.warn('Retrying lesson close')
        room.gracePeriodTimer = setTimeout(expire, 5000)
      })
      room.gracePeriodTimer = setTimeout(expire, GRACE_PERIOD_MS)
      app.log.info('Teacher disconnected, grace period started')
    } else {
      if (meta.studentId) room.students.delete(meta.studentId)
      if (room.teacher) {
        send(room.teacher, { type: 'student_left', studentId: meta.studentId, name: meta.name })
      }
      app.log.info('Student left room')
    }
  }
})

// ── Start ─────────────────────────────────────────────────────────────────────

const port = process.env.PORT ? Number(process.env.PORT) : 3001
await app.listen({ port, host: '0.0.0.0' })

// ── Heartbeat ─────────────────────────────────────────────────────────────────

const wss = app.websocketServer
const heartbeatInterval = setInterval(() => {
  void maintainArchive(rooms.size > 0).catch(() => app.log.warn('Lecture archive maintenance failed'))
  wss.clients.forEach((ws: WebSocket) => {
    if (isAlive.get(ws) === false) {
      ws.terminate()
      return
    }
    isAlive.set(ws, false)
    ws.ping()
  })
}, HEARTBEAT_INTERVAL_MS)

wss.on('close', () => clearInterval(heartbeatInterval))

// ── Graceful shutdown ─────────────────────────────────────────────────────────
// Hosting platforms send SIGTERM on every redeploy: close sockets cleanly so
// clients see a normal disconnect and reconnect to the new instance.
for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.once(signal, () => {
    app.log.info({ signal }, 'Shutting down')
    clearInterval(heartbeatInterval)
    void (async () => {
      for (const ws of wss.clients) ws.close(1001, 'Server restarting')
      await app.close()
      await Promise.all(queues.values())
      await closeArchive()
    })().then(() => process.exit(0), () => process.exit(1))
  })
}
