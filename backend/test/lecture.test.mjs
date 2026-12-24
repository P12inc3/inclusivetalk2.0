import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { mkdtemp, rm } from 'node:fs/promises'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createInterface } from 'node:readline'
import { test } from 'node:test'
import WebSocket from 'ws'
import { Client } from 'pg'

const postgres = process.env.TEST_LESSON_DATABASE_URL
if (process.env.npm_lifecycle_event === 'test:postgres' && !postgres) {
  throw new Error('Set TEST_LESSON_DATABASE_URL to a dedicated test database')
}
if (postgres && postgres === process.env.LESSON_DATABASE_URL) {
  throw new Error('Use a separate database for tests')
}

async function startBackend(t, env) {
  // Tests must never use the configured production archive.
  const config = { ...process.env, ...env, PORT: '0' }
  delete config.LESSON_DATABASE_URL
  if (postgres) config.LESSON_DATABASE_URL = postgres
  const child = spawn(process.execPath, ['--import', 'tsx', 'src/server.ts'], {
    cwd: new URL('../', import.meta.url),
    env: config,
    stdio: ['ignore', 'pipe', 'inherit'],
  })
  const exited = once(child, 'exit')
  async function stop() {
    if (child.exitCode === null && child.signalCode === null) child.kill('SIGKILL')
    await exited
  }
  t.after(stop)

  const output = []
  child.stdout.on('data', chunk => output.push(chunk.toString()))
  const logs = createInterface({ input: child.stdout })
  for await (const line of logs) {
    const port = line.match(/Server listening at http:\/\/127\.0\.0\.1:(\d+)/)?.[1]
    if (port) return { url: 'http://127.0.0.1:' + port, stop, output }
  }
  throw new Error('Backend exited before it started listening')
}

async function connect(t, url, registration) {
  const ws = new WebSocket(url.replace('http:', 'ws:') + '/ws')
  const inbox = []
  ws.on('message', data => inbox.push(JSON.parse(String(data))))
  await once(ws, 'open', { signal: AbortSignal.timeout(3000) })
  t.after(() => ws.terminate())

  return {
    send: payload => ws.send(JSON.stringify(payload)),
    close: () => ws.close(),
    async next(type) {
      const signal = AbortSignal.timeout(5000)
      for (;;) {
        const index = inbox.findIndex(message => message.type === type)
        if (index >= 0) return inbox.splice(index, 1)[0]
        await once(ws, 'message', { signal })
      }
    },
    register: () => ws.send(JSON.stringify({ type: 'register', ...registration })),
  }
}

