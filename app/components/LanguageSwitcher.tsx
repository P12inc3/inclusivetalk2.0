'use client'

import { useEffect } from 'react'
import { LANG_NAMES, type Lang } from '../constants'
import { setInterfaceLanguage, shellLabels, useInterfaceLanguage } from '../interfaceLanguage'

const languages: Lang[] = ['en', 'kk', 'ru']

export function LanguageSwitcher() {
  const lang = useInterfaceLanguage()
  return (
    <div role="group" aria-label={shellLabels[lang].language} className="it-text flex items-center gap-0.5 rounded-lg border border-gray-300 p-0.5 dark:border-gray-700">
      {languages.map(option => (
        <button key={option} type="button" lang={option} aria-label={LANG_NAMES[option]} title={LANG_NAMES[option]}
          aria-pressed={option === lang} onClick={() => setInterfaceLanguage(option)}
          className={`min-h-9 rounded-md px-2 text-xs font-semibold hover:bg-gray-100 dark:hover:bg-gray-800 ${option === lang ? 'bg-blue-700 text-white hover:bg-blue-800 dark:hover:bg-blue-800' : 'text-gray-700 dark:text-gray-200'}`}>
          <span className="sm:hidden">{option.toUpperCase()}</span>
          <span className="hidden sm:inline">{LANG_NAMES[option]}</span>
        </button>
      ))}
    </div>
  )
}

export function LocalizedSkipLink() {
  const lang = useInterfaceLanguage()
  useEffect(() => {
    document.documentElement.lang = lang
    document.title = `InclusiveTalk — ${shellLabels[lang].title}`
  }, [lang])
  return (
    <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-[100] focus:px-4 focus:py-3 focus:rounded-lg focus:bg-blue-700 focus:text-white focus:font-semibold">
      {shellLabels[lang].skip}
    </a>
  )
}
