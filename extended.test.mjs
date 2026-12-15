import test from 'node:test'
import assert from 'node:assert/strict'
import { extended, refs } from './extended.mjs'
import { grade } from './grade.mjs'
test('twenty tasks with two visible and five hidden examples', () => {
  assert.equal(Object.keys(extended).length, 20)
  for (const [name, [, examples, hidden]] of Object.entries(extended)) {
    assert.equal(examples.length, 2)
    assert.equal(hidden.length, 5)
    assert.equal(
      new Set([...examples, ...hidden].map(([x]) => JSON.stringify(x))).size,
      7,
      name,
    )
  }
})
for (const [name, fn] of Object.entries(refs)) {
  test(name + ' runs in guest', () => {
    const [, examples, hidden] = extended[name]
    assert.ok(
      grade('const solve=' + fn.toString(), [...examples, ...hidden]).every(
        (t) => t.pass,
      ),
    )
  })
}
test('a one-unit gap is disjoint', () =>
  assert.deepEqual(extended.intervals[2].at(-1)[1], [
    [1, 2],
    [3, 4],
  ]))
