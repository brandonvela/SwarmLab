import { readFileSync } from 'node:fs'
import { cases } from '../cases.mjs'
import { extended, refs } from '../extended.mjs'
import { grade } from '../grade.mjs'

const { op, code, tests, name, inputs } = JSON.parse(readFileSync(0, 'utf8'))
function run() {
  switch (op) {
    case 'cases': return cases
    case 'extended': return extended
    case 'grade': return grade(code, tests)
    case 'labels': return inputs.map(x => [x, refs[name](structuredClone(x))])
    default: throw Error('Unknown operation')
  }
}
process.stdout.write(JSON.stringify(run()))
