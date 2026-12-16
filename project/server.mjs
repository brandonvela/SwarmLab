import { createServer } from 'node:http'
import { DatabaseSync } from 'node:sqlite'
import { readFileSync, mkdirSync } from 'node:fs'
import { isDeepStrictEqual } from 'node:util'
import { pathToFileURL } from 'node:url'
import { grade } from '../sandbox/grade.mjs'
import { verify } from './verify.mjs'

export function createApp(dir, dbPath) {
  const read = (n) => readFileSync(dir + '/' + n, 'utf8')
  const files = { validation: read('validation.js'), tasks: read('tasks.js') }
  const trace = JSON.parse(read('trace.json'))
  if (trace.stage !== 'verified' || verify(files, trace.extra).failed.length)
    throw Error('Unverified project')
  const code =
    files.validation +
    '\n' +
    files.tasks +
    '\nfunction solve(v){return apply(v)}'
  const db = new DatabaseSync(dbPath)
  db.exec(
    "CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, data TEXT NOT NULL, next INTEGER NOT NULL); INSERT OR IGNORE INTO state VALUES(1,'[]',1)",
  )
  const server = createServer(async (req, res) => {
    const send = (status, object) => {
      res.writeHead(status, {
        'content-type': 'application/json',
        'cache-control': 'no-store',
      })
      res.end(JSON.stringify(object))
    }
    try {
      const host = '127.0.0.1:' + server.address().port
      if (
        req.headers.host !== host ||
        (req.headers.origin && req.headers.origin !== 'http://' + host)
      )
        return send(403, { error: 'Local requests only' })
      const { method, url } = req
      if (url === '/' && method === 'GET') {
        res.writeHead(200, {
          'content-type': 'text/html; charset=utf-8',
          'content-security-policy':
            "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'",
        })
        return res.end(readFileSync(new URL('./tasks.html', import.meta.url)))
      }
      const match = url.match(/^\/tasks\/([1-9]\d*)$/)
      if (url !== '/tasks' && !match)
        return send(404, { error: 'Unknown route' })
      if (!(match ? ['PATCH', 'DELETE'] : ['GET', 'POST']).includes(method))
        return send(405, { error: 'Unsupported method' })
      let body = {}
      if (['PATCH', 'POST'].includes(method)) {
        if (req.headers['content-type']?.split(';')[0] !== 'application/json')
          return send(415, { error: 'JSON required' })
        let chunks = [],
          size = 0
        for await (const chunk of req) {
          size += chunk.length
          if (size > 4096) return send(413, { error: 'Request too large' })
          chunks.push(chunk)
        }
        try {
          body = JSON.parse(Buffer.concat(chunks).toString())
        } catch {
          return send(400, { error: 'Invalid JSON' })
        }
      }
      const { data, next } = db
        .prepare('SELECT data,next FROM state WHERE id=1')
        .get()
      const tasks = JSON.parse(data)
      if (method === 'GET') return send(200, tasks)
      const id = match ? Number(match[1]) : next
      if (match && !tasks.some((t) => t.id === id))
        return send(404, { error: 'Task not found' })
      const action = { POST: 'create', PATCH: 'update', DELETE: 'delete' }[
        method
      ]
      const title = typeof body?.title === 'string' ? body.title.trim() : ''
      const done = body?.done
      if (method === 'POST' && (!title || title.length > 100))
        return send(422, { error: 'Enter a title of 1–100 characters' })
      if (method === 'PATCH' && typeof done !== 'boolean')
        return send(422, { error: 'Expected boolean done' })
      if (method === 'POST' && tasks.length >= 200)
        return send(409, { error: '200 task limit' })
      const expected =
        method === 'POST'
          ? [...tasks, { id, title, done: false }]
          : method === 'DELETE'
            ? tasks.filter((t) => t.id !== id)
            : tasks.map((t) => (t.id === id ? { ...t, done } : t))
      const { actual } = grade(code, [
        [{ tasks, action, id, title: body?.title, done }, expected],
      ])[0]
      if (!isDeepStrictEqual(expected, actual))
        return send(500, { error: 'Generated update rejected' })
      db.prepare('UPDATE state SET data=?,next=? WHERE id=1').run(
        JSON.stringify(actual),
        next + Number(method === 'POST'),
      )
      send(
        method === 'POST' ? 201 : 200,
        actual.find((t) => t.id === id) ?? { deleted: id },
      )
    } catch {
      send(500, { error: 'Request failed' })
    }
  })
  server.on('close', () => db.close())
  return server
}
if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  mkdirSync('runs', { recursive: true })
  createApp(process.argv[2] || 'benchmarks/v06', 'runs/tasks.sqlite').listen(
    8060,
    '127.0.0.1',
    () => console.log('http://127.0.0.1:8060'),
  )
}
