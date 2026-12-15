import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { extended, refs } from './extended.mjs'
import { grade } from './grade.mjs'
for (const name of ['dedupe', 'median', 'words']) {
  test(name + ' verifies tester labels, selected candidate and overlap', () => {
    const r = JSON.parse(readFileSync('benchmarks/v05/' + name + '.json'))
    assert.equal(r.stage, 'complete')
    assert.deepEqual(
      r.steps.slice(0, 4).map((s) => s.role),
      ['tester', 'planner', 'coder', 'reviewer'],
    )
    assert.ok(r.steps.length <= 5)
    const [, examples, hidden] = extended[name]
    for (const [input, expected] of r.tests)
      assert.deepEqual(refs[name](structuredClone(input)), expected)
    const draft = r.steps[2].output
    const patch = r.steps[4]?.output
    const visible = [...examples, ...r.tests]
    assert.equal(
      r.code,
      patch && grade(patch, visible).every((t) => t.pass) ? patch : draft,
    )
    assert.deepEqual(grade(r.code, visible), r.checks)
    assert.deepEqual(grade(draft, hidden), r.before)
    assert.deepEqual(grade(r.code, hidden), r.after)
    const filtered = r.after.filter(
      (t) =>
        !r.tests.some(([x]) => JSON.stringify(x) === JSON.stringify(t.input)),
    )
    assert.equal(r.overlap, 5 - filtered.length)
    console.log(
      name,
      filtered.filter((t) => t.pass).length,
      '/',
      filtered.length,
      'non-overlapping checks',
    )
  })
}
