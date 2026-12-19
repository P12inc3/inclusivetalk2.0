'use client'

import { useMemo, useState } from 'react'
import SignAvatar from '../components/SignAvatar'
import type { Lang } from '../constants'
import { letterMap, type SignLang } from '../sign/alphabets'
import { AVATARS, type AvatarId, type Body } from '../sign/skinnedAvatar'
import { buildTimeline } from '../sign/timeline'
import { translate } from '../sign/translate'
import { captionSignLabels, type CaptionExcerpt } from './captionSigns'

const LANGUAGES = ['ksl', 'rsl', 'asl'] as const
const FROM_CAPTION: Record<Lang, SignLang> = { kk: 'ksl', ru: 'rsl', en: 'asl' }
const LANGUAGE_KEY = 'inclusivetalk_student_sign_language'
const AVATAR_KEY = 'inclusivetalk_student_sign_avatar'
const AVATAR_IDS = Object.keys(AVATARS) as AvatarId[]
const MAX_EXCERPT_LENGTH = 3000
const buttonStyle = 'it-text it-border min-h-11 rounded-lg border border-gray-400 px-3 font-medium disabled:opacity-50'

export default function CaptionSignPlayer({ excerpts, uiLang }: {
  excerpts: CaptionExcerpt[]
  uiLang: Lang
}) {
  const t = captionSignLabels[uiLang]
  const [avatar, setAvatar] = useState<AvatarId>(() => {
    try {
      const saved = localStorage.getItem(AVATAR_KEY)
      return AVATAR_IDS.find(id => id === saved) ?? 'aigerim'
    } catch { return 'aigerim' }
  })
  const [signLang, setSignLang] = useState<SignLang>(() => {
    try {
      const saved = localStorage.getItem(LANGUAGE_KEY)
      const supported = LANGUAGES.find(lang => lang === saved)
      if (supported) return supported
    } catch { /* Browser storage may be unavailable. */ }
    return FROM_CAPTION[excerpts[0]?.lang ?? uiLang]
  })
  const [body, setBody] = useState<Body | null>(null)
  const [playing, setPlaying] = useState(true)
  const [finished, setFinished] = useState(false)
  const [slow, setSlow] = useState(false)
  const [restartKey, setRestartKey] = useState(0)

  const tooLong = excerpts.reduce((length, part) => length + part.text.length, 0) > MAX_EXCERPT_LENGTH
  const { tokens, canPlay, hasMissing } = useMemo(() => {
    const tokens = tooLong ? [] : excerpts.flatMap(part => translate(part.text, signLang, part.lang))
    const alphabet = letterMap(signLang)
    let canPlay = false
    let hasMissing = false
    for (const token of tokens) {
      if (token.kind === 'sign') {
        canPlay = true
        continue
      }
      for (const letter of token.text.toUpperCase().match(/[\p{L}\p{N}]/gu) ?? []) {
        if (alphabet.has(letter)) canPlay = true
        else hasMissing = true
      }
    }
    return { tokens, canPlay, hasMissing }
  }, [excerpts, signLang, tooLong])
  const timeline = useMemo(
    () => body && canPlay ? buildTimeline(tokens, signLang, body) : null,
    [body, canPlay, tokens, signLang],
  )

  function replay() {
    setRestartKey(key => key + 1)
    setFinished(false)
    setPlaying(true)
  }

  return (
    <div className="space-y-3">
      <label className="it-text flex flex-wrap items-center justify-between gap-2 font-medium">
        {t.language}
        <select
          value={signLang}
          className={`${buttonStyle} it-surface bg-white dark:bg-gray-900`}
          onChange={event => {
            const lang = LANGUAGES.find(item => item === event.target.value)
            if (!lang) return
            setSignLang(lang)
            try { localStorage.setItem(LANGUAGE_KEY, lang) } catch { /* Browser storage may be unavailable. */ }
            replay()
          }}
        >
          {LANGUAGES.map(lang => <option key={lang} value={lang}>{t.languages[lang]}</option>)}
        </select>
      </label>
      {!tooLong && (
        <p className="it-text break-words text-sm text-gray-700 dark:text-gray-200">
          {excerpts.map((part, index) => <span key={index} lang={part.lang}>{index > 0 && ' '}{part.text}</span>)}
        </p>
      )}
      {tooLong || !canPlay ? (
        <p role="status" className="it-text text-sm font-medium">{tooLong ? t.tooLong : t.unavailable}</p>
      ) : (
        <>
          <label className="it-text flex flex-wrap items-center justify-between gap-2 font-medium">
            {t.avatar}
            <select
              value={avatar}
              className={`${buttonStyle} it-surface bg-white dark:bg-gray-900`}
              onChange={event => {
                const id = AVATAR_IDS.find(item => item === event.target.value)
                if (!id || id === avatar) return
                setBody(null)
                setAvatar(id)
                try { localStorage.setItem(AVATAR_KEY, id) } catch { /* Browser storage may be unavailable. */ }
                replay()
              }}
            >
              {AVATAR_IDS.map(id => <option key={id} value={id}>{AVATARS[id].label}</option>)}
            </select>
          </label>
          <div className="h-[clamp(230px,42dvh,360px)] rounded-xl bg-slate-200">
            <SignAvatar
              avatar={avatar}
              timeline={timeline}
              playing={playing}
              speed={slow ? 0.65 : 1}
              loop={false}
              view="body"
              restartKey={restartKey}
              onReady={setBody}
              onEnd={() => { setPlaying(false); setFinished(true) }}
              label={`${t.title} · ${AVATARS[avatar].label} · ${t.languages[signLang]}`}
              messages={t}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={buttonStyle} disabled={!timeline} onClick={() => {
              if (finished) replay()
              else setPlaying(value => !value)
            }}>{finished ? t.replay : playing ? t.pause : t.play}</button>
            {!finished && (
              <button type="button" className={buttonStyle} disabled={!timeline} onClick={replay}>{t.replay}</button>
            )}
            <button type="button" className={buttonStyle} aria-pressed={slow} onClick={() => setSlow(value => !value)}>
              {t.slow}
            </button>
          </div>
          <p className="it-text text-sm text-gray-700 dark:text-gray-200">{t.draft}</p>
          {hasMissing && <p role="status" className="it-text text-sm font-medium">{t.missing}</p>}
        </>
      )}
    </div>
  )
}
