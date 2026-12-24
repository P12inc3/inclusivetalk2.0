import { createHash, randomBytes, randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DatabaseSync } from 'node:sqlite'

const RETENTION_MS = 7 * 24 * 60 * 60 * 1000

export interface Caption {
  id: string
  seq: number
  version: number
  text: string
  lang: string
}

// Use the same database whether launched from the repository root or backend/.
const path = process.env.LESSON_DB_PATH || fileURLToPath(new URL('../data/lessons.sqlite', import.meta.url))
if (path !== ':memory:') mkdirSync(dirname(path), { recursive: true })
const db = new DatabaseSync(path)
db.exec(`
  PRAGMA journal_mode = WAL;
  PRAGMA synchronous = FULL;
  PRAGMA busy_timeout = 5000;
  PRAGMA foreign_keys = ON;
  CREATE TABLE IF NOT EXISTS lessons (
    id TEXT PRIMARY KEY,
    ended_at INTEGER,
    interrupted INTEGER NOT NULL DEFAULT 0
  );
  CREATE TABLE IF NOT EXISTS participants (
    lesson_id TEXT NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL,
    PRIMARY KEY (lesson_id, token_hash)
  );
  CREATE TABLE IF NOT EXISTS captions (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id TEXT NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    id TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    text TEXT NOT NULL,
    lang TEXT NOT NULL,
    UNIQUE (lesson_id, id)
  );
  CREATE INDEX IF NOT EXISTS captions_in_lesson ON captions (lesson_id, seq);
`)

// Live sockets belong to one process. A restart leaves a downloadable partial transcript.
db.prepare('UPDATE lessons SET ended_at = ?, interrupted = 1 WHERE ended_at IS NULL').run(Date.now())
purgeExpiredLessons()

export function purgeExpiredLessons(): void {
  db.prepare('DELETE FROM lessons WHERE ended_at <= ?').run(Date.now() - RETENTION_MS)
}

export function createLesson(): string {
  const id = randomUUID()
  db.prepare('INSERT INTO lessons (id) VALUES (?)').run(id)
  return id
}

export function finishLesson(lessonId: string, interrupted: boolean): void {
  db.prepare('UPDATE lessons SET ended_at = ?, interrupted = ? WHERE id = ? AND ended_at IS NULL')
    .run(Date.now(), Number(interrupted), lessonId)
}

function hashToken(token: string): string {
  return createHash('sha256').update(token).digest('hex')
}

export function grantDownload(lessonId: string): string {
  const token = randomBytes(32).toString('base64url')
  db.prepare('INSERT INTO participants VALUES (?, ?)').run(lessonId, hashToken(token))
  return token
}

export function findParticipantLesson(lessonId: string, token: string) {
  if (!/^[\w-]{43}$/.test(token)) return
  return db.prepare(`
    SELECT ended_at AS endedAt, interrupted FROM lessons
    JOIN participants ON lessons.id = participants.lesson_id
    WHERE lessons.id = ? AND token_hash = ?
      AND (ended_at IS NULL OR ended_at > ?)
  `).get(lessonId, hashToken(token), Date.now() - RETENTION_MS) as
    { endedAt: number | null; interrupted: number } | undefined
}

export function findCaption(lessonId: string, id: string): Caption | undefined {
  return db.prepare('SELECT id, seq, version, text, lang FROM captions WHERE lesson_id = ? AND id = ?')
    .get(lessonId, id) as unknown as Caption | undefined
}

export function appendCaption(lessonId: string, id: string, text: string, lang: string) {
  const result = db.prepare('INSERT OR IGNORE INTO captions (lesson_id, id, text, lang) VALUES (?, ?, ?, ?)')
    .run(lessonId, id, text, lang)
  return { caption: findCaption(lessonId, id)!, inserted: Number(result.changes) === 1 }
}

export function editCaption(lessonId: string, id: string, version: number, text: string): boolean {
  return Number(db.prepare(
    'UPDATE captions SET text = ?, version = version + 1 WHERE lesson_id = ? AND id = ? AND version = ?',
  ).run(text, lessonId, id, version).changes) === 1
}

export function recentCaptions(lessonId: string, limit = 200): Caption[] {
  return (db.prepare(
    'SELECT id, seq, version, text, lang FROM captions WHERE lesson_id = ? ORDER BY seq DESC LIMIT ?',
  ).all(lessonId, limit) as unknown as Caption[]).reverse()
}

export function lectureText(lessonId: string): string {
  const lines = db.prepare('SELECT text FROM captions WHERE lesson_id = ? ORDER BY seq').all(lessonId)
  return lines.map(line => line.text).join('\n\n') + (lines.length ? '\n' : '')
}
