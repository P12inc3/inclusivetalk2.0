import { createHash, randomBytes, randomUUID } from 'node:crypto'
import { db } from './archiveDatabase.js'

export const RETENTION_MS = 7 * 24 * 60 * 60 * 1000
const STALE_MS = 90_000
const owner = randomUUID()
const prefix = db.postgres ? 'inclusivetalk.' : ''
const lessons = prefix + 'lessons'
const participants = prefix + 'participants'
const captions = prefix + 'captions'

export interface Caption {
  id: string
  seq: number
  version: number
  text: string
  lang: string
}

export async function openArchive() {
  if (db.postgres) await db.query('CREATE SCHEMA IF NOT EXISTS inclusivetalk')
  await db.query(`CREATE TABLE IF NOT EXISTS ${lessons} (
    id TEXT PRIMARY KEY,
    ended_at BIGINT,
    interrupted INTEGER NOT NULL DEFAULT 0
    ${db.postgres ? ', owner TEXT NOT NULL, last_seen BIGINT NOT NULL' : ''}
  )`)
  await db.query(`CREATE TABLE IF NOT EXISTS ${participants} (
    lesson_id TEXT NOT NULL REFERENCES ${lessons}(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL,
    PRIMARY KEY (lesson_id, token_hash)
  )`)
  await db.query(`CREATE TABLE IF NOT EXISTS ${captions} (
    seq ${db.postgres ? 'SERIAL PRIMARY KEY' : 'INTEGER PRIMARY KEY AUTOINCREMENT'},
    lesson_id TEXT NOT NULL REFERENCES ${lessons}(id) ON DELETE CASCADE,
    id TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    text TEXT NOT NULL,
    lang TEXT NOT NULL,
    UNIQUE (lesson_id, id)
  )`)
  await db.query(`CREATE INDEX IF NOT EXISTS captions_in_lesson ON ${captions} (lesson_id, seq)`)
  await db.query(`CREATE INDEX IF NOT EXISTS lesson_end ON ${lessons} (ended_at)`)
  if (!db.postgres) {
    await db.query('UPDATE lessons SET ended_at = ?, interrupted = 1 WHERE ended_at IS NULL', [Date.now()])
  }
  await maintainArchive(false)
}

let nextPurge = 0
let checkOrphans = true
export async function maintainArchive(active: boolean) {
  const now = Date.now()
  if (db.postgres && active) {
    await db.query(`UPDATE ${lessons} SET last_seen = ? WHERE owner = ? AND ended_at IS NULL`, [now, owner])
  }
  // A rolling restart can briefly have two processes. Never close the old
  // process's rooms until it has stopped refreshing them for three heartbeats.
  if (db.postgres && (checkOrphans || now >= nextPurge)) {
    await db.query(`UPDATE ${lessons} SET ended_at = last_seen, interrupted = 1
      WHERE ended_at IS NULL AND owner <> ? AND last_seen <= ?`, [owner, now - STALE_MS])
    checkOrphans = (await db.query(`SELECT 1 FROM ${lessons} WHERE ended_at IS NULL AND owner <> ? LIMIT 1`, [owner])).length > 0
  }
  if (now >= nextPurge) {
    await db.query(`DELETE FROM ${lessons} WHERE ended_at <= ?`, [now - RETENTION_MS])
    nextPurge = now + 60 * 60 * 1000
  }
}

export async function closeArchive() {
  try {
    if (db.postgres) await db.query(`UPDATE ${lessons} SET ended_at = ?, interrupted = 1
      WHERE ended_at IS NULL AND owner = ?`, [Date.now(), owner])
  } finally {
    await db.close()
  }
}

export async function createLesson() {
  const id = randomUUID()
  if (db.postgres) {
    await db.query(`INSERT INTO ${lessons} (id, owner, last_seen) VALUES (?, ?, ?)`, [id, owner, Date.now()])
  } else {
    await db.query('INSERT INTO lessons (id) VALUES (?)', [id])
  }
  return id
}

export async function finishLesson(lessonId: string, interrupted: boolean) {
  const [row] = await db.query<{ ended_at: number | string }>(
    `UPDATE ${lessons} SET ended_at = COALESCE(ended_at, ?),
      interrupted = CASE WHEN ended_at IS NULL THEN ? ELSE interrupted END
      WHERE id = ? RETURNING ended_at`, [Date.now(), Number(interrupted), lessonId])
  return Number(row.ended_at) + RETENTION_MS
}

function hashToken(token: string): string {
  return createHash('sha256').update(token).digest('hex')
}

export async function grantDownload(lessonId: string) {
  const token = randomBytes(32).toString('base64url')
  await db.query(`INSERT INTO ${participants} (lesson_id, token_hash) VALUES (?, ?)`, [lessonId, hashToken(token)])
  return token
}

export async function findParticipantLesson(lessonId: string, token: string) {
  if (!/^[\w-]{43}$/.test(token)) return
  const [row] = await db.query<{ ended_at: number | string | null; interrupted: number }>(`
    SELECT ended_at, interrupted FROM ${lessons} l
    JOIN ${participants} p ON l.id = p.lesson_id
    WHERE l.id = ? AND token_hash = ?
      AND (ended_at IS NULL OR ended_at > ?)
  `, [lessonId, hashToken(token), Date.now() - RETENTION_MS])
  if (!row) return
  return {
    expiresAt: row.ended_at === null ? null : Number(row.ended_at) + RETENTION_MS,
    interrupted: !!row.interrupted,
  }
}

export async function findCaption(lessonId: string, id: string): Promise<Caption | undefined> {
  return (await db.query<Caption>(`SELECT id, seq, version, text, lang FROM ${captions}
    WHERE lesson_id = ? AND id = ?`, [lessonId, id]))[0]
}

export async function appendCaption(lessonId: string, id: string, text: string, lang: string) {
  const [inserted] = await db.query<Caption>(`INSERT INTO ${captions} (lesson_id, id, text, lang)
    SELECT id, ?, ?, ? FROM ${lessons} WHERE id = ? AND ended_at IS NULL
    ON CONFLICT (lesson_id, id) DO NOTHING RETURNING id, seq, version, text, lang`, [id, text, lang, lessonId])
  const caption = inserted ?? await findCaption(lessonId, id)
  if (!caption) throw new Error('Lesson closed')
  return { caption, inserted: !!inserted }
}

export async function editCaption(lessonId: string, id: string, version: number, text: string) {
  const [caption] = await db.query<Caption>(`UPDATE ${captions} SET text = ?, version = version + 1
    WHERE lesson_id = ? AND id = ? AND version = ?
    AND EXISTS (SELECT 1 FROM ${lessons} WHERE id = ? AND ended_at IS NULL)
    RETURNING id, seq, version, text, lang`, [text, lessonId, id, version, lessonId])
  return caption
}

export async function recentCaptions(lessonId: string, limit = 200): Promise<Caption[]> {
  return (await db.query<Caption>(`SELECT id, seq, version, text, lang FROM ${captions}
    WHERE lesson_id = ? ORDER BY seq DESC LIMIT ?`, [lessonId, limit])).reverse()
}

export async function lectureText(lessonId: string): Promise<string> {
  const lines = await db.query<{ text: string }>(`SELECT text FROM ${captions} WHERE lesson_id = ? ORDER BY seq`, [lessonId])
  return lines.map(line => line.text).join('\n\n') + (lines.length ? '\n' : '')
}
