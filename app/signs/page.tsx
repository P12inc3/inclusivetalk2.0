'use client'

import { useMemo, useState } from 'react'
import SiteHeader from '../components/SiteHeader'
import { useInterfaceLanguage } from '../interfaceLanguage'
import { captionSignLabels } from '../student/captionSigns'
import { signsLabels } from './signsLabels'
import SignAvatar from '../components/SignAvatar'
import { ALPHABETS, type SignLang } from '../sign/alphabets'
import { buildTimeline, type Cursor } from '../sign/timeline'
import { translate, type Token } from '../sign/translate'
import { AVATARS, type AvatarId, type Body } from '../sign/skinnedAvatar'
import type { AvatarView } from '../sign/avatarScene'

const LANGS: SignLang[] = ['rsl', 'ksl', 'asl']
const EXAMPLES: Record<SignLang, string[]> = {
  rsl: ['Привет', 'Спасибо', 'Как дела?', 'Мама и папа', 'Где туалет?', 'Я не понимаю'],
  ksl: ['Сәлем', 'Рахмет', 'Қалыңыз қалай?', 'Ана мен әке', 'Қайда?'],
  asl: ['Hello', 'Thank you', 'How are you?', 'Mother and father', 'Where?'],
}
const SPEEDS = [0.5, 0.75, 1, 1.25]
const MAX_LEN = 80

const choice =
  'it-choice block min-w-11 px-3 py-2 text-center rounded-lg border-2 text-sm font-medium transition-colors border-gray-300 text-gray-800 bg-white dark:bg-gray-900 dark:border-gray-600 dark:text-gray-100 peer-checked:bg-blue-700 peer-checked:border-blue-700 peer-checked:text-white'
const btn =
  'min-h-11 px-4 py-2 rounded-xl border-2 border-gray-300 dark:border-gray-600 text-gray-900 dark:text-gray-100 font-semibold hover:border-blue-700 dark:hover:border-blue-400 transition-colors disabled:opacity-50'

