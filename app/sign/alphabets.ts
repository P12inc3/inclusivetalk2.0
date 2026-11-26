/**
 * Fingerspelling alphabets: RSL (Russian), KSL (Kazakh) and ASL.
 *
 * RSL/KSL handshapes follow the official dactyl charts; they are a first draft
 * and still need review by native signers (see STATUS below). ASL follows the
 * standard American manual alphabet.
 */
import type { MotionName } from './motions'
import type { Orient } from './pose'
import {
  type ShapeSpec, f, EXT, FIST, HOOK, ROUND, CUP, BEAK, HALF, spread, t,
  T_SIDE, T_OUT, T_TUCK, T_ACROSS, hold, ring, cGap, shape,
} from './shapes'

export type SignLang = 'rsl' | 'ksl' | 'asl'
export interface LetterDef { ch: string; shape: ShapeSpec; orient: Orient; motion?: MotionName }

const o = (fingers: [number, number, number], palm: [number, number, number]): Orient => ({ fingers, palm })

// ── Orientation presets ───────────────────────────────────────────────────────
const UP_FWD = o([0, 1, 0], [0.3, 0, 1])          // palm to the viewer
const UP_SIDE = o([0, 1, 0.05], [1, 0, 0.6])       // palm sideways: shape seen in profile (О, С, Е)
const UP_HALF = o([0, 1, 0], [0.7, 0, 1])          // in between
const DOWN = o([0.15, -1, 0.65], [0, -0.6, -1])    // fingers down, back of the hand to the viewer
const DOWN_DIAG = o([0.6, -1, 0.4], [0, -0.3, -1])
const MEDIAL = o([1, 0, 0.25], [0, 0, -1])         // fingers point across the body (G, H)
const BEAK_SIDE = o([1, 0.15, 0.35], [0, -1, 0.1])
const FWD_DOWN = o([0.3, -0.45, 0.85], [0.8, -0.2, -0.2])
const DOWN_SIDE = o([0.15, -1, 0.3], [0.9, 0, 0.2])
const DIAG_UP = o([0.55, 1, 0.1], [0.3, 0, 1])

// ── Shared handshapes ─────────────────────────────────────────────────────────
const S_A = shape(FIST, FIST, FIST, FIST, T_SIDE)
const S_FLAT = shape(EXT, EXT, EXT, EXT, T_TUCK)
const S_ONE = shape(EXT, FIST, FIST, FIST, hold('middle'))
const S_TWO_TOGETHER = shape(EXT, EXT, FIST, FIST, hold('ring'))
const S_TWO_SPREAD = shape(spread(EXT, 9), spread(EXT, 9), FIST, FIST, hold('ring'))
const S_THREE = shape(spread(EXT, 6), EXT, spread(EXT, 6), FIST, hold('pinky'))
const S_THREE_TOGETHER = shape(EXT, EXT, EXT, FIST, hold('pinky'))
const S_L = shape(EXT, FIST, FIST, FIST, T_OUT)
const S_Y = shape(FIST, FIST, FIST, spread(EXT, 8), T_OUT)
const S_E = shape(HALF, HALF, HALF, HALF, ring('middle'))
const S_C = shape(CUP, CUP, CUP, CUP, cGap('middle'))
const S_O_ALL = shape(ROUND, ROUND, ROUND, ROUND, ring('index'))
const S_OK = shape(ROUND, spread(EXT, 6), spread(EXT, 4), spread(EXT, 10), ring('index'))
const S_CROSS = shape(spread(EXT, 5), f(10, 0, 0, -17), FIST, FIST, hold('ring'))
const S_X = shape(HOOK, FIST, FIST, FIST, hold('middle'))

