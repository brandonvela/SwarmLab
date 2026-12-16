import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync, readFileSync } from 'node:fs'
import { once } from 'node:events'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createApp } from './server.mjs'
import { verify } from './verify.mjs'

const fixture = 'benchmarks/v06'
test('new checks reject stale verified output that reuses ids', () => {
  assert.throws(() => createApp(fixture + '/initial', ':memory:'), /Unverified/)
})
test('title and ID checks reject unsafe drafts', () => {
  const tasks = 'function apply(x){return x.tasks}'
  const result = verify({
    validation: 'function normalize(x){return x.trim().toLowerCase()}',
    tasks,
  })
  assert.ok(result.failed.includes('create'))
  assert.ok(result.failed.includes('title-0'))
})
test('API lifecycle, rejected input, non-reused IDs and SQLite restart', async (t) => {
  const folder = mkdtempSync(join(tmpdir(), 'swarm-test-'))
  let server, base
  async function start() {
    server = createApp(fixture, join(folder, 'test.sqlite'))
    server.listen(0, '127.0.0.1')
    await once(server, 'listening')
    base = 'http://127.0.0.1:' + server.address().port
  }
  const stop = () => new Promise((resolve) => server.close(resolve))
  t.after(async () => {
    if (server?.listening) await stop()
    rmSync(folder, { recursive: true, force: true })
  })
  await start()
  async function call(method, path, status, body) {
    const res = await fetch(base + path, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    const json = await res.json()
    assert.equal(res.status, status, JSON.stringify(json))
    return json
  }
  assert.equal(
    (
      await fetch(base + '/tasks', {
        headers: { Origin: 'https://example.org' },
      })
    ).status,
    403,
  )
  assert.equal((await fetch(base)).status, 200)
  for (const title of ['  ', null, 5, 'x'.repeat(101)])
    await call('POST', '/tasks', 422, { title })
  const a = await call('POST', '/tasks', 201, { title: '  Review PR  ' })
  assert.deepEqual(a, { id: 1, title: 'Review PR', done: false })
  await call('PATCH', '/tasks/1', 422, { done: 'true' })
  await call('PATCH', '/tasks/1', 200, { done: true })
  await stop()
  await start()
  assert.deepEqual(await call('GET', '/tasks', 200), [{ ...a, done: true }])
  await call('DELETE', '/tasks/1', 200)
  await call('DELETE', '/tasks/1', 404)
  assert.equal((await call('POST', '/tasks', 201, { title: 'Next' })).id, 2)
})