function Radio<T extends string | number>({ name, legend, value, options, onChange }: {
  name: string; legend: string; value: T; options: { value: T; label: string; hint?: string }[]; onChange: (v: T) => void
}) {
  return (
    <fieldset className="min-w-0 max-w-full">
      <legend className="it-text text-sm font-semibold text-gray-800 dark:text-gray-100 mb-2">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map(o => (
          <label key={String(o.value)} className="min-w-0 max-w-full cursor-pointer" title={o.hint}>
            <input type="radio" name={name} className="peer sr-only" checked={value === o.value} onChange={() => onChange(o.value)} />
            <span className={choice}>{o.label}{o.hint && <span className="sr-only"> — {o.hint}</span>}</span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

export default function SignsPage() {
  const uiLang = useInterfaceLanguage()
  const t = signsLabels[uiLang]
  const common = captionSignLabels[uiLang]
  const [avatar, setAvatar] = useState<AvatarId>('aigerim')
  const [body, setBody] = useState<Body | null>(null)
  const [lang, setLang] = useState<SignLang>('rsl')
  const [mode, setMode] = useState<'words' | 'spell'>('words')
  const [draft, setDraft] = useState(EXAMPLES.rsl[0])
  const [text, setText] = useState(EXAMPLES.rsl[0])
  const [playing, setPlaying] = useState(false)
  const [loop, setLoop] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [view, setView] = useState<AvatarView>('body')
  const [restartKey, setRestartKey] = useState(0)
  const [seek, setSeek] = useState<Cursor & { key: number }>()
  const [cursor, setCursor] = useState<Cursor>({ token: -1, letter: -1 })

  const tokens: Token[] = useMemo(() => {
    const t = translate(text, lang)
    return mode === 'spell' ? t.map(x => ({ ...x, kind: 'spell' as const, code: undefined })) : t
  }, [text, lang, mode])
  const timeline = useMemo(() => (body ? buildTimeline(tokens, lang, body) : null), [tokens, lang, body])
  const steps = timeline ? timeline.clips.filter(c => c.token >= 0).map(c => ({ token: c.token, letter: c.letter })) : []
  const stepIdx = steps.findIndex(s => s.token === cursor.token && s.letter === cursor.letter)
  const letters = useMemo(() => new Set(ALPHABETS[lang].map(l => l.ch)), [lang])

  function show(newText: string, opts: { loop?: boolean } = {}) {
    setText(newText)
    setLoop(opts.loop ?? false)
    setRestartKey(k => k + 1)
    setPlaying(true)
  }

  function changeLang(l: SignLang) {
    setLang(l)
    setDraft(EXAMPLES[l][0])
    setText(EXAMPLES[l][0])
    setPlaying(false)
    setRestartKey(k => k + 1)
  }

  function step(dir: 1 | -1) {
    if (!steps.length) return
    const next = stepIdx === -1 ? 0 : Math.min(steps.length - 1, Math.max(0, stepIdx + dir))
    setPlaying(false)
    setSeek({ ...steps[next], key: Date.now() })
  }

  const current = cursor.token >= 0 ? tokens[cursor.token] : undefined
  const caption = !current ? '' : current.kind === 'sign' ? current.text : current.text[cursor.letter]?.toUpperCase() ?? ''
  const signCount = tokens.filter(t => t.kind === 'sign').length

  return (
    <div className="min-h-screen flex flex-col bg-white dark:bg-gray-950">
      <SiteHeader />
      <main id="main" className="flex-1 w-full max-w-6xl mx-auto px-4 py-6 md:py-8">
        <h1 className="it-text text-2xl sm:text-3xl font-bold text-gray-900 dark:text-white">{common.title}</h1>
        <p className="it-muted mt-2 text-gray-700 dark:text-gray-300 max-w-2xl">
          {t.description}
        </p>

        <div className="mt-6 grid grid-cols-1 gap-6 [overflow-wrap:anywhere] lg:grid-cols-[minmax(0,1fr)_380px]">
          {/* ── Avatar ─────────────────────────────────────────── */}
          <section aria-labelledby="avatar-title" className="space-y-4">
            <h2 id="avatar-title" className="sr-only">{common.avatar}</h2>
            <div className="relative h-[min(70vh,600px)] min-h-80 rounded-2xl bg-gradient-to-b from-[#eef1f5] to-[#dfe5ec] dark:from-[#9aa6b6] dark:to-[#7f8b9c]">
              <SignAvatar
                avatar={avatar}
                timeline={timeline}
                playing={playing}
                speed={speed}
                loop={loop}
                view={view}
                restartKey={restartKey}
                seek={seek}
                onReady={setBody}
                onCursor={setCursor}
                onEnd={() => setPlaying(false)}
                label={`${AVATARS[avatar].label} · ${common.languages[lang]} · ${text}`}
                messages={common}
              />
              <div
                aria-hidden="true"
                className="pointer-events-none absolute top-3 right-3 max-w-[60%] truncate rounded-xl bg-white/90 dark:bg-gray-900/90 px-3 py-1 text-center text-3xl font-bold text-gray-900 dark:text-white"
              >
                {caption || '·'}
              </div>
            </div>

            {/* What is shown: signs vs fingerspelled words */}
            <div>
              <p className="sr-only">{t.text}: {text}</p>
              <ul className="flex flex-wrap gap-2" aria-label={t.words}>
                {tokens.map((tok, i) => (
                  <li
                    key={i}
                    className={`rounded-xl border-2 px-2.5 py-1 text-xl font-semibold ${
                      i === cursor.token ? 'border-blue-700 bg-blue-50 dark:bg-blue-950' : 'border-gray-200 dark:border-gray-700'
                    } text-gray-900 dark:text-gray-100`}
                  >
                    {tok.kind === 'sign' ? (
                      <span>
                        {tok.text}
                        <span className="ml-1.5 align-middle rounded-md bg-emerald-700 px-1.5 py-0.5 text-xs font-bold text-white">{t.sign}</span>
                      </span>
                    ) : (
                      <span aria-label={`${tok.text} · ${t.fingerspelled}`}>
                        {[...tok.text].map((ch, li) => (
                          <span
                            key={li}
                            aria-hidden="true"
                            className={
                              !letters.has(ch.toUpperCase()) ? 'text-gray-400 line-through'
                                : i === cursor.token && li === cursor.letter ? 'rounded bg-blue-700 px-0.5 text-white' : ''
                            }
                          >
                            {ch}
                          </span>
                        ))}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
              <p className="it-muted mt-2 text-sm text-gray-700 dark:text-gray-300">
                {mode === 'words'
                  ? t.counts.replace('{signs}', String(signCount)).replace('{letters}', String(tokens.length - signCount))
                  : t.spellInfo}
              </p>
            </div>

            {/* Playback controls */}
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                id="play-toggle"
                disabled={!timeline}
                onClick={() => { if (!playing && cursor.token === -1) setRestartKey(k => k + 1); setPlaying(p => !p) }}
                className="min-h-11 px-5 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold disabled:opacity-60"
              >
                {playing ? common.pause : t.show}
              </button>
              <button type="button" className={btn} disabled={!timeline} onClick={() => { setRestartKey(k => k + 1); setPlaying(true) }}>
                {t.restart}
              </button>
              <button type="button" className={btn} onClick={() => step(-1)} aria-label={t.previous} disabled={!steps.length}>
                {t.back}
              </button>
              <button type="button" className={btn} onClick={() => step(1)} aria-label={t.next} disabled={!steps.length}>
                {t.forward}
              </button>
              <label className="flex items-center gap-2 min-h-11 px-2 text-gray-900 dark:text-gray-100 cursor-pointer">
                <input type="checkbox" checked={loop} onChange={e => setLoop(e.target.checked)} className="size-5 accent-blue-700" />
                {t.repeat}
              </label>
            </div>

            <div className="flex flex-wrap gap-6">
              <Radio name="speed" legend={t.speed} value={speed} onChange={setSpeed} options={SPEEDS.map(s => ({ value: s, label: `${s}×` }))} />
              <Radio name="view" legend={t.view} value={view} onChange={setView} options={[{ value: 'body', label: t.body }, { value: 'hand', label: t.hands }]} />
              <Radio
                name="avatar"
                legend={common.avatar}
                value={avatar}
                onChange={v => { setBody(null); setAvatar(v) }}
                options={(Object.keys(AVATARS) as AvatarId[]).map(id => ({ value: id, label: AVATARS[id].label }))}
              />
            </div>
            <p className="it-muted text-sm text-gray-700 dark:text-gray-300">
              {t.orbit}
            </p>
          </section>

          {/* ── Input & alphabet ───────────────────────────────── */}
          <section aria-labelledby="input-title" className="space-y-6">
            <h2 id="input-title" className="sr-only">{t.textAlphabet}</h2>
            <Radio name="sign-lang" legend={common.language} value={lang} onChange={changeLang} options={LANGS.map(value => ({ value, label: common.languages[value] }))} />
            <Radio
              name="mode"
              legend={t.mode}
              value={mode}
              onChange={m => { setMode(m); setRestartKey(k => k + 1) }}
              options={[{ value: 'words', label: t.mixed }, { value: 'spell', label: t.spell }]}
            />

            <p className="it-surface it-border rounded-xl border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-950 px-4 py-3 text-sm text-amber-950 dark:text-amber-100">
              {t.draft}
            </p>

            <form onSubmit={e => { e.preventDefault(); if (draft.trim()) show(draft.trim()) }} className="space-y-2">
              <label htmlFor="sign-text" className="it-text block text-sm font-semibold text-gray-800 dark:text-gray-100">
                {t.input}
              </label>
              <div className="flex gap-2">
                <input
                  id="sign-text"
                  value={draft}
                  maxLength={MAX_LEN}
                  onChange={e => setDraft(e.target.value)}
                  autoComplete="off"
                  className="it-surface it-text min-w-0 flex-1 min-h-11 px-3 rounded-xl border-2 border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white text-lg"
                />
                <button type="submit" disabled={!timeline} className="min-h-11 px-4 rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold disabled:opacity-60">
                  {t.show}
                </button>
              </div>
              <p className="it-muted text-xs text-gray-600 dark:text-gray-300">{t.length.replace('{max}', String(MAX_LEN))}</p>
            </form>

            <div>
              <h3 className="it-text text-sm font-semibold text-gray-800 dark:text-gray-100 mb-2">{t.examples}</h3>
              <div className="flex flex-wrap gap-2">
                {EXAMPLES[lang].map(ex => (
                  <button key={ex} type="button" disabled={!timeline} className={btn} onClick={() => { setDraft(ex); show(ex) }}>
                    {ex}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <h3 className="it-text text-sm font-semibold text-gray-800 dark:text-gray-100 mb-2">
                {t.alphabet.replace('{language}', common.languages[lang])}
              </h3>
              <ul className="grid grid-cols-6 sm:grid-cols-8 lg:grid-cols-6 gap-1.5">
                {ALPHABETS[lang].map(l => (
                  <li key={l.ch}>
                    <button
                      type="button"
                      disabled={!timeline}
                      onClick={() => { setDraft(l.ch); setMode('spell'); show(l.ch, { loop: true }) }}
                      aria-pressed={loop && text === l.ch}
                      className="it-choice w-full min-h-11 rounded-lg border-2 border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-lg font-semibold text-gray-900 dark:text-gray-100 hover:border-blue-700 aria-pressed:bg-blue-700 aria-pressed:border-blue-700 aria-pressed:text-white disabled:opacity-60"
                    >
                      {l.ch}
                      {l.motion && <span className="sr-only">{t.motion}</span>}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          </section>
        </div>
      </main>
    </div>
  )
}
