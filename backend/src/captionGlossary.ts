export const MAX_GLOSSARY_LENGTH = 2000

export interface CaptionGlossary {
  source: string
  terms: string[]
  spellings: Map<string, string>
  matcher: RegExp | null
}

function lookupKey(value: string): string {
  return value.toLowerCase().replace(/\s+/g, ' ')
}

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

  const patterns = [...spellings.keys()]
    .sort((a, b) => b.length - a.length)
    .map(key => key.replace(/[.*+?^$(){}|[\]\\]/g, '\\$&').replace(/ /g, '\\s+'))

  // A whole term may contain punctuation (Next.js, C++). Keep surrounding words intact.
  const matcher = patterns.length
    ? new RegExp('(?<![\\p{L}\\p{M}\\p{N}_])(?:' + patterns.join('|') + ')(?![\\p{L}\\p{M}\\p{N}_])', 'giu')
    : null
  return { source, terms, spellings, matcher }
}

export const defaultCaptionGlossary = parseCaptionGlossary('')!

export function glossarySuggestion(glossary: CaptionGlossary, text: string): string | undefined {
  if (!glossary.matcher) return
  const suggestion = text.replace(glossary.matcher, match => glossary.spellings.get(lookupKey(match)) ?? match)
  if (suggestion !== text) return suggestion
}