test('lecture access, confirmed corrections and persisted export', { timeout: 20000 }, async t => {
  const folder = await mkdtemp(join(tmpdir(), 'inclusivetalk-'))
  const provider = createServer((_request, response) => {
    response.setHeader('Content-Type', 'application/json')
    response.end(JSON.stringify({
      choices: [{ message: { content: JSON.stringify({ from: 'футбол', to: 'фтор' }) } }],
    }))
  })
  provider.listen(0, '127.0.0.1')
  await once(provider, 'listening')

  const env = {
    LESSON_DB_PATH: join(folder, 'archive.sqlite'),
    AI_CHAT_COMPLETIONS_URL: 'http://127.0.0.1:' + provider.address().port,
    AI_MODEL: 'test',
    AI_API_KEY: '',
  }
  let backend
  try {
    backend = await startBackend(t, env)
    const code = '123456'
    const teacher = await connect(t, backend.url, { role: 'teacher', code, language: 'ru' })
    teacher.register()
    const registered = await teacher.next('registered')
    assert.equal(registered.aiAvailable, true)
    assert.equal(registered.glossary, '')
    const student = await connect(t, backend.url, { role: 'student', code, name: 'Студент' })
    student.register()
    const { lessonId, downloadToken } = await student.next('joined')
    function download(url = backend.url, token = downloadToken, format) {
      const suffix = format ? '?format=' + format : ''
      return fetch(url + '/lessons/' + lessonId + '/transcript' + suffix, {
        headers: token ? { Authorization: 'Bearer ' + token } : {},
      })
    }

    const status = (token = downloadToken) => fetch(backend.url + '/lessons/' + lessonId + '/status', {
      headers: { Authorization: 'Bearer ' + token },
    })
    assert.equal((await status('x'.repeat(43))).status, 404)
    assert.deepEqual(await (await status()).json(), { expiresAt: null, interrupted: false })
    assert.equal((await download(backend.url, '')).status, 404)
    assert.equal((await download()).status, 409)
    assert.equal((await download(backend.url, downloadToken, 'pdf')).status, 409)
    teacher.send({ type: 'caption_ai', enabled: true })
    assert.equal((await teacher.next('caption_ai')).enabled, true)
    const phrase = { type: 'transcript', id: 'first', text: 'Сегодня изучаем футбол.', lang: 'ru' }
    teacher.send(phrase)
    assert.equal((await student.next('transcript')).text, phrase.text)
    const hint = await teacher.next('caption_suggestion')
    assert.equal(hint.text, 'Сегодня изучаем фтор.')
    teacher.send(phrase)
    assert.equal((await teacher.next('caption')).caption.version, 1)
    assert.equal((await teacher.next('caption')).caption.version, 1)

    student.send({ type: 'caption_edit', id: hint.id, version: hint.version, text: 'Подмена' })
    teacher.send({ type: 'caption_edit', id: hint.id, version: hint.version, text: hint.text })
    assert.equal((await student.next('caption_updated')).caption.text, hint.text)
    assert.equal((await teacher.next('caption')).caption.version, 2)
    teacher.send({ type: 'caption_edit', id: hint.id, version: hint.version, text: 'Устаревшая редакция' })
    assert.equal((await teacher.next('caption_conflict')).caption.text, hint.text)
    teacher.send({ type: 'caption_edit', id: hint.id, version: 2, text: 'Сегодня изучаем фтор и хлор.' })
    assert.equal((await student.next('caption_updated')).caption.version, 3)
    await teacher.next('caption')

    teacher.send({ type: 'caption_ai', enabled: false })
    assert.equal((await teacher.next('caption_ai')).enabled, false)
    const lessonGlossary = 'Python = пайтон\nфотосинтез = фото синтез\nжылу өткізгіштік = жылу откизгиштик'
    teacher.send({ type: 'caption_glossary', glossary: lessonGlossary })
    assert.equal((await teacher.next('caption_glossary')).glossary, lessonGlossary)
    teacher.send({ type: 'transcript', id: 'python', text: 'Бүгін пайтон үйренеміз.', lang: 'kk' })
    assert.equal((await student.next('transcript')).text, 'Бүгін пайтон үйренеміз.')
    await teacher.next('caption')
    const glossaryHint = await teacher.next('caption_suggestion')
    assert.equal(glossaryHint.source, 'glossary')
    assert.equal(glossaryHint.text, 'Бүгін Python үйренеміз.')
    teacher.send({ type: 'caption_edit', id: glossaryHint.id, version: glossaryHint.version, text: glossaryHint.text })
    assert.equal((await student.next('caption_updated')).caption.text, glossaryHint.text)
    await teacher.next('caption')

    teacher.send({
      type: 'transcript', id: 'science', text: 'Термины: фото синтез, жылу откизгиштик, пайтончик.', lang: 'ru',
    })
    assert.equal((await student.next('transcript')).text, 'Термины: фото синтез, жылу откизгиштик, пайтончик.')
    await teacher.next('caption')
    const customHint = await teacher.next('caption_suggestion')
    assert.equal(customHint.text, 'Термины: фотосинтез, жылу өткізгіштік, пайтончик.')
    teacher.send({ type: 'caption_edit', id: customHint.id, version: customHint.version, text: customHint.text })
    assert.equal((await student.next('caption_updated')).caption.text, customHint.text)
    await teacher.next('caption')
    student.close()

    const resumed = await connect(t, backend.url, { role: 'student', code, name: 'Студент', lessonId, downloadToken })
    resumed.register()
    const rejoined = await resumed.next('joined')
    assert.equal(rejoined.downloadToken, downloadToken)
    assert.deepEqual(rejoined.captions.map(caption => caption.version), [3, 2, 2])
    resumed.close()

    teacher.send({ type: 'end_lesson' })
    await teacher.next('lesson_ended')
    const ended = await (await status()).json()
    assert.equal(ended.interrupted, false)
    assert.ok(Math.abs(ended.expiresAt - Date.now() - 7 * 86400000) < 5000)
    const file = await download()
    assert.match(file.headers.get('content-type'), /text\/plain; charset=utf-8/i)
    const expected = 'Сегодня изучаем фтор и хлор.\n\nБүгін Python үйренеміз.\n\nТермины: фотосинтез, жылу өткізгіштік, пайтончик.\n'
    assert.equal(await file.text(), expected)
    assert.equal((await download(backend.url, '', 'pdf')).status, 404)
    assert.equal((await download(backend.url, downloadToken, 'doc')).status, 400)
    for (const [format, mime, prefix] of [
      ['docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'PK'],
      ['pdf', 'application/pdf', '%PDF-'],
    ]) {
      const response = await download(backend.url, downloadToken, format)
      assert.equal(response.status, 200)
      assert.equal(response.headers.get('content-type'), mime)
      assert.match(response.headers.get('content-disposition'), new RegExp('\\.' + format + '"$'))
      const buffer = Buffer.from(await response.arrayBuffer())
      assert.equal(buffer.subarray(0, prefix.length).toString(), prefix)
    }
    const late = await connect(t, backend.url, { role: 'student', code, name: 'Поздний вход' })
    late.register()
    assert.equal((await late.next('error')).code, 'room_not_found')

    const otherTeacher = await connect(t, backend.url, { role: 'teacher', code, language: 'kk' })
    otherTeacher.register()
    await otherTeacher.next('registered')
    const second = await connect(t, backend.url, { role: 'student', code, name: 'Другой участник' })
    second.register()
    const secondGrant = await second.next('joined')
    assert.notEqual(secondGrant.lessonId, lessonId)
    assert.equal((await download(backend.url, secondGrant.downloadToken)).status, 404)

    await backend.stop()
    backend = await startBackend(t, env)
    assert.deepEqual(await (await status()).json(), ended)
    assert.equal(await (await download()).text(), expected)
    for (const format of ['pdf', 'docx']) {
      const archived = await download(backend.url, downloadToken, format)
      assert.equal(archived.status, 200)
      assert.ok((await archived.arrayBuffer()).byteLength > 1000)
    }
  } finally {
    await backend?.stop()
    provider.close()
    await rm(folder, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 })
  }
})

