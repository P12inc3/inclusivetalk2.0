import { LANGS, type Lang } from '../constants'

export interface CaptionExcerpt {
  text: string
  lang: Lang
}

export function selectedCaptionExcerpts(log: HTMLElement, selection: Selection | null): CaptionExcerpt[] {
  if (!selection || selection.isCollapsed || !selection.rangeCount) return []
  const range = selection.getRangeAt(0)
  if (!log.contains(range.startContainer) || !log.contains(range.endContainer)) return []

  const excerpts: CaptionExcerpt[] = []
  for (const caption of log.querySelectorAll<HTMLParagraphElement>('[data-sign-caption]')) {
    if (!range.intersectsNode(caption)) continue
    const lang = LANGS.find(value => value === caption.lang)
    if (!lang) continue
    const part = document.createRange()
    part.selectNodeContents(caption)
    if (caption.contains(range.startContainer)) part.setStart(range.startContainer, range.startOffset)
    if (caption.contains(range.endContainer)) part.setEnd(range.endContainer, range.endOffset)
    const text = part.toString().trim()
    if (text) excerpts.push({ text, lang })
  }
  return excerpts
}

export const captionSignLabels = {
  ru: {
    show: 'Показать жестами',
    showSelection: 'Показать выделенное жестами',
    title: 'Жестовый аватар',
    avatar: 'Аватар',
    language: 'Жестовый язык',
    languages: { ksl: 'Казахский (КЖЯ)', rsl: 'Русский (РЖЯ)', asl: 'Американский (ASL)' },
    pause: 'Пауза', play: 'Продолжить', replay: 'Повторить', slow: 'Медленнее',
    draft: 'Аватар показывает словарные жесты в порядке субтитров. Часть слов показывает по буквам.',
    missing: 'Для части отрывка нет жестов или букв в выбранном языке.',
    unavailable: 'Этот отрывок пока нельзя показать на выбранном жестовом языке.',
    tooLong: 'Выделите более короткий отрывок, чтобы показать его жестами.',
    loading: 'Загружаем аватар…',
    error: 'Не удалось открыть 3D-аватар. Попробуйте другой браузер с поддержкой WebGL.',
  },
  kk: {
    show: 'Ыммен көрсету',
    showSelection: 'Белгіленген мәтінді ыммен көрсету',
    title: 'Ым тілі аватары',
    avatar: 'Аватар',
    language: 'Ым тілі',
    languages: { ksl: 'Қазақ (ҚЫТ)', rsl: 'Орыс (ОЫТ)', asl: 'Америка (ASL)' },
    pause: 'Кідірту', play: 'Жалғастыру', replay: 'Қайталау', slow: 'Баяулату',
    draft: 'Аватар сөздіктегі ымдарды субтитр ретімен көрсетеді. Кейбір сөздерді әріптеп көрсетеді.',
    missing: 'Үзіндінің бір бөлігіне таңдалған тілде ым немесе әріп жоқ.',
    unavailable: 'Бұл үзіндіні таңдалған ым тілінде әзірше көрсету мүмкін емес.',
    tooLong: 'Ыммен көрсету үшін қысқарақ үзіндіні белгілеңіз.',
    loading: 'Аватар жүктелуде…',
    error: '3D аватар ашылмады. WebGL қолдайтын басқа браузерді қолданып көріңіз.',
  },
  en: {
    show: 'Show in signs',
    showSelection: 'Show selected text in signs',
    title: 'Signing avatar',
    avatar: 'Avatar',
    language: 'Sign language',
    languages: { ksl: 'Kazakh (KSL)', rsl: 'Russian (RSL)', asl: 'American (ASL)' },
    pause: 'Pause', play: 'Resume', replay: 'Replay', slow: 'Slow down',
    draft: 'The avatar shows dictionary signs in caption order and fingerspells some words.',
    missing: 'Some of this excerpt has no signs or letters in the selected language.',
    unavailable: 'This excerpt cannot yet be shown in the selected sign language.',
    tooLong: 'Select a shorter excerpt to show in signs.',
    loading: 'Loading the avatar…',
    error: 'The 3D avatar could not open. Try another browser with WebGL support.',
  },
}