// ── RSL (33) ──────────────────────────────────────────────────────────────────
const RSL: LetterDef[] = [
  { ch: 'А', shape: S_A, orient: UP_HALF },
  { ch: 'Б', shape: shape(EXT, f(40, 62, 42), FIST, FIST, ring('middle')), orient: UP_HALF, motion: 'bounce' },
  { ch: 'В', shape: S_FLAT, orient: UP_FWD },
  { ch: 'Г', shape: S_L, orient: DOWN },
  { ch: 'Д', shape: S_TWO_TOGETHER, orient: UP_FWD, motion: 'circle' },
  { ch: 'Е', shape: S_E, orient: UP_SIDE },
  { ch: 'Ё', shape: S_E, orient: UP_SIDE, motion: 'twist' },
  { ch: 'Ж', shape: shape(BEAK, BEAK, BEAK, BEAK, ring('middle')), orient: BEAK_SIDE },
  { ch: 'З', shape: S_ONE, orient: UP_FWD, motion: 'draw3' },
  { ch: 'И', shape: shape(FIST, FIST, spread(EXT, 4), spread(EXT, 4), hold('middle')), orient: UP_FWD },
  { ch: 'Й', shape: shape(FIST, FIST, spread(EXT, 4), spread(EXT, 4), hold('middle')), orient: UP_FWD, motion: 'arcDown' },
  { ch: 'К', shape: S_TWO_SPREAD, orient: UP_FWD, motion: 'forward' },
  { ch: 'Л', shape: S_TWO_SPREAD, orient: DOWN },
  { ch: 'М', shape: shape(spread(EXT, 10), EXT, spread(EXT, 10), FIST, hold('pinky')), orient: DOWN },
  { ch: 'Н', shape: shape(spread(EXT, 4), EXT, f(80, 90, 55), spread(EXT, 10), hold('ring')), orient: UP_FWD },
  { ch: 'О', shape: S_OK, orient: UP_HALF },
  { ch: 'П', shape: S_TWO_TOGETHER, orient: DOWN },
  { ch: 'Р', shape: shape(spread(EXT, 4), f(60, 70, 40), EXT, spread(EXT, 8), ring('middle')), orient: UP_HALF },
  { ch: 'С', shape: S_C, orient: UP_SIDE },
  { ch: 'Т', shape: S_THREE_TOGETHER, orient: DOWN },
  { ch: 'У', shape: S_Y, orient: UP_FWD },
  { ch: 'Ф', shape: shape(f(55, 45, 25), f(55, 45, 25), f(55, 45, 25), f(55, 45, 25), ring('middle')), orient: UP_SIDE },
  { ch: 'Х', shape: S_X, orient: UP_HALF },
  { ch: 'Ц', shape: S_TWO_TOGETHER, orient: UP_FWD, motion: 'down' },
  { ch: 'Ч', shape: shape(BEAK, BEAK, FIST, FIST, ring('middle')), orient: UP_SIDE },
  { ch: 'Ш', shape: S_THREE, orient: UP_FWD },
  { ch: 'Щ', shape: S_THREE, orient: UP_FWD, motion: 'down' },
  { ch: 'Ъ', shape: S_L, orient: UP_FWD, motion: 'twistIn' },
  { ch: 'Ы', shape: shape(spread(EXT, 5), spread(EXT, 5), FIST, FIST, T_OUT), orient: DOWN_DIAG },
  { ch: 'Ь', shape: S_L, orient: UP_FWD, motion: 'shiftOut' },
  { ch: 'Э', shape: shape(CUP, FIST, FIST, FIST, cGap('index')), orient: UP_SIDE },
  { ch: 'Ю', shape: shape(ROUND, ROUND, ROUND, spread(EXT, 10), ring('index')), orient: UP_HALF },
  { ch: 'Я', shape: S_CROSS, orient: UP_FWD },
]

// ── KSL (42): RSL base + Kazakh letters ───────────────────────────────────────
const KSL_EXTRA: LetterDef[] = [
  { ch: 'Ә', shape: S_A, orient: UP_HALF, motion: 'bounce' },
  { ch: 'Ғ', shape: S_L, orient: DOWN, motion: 'arcDown' },
  { ch: 'Қ', shape: S_TWO_TOGETHER, orient: UP_FWD, motion: 'arcDown' },
  { ch: 'Ң', shape: RSL.find(l => l.ch === 'Н')!.shape, orient: UP_FWD, motion: 'down' },
  { ch: 'Ө', shape: S_OK, orient: UP_HALF, motion: 'shiftOut' },
  { ch: 'Ұ', shape: S_Y, orient: UP_FWD, motion: 'flickUp' },
  { ch: 'Ү', shape: S_TWO_SPREAD, orient: UP_FWD },
  { ch: 'Һ', shape: S_ONE, orient: DIAG_UP },
  { ch: 'І', shape: S_ONE, orient: UP_FWD },
]
const KSL_OVERRIDES: Record<string, Partial<LetterDef>> = {
  // KSL «Ы» is the "horns" handshape: index and pinky up.
  'Ы': { shape: shape(EXT, FIST, FIST, spread(EXT, 6), hold('middle')), orient: UP_FWD },
}
const KSL_ORDER = 'АӘБВГҒДЕЁЖЗИЙКҚЛМНҢОӨПРСТУҰҮФХҺЦЧШЩЪЫІЬЭЮЯ'
const kslMap = new Map<string, LetterDef>([...RSL, ...KSL_EXTRA].map(l => [l.ch, { ...l, ...KSL_OVERRIDES[l.ch] }]))
const KSL: LetterDef[] = [...KSL_ORDER].map(ch => kslMap.get(ch)!)