test('mixed lesson preserves both caption languages and combines personal and subject hints', async t => {
  const { url } = await startBackend(t, { LESSON_DB_PATH: ':memory:' })
  const code = '474216'
  const teacher = await connect(t, url, {
    role: 'teacher', code, language: 'mixed', subject: 'biology', glossary: 'Excel = эксель',
  })
  teacher.register()
  await teacher.next('registered')
  const student = await connect(t, url, { role: 'student', code, name: 'Test' })
  student.register()
  assert.equal((await student.next('joined')).language, 'mixed')
  const raw = 'Бүгін фото синтез, откройте эксель.'
  teacher.send({ type: 'transcript', id: 'first', text: raw, lang: 'kk' })
  const first = await student.next('transcript')
  assert.equal(first.text, raw)
  assert.equal(first.lang, 'kk')
  const hint = await teacher.next('caption_suggestion')
  assert.equal(hint.text, 'Бүгін фотосинтез, откройте Excel.')
  teacher.send({ type: 'caption_edit', id: hint.id, version: hint.version, text: hint.text })
  assert.equal((await student.next('caption_updated')).caption.text, hint.text)
  teacher.send({ type: 'transcript', id: 'second', text: 'Следующий слайд.', lang: 'ru' })
  assert.equal((await student.next('transcript')).lang, 'ru')
  for (const language of ['ru', 'mixed']) {
    teacher.send({ type: 'language', language })
    assert.equal((await student.next('lesson_language')).language, language)
  }
  teacher.send({ type: 'end_lesson' })
  await student.next('room_closed')
})

