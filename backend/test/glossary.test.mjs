import assert from 'node:assert/strict'
import { test } from 'node:test'
import { defaultCaptionGlossary, glossarySuggestion, lessonGlossary, parseCaptionGlossary } from '../src/captionGlossary.ts'
import { subjectGlossaries } from '../src/subjectGlossaries.ts'

function suggest(subject, text, topic = '', personal = defaultCaptionGlossary) {
  return glossarySuggestion(lessonGlossary(subject, topic, personal).combined, text)
}

test('every subject provides terms, with corrections across all three lesson languages', () => {
  const examples = {
    computing: ['пай\u00adтон, джава скрипт, data base', 'Python, JavaScript, database'],
    math: ['Тендеу, гипатенуза', 'Теңдеу, гипотенуза'],
    physics: ['Жылу откізгіштик, тепло проводность', 'Жылу өткізгіштік, теплопроводность'],
    chemistry: ['комиркышкыл газы, hydro carbon', 'көмірқышқыл газы, hydrocarbon'],
    biology: ['Фото синтез, photo synthesis', 'Фотосинтез, photosynthesis'],
    history: ['казак хандыгы, silkroad', 'Қазақ хандығы, Silk Road'],
    geography: ['жауын шашын, лито сфера', 'жауын-шашын, литосфера'],
    kazakh: ['зат есим, ундестик заны', 'зат есім, үндестік заңы'],
    russian: ['дее причастие, соз тиркеси', 'деепричастие, сөз тіркесі'],
    english: ['презент перфект, осы шак', 'Present Perfect, осы шақ'],
    vocational: ['енбек кауипсиздиги, микро контроллер', 'еңбек қауіпсіздігі, микроконтроллер'],
  }
  assert.deepEqual(Object.keys(examples).sort(), Object.keys(subjectGlossaries).filter(id => id !== 'other').sort())
  for (const [id, [raw, expected]] of Object.entries(examples)) {
    assert.equal(suggest(id, raw), expected, id)
    assert.equal(suggest(id, expected), undefined, id)
  }
})

test('Kazakh suffixes stay attached to known terms, with a hyphen after Latin names', () => {
  for (const [raw, expected] of [
    ['Бүгін пайтонда деректер корын оқимыз.', 'Бүгін Python-да деректер қорын оқимыз.'],
    ['пайтоннын, пайтонга, Pythonмен, пайтон-да', 'Python-ның, Python-ға, Python-мен, Python-да'],
    ['джава скриптте, дерек корлардын', 'JavaScript-те, дерекқорлардың'],
    ['деректер   корында, деректер корынын', 'деректер қорында, деректер қорының'],
    ['Аружан, 12.5% и пайтон да', 'Аружан, 12.5% и Python да'],
  ]) {
    assert.equal(suggest('computing', raw), expected)
    assert.equal(suggest('computing', expected), undefined)
  }
  assert.equal(suggest('physics', 'жылу откизгиштиктин'), 'жылу өткізгіштіктің')
  assert.equal(suggest('physics', 'жылу откизгиштигин'), 'жылу өткізгіштігін')
  assert.equal(suggest('computing', 'Пайтончик, пайтон2, а_пайтон, 3пайтон, қате 42'), undefined)
})

test('topic enables individual terms only and never supplies arbitrary replacement instructions', () => {
  assert.equal(suggest('biology', 'пайтонда'), undefined)
  assert.equal(suggest('other', 'пай тон, фото синтез'), undefined)
  assert.equal(suggest('biology', 'пайтонда, джава скрипт', 'Python-да есептеу'), 'Python-да, джава скрипт')
  assert.equal(suggest('other', 'алма', 'банан = алма'), undefined)
  const invalid = lessonGlossary('__proto__', 42, defaultCaptionGlossary)
  assert.equal(invalid.subject, 'other')
  assert.equal(invalid.topic, '')
  assert.equal(lessonGlossary('math', 'x'.repeat(200), defaultCaptionGlossary).topic.length, 120)
})

test('personal aliases win, with literal punctuation and longest matches', () => {
  const manual = parseCaptionGlossary('Py = пайтон\nNext.js = некст\nC++ = си плюс плюс\nқұрал')
  assert.equal(suggest('computing', 'пайтонда, некст, си плюс плюс, куралдар', '', manual), 'Py-да, Next.js, C++, құралдар')
  assert.equal(suggest('computing', 'NextXjs, C++++, Python-да', '', manual), undefined)
  assert.equal(suggest('math', 'квадрат тендеу'), 'квадрат теңдеу')
  assert.equal(parseCaptionGlossary('A = x\nB = x'), null)
})
