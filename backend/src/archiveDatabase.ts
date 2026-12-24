import { mkdirSync } from 'node:fs'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DatabaseSync } from 'node:sqlite'
import { Pool } from 'pg'

type Params = (string | number)[]
interface Database {
  postgres: boolean
  query<T>(sql: string, args?: Params): Promise<T[]>
  close(): Promise<void>
}

// Only static statements use '?' placeholders. All user data is bound separately.
function openDatabase(): Database {
  const url = process.env.LESSON_DATABASE_URL
  if (url !== undefined) {
    if (!/^postgres(ql)?:\/\//.test(url)) throw new Error('Invalid LESSON_DATABASE_URL')
    const pool = new Pool({
      connectionString: url, max: 5, connectionTimeoutMillis: 5000,
      idleTimeoutMillis: 30000, statement_timeout: 10000, query_timeout: 12000,
    })
    pool.on('error', () => console.error('Archive connection lost'))
    return {
      postgres: true,
      async query<T>(sql: string, args: Params = []) {
        let n = 0
        const result = await pool.query(sql.replace(/\?/g, () => '$' + ++n), args)
        return result.rows as T[]
      },
      close: () => pool.end(),
    }
  }
  const path = process.env.LESSON_DB_PATH || fileURLToPath(new URL('../data/lessons.sqlite', import.meta.url))
  if (path !== ':memory:') mkdirSync(dirname(path), { recursive: true })
  const db = new DatabaseSync(path)
  db.exec('PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL; PRAGMA busy_timeout = 5000; PRAGMA foreign_keys = ON;')
  return {
    postgres: false,
    async query<T>(sql: string, args: Params = []) {
      return db.prepare(sql).all(...args) as T[]
    },
    async close() { db.close() },
  }
}

export const db = openDatabase()
