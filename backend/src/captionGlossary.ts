import { subjectGlossaries } from './subjectGlossaries.js'

export const MAX_GLOSSARY_LENGTH = 2000

export interface CaptionGlossary {
  source: string
  terms: string[]
  spellings: Map<string, string>
  folded: Map<string, string>
  matcher: RegExp | null
}

function lookupKey(value: string): string {
  return value.toLowerCase().replace(/\s+/g, ' ').replace(/\u00ad/g, '')
}

// Only allow these substitutions inside known terms. Never transliterate a caption.
const equivalents: Record<string, string> = {
  ә: 'а', ғ: 'г', қ: 'к', ң: 'н', ө: 'о', ұ: 'у', ү: 'у', һ: 'х', і: 'и',
}
function foldKazakh(key: string) {
  return key.replace(/[әғқңөұүһі]/g, letter => equivalents[letter])
}

// Accept a joined case ending, or a plural followed by a case ending.
// A separate "да" can be a particle and must not be attached to the term.
const endingVariants: Record<string, string> = {
  нын: 'ның', нин: 'нің', дын: 'дың', дин: 'дің', тын: 'тың', тин: 'тің',
  ни: 'ні', ди: 'ді', ти: 'ті', га: 'ға', ка: 'қа',
}
const cases = [
  'ның', 'нің', 'дың', 'дің', 'тың', 'тің', 'ны', 'ні', 'ды', 'ді', 'ты', 'ті',
  'ға', 'ге', 'қа', 'ке', 'да', 'де', 'та', 'те', 'дан', 'ден', 'тан', 'тен',
  'нан', 'нен', 'мен', 'бен', 'пен', 'нда', 'нде', 'на', 'не', 'н', ...Object.keys(endingVariants),
].join('|')
const plural = 'лар|лер|дар|дер|тар|тер'
const ending = '(?:(?:' + plural + ')(?:' + cases + ')?|' + cases + ')'
const pluralPrefix = new RegExp('^(?:' + plural + ')')

export function parseCaptionGlossary(value: unknown): CaptionGlossary | null {
  if (typeof value !== 'string' || value.length > MAX_GLOSSARY_LENGTH) return null
  const source = value.trim()
  const terms: string[] = []
  const spellings = new Map<string, string>()

  for (const line of source.split(/\r?\n/).map(line => line.trim()).filter(Boolean)) {
    const [word, aliases = '', extra] = line.split('=')
    const term = word.trim()
    if (extra !== undefined || !/^[\p{L}\p{M}\p{N}_.+# /-]{1,60}$/u.test(term) || !/\p{L}/u.test(term)) return null
    terms.push(term)

    for (const value of [term, ...aliases.split(',')]) {
      const key = lookupKey(value.trim())
      if (!key) continue
      if (key.length > 60 || !/[\p{L}\p{N}]/u.test(key)) return null
      if (spellings.has(key) && spellings.get(key) !== term) return null
      spellings.set(key, term)
    }
  }

  return compileGlossary(source, terms, spellings)
}

function compileGlossary(source: string, terms: string[], spellings: Map<string, string>): CaptionGlossary {
  const folded = new Map<string, string>()
  for (const [key, term] of spellings) {
    const plain = foldKazakh(key)
    if (plain === key) continue
    // An ambiguous spelling must have an explicit alias.
    folded.set(plain, folded.has(plain) && folded.get(plain) !== term ? '' : term)
  }
  const patterns = [...spellings.keys()]
    .sort((a, b) => b.length - a.length)
    .map(key => key.replace(/[.*+?^$(){}|[\]\\]/g, '\\$&').replace(/ /g, '\\s+'))
    .map(pattern => pattern.replace(/[әғқңөұүһі]/g, letter => '[' + letter + equivalents[letter] + ']'))

  // A whole term may contain punctuation (Next.js, C++). Keep surrounding words intact.
  const matcher = patterns.length
    ? new RegExp('(?<![\\p{L}\\p{M}\\p{N}_])(' + patterns.join('|') + ')(?:[-‑]?(' + ending + '))?(?![\\p{L}\\p{M}\\p{N}_])', 'giu')
    : null
  return { source, terms, spellings, folded, matcher }
}

export const defaultCaptionGlossary = parseCaptionGlossary('')!

function findTerm(glossary: CaptionGlossary, stem: string) {
  const key = lookupKey(stem)
  return glossary.spellings.get(key) ?? glossary.folded.get(foldKazakh(key))
}

const subjects = new Map(Object.entries(subjectGlossaries).map(([id, source]) => {
  const glossary = parseCaptionGlossary(source)
  if (!glossary) throw new Error('Invalid subject glossary: ' + id)
  return [id, glossary] as const
}))
const catalogue = compileGlossary('', [], new Map([...subjects.values()].flatMap(g => [...g.spellings])))

export function lessonGlossary(subjectId: unknown, title: unknown, personal: CaptionGlossary) {
  const subject = typeof subjectId === 'string' && subjects.has(subjectId) ? subjectId : 'other'
  const topic = typeof title === 'string' ? title.slice(0, 120).replace(/\s+/g, ' ').trim() : ''
  const thematic = new Map(subjects.get(subject)!.spellings)
  // A cross-disciplinary topic can activate individual terms from another subject.
  // The title is plain text, never parsed as a set of replacement rules.
  if (topic && catalogue.matcher) {
    const selected = new Set([...topic.matchAll(catalogue.matcher)].map(match => findTerm(catalogue, match[1])))
    for (const [key, term] of catalogue.spellings) {
      if (selected.has(term)) thematic.set(key, term)
    }
  }
  const subjectTerms = [...new Set(thematic.values())]
  const combined = thematic.size
    ? compileGlossary(personal.source, [...new Set([...personal.terms, ...subjectTerms])],
        new Map([...thematic, ...personal.spellings]))
    : personal
  return { subject, topic, subjectTerms, combined }
}

export function glossarySuggestion(glossary: CaptionGlossary, text: string): string | undefined {
  if (!glossary.matcher) return
  const clean = text.replace(/\u00ad/g, '')
  const suggestion = clean.replace(glossary.matcher, (match, stem: string, suffix?: string) => {
    const term = findTerm(glossary, stem)
    if (!term) return match
    const base = /^\p{Lu}/u.test(stem) && term === term.toLowerCase()
      ? term[0].toUpperCase() + term.slice(1) : term
    if (!suffix) return base
    const separator = /[a-z0-9+#]$/i.test(term) || /^[А-ЯӘҒҚҢӨҰҮҺІ]{2,}$/u.test(term) ? '-' : ''
    const lower = suffix.toLowerCase()
    const prefix = lower.match(pluralPrefix)?.[0] ?? ''
    const last = lower.slice(prefix.length)
    return base + separator + prefix + (endingVariants[last] ?? last)
  })
  if (suggestion !== clean) return suggestion
}
