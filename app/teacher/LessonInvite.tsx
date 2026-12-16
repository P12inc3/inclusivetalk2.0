import { useState } from 'react'
import { QRCodeSVG } from 'qrcode.react'
import Dialog from '../components/Dialog'

function studentLink(code: string) {
  const url = new URL('/student', window.location.origin)
  const host = process.env.NEXT_PUBLIC_LESSON_HOST
  if (host && ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) url.hostname = host
  url.searchParams.set('code', code)
  return url.href
}

export default function LessonInvite({ code }: { code: string }) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const link = studentLink(code)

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
        Показать QR-код
      </button>
      <button type="button" onClick={copyLink} aria-live="polite"
        className="min-h-11 rounded-xl border border-blue-700 px-4 text-sm font-semibold text-blue-800 dark:border-blue-400 dark:text-blue-200">
        {copied ? 'Ссылка скопирована' : 'Скопировать ссылку'}
      </button>
      {open && (
        <Dialog title="Вход на урок" closeLabel="Закрыть" onClose={() => setOpen(false)}>
          <div className="space-y-3 text-center">
            <QRCodeSVG value={link} level="M" marginSize={4} size={384}
              className="mx-auto h-auto w-full max-w-96" role="img" aria-label="QR-код для входа на урок" />
            <p className="font-mono text-4xl font-bold tracking-widest">{code}</p>
            <label className="block text-left text-sm font-medium">
              Ссылка для студента
              <input readOnly value={link} onFocus={event => event.target.select()}
                className="mt-1 w-full rounded-lg border border-gray-400 bg-transparent px-2 py-3" />
            </label>
          </div>
        </Dialog>
      )}
    </div>
  )
}
