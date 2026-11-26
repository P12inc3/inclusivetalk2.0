"""SQLite layer: schema, build-from-catalogs, import, backup, search.
Six independent tables (no cross-language mixing): rsl_signs rsl_phrases ksl_signs ksl_phrases asl_signs asl_phrases.
CLI:  python tools/db.py build | backup | import <lang> <signs|phrases> <file.jsonl> | search <lang> <query> | stats"""
import sqlite3, json, sys, shutil, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / 'db' / 'translator.sqlite'
LANGS = ('rsl', 'ksl', 'asl')
KINDS = ('signs', 'phrases')
STATUSES = ('VERIFIED', 'SOURCE_VERIFIED', 'NEEDS_REVIEW', 'ANIMATION_MISSING', 'UNAVAILABLE')
COLS = ['id', 'headword', 'lang', 'meaning', 'category', 'ru_reference', 'gloss', 'gloss_sequence', 'variants', 'context', 'regional',
        'source_name', 'source_url', 'source_license', 'source_ref', 'video_ref', 'video_note', 'description', 'transcription_type',
        'transcription', 'phonology_json', 'animation_ref', 'animation_status', 'status', 'review_notes', 'reviewer', 'reviewed_at',
        'ref_translation_status']

def table(lang, kind):
    assert lang in LANGS and kind in KINDS
    return '%s_%s' % (lang, kind)

def connect():
    DB.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    try:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('PRAGMA synchronous=NORMAL')
        c.execute('PRAGMA temp_store=MEMORY')
        c.execute('PRAGMA cache_size=-16000')
    except Exception:
        pass
    return c

def create_schema(c):
    for l in LANGS:
        for k in KINDS:
            t = table(l, k)
            cols = ', '.join('%s TEXT%s' % (n, ' PRIMARY KEY' if n == 'id' else " DEFAULT ''") for n in COLS)
            c.execute('CREATE TABLE IF NOT EXISTS %s (%s, created_at TEXT, updated_at TEXT, '
                      'CHECK (status IN (%s)))' % (t, cols, ','.join("'%s'" % s for s in STATUSES)))
            c.execute('CREATE INDEX IF NOT EXISTS ix_%s_cat ON %s(category)' % (t, t))
            c.execute('CREATE INDEX IF NOT EXISTS ix_%s_gloss ON %s(gloss)' % (t, t))
            c.execute('CREATE VIRTUAL TABLE IF NOT EXISTS %s_fts USING fts5(id UNINDEXED, headword, meaning, ru_reference, gloss, category, content="")' % t)
    c.execute('CREATE TABLE IF NOT EXISTS import_log (ts TEXT, tbl TEXT, source_file TEXT, rows INT)')
    c.execute('CREATE TABLE IF NOT EXISTS review_log (ts TEXT, tbl TEXT, entry_id TEXT, old_status TEXT, new_status TEXT, reviewer TEXT, note TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, source_text TEXT, source_lang TEXT, target_sl TEXT, gloss_line TEXT, playable INT, missing INT)')

def upsert(c, lang, kind, rows):
    t = table(lang, kind); now = datetime.datetime.now().isoformat(timespec='seconds')
    n = 0
    for r in rows:
        if r.get('status') not in STATUSES: raise ValueError('bad status %r in %s' % (r.get('status'), r.get('id')))
        if not r['id'].startswith(lang + '-'): raise ValueError('id %s does not belong to language %s' % (r['id'], lang))
        vals = [r.get(k, '') for k in COLS]
        c.execute('INSERT OR REPLACE INTO %s (%s, created_at, updated_at) VALUES (%s, ?, ?)' % (
            t, ','.join(COLS), ','.join('?' * len(COLS))), vals + [now, now])
        n += 1
    c.execute('DELETE FROM %s_fts' % t) if False else None
    rebuild_fts(c, t)
    return n

def rebuild_fts(c, t):
    c.execute("INSERT INTO %s_fts(%s_fts) VALUES('delete-all')" % (t, t))
    c.execute('INSERT INTO %s_fts(rowid, id, headword, meaning, ru_reference, gloss, category) '
              'SELECT rowid, id, headword, meaning, ru_reference, gloss, category FROM %s' % (t, t))

def read_jsonl(p):
    return [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]

def build():
    if DB.exists(): backup()
    pass
    c = connect(); create_schema(c)
    for l in LANGS:
        for k in KINDS:
            p = ROOT / 'data' / l / ('%s.jsonl' % k)
            if p.exists():
                n = upsert(c, l, k, read_jsonl(p)); c.execute('INSERT INTO import_log VALUES (?,?,?,?)', (datetime.datetime.now().isoformat(), table(l, k), str(p.relative_to(ROOT)), n))
    c.commit(); return stats(c)

def backup():
    if not DB.exists(): return None
    d = ROOT / 'backup' / 'db'; d.mkdir(parents=True, exist_ok=True)
    p = d / ('translator_%s.sqlite' % datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    src = sqlite3.connect(DB); dst = sqlite3.connect(p); src.backup(dst); dst.close(); src.close(); return p

def stats(c=None):
    c = c or connect(); out = {}
    for l in LANGS:
        out[l] = {}
        for k in KINDS:
            t = table(l, k)
            tot = c.execute('SELECT COUNT(*) FROM %s' % t).fetchone()[0]
            st = {r[0]: r[1] for r in c.execute('SELECT status, COUNT(*) FROM %s GROUP BY status' % t)}
            anim = c.execute("SELECT COUNT(*) FROM %s WHERE transcription<>''" % t).fetchone()[0]
            out[l][k] = dict(total=tot, with_sigml=anim, by_status=st)
    return out

def fts_query(q):
    toks = [''.join(ch for ch in w if ch.isalnum() or ch == '_') for w in q.split()]
    toks = [t for t in toks if t]
    return ' '.join('"%s"*' % t for t in toks)

def search(c, lang, q, kind=None, category=None, limit=50):
    res = []
    for k in ([kind] if kind else KINDS):
        t = table(lang, k)
        fq = fts_query(q) if q else ''
        sql = 'SELECT t.* FROM %s t' % t
        args = []
        where = []
        if fq:
            sql += ' JOIN %s_fts f ON f.rowid = t.rowid' % t
            where.append('%s_fts MATCH ?' % t); args.append(fq)
        if category: where.append('t.category = ?'); args.append(category)
        if where: sql += ' WHERE ' + ' AND '.join(where)
        sql += ' LIMIT ?'; args.append(limit)
        for r in c.execute(sql, args):
            d = dict(r); d['kind'] = k; res.append(d)
    return res[:limit]

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    if a[0] == 'build': print(json.dumps(build(), ensure_ascii=False, indent=1))
    elif a[0] == 'backup': print(backup())
    elif a[0] == 'stats': print(json.dumps(stats(), ensure_ascii=False, indent=1))
    elif a[0] == 'import':
        c = connect(); backup(); n = upsert(c, a[1], a[2], read_jsonl(a[3]))
        c.execute('INSERT INTO import_log VALUES (?,?,?,?)', (datetime.datetime.now().isoformat(), table(a[1], a[2]), a[3], n)); c.commit(); print('imported', n)
    elif a[0] == 'search':
        for r in search(connect(), a[1], ' '.join(a[2:])): print(r['id'], r['headword'], '|', r['meaning'], '|', r['status'])

