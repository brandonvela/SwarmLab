import { readFileSync, writeFileSync } from 'node:fs'
import { cases } from './cases.mjs'
import { grade } from './grade.mjs'
import assert from 'node:assert/strict'
const dir = process.argv[2] || 'benchmarks/v03'
const esc = (x) =>
  String(x)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
const fmt = (x) => esc(JSON.stringify(x))
const count = (a) => a.filter((t) => t.pass).length
const models = ['llama3.2', 'qwen3:8b']
const rows = Object.entries(cases).map(([name, [spec, examples, hidden]]) => {
  const results = models.map((model) => {
    const r = JSON.parse(
      readFileSync(dir + '/' + model.replace(':', '-') + '-' + name + '.json'),
    )
    assert.equal(r.name, name)
    assert.equal(r.model, model)
    const attempts = [r.draft, r.repair].filter(Boolean)
    const final = attempts.at(-1)
    for (const a of attempts) {
      assert.deepEqual(grade(a.code, examples), a.examples)
      assert.deepEqual(grade(a.code, hidden), a.hidden)
    }
    // Added after inspecting a candidate. Report separately from the original test suite.
    const regression =
      name === 'intervals'
        ? grade(final.code, [
            [
              [
                [1, 2],
                [3, 4],
              ],
              [
                [1, 2],
                [3, 4],
              ],
            ],
          ])[0]
        : null
    return { model, attempts, final, regression }
  })
  return { name, spec, results }
})
const cards = models.map((model, i) => {
  const runs = rows.map((r) => r.results[i])
  const calls = runs.flatMap((r) => r.attempts)
  const tests = runs.flatMap((r) => r.final.hidden)
  const solved = runs.filter((r) =>
    [...r.final.examples, ...r.final.hidden].every((t) => t.pass),
  ).length
  const draft = count(runs.flatMap((r) => r.attempts[0].hidden))
  const seconds = (calls.reduce((n, a) => n + a.ms, 0) / 1000).toFixed(1)
  const tokens = calls.reduce((n, a) => n + a.tokens, 0)
  console.log({
    model,
    draft,
    final: count(tests),
    solved,
    seconds,
    tokens,
    calls: calls.length,
    gap: runs[0].regression.pass,
  })
  return `<section><small>${model}</small><h2>${count(tests)}/${tests.length} <span>hidden checks</span></h2>
 <div class="bar"><div style="width:${(100 * count(tests)) / tests.length}%"></div></div>
 <p>${solved}/4 tasks solved · ${draft} checks before repair</p>${seconds} s · ${tokens} tokens · ${calls.length - 4} repairs</section>`
})
function panel({ model, attempts, final, regression }) {
  return `<section><small>${model}</small><h3>${count(final.hidden)}/5 hidden · ${count(final.examples)}/2 examples</h3>
 ${attempts
   .map(
     (
       a,
       i,
     ) => `<details><summary>${i ? 'Repair' : 'Draft'} · ${a.ms / 1000} s</summary><pre>${esc(a.code)}</pre>
 ${[...a.examples, ...a.hidden]
   .filter((t) => !t.pass)
   .map(
     (t) =>
       `<p>Input ${fmt(t.input)}<br>Expected ${fmt(t.expected)}<br>Received ${fmt(t.actual ?? t.error)}</p>`,
   )
   .join('')}</details>`,
   )
   .join('')}
 ${regression ? `<p>Extra gap test · ${regression.pass ? 'Passed' : 'Failed'}<br>[1,2] and [3,4] → ${fmt(regression.actual ?? regression.error)}</p>` : ''}</section>`
}
writeFileSync(
  'functions.html',
  `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SwarmLab • Function trials</title>
<style>body{background:#101923;color:#edf3fb;max-width:1020px;margin:5% auto;padding:0 4%;font:16px/1.55 system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:15px}section{min-width:0;overflow-wrap:anywhere;background:#192733;border-radius:18px;padding:22px;--c:#70ded1}section+section{--c:#c1adff}h1{font-size:clamp(34px,5vw,58px);margin:12px 0;letter-spacing:-.04em}h2{margin:24px 0 0;text-transform:capitalize}section h2{font-size:36px;margin:10px 0}span{font-size:15px}small{color:var(--c,#70ded1);letter-spacing:1px}p{color:#bfd0da}.bar{background:#344756;border-radius:6px;overflow:hidden}.bar div{background:var(--c);height:8px}summary{cursor:pointer;border-top:1px solid #435461;padding:12px 0}pre{white-space:pre-wrap;color:var(--c)}</style>
<small>SWARMLAB / 0.3 &nbsp; • &nbsp; LOCAL CPU</small><h1>Function trials</h1>
<p>One run per model. Each function gets two examples and one repair if an example fails. Hidden cases never enter the prompt. Times include model requests only.</p>
<main>${cards.join('')}</main>
${rows.map((r) => `<h2>${r.name}</h2><p>${esc(r.spec)}</p><main>${r.results.map(panel).join('')}</main>`).join('')}
<p>The extra interval gap test was added after inspecting outputs and is excluded from scores. Tests check values, not time complexity. Expand any draft to read the generated code.</p>`,
)