// ── ASL (26) ──────────────────────────────────────────────────────────────────
const ASL: LetterDef[] = [
  { ch: 'A', shape: S_A, orient: UP_FWD },
  { ch: 'B', shape: S_FLAT, orient: UP_FWD },
  { ch: 'C', shape: S_C, orient: UP_SIDE },
  { ch: 'D', shape: shape(EXT, ROUND, ROUND, ROUND, ring('middle')), orient: UP_HALF },
  { ch: 'E', shape: shape(f(20, 98, 70), f(20, 98, 70), f(20, 98, 70), f(20, 98, 70), T_TUCK), orient: UP_FWD },
  { ch: 'F', shape: S_OK, orient: UP_FWD },
  { ch: 'G', shape: shape(EXT, FIST, FIST, FIST, t(22, 30, -40, 0, 0)), orient: MEDIAL },
  { ch: 'H', shape: S_TWO_TOGETHER, orient: MEDIAL },
  { ch: 'I', shape: shape(FIST, FIST, FIST, EXT, T_ACROSS), orient: UP_FWD },
  { ch: 'J', shape: shape(FIST, FIST, FIST, EXT, T_ACROSS), orient: UP_FWD, motion: 'drawJ' },
  { ch: 'K', shape: shape(spread(EXT, 4), f(50, 0, 0, 6), FIST, FIST, { touch: 'middle', seg: 0, at: 0.35, side: 'pad', hint: t(20, 45, -60, 10, 0) }), orient: UP_FWD },
  { ch: 'L', shape: S_L, orient: UP_FWD },
  { ch: 'M', shape: shape(f(82, 95, 50), f(82, 95, 50), f(82, 95, 50), FIST, t(4, 30, -95, 40, 10)), orient: UP_FWD },
  { ch: 'N', shape: shape(f(82, 95, 50), f(82, 95, 50), FIST, FIST, t(6, 30, -95, 35, 10)), orient: UP_FWD },
  { ch: 'O', shape: S_O_ALL, orient: UP_SIDE },
  { ch: 'P', shape: shape(spread(EXT, 4), f(50, 0, 0, 6), FIST, FIST, { touch: 'middle', seg: 0, at: 0.35, side: 'pad', hint: t(20, 45, -60, 10, 0) }), orient: FWD_DOWN },
  { ch: 'Q', shape: shape(EXT, FIST, FIST, FIST, t(22, 30, -40, 0, 0)), orient: DOWN_SIDE },
  { ch: 'R', shape: S_CROSS, orient: UP_FWD },
  { ch: 'S', shape: shape(FIST, FIST, FIST, FIST, T_ACROSS), orient: UP_FWD },
  { ch: 'T', shape: shape(f(70, 95, 55), FIST, FIST, FIST, t(4, 34, -70, 18, 0)), orient: UP_FWD },
  { ch: 'U', shape: S_TWO_TOGETHER, orient: UP_FWD },
  { ch: 'V', shape: S_TWO_SPREAD, orient: UP_FWD },
  { ch: 'W', shape: S_THREE, orient: UP_FWD },
  { ch: 'X', shape: S_X, orient: UP_FWD },
  { ch: 'Y', shape: S_Y, orient: UP_FWD },
  { ch: 'Z', shape: S_ONE, orient: UP_FWD, motion: 'drawZ' },
]

export const ALPHABETS: Record<SignLang, LetterDef[]> = { rsl: RSL, ksl: KSL, asl: ASL }

export const SIGN_LANG_NAMES: Record<SignLang, string> = { rsl: 'РЖЯ', ksl: 'КЖЯ', asl: 'ASL' }

/**
 * Review status of each alphabet. RSL/KSL are drafted from the official charts
 * and must be checked by native signers before being called verified.
 */
export const STATUS: Record<SignLang, 'draft' | 'standard'> = { rsl: 'draft', ksl: 'draft', asl: 'standard' }

export function letterMap(lang: SignLang): Map<string, LetterDef> {
  return new Map(ALPHABETS[lang].map(l => [l.ch, l]))
}
