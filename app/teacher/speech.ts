import type { Lang, LessonLanguage } from '../constants'

export type MicError = 'denied' | 'speechDenied' | 'noMic' | 'speechFailed' | 'k5Unavailable' | 'k5Busy' | 'k5Unsupported'

interface Callbacks {
  ready(): void
  draft(text: string): void
  final(text: string, lang: Lang): void
  error(reason: MicError): void
}

export interface SpeechSession {
  finish(): Promise<void>
  abort(): void
}

const locales = { ru: 'ru-RU', kk: 'kk-KZ', en: 'en-US' }

export function supportsMixedHost() {
  return typeof window !== 'undefined' && ['http://localhost:3000', 'http://127.0.0.1:3000'].includes(location.origin)
}

export function startSpeech(mode: LessonLanguage, cb: Callbacks): SpeechSession {
  if (mode === 'mixed') return startK5(cb)
  const SpeechAPI = window.SpeechRecognition ?? window.webkitSpeechRecognition
  if (!SpeechAPI) throw new Error('Speech recognition unavailable')
  const r = new SpeechAPI()
  r.lang = locales[mode]
  r.continuous = true
  r.interimResults = true
  let stopping = false
  let done: () => void
  const finished = new Promise<void>(resolve => { done = resolve })
  let timer: ReturnType<typeof setTimeout>
  const abort = () => {
    clearTimeout(timer)
    r.onend = r.onresult = r.onerror = null
    try { r.abort() } catch { /* already inactive */ }
    done()
  }
  r.onresult = event => {
    let draft = ''
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const text = event.results[i][0].transcript.trim()
      if (event.results[i].isFinal) cb.final(text, mode)
      else draft += text + ' '
    }
    cb.draft(draft.trim())
  }
  r.onerror = event => {
    if (stopping || event.error === 'no-speech' || event.error === 'aborted') return
    const problems: Record<string, MicError> = {
      'not-allowed': 'denied', 'service-not-allowed': 'speechDenied', 'audio-capture': 'noMic',
    }
    cb.error(problems[event.error] ?? 'speechFailed')
  }
  r.onend = () => {
    if (stopping) return abort()
    try { r.start() } catch { cb.error('speechFailed') }
  }
  r.start()
  return {
    abort,
    finish() {
      if (!stopping) {
        stopping = true
        timer = setTimeout(abort, 2000)
        try { r.stop() } catch { abort() }
      }
      return finished
    },
  }
}

// K5 doesn't label individual words. Choose a default for screen readers and the
// sign player without translating or rewriting the mixed caption.
function captionLang(text: string): Lang {
  return /[әғқңөұүһі]/iu.test(text) || /(?:^|\s)(мен|біз|сен|ол|және|бар|осы|бала|сабақ|жасаймыз)(?:\s|$)/iu.test(text) ? 'kk' : 'ru'
}

function startK5(cb: Callbacks): SpeechSession {
  if (!supportsMixedHost() || !navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode) {
    throw new Error('K5 needs a local secure origin and AudioWorklet')
  }
  const ws = new WebSocket('ws://127.0.0.1:8765/k5')
  let context: AudioContext | undefined
  let stream: MediaStream | undefined
  let recorder: AudioWorkletNode | undefined
  let stopping = false
  let closed = false
  let done: () => void
  const finished = new Promise<void>(resolve => { done = resolve })
  let timer = setTimeout(() => fail('k5Unavailable'), 6000)

  function releaseMic() {
    stream?.getTracks().forEach(track => track.stop())
    recorder?.disconnect()
    if (context && context.state !== 'closed') void context.close()
    stream = undefined
    recorder = undefined
  }

  function abort() {
    if (closed) return
    closed = true
    clearTimeout(timer)
    releaseMic()
    ws.close()
    done()
  }

  function fail(reason: MicError) {
    if (closed) return
    abort()
    cb.error(reason)
  }

  async function openMic() {
    clearTimeout(timer)
    try {
      context = new AudioContext({ sampleRate: 16000 })
      if (context.sampleRate !== 16000) return fail('k5Unsupported')
      const input = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      })
      if (closed || stopping) {
        input.getTracks().forEach(track => track.stop())
        return
      }
      stream = input
      input.getAudioTracks()[0].onended = () => fail('noMic')
      // Permission can take as long as the teacher needs. Once granted, don't
      // hold the mic indefinitely if the worklet or audio context fails to start.
      timer = setTimeout(() => fail('k5Unsupported'), 8000)
      await context.audioWorklet.addModule('/k5-microphone.js')
      if (closed || stopping) return
      await context.resume()
      if (closed || stopping) return
      const source = context.createMediaStreamSource(input)
      recorder = new AudioWorkletNode(context, 'k5-microphone', { channelCount: 1, channelCountMode: 'explicit' })
      recorder.onprocessorerror = () => fail('k5Unsupported')
      recorder.port.onmessage = ({ data }) => {
        if (closed) return
        if (ws.readyState !== WebSocket.OPEN || ws.bufferedAmount > 160000) return fail('k5Unavailable')
        ws.send(data)
        if (data === 'finish') releaseMic()
      }
      source.connect(recorder).connect(context.destination)
      clearTimeout(timer)
      cb.ready()
    } catch (e) {
      if (e instanceof DOMException && e.name === 'NotAllowedError') fail('denied')
      else if (e instanceof DOMException && ['NotFoundError', 'NotReadableError'].includes(e.name)) fail('noMic')
      else fail('k5Unsupported')
    }
  }

  ws.onclose = event => fail(event.code === 1013 ? 'k5Busy' : 'k5Unavailable')
  ws.onmessage = event => {
    if (closed) return
    try {
      const message = JSON.parse(event.data)
      if (message.type === 'ready' && !context) void openMic()
      else if (message.type === 'done' && stopping) abort()
      else if (typeof message.text === 'string') {
        if (message.type === 'draft') cb.draft(message.text)
        if (message.type === 'final') {
          cb.draft('')
          cb.final(message.text.trim(), captionLang(message.text))
        }
      }
    } catch { fail('k5Unavailable') }
  }
  return {
    abort,
    finish() {
      if (!stopping && !closed) {
        stopping = true
        if (!recorder) abort()
        else {
          timer = setTimeout(() => fail('k5Unavailable'), 10000)
          // Stop hardware capture now. Drain the worklet's last audio before the end marker.
          stream?.getTracks().forEach(track => track.stop())
          recorder.port.postMessage('finish')
        }
      }
      return finished
    },
  }
}
