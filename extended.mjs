import { cases } from './cases.mjs'
export const extended = structuredClone(cases)
extended.intervals[2][4] = [
  [
    [1, 2],
    [3, 4],
  ],
  [
    [1, 2],
    [3, 4],
  ],
]
const lists = [
  [2, 3, 2],
  [1, 1, 4],
  [],
  [0],
  [-1, -1, 0, 1],
  [10, 2, 10, 2],
  [1, 3, 2, 2, 5],
]
const strings = [
  'hello world',
  'a b a',
  '',
  '   ',
  'Hello HELLO',
  'foo\tbar  baz',
  'x x y x',
]
export const refs = {}
function add(name, spec, inputs, fn) {
  const data = inputs.map((x) => [x, fn(structuredClone(x))])
  refs[name] = fn
  extended[name] = [spec, data.slice(0, 2), data.slice(2)]
}
add(
  'dedupe',
  'Remove duplicate numbers, preserving first appearance order.',
  lists,
  (x) => [...new Set(x)],
)
add(
  'median',
  'Median of a number array. Average the middle pair for even length. Empty returns null.',
  lists,
  (x) => {
    x.sort((a, b) => a - b)
    return x.length
      ? (x[Math.floor(x.length / 2)] + x[Math.floor((x.length - 1) / 2)]) / 2
      : null
  },
)
add(
  'runs',
  'Run-length encode consecutive identical numbers into [value,count] pairs.',
  lists,
  (x) =>
    x.reduce((a, n) => {
      if (a.length && a[a.length - 1][0] === n) a[a.length - 1][1]++
      else a.push([n, 1])
      return a
    }, []),
)
add(
  'balances',
  'Return running balances starting from zero after each transaction in a number array.',
  lists,
  (x) => x.map((_, i) => x.slice(0, i + 1).reduce((a, b) => a + b, 0)),
)
add(
  'singleton',
  'Return first number appearing exactly once or null.',
  lists,
  (x) => x.find((n) => x.indexOf(n) === x.lastIndexOf(n)) ?? null,
)
add(
  'slug',
  'Trim, lowercase and replace whitespace runs with a single hyphen.',
  strings,
  (x) => x.trim().toLowerCase().replace(/\s+/g, '-'),
)
add(
  'words',
  'Count distinct case insensitive whitespace-separated words.',
  strings,
  (x) => new Set(x.toLowerCase().split(/\s+/).filter(Boolean)).size,
)
add(
  'initials',
  'Return uppercase first letters of whitespace-separated words joined without spaces.',
  strings,
  (x) =>
    x
      .split(/\s+/)
      .filter(Boolean)
      .map((w) => w[0].toUpperCase())
      .join(''),
)
add(
  'path',
  'Normalize absolute Unix paths: ignore dot and empty parts, parent .. stops at root. No trailing slash except root.',
  ['/a/../b', '/a//b/', '/', '/../../c', '/x/./z', '/a/b/../..', '/.git/...'],
  (x) => {
    let a = []
    for (let s of x.split('/'))
      if (s === '..') a.pop()
      else if (s && s !== '.') a.push(s)
    return '/' + a.join('/')
  },
)
add(
  'duration',
  'Format nonnegative integer seconds as HH:MM:SS, zero padded, hours may exceed 99.',
  [65, 3601, 0, 59, 86400, 360000, 3599],
  (x) =>
    [Math.floor(x / 3600), Math.floor(x / 60) % 60, x % 60]
      .map((n) => String(n).padStart(2, '0'))
      .join(':'),
)
add(
  'brackets',
  'Return true for balanced properly nested () [] {}. Ignore other characters.',
  ['([])', '(]', '', '([)]', 'a(b)c', ']', '{{}'],
  (x) => {
    let s = x.replace(/[^(){}[\]]/g, '')
    while (/\(\)|\[\]|\{\}/.test(s)) s = s.replace(/\(\)|\[\]|\{\}/g, '')
    return !s
  },
)
add(
  'chunks',
  'Split input.items into arrays of length input.size with the last possibly shorter.',
  lists.map((items, i) => ({ items, size: 1 + (i % 3) })),
  (x) =>
    Array.from({ length: Math.ceil(x.items.length / x.size) }, (_, i) =>
      x.items.slice(i * x.size, (i + 1) * x.size),
    ),
)
add(
  'rotate',
  'Rotate array input.items right by input.k steps. Empty returns [].',
  lists.map((items, i) => ({ items, k: i + 1 })),
  (x) => {
    let n = x.k % x.items.length
    return x.items.slice(-n).concat(x.items.slice(0, -n))
  },
)
add(
  'intersection',
  'Given two arrays return distinct common numbers in order of first array.',
  lists.map((x, i) => [x, lists[(i + 5) % 7]]),
  (x) => [...new Set(x[0])].filter((n) => x[1].includes(n)),
)
add(
  'pagination',
  'Given [totalItems,pageSize] return page count. Zero items gives zero.',
  [
    [9, 4],
    [6, 2],
    [0, 4],
    [1, 10],
    [100, 10],
    [101, 10],
    [12, 1],
  ],
  (x) => Math.ceil(x[0] / x[1]),
)
add(
  'ipv4',
  'Validate dotted IPv4 as four decimal integers 0 to 255 without leading zeros. Return boolean.',
  [
    '1.2.3.4',
    '256.1.1.1',
    '0.0.0.0',
    '1.02.3.4',
    '255.255.255.255',
    '1.2.3',
    '1..2.3',
  ],
  (x) =>
    x.split('.').length === 4 &&
    x.split('.').every((n) => /^(0|[1-9]\d*)$/.test(n) && +n <= 255),
)