test('lesson context survives reconnects and only confirmed subject hints reach the archive', async t => {
  const { url } = await startBackend(t, { LESSON_DB_PATH: ':memory:' })
  const code = '574216'
  const topic = 'Фотосинтез және Python'
  const teacher = await connect(t, url, { role: 'teacher', code, language: 'kk', subject: 'biology', topic })
  teacher.register()
  const { teacherToken, subjectTerms, glossary } = await teacher.next('registered')
  assert.equal(glossary, '')
  assert.ok(subjectTerms.includes('Python') && subjectTerms.includes('фотосинтез'))
  const student = await connect(t, url, { role: 'student', code, name: 'Test' })
  student.register()
  const joined = await student.next('joined')
  assert.equal(joined.glossary, undefined)
  assert.equal(joined.topic, undefined)
  teacher.close()
  await student.next('teacher_disconnected')
  const resumed = await connect(t, url, { role: 'teacher', code, token: teacherToken, subject: 'math' })
  resumed.register()
  const context = await resumed.next('registered')
  assert.equal(context.subject, 'biology')
  assert.equal(context.topic, topic)
  assert.deepEqual(context.subjectTerms, subjectTerms)
  const custom = 'Excel = эксель'
  resumed.send({ type: 'caption_glossary', glossary: custom })
  assert.equal((await resumed.next('caption_glossary')).glossary, custom)
  const raw = 'Бүгін пайтонда фото синтез, эксель.'
  resumed.send({ type: 'transcript', id: 'first', text: raw, lang: 'kk' })
  assert.equal((await student.next('transcript')).text, raw)
  const hint = await resumed.next('caption_suggestion')
  assert.equal(hint.source, 'glossary')
  assert.equal(hint.text, 'Бүгін Python-да фотосинтез, Excel.')
  resumed.send({ type: 'caption_edit', id: hint.id, version: hint.version, text: hint.text })
  assert.equal((await student.next('caption_updated')).caption.text, hint.text)
  resumed.send({ type: 'caption_glossary', glossary: '' })
  await resumed.next('caption_glossary')
  resumed.send({ type: 'transcript', id: 'second', text: raw, lang: 'ru' })
  assert.equal((await resumed.next('caption_suggestion')).text, 'Бүгін Python-да фотосинтез, эксель.')
  resumed.send({ type: 'end_lesson' })
  await student.next('room_closed')
  const download = await fetch(url + '/lessons/' + joined.lessonId + '/transcript', {
    headers: { Authorization: 'Bearer ' + joined.downloadToken },
  })
  assert.equal(await download.text(), hint.text + '\n\n' + raw + '\n')
})

test('feedback survives both reconnects without duplicates or personal data in logs', async t => {
  const { url, output } = await startBackend(t, { LESSON_DB_PATH: ':memory:' })
  const code = '879421'
  const name = 'PrivateStudent'
  const text = 'PrivateQuestion'
  const teacher = await connect(t, url, { role: 'teacher', code })
  teacher.register()
  const { teacherToken } = await teacher.next('registered')
  const student = await connect(t, url, { role: 'student', code, name })
  student.register()
  const { studentId, lessonId, downloadToken } = await student.next('joined')
  teacher.close()
  await student.next('teacher_disconnected')

  const question = { type: 'question', text, feedbackId: 'question-1' }
  student.send(question)
  student.send(question)
  student.send({ type: 'signal', signalId: 'undo', signalType: 'repeat' })
  student.send({ type: 'signal_cancel', signalId: 'undo' })
  await student.next('cancel_confirmed')
  student.send({ type: 'signal', signalId: 'slow', signalType: 'slow' })
  const resumedTeacher = await connect(t, url, { role: 'teacher', code, token: teacherToken })
  resumedTeacher.register()
  await resumedTeacher.next('registered')
  await student.next('teacher_reconnected')
  const queued = await resumedTeacher.next('question')
  assert.equal(queued.text, text)
  assert.equal(queued.studentId, studentId)
  assert.equal((await resumedTeacher.next('signal')).signalId, 'slow')
  assert.equal((await resumedTeacher.next('signal_cancelled')).signalId, 'undo')
  const receipt = { studentId, feedbackId: question.feedbackId }
  resumedTeacher.send({ type: 'received', ...receipt })
  assert.equal((await student.next('delivered')).feedbackId, question.feedbackId)
  student.close()
  await resumedTeacher.next('student_left')
  resumedTeacher.send({ type: 'ack', ...receipt })
  await resumedTeacher.next('ack_confirmed')

  const resumedStudent = await connect(t, url, {
    role: 'student', code, name, lessonId, downloadToken, awaiting: [question.feedbackId],
  })
  resumedStudent.register()
  const joined = await resumedStudent.next('joined')
  assert.equal(joined.studentId, studentId)
  assert.equal(joined.teacherConnected, true)
  assert.equal((await resumedStudent.next('acknowledged')).feedbackId, question.feedbackId)
  resumedStudent.send(question)
  resumedStudent.send({ ...question, feedbackId: 'question-2' })
  assert.equal((await resumedTeacher.next('question')).feedbackId, 'question-2')
  resumedTeacher.send({ type: 'end_lesson' })
  await resumedTeacher.next('lesson_ended')
  for (const value of [text, name, downloadToken, teacherToken, studentId]) {
    assert.equal(output.join('').includes(value), false)
  }
  const expired = await connect(t, url, { role: 'teacher', code, token: teacherToken })
  expired.register()
  assert.equal((await expired.next('error')).code, 'lesson_expired')
})

