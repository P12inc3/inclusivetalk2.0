/**
 * Text → sequence of signs. Known words and phrases become dictionary signs;
 * everything else is fingerspelled (honest fallback — no invented signs).
 * Word order follows the text (no grammatical reordering yet).
 */
import type { SignLang } from './alphabets'
import type { Lang } from '../constants'
import { LEXICON, getSign } from './signs'

export interface Token {
  /** Original text of the word or phrase. */
  text: string
  kind: 'sign' | 'spell'
  /** Lexicon code for signs. */
  code?: string
  /** Sentence type, for facial grammar on the whole sentence. */
  question?: 'wh' | 'yn'
}

const WH = new Set(['WHAT', 'WHO', 'WHERE', 'WHERE_TO', 'WHEN', 'WHY', 'WHAT_FOR', 'HOW', 'HOW_MUCH', 'WHICH', 'HOW_ARE_YOU'])
const MAX_PHRASE = 3

function dictionaries(lang: SignLang): Record<string, string>[] {
  const w = LEXICON.words
  // Kazakh text may also be written in Russian — fall back to Russian words for KSL.
  return lang === 'rsl' ? [w.ru] : lang === 'ksl' ? [w.kk, w.ru] : [w.en]
}

const RU_ENDINGS = ['ами', 'ями', 'ого', 'его', 'ому', 'ему', 'ыми', 'ими', 'ешь', 'ишь', 'ете', 'ите', 'ов', 'ев', 'ей', 'ам', 'ям', 'ах', 'ях', 'ом', 'ем', 'ой', 'ую', 'юю', 'ая', 'яя', 'ое', 'ее', 'ые', 'ие', 'ый', 'ий', 'ть', 'ла', 'ло', 'ли', 'ет', 'ит', 'ут', 'ют', 'ат', 'ят', 'а', 'я', 'о', 'е', 'ы', 'и', 'у', 'ю', 'ь']
function ruStem(w: string): string {
  for (const e of RU_ENDINGS) if (w.length - e.length >= 3 && w.endsWith(e)) return w.slice(0, -e.length)
  return w
}

const stemIndex = new Map<string, Map<string, string | null>>()
function stems(dict: Record<string, string>): Map<string, string | null> {
  const key = Object.keys(dict).slice(0, 3).join('|')
  let idx = stemIndex.get(key)
  if (idx) return idx
  idx = new Map()
  for (const [word, code] of Object.entries(dict)) {
    if (word.includes(' ')) continue
    const s = ruStem(word)
    // Ambiguous stems (two different signs) are not used.
    idx.set(s, idx.has(s) && idx.get(s) !== code ? null : code)
  }
  stemIndex.set(key, idx)
  return idx
}

function lookup(phrase: string, lang: SignLang, allowStem: boolean, sourceLang?: Lang): string | undefined {
  const dicts = sourceLang ? [LEXICON.words[sourceLang]] : dictionaries(lang)
  // Lesson playback uses only signs recorded for the student's chosen language.
  const hasSign = (code: string) => sourceLang ? LEXICON.signs[lang][code] : getSign(lang, code)
  for (const dict of dicts) {
    const code = dict[phrase]
    if (code && hasSign(code)) return code
  }
  if (!allowStem || phrase.includes(' ') || (sourceLang ? sourceLang !== 'ru' : lang === 'asl')) return
  for (const dict of dicts) {
    const code = stems(dict).get(ruStem(phrase))
    if (code && hasSign(code)) return code
  }
}

export function translate(text: string, lang: SignLang, sourceLang?: Lang): Token[] {
  const tokens: Token[] = []
  for (const sentence of text.split(/(?<=[.!?])\s+/)) {
    const isQuestion = /\?\s*$/.test(sentence)
    const words = sentence.toLowerCase().replace(/ё/g, 'е').match(/[\p{L}\p{N}]+(?:[-'][\p{L}\p{N}]+)*/gu) ?? []
    const original = sentence.match(/[\p{L}\p{N}]+(?:[-'][\p{L}\p{N}]+)*/gu) ?? []
    const start = tokens.length
    for (let i = 0; i < words.length; ) {
      let matched = false
      for (let n = Math.min(MAX_PHRASE, words.length - i); n >= 1; n--) {
        const phrase = words.slice(i, i + n).join(' ')
        const code = lookup(phrase, lang, n === 1, sourceLang)
        if (code) {
          tokens.push({ text: original.slice(i, i + n).join(' '), kind: 'sign', code })
          i += n
          matched = true
          break
        }
      }
      if (!matched) {
        tokens.push({ text: original[i], kind: 'spell' })
        i++
      }
    }
    if (isQuestion) {
      const wh = tokens.slice(start).some(t => t.code && WH.has(t.code))
      for (const t of tokens.slice(start)) t.question = wh ? 'wh' : 'yn'
    }
  }
  return tokens
}
