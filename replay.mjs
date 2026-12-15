import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { extended } from './extended.mjs'
import { grade } from './grade.mjs'
const dir = process.argv[2] || 'benchmarks/v04'
const load = (model) =>
  Object.entries(extended).map(([name, [, examples, hidden]]) => {
    const r = JSON.parse(
      readFileSync(dir + '/' + model.replace(':', '-') + '-' + name + '.json'),
    )
    assert.equal(r.name, name)
    assert.equal(r.model, model)
    assert.equal(
      Boolean(r.repair),
      r.draft.examples.some((t) => !t.pass),
    )
    for (const a of [r.draft, r.repair].filter(Boolean)) {
      assert.deepEqual(grade(a.code, examples), a.examples)
      assert.deepEqual(grade(a.code, hidden), a.hidden)
    }
    return [r.draft, r.repair].filter(Boolean)
  })
const llama = load('llama3.2'),
  qwen = load('qwen3:8b')
const routed = llama.map(([draft], i) =>
  draft.examples.every((t) => t.pass) ? [draft] : [draft, ...qwen[i]],
)
function summary(runs) {
  const finals = runs.map((a) => a.at(-1))
  const score = (a) => a.flatMap((x) => x.hidden).filter((t) => t.pass).length
  return {
    solved: finals.filter((a) =>
      [...a.examples, ...a.hidden].every((t) => t.pass),
    ).length,
    draft: score(runs.map((a) => a[0])),
    final: score(finals),
    calls: runs.flat().length,
    tokens: runs.flat().reduce((s, a) => s + a.tokens, 0),
    seconds: runs.flat().reduce((s, a) => s + a.ms, 0) / 1000,
  }
}
console.table({
  llama: summary(llama),
  qwen: summary(qwen),
  simulatedFallback: summary(routed),
})
