import { grade } from '../sandbox/grade.mjs'
export function verify({ validation, tasks }, extra = []) {
  const names = [],
    failed = []
  const check = (name, code, input, expected) => {
    names.push(name)
    if (!grade(code, [[input, expected]])[0].pass) failed.push(name)
  }
  const values = [
    ' Ok ',
    '',
    null,
    false,
    0,
    {},
    [],
    '  ',
    'a'.repeat(100),
    'a'.repeat(101),
    ...extra,
  ]
  for (const [i, v] of values.entries()) {
    const s = typeof v === 'string' ? v.trim() : ''
    check(
      'title-' + i,
      validation + '\nfunction solve(v){return normalize(v)}',
      v,
      s.length && s.length <= 100 ? s : null,
    )
  }
  const code =
    validation + '\n' + tasks + '\nfunction solve(v){return apply(v)}'
  const a = { id: 1, title: 'First', done: false },
    b = { id: 2, title: 'Second', done: true }
  const input = { tasks: [a, b], id: 1, done: true }
  for (const [name, changes, expected] of [
    [
      'create',
      { action: 'create', id: 9, title: ' New ' },
      [a, b, { id: 9, title: 'New', done: false }],
    ],
    ['blank', { action: 'create', id: 9, title: ' ' }, [a, b]],
    ['complete', { action: 'update' }, [{ ...a, done: true }, b]],
    [
      'reopen',
      { action: 'update', id: 2, done: false },
      [a, { ...b, done: false }],
    ],
    ['remove', { action: 'delete' }, [b]],
    ['absent', { action: 'delete', id: 99 }, [a, b]],
    ['unknown', { action: 'other' }, [a, b]],
  ]) {
    check(name, code, { ...input, ...changes }, expected)
  }
  return { total: names.length, failed }
}
