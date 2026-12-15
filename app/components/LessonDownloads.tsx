import { useState } from 'react'
import { getWsUrl, type Lang } from '../constants'

export interface LessonGrant {
  lessonId: string
  token: string
  code: string
  joinedAt: number
}

const STORAGE_KEY = 'inclusivetalk_lesson_downloads'
const MAX_AGE = 8 * 24 * 60 * 60 * 1000
const formats = [
  { id: 'docx', label: 'Word' },
  { id: 'pdf', label: 'PDF' },
  { id: 'txt', label: 'TXT' },
] as const
type LectureFormat = typeof formats[number]['id']

function readGrants(): LessonGrant[] {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    if (!Array.isArray(stored)) return []
    return stored.filter(grant => grant && typeof grant.lessonId === 'string'
      && typeof grant.token === 'string' && typeof grant.code === 'string'
      && typeof grant.joinedAt === 'number' && grant.joinedAt > Date.now() - MAX_AGE)
  } catch {
    return []
  }
}

export function saveLessonGrant(grant: LessonGrant): void {
  try {
    const grants = readGrants().filter(item => item.lessonId !== grant.lessonId)
    localStorage.setItem(STORAGE_KEY, JSON.stringify([grant, ...grants]))
  } catch { /* The current tab can still download with its in-memory grant. */ }
}

const labels = {
  ru: {
    title: 'Лекции в этом браузере', download: 'Скачать лекцию', loading: 'Скачиваем…',
    pending: 'Лекцию можно скачать после завершения урока.',
    unavailable: 'Срок доступа к этой лекции истёк или она недоступна.',
    retry: 'Не удалось скачать. Проверьте связь и попробуйте снова.',
  },
  kk: {
    title: 'Осы браузердегі дәрістер', download: 'Дәрісті жүктеп алу', loading: 'Жүктелуде…',
    pending: 'Дәрісті сабақ аяқталған соң жүктеп алуға болады.',
    unavailable: 'Бұл дәрістің қолжетімділік мерзімі аяқталды немесе дәріс қолжетімсіз.',
    retry: 'Жүктеу сәтсіз аяқталды. Байланысты тексеріп, қайта көріңіз.',
  },
  en: {
    title: 'Lectures in this browser', download: 'Download lecture', loading: 'Downloading…',
    pending: 'The lecture is available to download after the lesson ends.',
    unavailable: 'This lecture has expired or is no longer available.',
    retry: 'Download failed. Check your connection and try again.',
  },
}

function DownloadLecture({ grant, lang, showDate }: { grant: LessonGrant; lang: Lang; showDate: boolean }) {
  const [downloading, setDownloading] = useState<LectureFormat | null>(null)
  const [error, setError] = useState<'pending' | 'unavailable' | 'retry' | null>(null)
  const t = labels[lang]

  const download = async (format: LectureFormat) => {
    setDownloading(format)
    setError(null)
    try {
      const url = new URL('/lessons/' + encodeURIComponent(grant.lessonId) + '/transcript', getWsUrl())
      url.protocol = url.protocol === 'wss:' ? 'https:' : 'http:'
      url.searchParams.set('format', format)
      const response = await fetch(url, {
        headers: { Authorization: 'Bearer ' + grant.token },
        cache: 'no-store',
        redirect: 'error',
      })
      if (!response.ok) {
        setError(response.status === 409 ? 'pending' : response.status === 404 ? 'unavailable' : 'retry')
        return
      }
      const file = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = file
      link.download = 'InclusiveTalk-' + grant.code + '-' + grant.lessonId + '.' + format
      document.body.append(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(file), 1000)
    } catch {
      setError('retry')
    } finally {
      setDownloading(null)
    }
  }

  return (
    <div className="space-y-1">
      {showDate && (
        <p className="it-text text-sm text-gray-700 dark:text-gray-200">
          {new Date(grant.joinedAt).toLocaleString(lang, { dateStyle: 'medium', timeStyle: 'short' })} · {grant.code}
        </p>
      )}
      <p className="it-text text-sm font-semibold text-gray-900 dark:text-gray-100">{t.download}</p>
      <div role="group" aria-label={t.download} className={`flex flex-wrap gap-2 ${showDate ? 'justify-start' : 'justify-center'}`}>
        {formats.map(({ id, label }) => (
          <button key={id} type="button" onClick={() => download(id)} disabled={downloading !== null}
            aria-label={t.download + ' (' + label + ')'}
            className="min-h-11 rounded-xl bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-60">
            {label}
          </button>
        ))}
      </div>
      <p role="status" className="it-text text-sm text-gray-800 dark:text-gray-100">
        {error ? t[error] : downloading ? t.loading : ''}
      </p>
    </div>
  )
}

export default function LessonDownloads({ lang, grant }: { lang: Lang; grant?: LessonGrant }) {
  const [grants] = useState(() => grant ? [] : readGrants())
  if (grant) return <DownloadLecture key={grant.lessonId} grant={grant} lang={lang} showDate={false} />
  if (!grants.length) return null
  return (
    <section className="w-full space-y-4 text-left" aria-label={labels[lang].title}>
      <h2 className="it-text font-semibold text-gray-900 dark:text-gray-100">{labels[lang].title}</h2>
      <ul className="space-y-4">
        {grants.map(item => <li key={item.lessonId}><DownloadLecture grant={item} lang={lang} showDate /></li>)}
      </ul>
    </section>
  )
}
