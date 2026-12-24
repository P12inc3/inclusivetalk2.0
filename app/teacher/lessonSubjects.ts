import type { Lang } from '../constants'

// The first item is the localized subject name. The rest are editable topic suggestions.
export const lessonSubjects = {
  other: {
    ru: ['Другой предмет', 'Фотосинтез', 'Программирование на Python'],
    kk: ['Басқа пән', 'Фотосинтез', 'Python тілінде бағдарламалау'],
    en: ['Other subject', 'Photosynthesis', 'Programming in Python'],
  },
  computing: {
    ru: ['Информатика и программирование', 'Основы Python', 'Базы данных и SQL', 'JavaScript и HTML'],
    kk: ['Информатика және бағдарламалау', 'Python негіздері', 'Деректер қоры және SQL', 'JavaScript және HTML'],
    en: ['Computing and programming', 'Python basics', 'Databases and SQL', 'JavaScript and HTML'],
  },
  math: {
    ru: ['Математика', 'Квадратные уравнения', 'Логарифмы', 'Геометрия'],
    kk: ['Математика', 'Квадрат теңдеу', 'Логарифмдер', 'Геометрия'],
    en: ['Mathematics', 'Quadratic equations', 'Logarithms', 'Geometry'],
  },
  physics: {
    ru: ['Физика', 'Теплопроводность', 'Электрическое поле', 'Термодинамика'],
    kk: ['Физика', 'Жылу өткізгіштік', 'Электр өрісі', 'Термодинамика'],
    en: ['Physics', 'Thermal conductivity', 'Electric fields', 'Thermodynamics'],
  },
  chemistry: {
    ru: ['Химия', 'Электролиз', 'Строение молекулы'],
    kk: ['Химия', 'Электролиз', 'Молекула құрылысы'],
    en: ['Chemistry', 'Electrolysis', 'Molecular structure'],
  },
  biology: {
    ru: ['Биология', 'Фотосинтез', 'Строение клетки', 'Экосистемы'],
    kk: ['Биология', 'Фотосинтез', 'Жасуша құрылысы', 'Экожүйелер'],
    en: ['Biology', 'Photosynthesis', 'Cell structure', 'Ecosystems'],
  },
  history: {
    ru: ['История', 'Казахское ханство', 'Великий шёлковый путь'],
    kk: ['Тарих', 'Қазақ хандығы', 'Ұлы Жібек жолы'],
    en: ['History', 'Kazakh Khanate', 'The Silk Road'],
  },
  geography: {
    ru: ['География', 'Атмосфера Земли', 'Мировой океан'],
    kk: ['География', 'Жер атмосферасы', 'Дүниежүзілік мұхит'],
    en: ['Geography', 'Earth’s atmosphere', 'The world ocean'],
  },
  kazakh: {
    ru: ['Казахский язык', 'Зат есім', 'Үндестік заңы'],
    kk: ['Қазақ тілі', 'Зат есім', 'Үндестік заңы'],
    en: ['Kazakh language', 'Зат есім', 'Үндестік заңы'],
  },
  russian: {
    ru: ['Русский язык', 'Имя существительное', 'Правописание суффиксов'],
    kk: ['Орыс тілі', 'Зат есім', 'Жұрнақтардың жазылуы'],
    en: ['Russian language', 'Nouns', 'Spelling of suffixes'],
  },
  english: {
    ru: ['Английский язык', 'Present Simple', 'Present Perfect'],
    kk: ['Ағылшын тілі', 'Present Simple', 'Present Perfect'],
    en: ['English language', 'Present Simple', 'Present Perfect'],
  },
  vocational: {
    ru: ['Специальные дисциплины', 'Техника безопасности', 'Микроконтроллеры'],
    kk: ['Арнайы пәндер', 'Қауіпсіздік техникасы', 'Микроконтроллерлер'],
    en: ['Vocational subjects', 'Workplace safety', 'Microcontrollers'],
  },
} satisfies Record<string, Record<Lang, [string, ...string[]]>>

export type Subject = keyof typeof lessonSubjects

export function readSubject(value: unknown): Subject {
  return typeof value === 'string' && Object.hasOwn(lessonSubjects, value) ? value as Subject : 'other'
}