test('ordered archive includes a burst of more than 200 captions, edits and the final phrase', { timeout: 30000 }, async t => {
  const { url } = await startBackend(t, { LESSON_DB_PATH: ':memory:' })
  const code = '421487'
  const teacher = await connect(t, url, { role: 'teacher', code })
  teacher.register()
  await teacher.next('registered')
  const student = await connect(t, url, { role: 'student', code, name: 'Test' })
  student.register()
  const { lessonId, downloadToken } = await student.next('joined')
  const phrases = Array.from({ length: 220 }, (_, i) => 'Қазақша — фраза ' + i)
  for (const [i, text] of phrases.entries()) teacher.send({ type: 'transcript', id: String(i), text })
  teacher.send({ type: 'transcript', id: '99', text: 'duplicate' })
  phrases[0] = 'Фотосинтез'
  teacher.send({ type: 'caption_edit', id: '0', version: 1, text: phrases[0] })
  teacher.send({ type: 'end_lesson' })
  const closed = await student.next('room_closed')
  assert.equal(closed.reason, 'ended_by_teacher')
  const headers = { Authorization: 'Bearer ' + downloadToken }
  const endpoint = url + '/lessons/' + lessonId
  const status = await (await fetch(endpoint + '/status', { headers })).json()
  assert.equal(status.expiresAt, closed.expiresAt)
  const response = await fetch(endpoint + '/transcript', { headers })
  assert.equal(await response.text(), phrases.join('\n\n') + '\n')
})

test('PostgreSQL protects live rooms, recovers after a crash and purges expired grants', { skip: !postgres }, async t => {
  const db = new Client({ connectionString: postgres })
  await db.connect()
  t.after(() => db.end())
  const backend = await startBackend(t, {})
  const code = '382219'
  const teacher = await connect(t, backend.url, { role: 'teacher', code })
  teacher.register()
  await teacher.next('registered')
  const student = await connect(t, backend.url, { role: 'student', code, name: 'Test' })
  student.register()
  const { lessonId, downloadToken } = await student.next('joined')
  const text = 'Сақталған мәтін'
  teacher.send({ type: 'transcript', id: 'saved', text })
  await teacher.next('caption')
  const headers = { Authorization: 'Bearer ' + downloadToken }
  const request = (server, resource) => fetch(server.url + '/lessons/' + lessonId + '/' + resource, { headers })
  const overlapping = await startBackend(t, {})
  assert.equal((await request(overlapping, 'transcript')).status, 409)
  await overlapping.stop()
  await backend.stop()
  // Age only this test's lesson to simulate three missed heartbeats.
  const stale = Date.now() - 100000
  await db.query('UPDATE inclusivetalk.lessons SET last_seen = $1 WHERE id = $2', [stale, lessonId])
  const recovered = await startBackend(t, {})
  assert.deepEqual(await (await request(recovered, 'status')).json(), {
    expiresAt: stale + 7 * 86400000, interrupted: true,
  })
  assert.equal(await (await request(recovered, 'transcript')).text(), text + '\n')
  await db.query('UPDATE inclusivetalk.lessons SET ended_at = $1 WHERE id = $2', [Date.now() - 7 * 86400000, lessonId])
  for (const resource of ['status', 'transcript']) assert.equal((await request(recovered, resource)).status, 404)
  await recovered.stop()
  await startBackend(t, {})
  for (const table of ['participants', 'captions']) {
    const rows = await db.query('SELECT 1 FROM inclusivetalk.' + table + ' WHERE lesson_id = $1', [lessonId])
    assert.equal(rows.rowCount, 0)
  }
})
