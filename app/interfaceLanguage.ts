'use client'

import { useSyncExternalStore } from 'react'
import { LANGS, type Lang } from './constants'

const STORAGE = 'inclusivetalk_student_lang'
const CHANGE = 'inclusivetalk-interface-language'
let inMemoryLanguage: Lang | undefined

function parseLanguage(value: string | null): Lang | undefined {
  return LANGS.find(lang => lang === value)
}

function readLanguage(): Lang {
  const fromLink = parseLanguage(new URLSearchParams(window.location.search).get('lang'))
  if (fromLink) return fromLink
  if (inMemoryLanguage) return inMemoryLanguage
  try { return parseLanguage(localStorage.getItem(STORAGE)) ?? 'ru' } catch { return 'ru' }
}

function subscribe(listener: () => void) {
  const storage = (event: StorageEvent) => {
    if (event.key !== null && event.key !== STORAGE) return
    inMemoryLanguage = undefined
    listener()
  }
  window.addEventListener(CHANGE, listener)
  window.addEventListener('popstate', listener)
  window.addEventListener('storage', storage)
  return () => {
    window.removeEventListener(CHANGE, listener)
    window.removeEventListener('popstate', listener)
    window.removeEventListener('storage', storage)
  }
}

export function useInterfaceLanguage() {
  return useSyncExternalStore(subscribe, readLanguage, () => 'ru' as Lang)
}

export function setInterfaceLanguage(lang: Lang) {
  inMemoryLanguage = lang
  try { localStorage.setItem(STORAGE, lang) } catch { /* Keep the choice in this tab. */ }
  const url = new URL(window.location.href)
  if (url.searchParams.has('lang')) {
    url.searchParams.set('lang', lang)
    window.history.replaceState(window.history.state, '', url)
  }
  window.dispatchEvent(new Event(CHANGE))
}

export const shellLabels = {
  ru: { title: 'Живые субтитры для занятий', language: 'Язык интерфейса', skip: 'Перейти к содержимому', theme: 'Переключить тему', light: 'Включить светлую тему', dark: 'Включить тёмную тему' },
  kk: { title: 'Сабаққа арналған тікелей субтитрлер', language: 'Интерфейс тілі', skip: 'Мазмұнға өту', theme: 'Тақырыпты ауыстыру', light: 'Ашық тақырыпты қосу', dark: 'Қараңғы тақырыпты қосу' },
  en: { title: 'Live captions for lessons', language: 'Interface language', skip: 'Skip to content', theme: 'Toggle theme', light: 'Switch to light theme', dark: 'Switch to dark theme' },
}
