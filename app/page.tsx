'use client'

import Image from 'next/image'
import Link from 'next/link'
import SiteHeader from './components/SiteHeader'
import { homeLabels } from './homeLabels'
import { useInterfaceLanguage } from './interfaceLanguage'

const stepIcons = ['🎤', '🔢', '📱']

export default function Home() {
  const lang = useInterfaceLanguage()
  const t = homeLabels[lang]
  return (
    <div className="min-h-screen flex flex-col bg-white dark:bg-gray-950">
      <SiteHeader />

      <main id="main" className="flex-1">
        {/* Hero */}
        <section className="flex flex-col items-center text-center px-6 py-16 md:py-24">
          <div className="max-w-2xl mx-auto space-y-8">
            <Image
              src="/logorb.png"
              alt=""
              width={200}
              height={200}
              className="mx-auto rounded-3xl shadow-lg dark:brightness-0 dark:invert"
              priority
            />

            <div className="space-y-4">
              <h1 className="text-4xl md:text-5xl font-bold text-gray-900 dark:text-white tracking-tight">
                InclusiveTalk
              </h1>
              <p className="text-xl md:text-2xl text-gray-700 dark:text-gray-200 font-medium">
                {t.title}
              </p>
              <p className="text-base text-gray-700 dark:text-gray-300 leading-relaxed max-w-lg mx-auto">
                {t.description}
              </p>
            </div>

            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link
                href={`/teacher/?lang=${lang}`}
                className="px-8 py-4 bg-blue-700 hover:bg-blue-800 active:bg-blue-900 text-white text-lg font-semibold rounded-2xl transition-colors text-center"
              >
                {t.teacher}
              </Link>
              <Link
                href={`/student/?lang=${lang}`}
                className="px-8 py-4 border-2 border-gray-400 dark:border-gray-500 hover:border-blue-700 dark:hover:border-blue-400 text-gray-900 dark:text-white hover:text-blue-800 dark:hover:text-blue-300 text-lg font-semibold rounded-2xl transition-colors text-center"
              >
                {t.student}
              </Link>
            </div>
            <p>
              <Link
                href={`/signs/?lang=${lang}`}
                className="text-lg font-semibold text-blue-800 dark:text-blue-300 underline underline-offset-4 hover:text-blue-900 dark:hover:text-blue-200"
              >
                {t.avatar}
              </Link>
            </p>
          </div>
        </section>

        {/* How it works */}
        <section className="px-6 py-16 bg-gray-50 dark:bg-gray-900">
          <div className="max-w-5xl mx-auto">
            <h2 className="text-3xl font-bold text-gray-900 dark:text-white text-center mb-12">
              {t.how}
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {t.steps.map(([title, description], index) => (
                <div key={stepIcons[index]} className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-2xl p-8 shadow-sm">
                  <div aria-hidden="true" className="text-5xl mb-4">{stepIcons[index]}</div>
                  <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-3">{index + 1}. {title}</h3>
                  <p className="text-gray-700 dark:text-gray-300 leading-relaxed">{description}</p>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-100 dark:border-gray-800 px-6 py-6">
        <div className="max-w-5xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-gray-600 dark:text-gray-300">
          <span>© 2026 InclusiveTalk. {t.footer}</span>
          <a
            href="https://github.com/P12inc3/inclusivetalk2.0"
            target="_blank"
            rel="noopener noreferrer"
            className="underline underline-offset-4 hover:text-gray-900 dark:hover:text-white transition-colors"
          >
            GitHub<span className="sr-only">{t.newTab}</span>
          </a>
        </div>
      </footer>
    </div>
  )
}
