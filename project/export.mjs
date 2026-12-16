import { readFileSync, writeFileSync, copyFileSync } from 'node:fs'
import { join } from 'node:path'
import { verify } from './verify.mjs'
export function packageProject(dir) {
  const read = (n) => readFileSync(join(dir, n), 'utf8')
  const trace = JSON.parse(read('trace.json'))
  if (
    trace.stage !== 'verified' ||
    verify(
      { validation: read('validation.js'), tasks: read('tasks.js') },
      trace.extra,
    ).failed.length
  )
    throw Error('Failed verification')
  for (const f of ['verify.mjs', 'server.mjs']) {
    const source = readFileSync(new URL(f, import.meta.url), 'utf8')
    writeFileSync(
      join(dir, f),
      source
        .replace('../sandbox/grade.mjs', './grade.mjs')
        .replace('benchmarks/v06', '.'),
    )
  }
  copyFileSync(new URL('../sandbox/grade.mjs', import.meta.url), join(dir, 'grade.mjs'))
  copyFileSync(
    new URL('./tasks.html', import.meta.url),
    join(dir, 'tasks.html'),
  )
  writeFileSync(
    join(dir, 'package.json'),
    JSON.stringify(
      {
        name: 'swarm-tasks',
        private: true,
        type: 'module',
        scripts: { start: 'node server.mjs', test: 'node --test' },
        dependencies: { 'quickjs-emscripten': '0.31.0' },
      },
      null,
      2,
    ),
  )
  writeFileSync(
    join(dir, 'smoke.test.mjs'),
    `import test from 'node:test'
import {createApp} from './server.mjs'
test('generated project passes contract checks',()=>createApp(import.meta.dirname,':memory:').close())
`,
  )
  writeFileSync(
    join(dir, 'README.md'),
    '# Task manager\n\nUse Node 24. Run npm install --ignore-scripts, npm test, then npm start. Open http://127.0.0.1:8060. The local database lives in runs/. Qwen generated validation.js and tasks.js. SwarmLab supplied the host and tests.\n',
  )
}
