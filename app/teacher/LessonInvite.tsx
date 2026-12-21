import { useState } from 'react'
import { QRCodeSVG } from 'qrcode.react'
import Dialog from '../components/Dialog'
import type { Lang } from '../constants'
import { teacherLabels } from './teacherLabels'

function studentLink(code: string, lang: Lang) {
  const url = new URL('/student/', window.location.origin)
  const host = process.env.NEXT_PUBLIC_LESSON_HOST
  if (host && ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) url.hostname = host
  url.searchParams.set('code', code)
  url.searchParams.set('lang', lang)
  return url.href
}

export default function LessonInvite({ code, lang }: { code: string; lang: Lang }) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const link = studentLink(code, lang)
  const t = teacherLabels[lang]

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(link)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2500)
    } catch {
      setOpen(true)
    }
  }

  return (
    <div className="flex flex-wrap gap-2">
      <button type="button" onClick={() => setOpen(true)}
        className="min-h-11 rounded-xl bg-blue-700 px-4 text-sm font-semibold text-white hover:bg-blue-800">
        {t.showQr}
      </button>
      <button type="button" onClick={copyLink} aria-live="polite"
        className="min-h-11 rounded-xl border border-blue-700 px-4 text-sm font-semibold text-blue-800 dark:border-blue-400 dark:text-blue-200">
        {copied ? t.linkCopied : t.copyLink}
      </button>
      {open && (
        <Dialog title={t.joinLesson} closeLabel={t.close} onClose={() => setOpen(false)}>
          <div className="space-y-3 text-center">
            <QRCodeSVG value={link} level="M" marginSize={4} size={384}
              className="mx-auto h-auto w-full max-w-96" role="img" aria-label={t.joinQr} />
            <p className="font-mono text-4xl font-bold tracking-widest">{code}</p>
            <label className="block text-left text-sm font-medium">
              {t.studentLink}
              <input readOnly value={link} onFocus={event => event.target.select()}
                className="mt-1 w-full rounded-lg border border-gray-400 bg-transparent px-2 py-3" />
            </label>
          </div>
        </Dialog>
      )}
    </div>
  )
}
