import { build } from 'esbuild'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
const folder = process.argv[2] || 'benchmarks/v04'
const rows = readdirSync(folder)
  .filter((f) => f.endsWith('.json'))
  .map((f) => JSON.parse(readFileSync(folder + '/' + f)))
const bundle = await build({
  entryPoints: ['app.jsx'],
  bundle: true,
  minify: true,
  write: false,
})
const agents = readdirSync('benchmarks/v05')
  .filter((f) => f.endsWith('.json'))
  .map((f) => JSON.parse(readFileSync('benchmarks/v05/' + f)))
const data = JSON.stringify({ rows, agents, events: [] }).replaceAll(
  '<',
  '\\u003c',
)
const scripts =
  '<script>window.snapshot=' +
  data +
  '</script><script>' +
  bundle.outputFiles[0].text +
  '</script>'
writeFileSync(
  '../SwarmLab-v0.8.1.html',
  readFileSync('web/index.html', 'utf8').replace(
    /<script src="\/app.js"><\/script>/,
    () => scripts,
  ),
)
